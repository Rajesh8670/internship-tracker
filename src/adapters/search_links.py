"""Authorized search-link generator for platforms that prohibit automated scraping."""

from __future__ import annotations

from urllib.parse import quote_plus

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, SearchLink, SourceRunStats


def _slugify(text: str) -> str:
    return "-".join(text.lower().strip().split())


class SearchLinksAdapter(BaseSourceAdapter):
    """Generates direct filtered search URLs for LinkedIn, Internshala, Naukri, Indeed, Wellfound.

    Does NOT send any scraping request to these platforms.
    """

    name = "search_links"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        presets = self.config.get("search_presets", {})
        roles = presets.get("roles", ["Software Developer", "SDE", "Web Developer", "AI ML"])
        locations = presets.get("locations", ["India", "Remote"])
        enabled = {str(p).lower() for p in self.config.get("link_only_platforms", ["linkedin", "internshala", "naukri", "indeed", "wellfound"])}

        links: list[SearchLink] = []
        for role in roles:
            for loc in locations:
                query = f"{role} intern"
                q_enc = quote_plus(query)
                loc_enc = quote_plus(loc)
                role_slug = _slugify(role)
                loc_slug = _slugify(loc)

                if "linkedin" in enabled:
                    remote_flag = "&f_WT=2" if loc.lower() == "remote" else ""
                    links.append(
                        SearchLink(
                            platform="LinkedIn Jobs",
                            role=role,
                            location=loc,
                            url=f"https://www.linkedin.com/jobs/search/?keywords={q_enc}&location={loc_enc}&f_E=1{remote_flag}",
                            notes="Link only (ToS restricts automated scraping)",
                        )
                    )
                if "internshala" in enabled:
                    if loc.lower() == "remote":
                        url = f"https://internshala.com/internships/work-from-home-{role_slug}-internships/"
                    elif loc.lower() == "india":
                        url = f"https://internshala.com/internships/{role_slug}-internship/"
                    else:
                        url = f"https://internshala.com/internships/{role_slug}-internship-in-{loc_slug}/"
                    links.append(
                        SearchLink(
                            platform="Internshala",
                            role=role,
                            location=loc,
                            url=url,
                            notes="Link only (no public API; ToS/robots restrict scraping)",
                        )
                    )
                if "naukri" in enabled:
                    if loc.lower() == "remote":
                        url = f"https://www.naukri.com/{role_slug}-internship-jobs?wfhType=2"
                    elif loc.lower() == "india":
                        url = f"https://www.naukri.com/{role_slug}-internship-jobs"
                    else:
                        url = f"https://www.naukri.com/{role_slug}-internship-jobs-in-{loc_slug}"
                    links.append(
                        SearchLink(
                            platform="Naukri",
                            role=role,
                            location=loc,
                            url=url,
                            notes="Link only (ToS & anti-bot restrict scraping)",
                        )
                    )
                if "indeed" in enabled:
                    links.append(
                        SearchLink(
                            platform="Indeed India",
                            role=role,
                            location=loc,
                            url=f"https://in.indeed.com/jobs?q={q_enc}&l={loc_enc}&jt=internship",
                            notes="Link only (partner API required; scraping restricted)",
                        )
                    )
                if "wellfound" in enabled:
                    if loc.lower() == "remote":
                        url = f"https://wellfound.com/role/r/{role_slug}"
                    else:
                        url = f"https://wellfound.com/role/l/{role_slug}/{loc_slug}"
                    links.append(
                        SearchLink(
                            platform="Wellfound",
                            role=role,
                            location=loc,
                            url=url,
                            notes="Link only (no open public jobs API)",
                        )
                    )

        stats.raw_fetched = len(links)
        return AdapterResult(records=[], search_links=links, stats=stats)
