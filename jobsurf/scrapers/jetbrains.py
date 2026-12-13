"""Scraper for JetBrains Careers (Greenhouse JSON feed)."""

from urllib.parse import parse_qs, urlparse

import httpx

from jobsurf.http import request_with_retry
from jobsurf.models import Job, SiteConfig
from jobsurf.scrapers.base import BaseScraper

_FEED_URL = "https://resources.jetbrains.com/greenhouse/greenhouse-data.json"


def _extract_job_category(raw_job: dict) -> str:
    for meta in raw_job.get("metadata") or []:
        if isinstance(meta, dict) and str(meta.get("name") or "").lower() == "job category":
            return str(meta.get("value") or "").strip()
    return ""


class JetBrainsScraper(BaseScraper):
    """Fetch JetBrains jobs from their Greenhouse JSON feed and apply URL filters locally."""

    def fetch(self, client: httpx.Client, site: SiteConfig) -> list[Job]:
        qs = parse_qs(urlparse(site.url).query, keep_blank_values=False)
        allowed_locations = {loc.strip() for loc in qs.get("location", []) if loc.strip()}
        allowed_categories = {cat.strip() for cat in qs.get("jobCategory", []) if cat.strip()}

        resp = request_with_retry(client, "GET", _FEED_URL)
        data = resp.json()
        raw_jobs = data.get("jobs") or []

        jobs: list[Job] = []
        for raw in raw_jobs:
            job_id = str(raw.get("id") or "").strip()
            title = str(raw.get("title") or "").strip()
            if not job_id or not title:
                continue

            loc_str = str((raw.get("location") or {}).get("name") or "").strip()
            job_locs = {part.strip() for part in loc_str.split(";") if part.strip()}
            if allowed_locations and not (job_locs & allowed_locations):
                continue

            category = _extract_job_category(raw)
            if allowed_categories and category not in allowed_categories:
                continue

            # Keep display location concise if there are many offices
            display_loc = (
                ", ".join(sorted(job_locs & allowed_locations))
                if allowed_locations
                else loc_str
            )
            jobs.append(
                Job(
                    uid=f"{site.id}:{job_id}",
                    site_id=site.id,
                    company=site.company,
                    title=title,
                    location=display_loc,
                    url=f"https://job-boards.eu.greenhouse.io/jetbrains/jobs/{job_id}",
                )
            )
        return jobs
