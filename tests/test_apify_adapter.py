from types import SimpleNamespace

import requests

from src.adapters import apify_adapter as apify_module
from src.adapters.apify_adapter import ApifyAdapter


class AllowRobots:
    def can_fetch(self, url: str) -> bool:
        return True


class DenyRobots:
    def can_fetch(self, url: str) -> bool:
        return False


class FakeResponse:
    def __init__(self, payload, status_code=200, text=""):
        self.payload = payload
        self.status_code = status_code
        self.ok = 200 <= status_code < 400
        self.text = text

    def json(self):
        return self.payload


def _adapter(actors, max_records=25):
    return ApifyAdapter(
        http=SimpleNamespace(user_agent="InternshipPortalBot/1.0"),
        robots=AllowRobots(),
        config={"apify": {"enabled": True, "actors": actors}},
        max_records=max_records,
    )


def _actor(actor_id, source_name):
    return {
        "enabled": True,
        "actor_id": actor_id,
        "source_name": source_name,
        "input": {"search": "internship"},
        "max_items": 25,
        "robots_urls": ["https://example.com/jobs"],
    }


def test_apify_adapter_skips_when_token_is_missing(monkeypatch, caplog):
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    monkeypatch.setattr(
        apify_module.requests,
        "post",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("unexpected API request")),
    )

    result = _adapter([_actor("owner/test-actor", "Test Actor")]).run()

    assert result.records == []
    assert result.stats.status == "skipped"
    assert result.stats.error == "APIFY_TOKEN is not set"
    assert "APIFY_TOKEN is not set" in caplog.text


def test_apify_adapter_maps_common_fields_and_encodes_actor_id(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "test-token")
    calls = []

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse(
            [
                {
                    "position": "Software Engineering Intern",
                    "companyName": "Acme",
                    "location": "Bengaluru",
                    "jobUrl": "https://jobs.example.com/123",
                    "salary": "₹25,000/month",
                    "postedAt": "2026-12-22",
                    "description": "Build Python services.",
                }
            ]
        )

    monkeypatch.setattr(apify_module.requests, "post", fake_post)
    result = _adapter([_actor("owner/linkedin-job-scraper", "LinkedIn")]).run()

    assert len(result.records) == 1
    record = result.records[0]
    assert record.title == "Software Engineering Intern"
    assert record.company == "Acme"
    assert record.location == "Bengaluru"
    assert record.application_url == "https://jobs.example.com/123"
    assert record.stipend == "₹25,000/month"
    assert record.posted_date == "2026-12-22"
    assert record.source_platform == "LinkedIn"
    assert calls[0][0] == (
        "https://api.apify.com/v2/acts/owner~linkedin-job-scraper/"
        "run-sync-get-dataset-items"
    )
    assert calls[0][1]["params"] == {"token": "test-token", "maxItems": 25}
    assert calls[0][1]["json"] == {"search": "internship"}


def test_apify_adapter_continues_after_actor_rate_limit(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "test-token")
    outcomes = iter(
        [
            FakeResponse({"error": "too many requests"}, status_code=429),
            FakeResponse(
                [
                    {
                        "title": "Data Science Intern",
                        "organization": "Beta",
                        "link": "https://jobs.example.com/456",
                    }
                ]
            ),
        ]
    )
    monkeypatch.setattr(
        apify_module.requests,
        "post",
        lambda *args, **kwargs: next(outcomes),
    )

    result = _adapter(
        [
            _actor("owner/limited-actor", "Limited Actor"),
            _actor("owner/healthy-actor", "Healthy Actor"),
        ]
    ).run()

    assert len(result.records) == 1
    assert result.records[0].title == "Data Science Intern"
    assert result.records[0].company == "Beta"
    assert result.stats.status == "partial"
    assert "HTTP 429 rate limit" in result.stats.error


def test_apify_adapter_handles_request_timeout_per_actor(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "test-token")
    calls = 0

    def fake_post(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise requests.Timeout()
        return FakeResponse(
            [{"title": "QA Intern", "company": "Gamma", "url": "https://jobs.example.com/789"}]
        )

    monkeypatch.setattr(apify_module.requests, "post", fake_post)
    result = _adapter(
        [
            _actor("owner/slow-actor", "Slow Actor"),
            _actor("owner/healthy-actor", "Healthy Actor"),
        ]
    ).run()

    assert calls == 2
    assert len(result.records) == 1
    assert result.stats.status == "partial"
    assert "request timed out" in result.stats.error


def test_apify_adapter_does_not_run_actor_when_robots_disallows(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "test-token")
    monkeypatch.setattr(
        apify_module.requests,
        "post",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("robots-disallowed Actor ran")),
    )
    adapter = ApifyAdapter(
        http=SimpleNamespace(user_agent="InternshipPortalBot/1.0"),
        robots=DenyRobots(),
        config={"apify": {"enabled": True, "actors": [_actor("owner/test-actor", "Test Actor")]}},
        max_records=25,
    )

    result = adapter.run()

    assert result.records == []
    assert result.stats.status == "error"
    assert "robots.txt disallows" in result.stats.error


def test_apify_actor_can_skip_local_robots_check_when_configured(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "test-token")
    calls = []
    monkeypatch.setattr(
        apify_module.requests,
        "post",
        lambda url, **kwargs: (
            calls.append(url)
            or FakeResponse(
                [
                    {
                        "title": "Product Intern",
                        "company": "Delta",
                        "url": "https://jobs.example.com/101",
                    }
                ]
            )
        ),
    )
    actor = _actor("owner/test-actor", "Test Actor")
    actor["respect_robots"] = False
    adapter = ApifyAdapter(
        http=SimpleNamespace(user_agent="InternshipPortalBot/1.0"),
        robots=DenyRobots(),
        config={"apify": {"enabled": True, "actors": [actor]}},
        max_records=25,
    )

    result = adapter.run()

    assert calls
    assert len(result.records) == 1
    assert result.stats.status == "ok"


def test_naukri_actor_uses_minimum_50_api_items_only_for_that_actor(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "test-token")
    calls = []
    monkeypatch.setattr(
        apify_module.requests,
        "post",
        lambda url, **kwargs: (calls.append(kwargs) or FakeResponse([])),
    )
    naukri_actor = _actor(
        "muhammetakkurtt/naukri-job-scraper",
        "Naukri (Apify)",
    )
    naukri_actor["max_items"] = 50
    naukri_actor["max_total_charge_usd"] = 0.10
    result = _adapter([naukri_actor], max_records=250).run()

    assert result.stats.status == "ok"
    assert calls[0]["params"]["maxItems"] == 50
    assert calls[0]["params"]["maxTotalChargeUsd"] == 0.10


def test_naukri_charge_cap_is_raised_to_required_minimum(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "test-token")
    calls = []
    monkeypatch.setattr(
        apify_module.requests,
        "post",
        lambda url, **kwargs: (calls.append(kwargs) or FakeResponse([])),
    )
    naukri_actor = _actor(
        "muhammetakkurtt/naukri-job-scraper",
        "Naukri (Apify)",
    )
    naukri_actor["max_total_charge_usd"] = 0.05

    result = _adapter([naukri_actor], max_records=250).run()

    assert result.stats.status == "ok"
    assert calls[0]["params"]["maxTotalChargeUsd"] == 0.10


def test_apify_http_error_logs_truncated_body_without_exposing_token(monkeypatch, caplog):
    token = "secret-apify-token"
    monkeypatch.setenv("APIFY_TOKEN", token)
    response_body = f"bad input: {token} " + ("x" * 600)
    monkeypatch.setattr(
        apify_module.requests,
        "post",
        lambda *args, **kwargs: FakeResponse(
            {"error": "bad input"},
            status_code=400,
            text=response_body,
        ),
    )

    result = _adapter([_actor("owner/test-actor", "Test Actor")]).run()
    body_snippet = response_body[:500].replace(token, "[REDACTED]")

    assert "HTTP 400" in result.stats.error
    assert body_snippet in result.stats.error
    assert body_snippet in caplog.text
    assert token not in result.stats.error
    assert token not in caplog.text
    assert ("x" * 501) not in result.stats.error


def test_apify_adapter_maps_naukri_jd_url_and_created_date(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "test-token")
    monkeypatch.setattr(
        apify_module.requests,
        "post",
        lambda *args, **kwargs: FakeResponse(
            [
                {
                    "title": "Software Engineer Intern",
                    "companyName": "Acme",
                    "jdURL": "https://www.naukri.com/job-listing-123",
                    "createdDate": "2026-12-23",
                }
            ]
        ),
    )
    actor = _actor("muhammetakkurtt/naukri-job-scraper", "Naukri (Apify)")
    actor["max_items"] = 50

    result = _adapter([actor], max_records=100).run()

    assert len(result.records) == 1
    assert result.records[0].application_url == "https://www.naukri.com/job-listing-123"
    assert result.records[0].posted_date == "2026-12-23"


def test_other_actors_keep_their_configured_api_item_limit(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "test-token")
    calls = []
    monkeypatch.setattr(
        apify_module.requests,
        "post",
        lambda url, **kwargs: (calls.append(kwargs) or FakeResponse([])),
    )
    linkedin_actor = _actor("curious_coder/linkedin-jobs-scraper", "LinkedIn")
    linkedin_actor["max_items"] = 25
    linkedin_actor["max_total_charge_usd"] = 0.05

    result = _adapter([linkedin_actor], max_records=250).run()

    assert result.stats.status == "ok"
    assert calls[0]["params"]["maxItems"] == 25
    assert calls[0]["params"]["maxTotalChargeUsd"] == 0.05


def test_actor_without_charge_cap_does_not_receive_charge_parameter(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "test-token")
    calls = []
    monkeypatch.setattr(
        apify_module.requests,
        "post",
        lambda url, **kwargs: (calls.append(kwargs) or FakeResponse([])),
    )

    result = _adapter([_actor("owner/internshala", "Internshala")]).run()

    assert result.stats.status == "ok"
    assert "maxTotalChargeUsd" not in calls[0]["params"]
