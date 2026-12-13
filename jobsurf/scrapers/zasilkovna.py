"""Scraper for Zasilkovna.cz (Nuxt 3 + Recruitis payload)."""

from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx

from jobsurf.http import request_with_retry
from jobsurf.models import Job, SiteConfig
from jobsurf.nuxt import extract_nuxt_data
from jobsurf.scrapers.base import BaseScraper

_DEPARTMENT_GROUP_ID = 672


def _find_careers_list(nuxt_root: Any) -> list[dict[str, Any]]:
    data = nuxt_root.get("data") if isinstance(nuxt_root, dict) else None
    if not isinstance(data, dict):
        raise ValueError("Unexpected __NUXT_DATA__ structure: missing 'data' dict")

    for val in data.values():
        if isinstance(val, dict) and isinstance(val.get("careers"), list):
            return val["careers"]
    raise ValueError("Could not find 'careers' list in Zasilkovna __NUXT_DATA__")


class ZasilkovnaScraper(BaseScraper):
    """Fetch jobs from Zásilkovna's embedded Nuxt 3 Recruitis payload."""

    def fetch(self, client: httpx.Client, site: SiteConfig) -> list[Job]:
        qs = parse_qs(urlparse(site.url).query, keep_blank_values=False)
        allowed_categories = {c.strip().lower() for c in qs.get("category", []) if c.strip()}
        allowed_regions = {r.strip().lower() for r in qs.get("region", []) if r.strip()}

        resp = request_with_retry(client, "GET", site.url)
        nuxt_root = extract_nuxt_data(resp.text)
        careers = _find_careers_list(nuxt_root)

        jobs: list[Job] = []
        for item in careers:
            if not isinstance(item, dict) or item.get("active") is not True:
                continue

            if allowed_categories:
                depts = {
                    str(f.get("name") or "").strip().lower()
                    for f in (item.get("filterlist") or [])
                    if isinstance(f, dict) and f.get("group_id") == _DEPARTMENT_GROUP_ID
                }
                if not (depts & allowed_categories):
                    continue

            addresses = [a for a in (item.get("addresses") or []) if isinstance(a, dict)]
            if allowed_regions:
                regions = {str(a.get("region") or "").strip().lower() for a in addresses}
                if not (regions & allowed_regions):
                    continue

            job_id = str(item.get("job_id") or "").strip()
            title = str(item.get("title") or "").strip()
            if not job_id or not title:
                continue

            cities = [str(a.get("city") or "").strip() for a in addresses if a.get("city")]
            location = ", ".join(dict.fromkeys(cities))
            url = str(item.get("public_link") or f"https://www.zasilkovna.cz/pozice/{job_id}").strip()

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
