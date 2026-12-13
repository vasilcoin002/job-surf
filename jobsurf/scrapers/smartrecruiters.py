"""Scraper for SmartRecruiters public postings API (e.g. 2N)."""

from urllib.parse import urlparse

import httpx

from jobsurf.http import request_with_retry
from jobsurf.models import Job, SiteConfig
from jobsurf.scrapers.base import BaseScraper

_PAGE_LIMIT = 100


class SmartRecruitersScraper(BaseScraper):
    """Fetch jobs via `api.smartrecruiters.com/v1/companies/{slug}/postings`."""

    def fetch(self, client: httpx.Client, site: SiteConfig) -> list[Job]:
        slug = str(site.params.get("company_slug") or "").strip()
        if not slug:
            parts = [p for p in urlparse(site.url).path.split("/") if p]
            if not parts:
                raise ValueError(f"Cannot determine SmartRecruiters company_slug for {site.id}")
            slug = parts[-1]

        allowed_cities = {
            str(c).strip().lower()
            for c in (site.params.get("cities") or [])
            if str(c).strip()
        }

        api_url = f"https://api.smartrecruiters.com/v1/companies/{slug}/postings"
        all_jobs: list[Job] = []
        offset = 0
        total_found = _PAGE_LIMIT

        while offset < total_found:
            resp = request_with_retry(
                client,
                "GET",
                api_url,
                params={"limit": _PAGE_LIMIT, "offset": offset},
            )
            data = resp.json()
            total_found = int(data.get("totalFound") or 0)
            items = data.get("content") or []
            if not items:
                break

            for item in items:
                job_id = str(item.get("id") or "").strip()
                title = str(item.get("name") or "").strip()
                if not job_id or not title:
                    continue

                city = str((item.get("location") or {}).get("city") or "").strip()
                if allowed_cities and city.lower() not in allowed_cities:
                    continue

                all_jobs.append(
                    Job(
                        uid=f"{site.id}:{job_id}",
                        site_id=site.id,
                        company=site.company,
                        title=title,
                        location=city,
                        url=f"https://jobs.smartrecruiters.com/{slug}/{job_id}",
                    )
                )

            offset += len(items)

        return all_jobs
