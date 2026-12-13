"""Runner that orchestrates parallel scraping across configured sites and syncs with storage."""

from concurrent.futures import ThreadPoolExecutor

import httpx

from jobsurf.http import create_client
from jobsurf.models import Job, ScrapeResult, SiteConfig
from jobsurf.scrapers import get_scraper
from jobsurf.storage import JobStorage

_MAX_WORKERS = 8


def _fetch_one(
    site: SiteConfig,
    client: httpx.Client,
) -> tuple[SiteConfig, list[Job] | None, str | None]:
    try:
        scraper = get_scraper(site.scraper)
        jobs = scraper.fetch(client, site)
        return site, jobs, None
    except Exception as exc:
        return site, None, str(exc)


def run_sites(
    sites: list[SiteConfig],
    storage: JobStorage,
    *,
    site_id: str | None = None,
    max_workers: int = _MAX_WORKERS,
) -> list[ScrapeResult]:
    """Run scrapers in parallel for enabled sites (or a specific site_id) and sync with SQLite."""
    if site_id is not None:
        targets = [s for s in sites if s.id == site_id]
        if not targets:
            available = ", ".join(s.id for s in sites)
            raise ValueError(f"Unknown site '{site_id}'. Available: {available}")
    else:
        targets = [s for s in sites if s.enabled]

    if not targets:
        return []

    workers = max(1, min(max_workers, len(targets)))
    with (
        create_client(verify_ssl=True) as verified_client,
        create_client(verify_ssl=False) as unverified_client,
        ThreadPoolExecutor(max_workers=workers) as pool,
    ):
        futures = [
            pool.submit(
                _fetch_one,
                site,
                verified_client if site.verify_ssl else unverified_client,
            )
            for site in targets
        ]
        fetched = [future.result() for future in futures]

    results: list[ScrapeResult] = []
    for site, jobs, error in fetched:
        if error is not None or jobs is None:
            results.append(ScrapeResult(site=site, error=error or "Unknown error"))
        else:
            new_jobs = storage.sync_site(site.id, jobs)
            results.append(ScrapeResult(site=site, jobs=jobs, new_jobs=new_jobs))

    return results
