"""Generic CSS-selector HTML scraper (e.g. Quanti Webflow CMS)."""

from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import httpx

from jobsurf.http import request_with_retry
from jobsurf.models import Job, SiteConfig
from jobsurf.scrapers.base import BaseScraper


class GenericHtmlScraper(BaseScraper):
    """Fetch jobs from a static HTML page using CSS selectors from `site.params`."""

    def fetch(self, client: httpx.Client, site: SiteConfig) -> list[Job]:
        item_selector = str(site.params.get("item_selector") or "").strip()
        if not item_selector:
            raise ValueError(f"generic_html scraper requires 'item_selector' for site {site.id}")

        title_selector = str(site.params.get("title_selector") or "").strip()
        location_selector = str(site.params.get("location_selector") or "").strip()
        allowed_locations = [
            str(loc).strip().lower()
            for loc in (site.params.get("locations") or [])
            if str(loc).strip()
        ]

        resp = request_with_retry(client, "GET", site.url)
        soup = BeautifulSoup(resp.text, "html.parser")

        jobs: list[Job] = []
        seen_uids: set[str] = set()
        for elem in soup.select(item_selector):
            link_elem = elem if elem.name == "a" else elem.select_one("a[href]")
            href = str(link_elem.get("href") or "").strip() if link_elem else ""
            url = urljoin(site.url, href) if href else site.url

            if title_selector:
                title_elem = elem.select_one(title_selector)
                title = title_elem.get_text(" ", strip=True) if title_elem else ""
            else:
                title = elem.get_text(" ", strip=True)

            if not title:
                continue

            location = ""
            if location_selector:
                loc_elem = elem.select_one(location_selector)
                if loc_elem:
                    location = loc_elem.get_text(" ", strip=True)

            if allowed_locations and not any(loc in location.lower() for loc in allowed_locations):
                continue

            job_id = urlparse(url).path.rstrip("/").split("/")[-1] or title
            uid = f"{site.id}:{job_id}"
            if uid in seen_uids:
                continue
            seen_uids.add(uid)

            jobs.append(
                Job(
                    uid=uid,
                    site_id=site.id,
                    company=site.company,
                    title=title,
                    location=location,
                    url=url,
                )
            )
        return jobs
