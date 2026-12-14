"""Console reporting with Rich tables and relevance highlighting."""

from collections.abc import Sequence
import re

from rich.console import Console
from rich.table import Table

from jobsurf.models import Job, ScrapeResult

_HIGHLIGHT_RE = re.compile(
    r"\b(?:java|kotlin|jvm|spring|intern|internship|junior|trainee|developer|programmer|praktikum|werkstudent"
    r"|softwar\w*|st[aá][zž](?:ist[ak])?|brig[aá]d\w*|zkr[aá]cen\w*|[cč][aá]ste[cč]n\w*"
    r"|v[yý]voj[aá][rř]\w*|program[aá]tor\w*|absolvent\w*)\b"
    r"|part[\s\-]?time",
    re.IGNORECASE,
)
_JAVA_RE = re.compile(r"\b(?:java|kotlin|jvm|spring)\b", re.IGNORECASE)


def is_highlighted(title: str) -> bool:
    """Return True if the job title matches key developer/junior/intern terms."""
    return bool(_HIGHLIGHT_RE.search(title))


def is_java_role(title: str) -> bool:
    """Return True if the job title mentions Java/Kotlin/JVM/Spring."""
    return bool(_JAVA_RE.search(title))


def render_summary(results: list[ScrapeResult], console: Console) -> None:
    """Print per-site scrape status summary."""
    table = Table(title="Site Summary", show_lines=False)
    table.add_column("Site", style="bold")
    table.add_column("Company")
    table.add_column("Status")
    table.add_column("Active", justify="right")
    table.add_column("New", justify="right")

    for res in results:
        if res.ok:
            status = "[green]OK[/green]"
            active_str = str(len(res.jobs))
            new_count = len(res.new_jobs)
            new_str = f"[bold cyan]{new_count}[/bold cyan]" if new_count > 0 else "0"
        else:
            status = f"[red]ERROR: {res.error}[/red]"
            active_str = "-"
            new_str = "-"
        table.add_row(res.site.id, res.site.company, status, active_str, new_str)

    console.print(table)


def render_jobs(
    jobs: Sequence[Job | dict[str, object]],
    *,
    title: str,
    console: Console,
    empty_message: str = "No jobs to display.",
) -> None:
    """Print a compact table of jobs followed by clean, copyable URLs."""
    if not jobs:
        console.print(f"[dim]{empty_message}[/dim]")
        return

    table = Table(title=title, show_lines=False)
    table.add_column("#", justify="right", style="dim")
    table.add_column("★", justify="center", width=3)
    table.add_column("Company", style="cyan", no_wrap=True)
    table.add_column("Title", style="bold")
    table.add_column("Location")

    rows_data: list[tuple[int, bool, str, str, str, str]] = []
    for idx, item in enumerate(jobs, start=1):
        if isinstance(item, Job):
            company = item.company
            job_title = item.title
            location = item.location
            url = item.url
        else:
            company = str(item.get("company") or "")
            job_title = str(item.get("title") or "")
            location = str(item.get("location") or "")
            url = str(item.get("url") or "")

        highlighted = is_highlighted(job_title)
        star = "[bold yellow]★[/bold yellow]" if highlighted else ""
        table.add_row(str(idx), star, company, job_title, location)
        rows_data.append((idx, highlighted, company, job_title, location, url))

    console.print(table)
    console.print("\n[bold]Links:[/bold]")
    for idx, highlighted, company, job_title, location, url in rows_data:
        star_prefix = "[bold yellow]★[/bold yellow] " if highlighted else ""
        loc_suffix = f" [dim]({location})[/dim]" if location else ""
        console.print(f"[dim][{idx}][/dim] {star_prefix}[cyan]{company}[/cyan] — {job_title}{loc_suffix}")
        console.print(url, soft_wrap=True, markup=False, highlight=False)
