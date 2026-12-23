# AI-Powered Internship Search Portal

A free, open-source, modular internship aggregator that collects genuine internships from authorized public job board APIs, RSS/GitHub feeds, and `robots.txt`-compliant company career pages—filters out non-internships and likely scams—and saves/upserts everything into `internships.xlsx`.

## Key Features

- **Zero Paid Scraping APIs**: Uses keyless official ATS APIs (Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Recruitee), public feeds (Arbeitnow, Jobicy, Himalayas, RemoteOK, We Work Remotely, The Muse), open-source GitHub internship feeds, and **Crawl4AI + Playwright** for JS-rendered public career pages.
- **Compliance First**: Never bypasses logins, CAPTCHAs, paywalls, or anti-bot protections. Direct LinkedIn/Naukri (JobSpy) and Internshala adapters are opt-in and disabled by default; the existing filtered links remain available in the Excel **`Search Links`** sheet.
- **Non-Internship & Scam Filtering**: Rejects senior/full-time roles (even if they mention mentoring interns) and common scam signals (registration/training fees, WhatsApp/Telegram-only application links, MLM, daily-earning spam). Ambiguous legitimate links (e.g., Google Forms) are kept and highlighted as `Review`.
- **Excel + JSON Upsert**: Deduplicates by canonicalized URL and `(company, title, location)` fingerprint and preserves older rows in both `internships.xlsx` and `internships.json`. Excel enables AutoFilter + frozen headers + clickable hyperlinks and logs per-source telemetry in `Run Summary`.
- **Configurable Apify Actors**: Can import public internship dataset items from configured Apify Actors using `APIFY_TOKEN` from the environment; Actor inputs and item limits live in `config/sources.yaml`, and enabled Actors must pass configured robots.txt checks.

## Installation (Windows PowerShell)

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install Python dependencies
python -m pip install -r requirements.txt

# 3. Install Playwright Chromium browser for Crawl4AI / JS-rendered pages
crawl4ai-setup
# (or: playwright install chromium)

# 4. Optional: copy .env.example if you want Adzuna / Jooble / The Muse API keys
Copy-Item .env.example .env
```

## Usage Examples

```powershell
# List all modular source adapters
.\.venv\Scripts\python.exe -m src.main --list-sources

# Quick smoke test (small sample, no heavy browser crawl)
.\.venv\Scripts\python.exe -m src.main --sources greenhouse,lever,arbeitnow,github_feeds,search_links --limit 15

# Full collection across all sources (including Crawl4AI career pages)
.\.venv\Scripts\python.exe -m src.main

# Opt in to the LinkedIn/Naukri JobSpy and Internshala adapters by setting
# their `enabled` fields to true in config/sources.yaml, then select them:
.\.venv\Scripts\python.exe -m src.main --sources jobspy,internshala

# Filter by role, location, skills, paid status, duration, eligibility
.\.venv\Scripts\python.exe -m src.main --role "SDE,Software Developer,AI" --location "India,Remote" --skills "Python,React,C++,Java" --paid paid --skip-crawl

# Generate authorized Search Links sheet only (offline)
.\.venv\Scripts\python.exe -m src.main --links-only

# Dry run (inspect results without writing internships.xlsx)
.\.venv\Scripts\python.exe -m src.main --sources greenhouse,arbeitnow --limit 10 --dry-run
```

GitHub Actions runs the default collection every six hours and on manual dispatch
using [`.github/workflows/update_internships.yml`](.github/workflows/update_internships.yml).
It commits changes to `internships.json` and `internships.xlsx`; the repository must
allow GitHub Actions to write contents.

## Running Tests

```powershell
.\.venv\Scripts\pytest.exe -v
```

## Adding More Companies

Edit [`config/sources.yaml`](config/sources.yaml) to add any public ATS board slug (`greenhouse_boards`, `lever_boards`, `ashby_boards`, `smartrecruiters_companies`, `workable_accounts`, `recruitee_accounts`) or any `robots.txt`-permitted `career_pages` URL.

## Project Layout

- `config/sources.yaml` — Source lists, search presets, and politeness settings
- `src/models.py` — Pydantic models & URL/fingerprint normalization
- `src/extractors/quality_filter.py` — Internship classifier & scam/spam filter
- `src/extractors/field_extractor.py` — Skills, stipend, work mode, duration, eligibility, deadline extraction
- `src/adapters/` — Separate isolated adapter per job source
- `src/storage/excel_exporter.py` — Deduplicating `openpyxl` exporter (`Internships`, `Search Links`, `Run Summary`)
- `src/storage/json_exporter.py` — Persistent deduplicating JSON exporter (`internships.json`)
- `src/utils/` — Polite HTTP client, per-domain rate limiter, cached `robots.txt` checker, rotating logs
- `tests/` — Unit tests
