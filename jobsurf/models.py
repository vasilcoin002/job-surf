"""Core data models for JobSurf."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class Job:
    """Normalized job posting."""

    uid: str
    site_id: str
    company: str
    title: str
    location: str
    url: str


@dataclass(frozen=True, slots=True)
class SiteConfig:
    """Configuration for a single career site."""

    id: str
    company: str
    scraper: str
    url: str
    enabled: bool = True
    verify_ssl: bool = True
    params: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ScrapeResult:
    """Outcome of scraping and syncing a single site."""

    site: SiteConfig
    jobs: list[Job] = field(default_factory=list)
    new_jobs: list[Job] = field(default_factory=list)
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None
