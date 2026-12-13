"""Command-line interface for JobSurf."""

import argparse
from pathlib import Path
import sys

from rich.console import Console

from jobsurf.config import DEFAULT_CONFIG_PATH, load_sites_config
from jobsurf.report import is_java_role, render_jobs, render_summary
from jobsurf.runner import run_sites
from jobsurf.storage import DEFAULT_DB_PATH, JobStorage


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jobsurf",
        description="Track new IT job postings across company career sites.",
    )
    sub = parser.add_subparsers(dest="command")

    run_p = sub.add_parser("run", help="Fetch sites, show new jobs, and mark them seen")
    run_p.add_argument("--site", help="Run only a specific site ID from sites.yaml")
    run_p.add_argument(
        "--keep-new",
        action="store_true",
        help="Do not mark displayed new jobs as seen",
    )
    run_p.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    run_p.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)

    list_p = sub.add_parser("list", help="List stored jobs from the local database")
    list_p.add_argument("--site", help="Filter by site ID")
    list_p.add_argument("--java", action="store_true", help="Show only Java/Kotlin/JVM/Spring roles")
    seen_group = list_p.add_mutually_exclusive_group()
    seen_group.add_argument("--new", action="store_true", help="Show only unseen jobs")
    seen_group.add_argument("--seen", action="store_true", help="Show only seen jobs")
    list_p.add_argument(
        "--all",
        action="store_true",
        dest="include_inactive",
        help="Include inactive jobs that disappeared from sites",
    )
    list_p.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)

    return parser


def _cmd_run(args: argparse.Namespace, console: Console) -> int:
    sites = load_sites_config(args.config)
    with JobStorage(args.db) as storage:
        with console.status("Fetching career sites..."):
            results = run_sites(sites, storage, site_id=args.site)
        render_summary(results, console)

        unseen = storage.get_unseen_jobs(site_id=args.site)
        render_jobs(
            unseen,
            title=f"New Jobs ({len(unseen)})",
            console=console,
            empty_message="No new jobs found.",
        )

        if unseen and not args.keep_new:
            marked = storage.mark_seen([job.uid for job in unseen])
            console.print(f"[dim]Marked {marked} job(s) as seen.[/dim]")

    has_errors = any(not r.ok for r in results)
    return 1 if has_errors else 0


def _cmd_list(args: argparse.Namespace, console: Console) -> int:
    seen_filter: bool | None = None
    if args.new:
        seen_filter = False
    elif args.seen:
        seen_filter = True

    with JobStorage(args.db) as storage:
        rows = storage.list_jobs(
            active_only=not args.include_inactive,
            seen=seen_filter,
            site_id=args.site,
        )

    if args.java:
        rows = [r for r in rows if is_java_role(str(r.get("title") or ""))]

    render_jobs(
        rows,
        title=f"Stored Jobs ({len(rows)})",
        console=console,
        empty_message="No matching jobs in database.",
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    # Default to `run` when invoked without a subcommand (or with run flags directly)
    if not raw_argv or (raw_argv[0].startswith("-") and raw_argv[0] not in ("-h", "--help")):
        raw_argv = ["run", *raw_argv]

    parser = _build_parser()
    args = parser.parse_args(raw_argv)
    console = Console()

    if args.command == "run":
        return _cmd_run(args, console)
    if args.command == "list":
        return _cmd_list(args, console)
    parser.print_help()
    return 0
