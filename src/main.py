"""CLI entrypoint for the AI-powered Internship Search Portal."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any, List

import yaml
from dotenv import load_dotenv

from src.adapters import ADAPTER_REGISTRY
from src.filters import filter_internships
from src.models import InternshipRecord, SearchLink, SourceRunStats
from src.storage.excel_exporter import export_to_excel
from src.storage.json_exporter import export_to_json
from src.utils.http_client import PoliteHttpClient
from src.utils.logging_setup import setup_logging
from src.utils.robots import RobotsChecker


def load_config(config_path: str | Path) -> dict[str, Any]:
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collect verified internships from authorized public sources and export to internships.xlsx",
    )
    parser.add_argument(
        "--config",
        default="config/sources.yaml",
        help="Path to sources YAML configuration (default: config/sources.yaml)",
    )
    parser.add_argument(
        "--output",
        default="internships.xlsx",
        help="Output Excel file path (default: internships.xlsx)",
    )
    parser.add_argument(
        "--json-output",
        default="internships.json",
        help="Output JSON file path (default: internships.json)",
    )
    parser.add_argument(
        "--sources",
        default="",
        help="Comma-separated adapter names to run (e.g. greenhouse,lever,arbeitnow,github_feeds). Default: all.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Max internships to collect per source adapter (0 = use config default).",
    )
    parser.add_argument("--role", default="", help="Filter roles (comma-separated, e.g. 'SDE,Web Developer,AI')")
    parser.add_argument("--location", default="", help="Filter locations (comma-separated, e.g. 'India,Remote,Bengaluru')")
    parser.add_argument("--skills", default="", help="Filter skills (comma-separated, e.g. 'Python,React,C++,Java')")
    parser.add_argument("--paid", choices=["", "paid", "unpaid"], default="", help="Filter paid or unpaid internships")
    parser.add_argument("--duration", default="", help="Filter duration text (e.g. '6 months', 'Summer')")
    parser.add_argument("--eligibility", default="", help="Filter eligibility text (e.g. 'B.Tech', '2026')")
    parser.add_argument("--exclude-review", action="store_true", help="Exclude listings marked 'Review' by the quality gate")
    parser.add_argument("--skip-crawl", action="store_true", help="Skip Crawl4AI/Playwright career page crawling")
    parser.add_argument("--links-only", action="store_true", help="Only generate Search Links sheet (no network calls)")
    parser.add_argument("--dry-run", action="store_true", help="Collect and print stats without writing internships.xlsx")
    parser.add_argument("--list-sources", action="store_true", help="List available source adapters and exit")
    return parser.parse_args(argv)


def _split_csv(val: str) -> List[str]:
    return [x.strip() for x in (val or "").split(",") if x.strip()]


def main(argv: list[str] | None = None) -> int:
    # Avoid UnicodeEncodeError on Windows cp1252 terminals
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    load_dotenv()
    args = parse_args(argv)

    if args.list_sources:
        print("Available source adapters:")
        for name in ADAPTER_REGISTRY:
            print(f"  - {name}")
        return 0

    log_level = os.getenv("LOG_LEVEL", "INFO")
    logger = setup_logging(level=log_level)

    config = load_config(args.config)
    settings = config.get("settings", {})
    user_agent = os.getenv("SCRAPER_USER_AGENT") or settings.get("user_agent") or "InternshipPortalBot/1.0"
    timeout = float(os.getenv("SCRAPER_REQUEST_TIMEOUT") or settings.get("request_timeout") or 20)
    default_delay = float(os.getenv("SCRAPER_DEFAULT_DELAY") or settings.get("default_delay") or 0.8)
    max_retries = int(settings.get("max_retries") or 2)
    max_per_source = args.limit if args.limit > 0 else int(settings.get("max_per_source") or 250)
    respect_robots = bool(settings.get("respect_robots_txt", True))

    if args.links_only:
        selected = ["search_links"]
    elif args.sources.strip():
        selected = [s.strip().lower() for s in args.sources.split(",") if s.strip()]
        unknown = [s for s in selected if s not in ADAPTER_REGISTRY]
        if unknown:
            logger.error("Unknown source adapter(s): %s. Use --list-sources to see valid names.", ", ".join(unknown))
            return 2
    else:
        selected = list(ADAPTER_REGISTRY.keys())
        optional_adapters = {
            "jobspy": config.get("jobspy", {}).get("enabled", False),
            "internshala": config.get("internshala", {}).get("enabled", False),
        }
        selected = [
            name for name in selected
            if name not in optional_adapters or optional_adapters[name]
        ]
        if args.skip_crawl and "career_pages" in selected:
            selected.remove("career_pages")

    logger.info("Running %d adapter(s): %s (max_per_source=%d)", len(selected), ", ".join(selected), max_per_source)

    all_records: List[InternshipRecord] = []
    all_links: List[SearchLink] = []
    all_stats: List[SourceRunStats] = []

    robots = RobotsChecker(user_agent=user_agent, timeout=min(timeout, 10.0), enabled=respect_robots)
    with PoliteHttpClient(
        user_agent=user_agent,
        timeout=timeout,
        default_delay=default_delay,
        max_retries=max_retries,
    ) as http:
        for adapter_name in selected:
            adapter_cls = ADAPTER_REGISTRY[adapter_name]
            adapter = adapter_cls(http=http, robots=robots, config=config, max_records=max_per_source)
            res = adapter.run()
            all_records.extend(res.records)
            all_links.extend(res.search_links)
            all_stats.append(res.stats)

    # Apply optional user filters
    has_filters = any([args.role, args.location, args.skills, args.paid, args.duration, args.eligibility, args.exclude_review])
    final_records = (
        filter_internships(
            all_records,
            roles=_split_csv(args.role),
            locations=_split_csv(args.location),
            skills=_split_csv(args.skills),
            paid=args.paid or None,
            duration=args.duration or None,
            eligibility=args.eligibility or None,
            include_review=not args.exclude_review,
        )
        if has_filters
        else all_records
    )

    print("\n=== Collection Summary ===")
    print(f"{'Source':<18} {'Status':<9} {'Raw':>6} {'Kept':>6} {'NonInt':>7} {'Scam':>6} {'Time(s)':>8}")
    print("-" * 68)
    for st in all_stats:
        print(
            f"{st.source:<18} {st.status:<9} {st.raw_fetched:>6} {st.internships_kept:>6} "
            f"{st.rejected_non_intern:>7} {st.rejected_scam:>6} {st.duration_sec:>8.2f}"
        )
        if st.error:
            print(f"    note: {st.error}")
    print("-" * 68)
    print(f"Total collected (pre-filter): {len(all_records)}")
    print(f"Total after filters:          {len(final_records)}")
    print(f"Authorized search links:      {len(all_links)}")

    if args.dry_run:
        print("\n[dry-run] Skipping Excel write. Sample opportunities:")
        for rec in final_records[:10]:
            print(f"  - [{rec.source_platform}] {rec.title} @ {rec.company} ({rec.location} | {rec.work_mode} | {rec.stipend})")
        return 0

    export_res = export_to_excel(
        final_records,
        output_path=args.output,
        search_links=all_links,
        run_stats=all_stats,
    )
    json_res = export_to_json(final_records, output_path=args.json_output)
    print(
        f"\nExcel updated: {export_res.file_path.resolve()}\n"
        f"  Total rows: {export_res.total_rows} | Added: {export_res.added} | "
        f"Updated: {export_res.updated} | Unchanged duplicates: {export_res.skipped_duplicates}\n"
        f"JSON updated: {json_res.file_path.resolve()}\n"
        f"  Total rows: {json_res.total_rows} | Added: {json_res.added} | "
        f"Updated: {json_res.updated} | Unchanged duplicates: {json_res.skipped_duplicates}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
