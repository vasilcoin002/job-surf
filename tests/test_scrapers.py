"""Tests for site scrapers using mocked HTTP transports."""

import json

import httpx

from jobsurf.models import SiteConfig
from jobsurf.scrapers.almacareer import AlmaCareerScraper
from jobsurf.scrapers.generic_html import GenericHtmlScraper
from jobsurf.scrapers.greenhouse import GreenhouseScraper
from jobsurf.scrapers.jetbrains import JetBrainsScraper
from jobsurf.scrapers.phenom import PhenomScraper
from jobsurf.scrapers.smartrecruiters import SmartRecruitersScraper
from jobsurf.scrapers.typesense_jobshop import TypesenseJobShopScraper
from jobsurf.scrapers.workday import WorkdayScraper
from jobsurf.scrapers.zasilkovna import ZasilkovnaScraper


def _mock_client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_phenom_scraper_with_filters() -> None:
    ddo = {
        "eagerLoadRefineSearch": {
            "totalHits": 2,
            "data": {
                "jobs": [
                    {
                        "jobId": "J1",
                        "title": "Java Intern",
                        "country": "Czechia",
                        "category": "IT & Digital Data",
                        "cityStateCountry": "Prague, Czechia",
                    },
                    {
                        "jobId": "J2",
                        "title": "Sales Rep",
                        "country": "Brazil",
                        "category": "Sales",
                        "cityStateCountry": "Sao Paulo, Brazil",
                    },
                ]
            },
        }
    }
    html = f'<script>var phApp = {{"baseUrl":"https://jobs.msd.com/gb/en/"}}; phApp.ddo = {json.dumps(ddo)}; phApp.init = 1;</script>'
    site = SiteConfig(
        id="msd",
        company="MSD",
        scraper="phenom",
        url="https://jobs.msd.com/gb/en/search-results?keywords=Czechia",
        params={"countries": ["Czechia"], "categories": ["IT & Digital Data"]},
    )
    with _mock_client(lambda req: httpx.Response(200, text=html)) as client:
        jobs = PhenomScraper().fetch(client, site)

    assert len(jobs) == 1
    assert jobs[0].uid == "msd:J1"
    assert jobs[0].url == "https://jobs.msd.com/gb/en/job/J1"


def test_workday_scraper() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        assert req.url.path == "/wday/cxs/valeo/valeo_jobs/jobs"
        return httpx.Response(
            200,
            json={
                "total": 1,
                "jobPostings": [
                    {
                        "title": "Junior Java Engineer",
                        "externalPath": "/job/Prague/Junior-Java_REQ1",
                        "locationsText": "Prague",
                        "bulletFields": ["REQ1"],
                    }
                ],
            },
        )

    site = SiteConfig(
        id="valeo",
        company="Valeo",
        scraper="workday",
        url="https://valeo.wd3.myworkdayjobs.com/en-EN/valeo_jobs?locationCountry=CZ",
    )
    with _mock_client(handler) as client:
        jobs = WorkdayScraper().fetch(client, site)

    assert len(jobs) == 1
    assert jobs[0].uid == "valeo:REQ1"
    assert jobs[0].url == "https://valeo.wd3.myworkdayjobs.com/en-EN/valeo_jobs/job/Prague/Junior-Java_REQ1"


def test_almacareer_scraper() -> None:
    html = '<html><script src="/assets/js/script.min.js?v=1"></script></html>'
    js = 'var cfg={"widgets":{"main":{"id":"wid-1","apiKey":"key-1","detailPath":"detail-pozice"}}};'
    gql_resp = {
        "data": {
            "widget": {
                "jobAdList": {
                    "paginator": {"currentPage": 1, "lastPage": 1},
                    "groupedJobAds": {
                        "jobAds": [
                            {"id": "123", "title": "Java Developer", "locations": [{"city": "Praha"}]}
                        ],
                        "groups": [],
                    },
                }
            }
        }
    }

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("script.min.js"):
            return httpx.Response(200, text=js)
        if "graphql/widget" in str(req.url):
            assert req.headers["x-api-key"] == "key-1"
            return httpx.Response(200, json=gql_resp)
        return httpx.Response(200, text=html)

    site = SiteConfig(
        id="kb",
        company="Komerční banka",
        scraper="almacareer",
        url="https://kb.jobs.cz/?custom_pobocka=it",
    )
    with _mock_client(handler) as client:
        jobs = AlmaCareerScraper().fetch(client, site)

    assert len(jobs) == 1
    assert jobs[0].uid == "kb:123"
    assert jobs[0].url == "https://kb.jobs.cz/detail-pozice?id=123"


def test_almacareer_scraper_meta_refresh_and_localized_widget() -> None:
    html = (
        '<html>'
        '<script src="https://cdn.example.com/atmoskop/script.min.js"></script>'
        '<script src="/assets/js/script.min.js?av=1"></script>'
        '</html>'
    )
    meta_refresh = (
        '<html><head><meta http-equiv="refresh" '
        'content="0;url=\'https://site-assets.jobs.cz/assets/rb/script.min.js\'" /></head></html>'
    )
    js = 'var cfg={"widgets":{"main-cs":{"id":"wid-cs","apiKey":"key-cs","detailPath":"detail-pozice"}}};'
    gql_resp = {
        "data": {
            "widget": {
                "jobAdList": {
                    "paginator": {"currentPage": 1, "lastPage": 1},
                    "groupedJobAds": {
                        "jobAds": [
                            {"id": "456", "title": "Java Intern", "locations": [{"city": "Praha"}]}
                        ],
                        "groups": [],
                    },
                }
            }
        }
    }

    def handler(req: httpx.Request) -> httpx.Response:
        url = str(req.url)
        if "atmoskop" in url:
            return httpx.Response(200, text="console.log('unrelated');")
        if url.startswith("https://rb.jobs.cz/assets/js/script.min.js"):
            return httpx.Response(200, text=meta_refresh)
        if url == "https://site-assets.jobs.cz/assets/rb/script.min.js":
            return httpx.Response(200, text=js)
        if "graphql/widget" in url:
            assert req.headers["x-api-key"] == "key-cs"
            return httpx.Response(200, json=gql_resp)
        return httpx.Response(200, text=html)

    site = SiteConfig(
        id="rb",
        company="Raiffeisenbank",
        scraper="almacareer",
        url="https://rb.jobs.cz/?location=R200000",
    )
    with _mock_client(handler) as client:
        jobs = AlmaCareerScraper().fetch(client, site)

    assert len(jobs) == 1
    assert jobs[0].uid == "rb:456"
    assert jobs[0].url == "https://rb.jobs.cz/detail-pozice?id=456"


def test_typesense_jobshop_scraper() -> None:
    nuxt_payload = [
        ["ShallowReactive", 1],
        {"data": 2},
        ["ShallowReactive", 3],
        {"typesenseApiKey-1": 4, "jobShopData": 5, "organizationData-1": 6},
        "ts-key",
        {"jobShopId": 7},
        {"profile": 8},
        "shop-1",
        {"tenantId": 9},
        "deutsche-boerse",
    ]
    html = f'<script id="__NUXT_DATA__">{json.dumps(nuxt_payload)}</script>'
    ts_resp = {
        "results": [
            {
                "found": 1,
                "hits": [
                    {
                        "document": {
                            "offer_uuid": "uuid-1",
                            "title": "Working Student IT",
                            "location": ["Prague"],
                            "url": "/jobs/working-student-it/uuid-1",
                        }
                    }
                ],
            }
        ]
    }

    def handler(req: httpx.Request) -> httpx.Response:
        if "multi_search" in str(req.url):
            assert req.headers["x-typesense-api-key"] == "ts-key"
            return httpx.Response(200, json=ts_resp)
        return httpx.Response(200, text=html)

    site = SiteConfig(
        id="db",
        company="Deutsche Börse",
        scraper="typesense_jobshop",
        url="https://careers.deutsche-boerse.com/search?location=Prague",
    )
    with _mock_client(handler) as client:
        jobs = TypesenseJobShopScraper().fetch(client, site)

    assert len(jobs) == 1
    assert jobs[0].uid == "db:uuid-1"
    assert jobs[0].url == "https://careers.deutsche-boerse.com/jobs/working-student-it/uuid-1"


def test_jetbrains_scraper_filters() -> None:
    feed = {
        "jobs": [
            {
                "id": 100,
                "title": "Kotlin Backend Developer",
                "location": {"name": "Prague, Czech Republic; Munich, Germany"},
                "metadata": [{"name": "Job Category", "value": "Software Development"}],
            },
            {
                "id": 101,
                "title": "Sales Manager",
                "location": {"name": "Prague, Czech Republic"},
                "metadata": [{"name": "Job Category", "value": "Sales"}],
            },
        ]
    }
    site = SiteConfig(
        id="jetbrains",
        company="JetBrains",
        scraper="jetbrains",
        url="https://www.jetbrains.com/careers/jobs/?location=Prague%2C+Czech+Republic&jobCategory=Software+Development",
    )
    with _mock_client(lambda req: httpx.Response(200, json=feed)) as client:
        jobs = JetBrainsScraper().fetch(client, site)

    assert len(jobs) == 1
    assert jobs[0].uid == "jetbrains:100"
    assert jobs[0].location == "Prague, Czech Republic"


def test_smartrecruiters_scraper_city_filter() -> None:
    payload = {
        "totalFound": 2,
        "content": [
            {"id": "1", "name": "Kotlin/Java developer", "location": {"city": "Prague"}},
            {"id": "2", "name": "Account Manager", "location": {"city": "Brno"}},
        ],
    }
    site = SiteConfig(
        id="2n",
        company="2N",
        scraper="smartrecruiters",
        url="https://www.smartrecruiters.com/2NTELEKOMUNIKACEAS",
        params={"company_slug": "2NTELEKOMUNIKACEAS", "cities": ["Prague", "Praha"]},
    )
    with _mock_client(lambda req: httpx.Response(200, json=payload)) as client:
        jobs = SmartRecruitersScraper().fetch(client, site)

    assert len(jobs) == 1
    assert jobs[0].uid == "2n:1"


def test_zasilkovna_scraper_filters() -> None:
    nuxt_payload = [
        ["ShallowReactive", 1],
        {"data": 2},
        ["ShallowReactive", 3],
        {"page": 4},
        {"careers": 5},
        [6, 7],
        {
            "job_id": 11,
            "active": 12,
            "title": 13,
            "public_link": 14,
            "filterlist": 15,
            "addresses": 16,
        },
        {
            "job_id": 17,
            "active": 12,
            "title": 18,
            "filterlist": 19,
            "addresses": 16,
        },
        {"group_id": 20, "name": 21},
        {"city": 22, "region": 22},
        {"group_id": 20, "name": 23},
        501606,
        True,
        "Software QA Trainee",
        "https://jobs.recruitis.io/zasilkovnasro/501606",
        [8],
        [9],
        482542,
        "Warehouse Operator",
        [10],
        672,
        "IT",
        "Praha",
        "Operations",
    ]
    html = f'<script id="__NUXT_DATA__">{json.dumps(nuxt_payload)}</script>'
    site = SiteConfig(
        id="zasilkovna",
        company="Zásilkovna",
        scraper="zasilkovna",
        url="https://www.zasilkovna.cz/volne-pozice?category=it&region=praha",
    )
    with _mock_client(lambda req: httpx.Response(200, text=html)) as client:
        jobs = ZasilkovnaScraper().fetch(client, site)

    assert len(jobs) == 1
    assert jobs[0].uid == "zasilkovna:501606"


def test_generic_html_scraper() -> None:
    html = """
    <div class="w-dyn-item">
      <a href="/careers/android-developer" class="career-link">
        <div class="body-big">Android Developer</div>
        <div class="body-tiny">Centrála Praha</div>
      </a>
    </div>
    """
    site = SiteConfig(
        id="quanti",
        company="Quanti",
        scraper="generic_html",
        url="https://www.quanti.cz/kariera",
        params={
            "item_selector": ".w-dyn-item a.career-link",
            "title_selector": ".body-big",
            "location_selector": ".body-tiny",
        },
    )
    with _mock_client(lambda req: httpx.Response(200, text=html)) as client:
        jobs = GenericHtmlScraper().fetch(client, site)

    assert len(jobs) == 1
    assert jobs[0].uid == "quanti:android-developer"
    assert jobs[0].location == "Centrála Praha"


def test_generic_html_scraper_location_filter() -> None:
    html = """
    <div class="Positions-item">
      <a href="https://jobs.ataccama.com/id1/london/sales/"><h3 class="Positions-title">Sales</h3></a>
      <h4 class="Positions-location">London</h4>
    </div>
    <div class="Positions-item">
      <a href="https://jobs.ataccama.com/id2/prague/java-dev/"><h3 class="Positions-title">Java Dev</h3></a>
      <h4 class="Positions-location">Prague</h4>
    </div>
    """
    site = SiteConfig(
        id="ataccama",
        company="Ataccama",
        scraper="generic_html",
        url="https://jobs.ataccama.com/?limit=100",
        params={
            "item_selector": ".Positions-item",
            "title_selector": ".Positions-title",
            "location_selector": ".Positions-location",
            "locations": ["Prague", "Praha"],
        },
    )
    with _mock_client(lambda req: httpx.Response(200, text=html)) as client:
        jobs = GenericHtmlScraper().fetch(client, site)

    assert len(jobs) == 1
    assert jobs[0].title == "Java Dev"
    assert jobs[0].location == "Prague"


def test_greenhouse_scraper() -> None:
    payload = {
        "jobs": [
            {
                "id": 101,
                "title": "Backend Engineer (Java)",
                "location": {"name": "Prague, Czech Republic"},
                "absolute_url": "https://boards.greenhouse.io/purestorage/jobs/101",
            },
            {
                "id": 102,
                "title": "Sales Rep",
                "location": {"name": "Austin, TX"},
                "absolute_url": "https://boards.greenhouse.io/purestorage/jobs/102",
            },
        ]
    }
    site = SiteConfig(
        id="pure_storage",
        company="Pure Storage",
        scraper="greenhouse",
        url="https://boards.greenhouse.io/purestorage",
        params={"board": "purestorage", "locations": ["Prague"]},
    )
    with _mock_client(lambda req: httpx.Response(200, json=payload)) as client:
        jobs = GreenhouseScraper().fetch(client, site)

    assert len(jobs) == 1
    assert jobs[0].uid == "pure_storage:101"
    assert jobs[0].location == "Prague, Czech Republic"
