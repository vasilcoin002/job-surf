"""Scraper for Alma Career / LMC (*.jobs.cz) GraphQL career widgets."""

import re
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

import httpx

from jobsurf.http import request_with_retry
from jobsurf.models import Job, SiteConfig
from jobsurf.scrapers.base import BaseScraper

_GRAPHQL_ENDPOINT = "https://api.capybara.lmc.cz/api/graphql/widget"
_SCRIPT_SRC_RE = re.compile(r'<script[^>]+src=["\']([^"\']*script\.min\.js[^"\']*)["\']', re.IGNORECASE)
_WIDGET_CONFIG_RE = re.compile(
    r'"widgets"\s*:\s*\{\s*"main"\s*:\s*\{(?P<body>[^}]+)\}',
    re.DOTALL,
)
_FIELD_RE = {
    "id": re.compile(r'"id"\s*:\s*"([^"]+)"'),
    "apiKey": re.compile(r'"apiKey"\s*:\s*"([^"]+)"'),
    "detailPath": re.compile(r'"detailPath"\s*:\s*"([^"]+)"'),
}

_LISTING_QUERY = """
query LISTING_QUERY($widgetId: ID!, $filters: [JobAdFilter!]!, $page: Int, $useExampleData: Boolean!) {
  widget(id: $widgetId, useExampleData: $useExampleData) {
    jobAdList(page: $page, filters: $filters) {
      groupedJobAds {
        ...jobAdFields
        groups {
          ...jobAdFields
          groups {
            ...jobAdFields
          }
        }
      }
      paginator {
        currentPage
        lastPage
      }
    }
  }
}

fragment jobAdFields on JobAdGroup {
  jobAds {
    id
    title
    locations {
      city
    }
  }
}
"""


def _extract_widget_meta(script_text: str) -> tuple[str, str, str]:
    match = _WIDGET_CONFIG_RE.search(script_text)
    if not match:
        raise ValueError("Could not locate main widget config in Alma Career script.min.js")
    body = match.group("body")

    id_match = _FIELD_RE["id"].search(body)
    key_match = _FIELD_RE["apiKey"].search(body)
    if not id_match or not key_match:
        raise ValueError("Missing widget id or apiKey in Alma Career widget config")

    detail_match = _FIELD_RE["detailPath"].search(body)
    detail_path = detail_match.group(1) if detail_match else "detail-pozice"
    return id_match.group(1), key_match.group(1), detail_path.lstrip("/")


def _collect_job_ads(node: Any) -> list[dict[str, Any]]:
    ads: list[dict[str, Any]] = []
    if isinstance(node, list):
        for item in node:
            ads.extend(_collect_job_ads(item))
    elif isinstance(node, dict):
        ads.extend(node.get("jobAds") or [])
        if node.get("groups"):
            ads.extend(_collect_job_ads(node["groups"]))
    return ads


def _build_filters(url: str) -> list[dict[str, Any]]:
    qs = parse_qs(urlparse(url).query, keep_blank_values=False)
    return [{"type": key, "values": values} for key, values in qs.items()]


class AlmaCareerScraper(BaseScraper):
    """Fetch jobs from Alma Career (`*.jobs.cz`) sites via their GraphQL widget API."""

    def fetch(self, client: httpx.Client, site: SiteConfig) -> list[Job]:
        html_resp = request_with_retry(client, "GET", site.url)
        script_match = _SCRIPT_SRC_RE.search(html_resp.text)
        if not script_match:
            raise ValueError(f"Could not find script.min.js in {site.url}")

        script_url = urljoin(site.url, script_match.group(1))
        script_resp = request_with_retry(client, "GET", script_url)
        widget_id, api_key, detail_path = _extract_widget_meta(script_resp.text)

        parsed = urlparse(site.url)
        base_host = f"{parsed.scheme}://{parsed.netloc}"
        filters = _build_filters(site.url)

        all_jobs: list[Job] = []
        seen_uids: set[str] = set()
        page = 1
        last_page = 1

        while page <= last_page:
            gql_resp = request_with_retry(
                client,
                "POST",
                _GRAPHQL_ENDPOINT,
                headers={"Content-Type": "application/json", "X-API-KEY": api_key},
                json={
                    "query": _LISTING_QUERY,
                    "variables": {
                        "widgetId": widget_id,
                        "useExampleData": False,
                        "page": page,
                        "filters": filters,
                    },
                },
            )
            payload = gql_resp.json()
            job_ad_list = ((payload.get("data") or {}).get("widget") or {}).get("jobAdList") or {}
            paginator = job_ad_list.get("paginator") or {}
            last_page = int(paginator.get("lastPage") or 1)

            for ad in _collect_job_ads(job_ad_list.get("groupedJobAds")):
                job_id = str(ad.get("id") or "").strip()
                title = str(ad.get("title") or "").strip()
                if not job_id or not title:
                    continue
                uid = f"{site.id}:{job_id}"
                if uid in seen_uids:
                    continue
                seen_uids.add(uid)

                cities = [
                    str(loc.get("city")).strip()
                    for loc in (ad.get("locations") or [])
                    if isinstance(loc, dict) and loc.get("city")
                ]
                location = ", ".join(dict.fromkeys(cities))
                all_jobs.append(
                    Job(
                        uid=uid,
                        site_id=site.id,
                        company=site.company,
                        title=title,
                        location=location,
                        url=f"{base_host}/{detail_path}?id={job_id}",
                    )
                )

            page += 1

        return all_jobs
