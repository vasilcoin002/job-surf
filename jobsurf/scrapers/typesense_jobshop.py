"""Scraper for my-job-shop.com Nuxt + Typesense career portals (Deutsche Börse)."""

from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

import httpx

from jobsurf.http import request_with_retry
from jobsurf.models import Job, SiteConfig
from jobsurf.nuxt import extract_nuxt_data
from jobsurf.scrapers.base import BaseScraper

_TYPESENSE_MULTI_SEARCH = "https://api.my-job-shop.com/api/typesense/multi_search"
_PER_PAGE = 250


def _extract_typesense_creds(nuxt_root: Any) -> tuple[str, str, str]:
    data = nuxt_root.get("data") if isinstance(nuxt_root, dict) else None
    if not isinstance(data, dict):
        raise ValueError("Unexpected __NUXT_DATA__ structure: missing 'data' dict")

    api_key = ""
    job_shop_id = str((data.get("jobShopData") or {}).get("jobShopId") or "")
    tenant_id = ""

    for key, val in data.items():
        if key.startswith("typesenseApiKey-") and isinstance(val, str):
            api_key = val
        elif key.startswith("organizationData-") and isinstance(val, dict):
            tenant_id = str((val.get("profile") or {}).get("tenantId") or "")

    if not (api_key and job_shop_id and tenant_id):
        raise ValueError("Missing Typesense credentials in __NUXT_DATA__")
    return tenant_id, job_shop_id, api_key


def _build_filter_by(url: str) -> str:
    qs = parse_qs(urlparse(url).query, keep_blank_values=False)
    clauses: list[str] = []
    for field, values in qs.items():
        escaped = ", ".join(f"`{v.replace('`', '')}`" for v in values)
        clauses.append(f"{field}:=[{escaped}]")
    return " && ".join(clauses)


class TypesenseJobShopScraper(BaseScraper):
    """Fetch jobs from Nuxt + Typesense career portals."""

    def fetch(self, client: httpx.Client, site: SiteConfig) -> list[Job]:
        html_resp = request_with_retry(client, "GET", site.url)
        nuxt_root = extract_nuxt_data(html_resp.text)
        tenant_id, job_shop_id, api_key = _extract_typesense_creds(nuxt_root)
        filter_by = _build_filter_by(site.url)

        parsed = urlparse(site.url)
        base_url = f"{parsed.scheme}://{parsed.netloc}/"

        all_jobs: list[Job] = []
        page = 1
        found = _PER_PAGE

        while (page - 1) * _PER_PAGE < found:
            search_req: dict[str, Any] = {
                "collection": "offers",
                "q": "*",
                "per_page": _PER_PAGE,
                "page": page,
                "exclude_fields": "title_embed,description,about,offering,contact_text,additional,benefits",
            }
            if filter_by:
                search_req["filter_by"] = filter_by

            resp = request_with_retry(
                client,
                "POST",
                _TYPESENSE_MULTI_SEARCH,
                headers={
                    "Content-Type": "application/json",
                    "X-Tenant-Id": tenant_id,
                    "X-JobShop-Id": job_shop_id,
                    "X-Typesense-Api-Key": api_key,
                },
                json={"searches": [search_req]},
            )
            result = (resp.json().get("results") or [{}])[0]
            found = int(result.get("found") or 0)
            hits = result.get("hits") or []
            if not hits:
                break

            for hit in hits:
                doc = hit.get("document") or {}
                job_id = str(doc.get("offer_uuid") or doc.get("id") or "").strip()
                title = str(doc.get("title") or "").strip()
                if not job_id or not title:
                    continue

                locs = doc.get("location") or doc.get("full_address") or []
                location = ", ".join(str(x).strip() for x in locs if x) if isinstance(locs, list) else str(locs)
                raw_url = str(doc.get("url") or doc.get("application_url") or "").strip()
                url = urljoin(base_url, raw_url) if raw_url else site.url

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

            page += 1

        return all_jobs
