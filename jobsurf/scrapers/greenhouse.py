"""Scraper for Greenhouse Job Board API (`boards-api.greenhouse.io`)."""

from urllib.parse import urlparse

import httpx

from jobsurf.http import request_with_retry
from jobsurf.models import Job, SiteConfig
from jobsurf.scrapers.base import BaseScraper


def _resolve_board_token(site: SiteConfig) -> str:
    board = str(site.params.get("board") or "").strip()
    if board:
        return board

    parts = [p for p in urlparse(site.url).path.split("/") if p]
    if "boards" in parts:
        idx = parts.index("boards")
        if idx + 1 < len(parts):
            return parts[idx + 1]
    if parts:
        return parts[-1]
    raise ValueError(f"Cannot determine Greenhouse board token for site {site.id}")


class GreenhouseScraper(BaseScraper):
    """Fetch jobs from the public Greenhouse Job Board API."""

    def fetch(self, client: httpx.Client, site: SiteConfig) -> list[Job]:
        board = _resolve_board_token(site)
        api_url = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs"
        allowed_locations = [
            str(loc).strip().lower()
            for loc in (site.params.get("locations") or [])
            if str(loc).strip()
        ]

        resp = request_with_retry(client, "GET", api_url)
        raw_jobs = resp.json().get("jobs") or []

        jobs: list[Job] = []
        for raw in raw_jobs:
            job_id = str(raw.get("id") or "").strip()
            title = str(raw.get("title") or "").strip()
            if not job_id or not title:
                continue

            location = str((raw.get("location") or {}).get("name") or "").strip()
            if allowed_locations and not any(loc in location.lower() for loc in allowed_locations):
                continue

            url = str(raw.get("absolute_url") or site.url).strip()
            jobs.append(
                Job(
                    uid=f"{site.id}:{job_id}",
                    site_id=site.id,
                    company=site.company,
                    title=title,
                    location=location,
                    url=url,
                )
            )
        return jobs
