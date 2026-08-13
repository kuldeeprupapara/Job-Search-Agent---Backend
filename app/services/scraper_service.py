from datetime import datetime
from typing import Any

import pandas as pd
from jobspy import scrape_jobs


def _clean_str(value: Any, default: str = "") -> str:
    """Safely coerce a pandas cell to a stripped string.

    pandas represents missing values as float('nan'), and `value or default`
    does NOT catch that case because NaN is truthy in Python. This caused
    "NaN" / "nan" to be stored and displayed as literal text.
    """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return default

    text = str(value).strip()

    if not text or text.lower() == "nan":
        return default

    return text


class JobScraperService:
    def fetch(
        self,
        *,
        search_term: str,
        location: str,
        results_wanted: int,
        hours_old: int | None,
        is_remote: bool | None,
    ) -> list[dict[str, Any]]:
        arguments: dict[str, Any] = {
            "search_term": search_term,
            "location": location,
            "results_wanted": results_wanted,
            "site_name": ["linkedin", "indeed"],
            "country_indeed": "India",
            "description_format": "markdown",
        }

        if hours_old is not None:
            arguments["hours_old"] = hours_old
        elif is_remote is not None:
            arguments["is_remote"] = is_remote

        jobs_df = scrape_jobs(**arguments)

        if jobs_df is None or jobs_df.empty:
            return []

        jobs: list[dict[str, Any]] = []
        seen_fingerprints: set[tuple[str, str, str]] = set()

        for _, row in jobs_df.iterrows():
            job_url = _clean_str(row.get("job_url"))

            if not job_url:
                continue

            remote = row.get("is_remote")
            is_remote_value = (
                bool(remote)
                if remote is not None and not pd.isna(remote)
                else False
            )

            title = _clean_str(row.get("title"), "Untitled role")
            company = _clean_str(row.get("company"), "Unknown company")
            location_value = _clean_str(row.get("location"))

            # Cross-site duplicate guard: the same posting frequently shows
            # up on both LinkedIn and Indeed with different job_url values.
            # A URL-only check (done later, in JobService) would let both
            # copies through, so also skip near-identical postings within
            # a single scrape based on title + company + location.
            fingerprint = (
                title.lower().strip(),
                company.lower().strip(),
                location_value.lower().strip(),
            )
            if fingerprint in seen_fingerprints:
                continue
            seen_fingerprints.add(fingerprint)

            jobs.append(
                {
                    "title": title,
                    "company": company,
                    "location": location_value,
                    "job_url": job_url,
                    "description": _clean_str(row.get("description"))[:5000],
                    "job_type": _clean_str(row.get("job_type"), "fulltime"),
                    "is_remote": is_remote_value,
                    "site": _clean_str(row.get("site")),
                    "date_posted": self._parse_date(
                        row.get("date_posted")
                    ),
                }
            )

        if is_remote is True and hours_old is not None:
            jobs = [job for job in jobs if job["is_remote"]]

        return jobs

    @staticmethod
    def _parse_date(value: Any) -> datetime | None:
        if value is None or pd.isna(value):
            return None

        if isinstance(value, datetime):
            return value

        parsed = pd.to_datetime(value, errors="coerce")

        if pd.isna(parsed):
            return None

        return parsed.to_pydatetime()