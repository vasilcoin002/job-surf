"""Scraper for Workday career sites (e.g. Valeo)."""

from urllib.parse import parse_qs, urlparse

import httpx

from jobsurf.http import request_with_retry
from jobsurf.models import Job, SiteConfig
from jobsurf.scrapers.base import BaseScraper

_PAGE_LIMIT = 20


def _parse_workday_url(url: str) -> tuple[str, str, str, str, dict[str, list[str]]]:
    parsed = urlparse(url)
    host = parsed.netloc
    tenant = host.split(".")[0]
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) >= 2:
        locale, site_slug = parts[0], parts[1]
    elif len(parts) == 1:
        locale, site_slug = "", parts[0]
    else:
        raise ValueError(f"Cannot extract Workday site slug from URL: {url}")

    facets = parse_qs(parsed.query, keep_blank_values=False)
    return host, tenant, locale, site_slug, facets


class WorkdayScraper(BaseScraper):
    """Fetch jobs via Workday's `/wday/cxs/{tenant}/{site}/jobs` JSON API."""

    def fetch(self, client: httpx.Client, site: SiteConfig) -> list[Job]:
        host, tenant, locale, site_slug, facets = _parse_workday_url(site.url)
        api_url = f"https://{host}/wday/cxs/{tenant}/{site_slug}/jobs"
        base_web = f"https://{host}/{locale}/{site_slug}" if locale else f"https://{host}/{site_slug}"

        all_jobs: list[Job] = []
        offset = 0
        total = _PAGE_LIMIT

        while offset < total:
            payload = {
                "appliedFacets": facets,
                "limit": _PAGE_LIMIT,
                "offset": offset,
                "searchText": "",
            }
            resp = request_with_retry(
                client,
                "POST",
                api_url,
                json=payload,
                headers={"Accept": "application/json", "Content-Type": "application/json"},
            )
            data = resp.json()
            total = int(data.get("total") or 0)
            postings = data.get("jobPostings") or []
            if not postings:
                break

            for item in postings:
                ext_path = str(item.get("externalPath") or "").strip()
                bullet_fields = item.get("bulletFields") or []
                job_id = str(bullet_fields[0] if bullet_fields else ext_path).strip()
                title = str(item.get("title") or "").strip()
                if not job_id or not title:
                    continue
                location = str(item.get("locationsText") or "").strip()
                url = f"{base_web}{ext_path}" if ext_path else site.url
                all_jobs.append(
                    Job(
                        uid=f"{site.id}:{job_id}",
                        site_id=site.id,
                        company=site.company,
                        title=title,
                        location=location,
                        url=url,
                    )
                )

            offset += len(postings)

        return all_jobs
