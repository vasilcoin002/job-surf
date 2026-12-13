"""Scraper registry mapping config `scraper` names to implementations."""

from jobsurf.scrapers.almacareer import AlmaCareerScraper
from jobsurf.scrapers.base import BaseScraper
from jobsurf.scrapers.generic_html import GenericHtmlScraper
from jobsurf.scrapers.greenhouse import GreenhouseScraper
from jobsurf.scrapers.jetbrains import JetBrainsScraper
from jobsurf.scrapers.phenom import PhenomScraper
from jobsurf.scrapers.smartrecruiters import SmartRecruitersScraper
from jobsurf.scrapers.typesense_jobshop import TypesenseJobShopScraper
from jobsurf.scrapers.workday import WorkdayScraper
from jobsurf.scrapers.zasilkovna import ZasilkovnaScraper

SCRAPERS: dict[str, BaseScraper] = {
    "phenom": PhenomScraper(),
    "workday": WorkdayScraper(),
    "almacareer": AlmaCareerScraper(),
    "typesense_jobshop": TypesenseJobShopScraper(),
    "jetbrains": JetBrainsScraper(),
    "greenhouse": GreenhouseScraper(),
    "smartrecruiters": SmartRecruitersScraper(),
    "zasilkovna": ZasilkovnaScraper(),
    "generic_html": GenericHtmlScraper(),
}


def get_scraper(name: str) -> BaseScraper:
    """Return a scraper instance by name or raise ValueError."""
    scraper = SCRAPERS.get(name)
    if scraper is None:
        available = ", ".join(sorted(SCRAPERS))
        raise ValueError(f"Unknown scraper '{name}'. Available: {available}")
    return scraper
