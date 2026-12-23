"""Registry of all modular internship source adapters."""

from src.adapters.adzuna import AdzunaAdapter
from src.adapters.apify_adapter import ApifyAdapter
from src.adapters.arbeitnow import ArbeitnowAdapter
from src.adapters.ashby import AshbyAdapter
from src.adapters.base import BaseSourceAdapter
from src.adapters.career_pages import CareerPagesAdapter
from src.adapters.github_feeds import GitHubFeedsAdapter
from src.adapters.greenhouse import GreenhouseAdapter
from src.adapters.himalayas import HimalayasAdapter
from src.adapters.internshala import InternshalaAdapter
from src.adapters.jobicy import JobicyAdapter
from src.adapters.jobspy_adapter import JobSpyAdapter
from src.adapters.jooble import JoobleAdapter
from src.adapters.lever import LeverAdapter
from src.adapters.recruitee import RecruiteeAdapter
from src.adapters.remoteok import RemoteOKAdapter
from src.adapters.search_links import SearchLinksAdapter
from src.adapters.smartrecruiters import SmartRecruitersAdapter
from src.adapters.themuse import TheMuseAdapter
from src.adapters.weworkremotely import WeWorkRemotelyAdapter
from src.adapters.workable import WorkableAdapter

ADAPTER_REGISTRY: dict[str, type[BaseSourceAdapter]] = {
    "greenhouse": GreenhouseAdapter,
    "lever": LeverAdapter,
    "ashby": AshbyAdapter,
    "smartrecruiters": SmartRecruitersAdapter,
    "workable": WorkableAdapter,
    "recruitee": RecruiteeAdapter,
    "arbeitnow": ArbeitnowAdapter,
    "jobicy": JobicyAdapter,
    "himalayas": HimalayasAdapter,
    "remoteok": RemoteOKAdapter,
    "weworkremotely": WeWorkRemotelyAdapter,
    "themuse": TheMuseAdapter,
    "github_feeds": GitHubFeedsAdapter,
    "adzuna": AdzunaAdapter,
    "jooble": JoobleAdapter,
    "career_pages": CareerPagesAdapter,
    "search_links": SearchLinksAdapter,
    "jobspy": JobSpyAdapter,
    "internshala": InternshalaAdapter,
    "apify": ApifyAdapter,
}

__all__ = ["ADAPTER_REGISTRY", "BaseSourceAdapter"]
