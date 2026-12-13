"""Abstract base class for site scrapers."""

from abc import ABC, abstractmethod

import httpx

from jobsurf.models import Job, SiteConfig


class BaseScraper(ABC):
    """Base interface that all platform/site scrapers must implement."""

    @abstractmethod
    def fetch(self, client: httpx.Client, site: SiteConfig) -> list[Job]:
        """Fetch and normalize current job postings for the given site."""
