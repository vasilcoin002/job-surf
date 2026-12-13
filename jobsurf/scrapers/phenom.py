"""Scraper for Phenom People career sites (PwC, MSD)."""

import json
import re
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import httpx

from jobsurf.http import request_with_retry
from jobsurf.models import Job, SiteConfig
from jobsurf.scrapers.base import BaseScraper

_PHAPP_DDO_RE = re.compile(r"phApp\.ddo\s*=\s*(\{.*?\});\s*phApp", re.DOTALL)
_PHAPP_BASE_URL_RE = re.compile(r'"baseUrl"\s*:\s*"([^"]+)"')
_MAX_JOBS_SAFETY = 200
_PAGE_SIZE = 10


def _with_pagination(url: str, offset: int) -> str:
    parsed = urlparse(url)
    qs = parse_qs(parsed.query, keep_blank_values=False)
    qs["from"] = [str(offset)]
    qs["s"] = ["1"]
    return urlunparse(parsed._replace(query=urlencode(qs, doseq=True)))


def _matches_filters(raw_job: dict[str, Any], params: dict[str, Any]) -> bool:
    countries = params.get("countries")
    if countries:
        job_country = str(raw_job.get("country") or "").strip()
        if job_country not in countries:
            return False

    categories = params.get("categories")
    if categories:
        allowed = {str(c).strip() for c in categories}
        job_cats = set()
        if raw_job.get("category"):
            job_cats.add(str(raw_job["category"]).strip())
        for cat in raw_job.get("multi_category") or []:
            job_cats.add(str(cat).strip())
        if not (job_cats & allowed):
            return False

    return True


def parse_phenom_html(html: str, site: SiteConfig) -> tuple[list[Job], int]:
    """Parse a single Phenom HTML page into (jobs, total_hits)."""
    ddo_match = _PHAPP_DDO_RE.search(html)
    if not ddo_match:
        raise ValueError(f"phApp.ddo not found in Phenom response for {site.id}")

    ddo = json.loads(ddo_match.group(1))
    refine = ddo.get("eagerLoadRefineSearch") or {}
    total_hits = int(refine.get("totalHits") or 0)
    raw_jobs = (refine.get("data") or {}).get("jobs") or []

    base_match = _PHAPP_BASE_URL_RE.search(html)
    if base_match:
        base_url = base_match.group(1).rstrip("/") + "/"
    else:
        parsed = urlparse(site.url)
        base_url = f"{parsed.scheme}://{parsed.netloc}/"

    jobs: list[Job] = []
    for raw in raw_jobs:
        if not _matches_filters(raw, site.params):
            continue
        job_id = str(raw.get("jobId") or raw.get("reqId") or raw.get("jobSeqNo") or "").strip()
        title = str(raw.get("title") or "").strip()
        if not job_id or not title:
            continue
        location = str(
            raw.get("cityStateCountry") or raw.get("location") or raw.get("city") or ""
        ).strip()
        url = str(raw.get("applyUrl") or f"{base_url}job/{job_id}").strip()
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
    return jobs, total_hits


class PhenomScraper(BaseScraper):
    """Fetch jobs from Phenom People sites by paginating `from` & `s=1`."""

    def fetch(self, client: httpx.Client, site: SiteConfig) -> list[Job]:
        all_jobs: list[Job] = []
        seen_uids: set[str] = set()
        offset = 0
        total_hits = _PAGE_SIZE

        while offset < min(total_hits, _MAX_JOBS_SAFETY):
            page_url = _with_pagination(site.url, offset)
            resp = request_with_retry(client, "GET", page_url)
            page_jobs, total_hits = parse_phenom_html(resp.text, site)
            for job in page_jobs:
                if job.uid not in seen_uids:
                    seen_uids.add(job.uid)
                    all_jobs.append(job)

            if total_hits == 0 or offset + _PAGE_SIZE >= total_hits:
                break
            offset += _PAGE_SIZE

        return all_jobs
