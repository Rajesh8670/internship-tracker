from types import SimpleNamespace

import pandas as pd

from src.adapters import internshala as internshala_module
from src.adapters import jobspy_adapter as jobspy_module
from src.adapters.internshala import InternshalaAdapter
from src.adapters.jobspy_adapter import JobSpyAdapter


class AllowRobots:
    def can_fetch(self, url: str) -> bool:
        return True


def test_jobspy_adapter_keeps_naukri_results_when_linkedin_is_rate_limited(monkeypatch):
    calls = []

    def fake_scrape_jobs(**kwargs):
        calls.append(kwargs)
        if kwargs["site_name"] == "linkedin":
            raise RuntimeError("HTTP 429 Too Many Requests")
        return pd.DataFrame(
            [
                {
                    "title": "Software Engineering Intern",
                    "company": "Acme",
                    "job_url": "https://www.naukri.com/job/123",
                    "location": "India",
                    "job_type": "internship",
                    "date_posted": "2026-12-22",
                    "description": "Work with Python.",
                    "is_remote": False,
                }
            ]
        )

    monkeypatch.setattr(jobspy_module, "scrape_jobs", fake_scrape_jobs)
    adapter = JobSpyAdapter(
        http=SimpleNamespace(user_agent="InternshipPortalBot/1.0"),
        robots=AllowRobots(),
        config={"jobspy": {"enabled": True}},
        max_records=25,
    )

    result = adapter.run()

    assert [call["site_name"] for call in calls] == ["linkedin", "naukri"]
    assert calls[0]["hours_old"] == 24
    assert calls[0]["job_type"] == "internship"
    assert calls[0]["results_wanted"] == 25
    assert len(result.records) == 1
    assert result.records[0].source_platform == "JobSpy (Naukri)"
    assert result.stats.status == "partial"
    assert "429" in result.stats.error


def test_internshala_adapter_extracts_public_listing_card(monkeypatch):
    class Response:
        text = """
        <div class="individual_internship">
          <div class="profile"><div class="heading_4_5">Software Development Intern</div></div>
          <div class="company_name">Acme</div>
          <div class="locations">Bengaluru</div>
          <div class="stipend">₹15,000 /month</div>
          <div class="duration">6 months</div>
          <a class="view_detail_button" href="/internship/detail/software-intern-123"></a>
        </div>
        """

        def raise_for_status(self):
            return None

    def fake_get(url, **kwargs):
        assert "software-development-internship" in url
        assert kwargs["headers"]["User-Agent"] == "InternshipPortalBot/1.0"
        return Response()

    monkeypatch.setattr(internshala_module.requests, "get", fake_get)
    adapter = InternshalaAdapter(
        http=SimpleNamespace(user_agent="InternshipPortalBot/1.0"),
        robots=AllowRobots(),
        config={
            "internshala": {
                "enabled": True,
                "category_slugs": ["software-development-internship"],
            }
        },
    )

    result = adapter.run()

    assert len(result.records) == 1
    assert result.records[0].title == "Software Development Intern"
    assert result.records[0].company == "Acme"
    assert result.records[0].application_url.endswith("/internship/detail/software-intern-123")


def test_new_adapters_are_disabled_by_default():
    http = SimpleNamespace(user_agent="InternshipPortalBot/1.0")
    for adapter_class in (JobSpyAdapter, InternshalaAdapter):
        result = adapter_class(
            http=http,
            robots=AllowRobots(),
            config={},
        ).run()
        assert result.stats.status == "skipped"
        assert not result.records
