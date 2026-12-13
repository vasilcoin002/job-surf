"""Runner that orchestrates scraping across configured sites and syncs with storage."""

from jobsurf.http import create_client
from jobsurf.models import ScrapeResult, SiteConfig
from jobsurf.scrapers import get_scraper
from jobsurf.storage import JobStorage


def run_sites(
    sites: list[SiteConfig],
    storage: JobStorage,
    *,
    site_id: str | None = None,
) -> list[ScrapeResult]:
    """Run scrapers for all enabled sites (or a specific site_id) and sync with SQLite."""
    if site_id is not None:
        targets = [s for s in sites if s.id == site_id]
        if not targets:
            available = ", ".join(s.id for s in sites)
            raise ValueError(f"Unknown site '{site_id}'. Available: {available}")
    else:
        targets = [s for s in sites if s.enabled]

    results: list[ScrapeResult] = []
    with (
        create_client(verify_ssl=True) as verified_client,
        create_client(verify_ssl=False) as unverified_client,
    ):
        for site in targets:
            client = verified_client if site.verify_ssl else unverified_client
            try:
                scraper = get_scraper(site.scraper)
                jobs = scraper.fetch(client, site)
                new_jobs = storage.sync_site(site.id, jobs)
                results.append(ScrapeResult(site=site, jobs=jobs, new_jobs=new_jobs))
            except Exception as exc:
                results.append(ScrapeResult(site=site, error=str(exc)))

    return results
