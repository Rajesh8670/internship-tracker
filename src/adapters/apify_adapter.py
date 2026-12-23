"""Configurable Apify Actor integration for public internship listings."""

from __future__ import annotations

import logging
import math
import os
from typing import Any
from urllib.parse import quote

import requests

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats

logger = logging.getLogger("internship_portal.adapter.apify")
_APIFY_SYNC_DATASET_URL = "https://api.apify.com/v2/acts/{actor_id}/run-sync-get-dataset-items"
_APIFY_TIMEOUT_SEC = 120


def _value(item: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = item.get(key)
        if value is None or value == "":
            continue
        if isinstance(value, dict):
            value = value.get("name") or value.get("value") or value
        if isinstance(value, (list, tuple)):
            value = ", ".join(str(part) for part in value if part is not None)
        text = str(value).strip()
        if text.lower() not in {"nan", "nat", "<na>", "none", "null"}:
            return text
    return ""


def _http_error_message(status_code: int) -> str:
    if status_code == 429:
        return "HTTP 429 rate limit"
    if status_code in {402, 403}:
        return f"HTTP {status_code} quota or authorization error"
    return f"HTTP {status_code}"


def _http_response_error(source_name: str, response: requests.Response, token: str) -> str:
    body = response.text[:500].replace(token, "[REDACTED]")
    return f"{source_name}: {_http_error_message(response.status_code)}; response body: {body}"


class ApifyAdapter(BaseSourceAdapter):
    """Runs configured Apify Actors and maps their dataset items to internship records."""

    name = "apify"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        settings = self.config.get("apify", {})
        if not settings.get("enabled", False):
            stats.status = "skipped"
            stats.error = "Disabled by config (apify.enabled=false)"
            return AdapterResult(stats=stats)

        token = os.getenv("APIFY_TOKEN")
        if not token:
            self.logger.warning("[apify] APIFY_TOKEN is not set; skipping Apify Actors.")
            stats.status = "skipped"
            stats.error = "APIFY_TOKEN is not set"
            return AdapterResult(stats=stats)

        actors = settings.get("actors", [])
        records: list[InternshipRecord] = []
        errors: list[str] = []
        enabled_count = 0

        for actor in actors:
            if not isinstance(actor, dict) or not actor.get("enabled", False):
                continue
            enabled_count += 1
            actor_id = str(actor.get("actor_id") or "").strip()
            source_name = str(actor.get("source_name") or actor_id or "Apify Actor").strip()
            if not actor_id:
                errors.append(f"{source_name}: actor_id is missing")
                continue

            if actor.get("respect_robots", True):
                robots_urls = actor.get("robots_urls", [])
                if isinstance(robots_urls, str):
                    robots_urls = [robots_urls]
                if not robots_urls:
                    errors.append(f"{source_name}: configure robots_urls before enabling this Actor")
                    continue
                try:
                    blocked_url = next(
                        (url for url in robots_urls if not self.robots.can_fetch(str(url))),
                        None,
                    )
                except Exception as exc:
                    errors.append(f"{source_name}: robots check failed ({type(exc).__name__})")
                    continue
                if blocked_url:
                    message = f"{source_name}: robots.txt disallows {blocked_url}"
                    errors.append(message)
                    self.logger.warning("[apify] %s", message)
                    continue

            actor_input = actor.get("input", {})
            if not isinstance(actor_input, dict):
                errors.append(f"{source_name}: input must be a JSON object")
                continue
            try:
                requested_items = int(actor.get("max_items", 25))
            except (TypeError, ValueError):
                errors.append(f"{source_name}: max_items must be an integer")
                continue
            max_items = min(requested_items, self.max_records)
            if max_items < 1:
                errors.append(f"{source_name}: max_items must be greater than zero")
                continue

            encoded_actor_id = quote(actor_id.replace("/", "~"), safe="~")
            endpoint = _APIFY_SYNC_DATASET_URL.format(actor_id=encoded_actor_id)
            request_max_items = (
                max(max_items, 50)
                if actor_id == "muhammetakkurtt/naukri-job-scraper"
                else max_items
            )
            request_params: dict[str, str | int | float] = {
                "token": token,
                "maxItems": request_max_items,
            }
            if "max_total_charge_usd" in actor:
                try:
                    max_charge_usd = float(actor["max_total_charge_usd"])
                except (TypeError, ValueError):
                    errors.append(f"{source_name}: max_total_charge_usd must be numeric")
                    continue
                if not math.isfinite(max_charge_usd) or max_charge_usd < 0:
                    errors.append(f"{source_name}: max_total_charge_usd must be finite and non-negative")
                    continue
                if actor_id == "muhammetakkurtt/naukri-job-scraper":
                    max_charge_usd = max(max_charge_usd, 0.10)
                request_params["maxTotalChargeUsd"] = max_charge_usd
            try:
                response = requests.post(
                    endpoint,
                    params=request_params,
                    json=actor_input,
                    headers={"User-Agent": self.http.user_agent},
                    timeout=_APIFY_TIMEOUT_SEC,
                )
            except requests.Timeout:
                message = f"{source_name}: request timed out"
                errors.append(message)
                self.logger.warning("[apify] %s", message)
                continue
            except requests.RequestException as exc:
                response_obj = getattr(exc, "response", None)
                status_code = getattr(response_obj, "status_code", None)
                message = (
                    f"{source_name}: {_http_error_message(status_code)}"
                    if status_code
                    else f"{source_name}: request failed ({type(exc).__name__})"
                )
                errors.append(message)
                self.logger.warning("[apify] %s", message)
                continue

            if not 200 <= response.status_code < 300:
                message = _http_response_error(source_name, response, token)
                errors.append(message)
                self.logger.warning("[apify] %s", message)
                continue

            try:
                items = response.json()
            except ValueError:
                message = f"{source_name}: response was not valid JSON"
                errors.append(message)
                self.logger.warning("[apify] %s", message)
                continue

            if not isinstance(items, list):
                message = f"{source_name}: dataset response must be a JSON array"
                errors.append(message)
                self.logger.warning("[apify] %s", message)
                continue

            for item in items[:max_items]:
                if len(records) >= self.max_records:
                    break
                if not isinstance(item, dict):
                    continue
                stats.raw_fetched += 1
                try:
                    record = self.build_record(
                        title=_value(item, "title", "position"),
                        company=_value(item, "company", "companyName", "organization"),
                        application_url=_value(item, "url", "jobUrl", "jdURL", "link", "applyUrl"),
                        source_platform=source_name,
                        location=_value(item, "location") or "Not specified",
                        raw_description=_value(item, "description", "jobDescription"),
                        employment_type="internship",
                        explicit_stipend=_value(item, "stipend", "salary"),
                        posted_date=_value(item, "postedAt", "createdDate", "date"),
                        stats=stats,
                    )
                except (TypeError, ValueError) as exc:
                    message = f"{source_name}: invalid dataset item ({type(exc).__name__})"
                    errors.append(message)
                    self.logger.warning("[apify] %s", message)
                    continue
                if record:
                    records.append(record)

        if errors:
            stats.error = "; ".join(errors)
            stats.status = "partial" if records else ("error" if enabled_count else "skipped")
        elif not enabled_count:
            stats.status = "skipped"
            stats.error = "No enabled Apify Actors configured"

        return AdapterResult(records=records, stats=stats)
