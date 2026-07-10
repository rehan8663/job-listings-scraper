"""
Job Listings Scraper
====================

Pulls remote job postings from the RemoteOK public API, filters them by keyword,
tag, and location, removes duplicates, and exports the results to CSV and JSON.

The same pattern (paginated/feed listings -> normalized records -> export) applies
directly to real-estate or classifieds listings; only the fetch + field mapping
change.

Author: Rehan
License: MIT
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import time
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone

import requests

API_URL = "https://remoteok.com/api"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("job-scraper")


@dataclass
class Job:
    job_id: str
    position: str
    company: str
    location: str
    tags: list[str] = field(default_factory=list)
    salary_min: int | None = None
    salary_max: int | None = None
    date_posted: str | None = None
    apply_url: str | None = None


class JobScraper:
    def __init__(self, timeout: int = 20, retries: int = 3, backoff: float = 2.0):
        self.timeout = timeout
        self.retries = retries
        self.backoff = backoff
        self.session = requests.Session()
        self.session.headers.update(
            {"User-Agent": "Mozilla/5.0 (compatible; JobScraper/1.0)"}
        )

    def fetch_raw(self) -> list[dict]:
        """Fetch the feed with retry + exponential backoff."""
        for attempt in range(1, self.retries + 1):
            try:
                resp = self.session.get(API_URL, timeout=self.timeout)
                resp.raise_for_status()
                return resp.json()
            except (requests.RequestException, ValueError) as exc:
                wait = self.backoff ** attempt
                log.warning("Attempt %s failed (%s). Retrying in %.1fs",
                            attempt, exc, wait)
                time.sleep(wait)
        raise RuntimeError("Failed to fetch job feed after retries")

    @staticmethod
    def _to_job(raw: dict) -> Job:
        return Job(
            job_id=str(raw.get("id", "")),
            position=(raw.get("position") or "").strip(),
            company=(raw.get("company") or "").strip(),
            location=(raw.get("location") or "Remote").strip() or "Remote",
            tags=[t.lower() for t in raw.get("tags", [])],
            salary_min=raw.get("salary_min") or None,
            salary_max=raw.get("salary_max") or None,
            date_posted=raw.get("date"),
            apply_url=raw.get("apply_url") or raw.get("url"),
        )

    def scrape(
        self,
        keyword: str | None = None,
        tag: str | None = None,
        location: str | None = None,
    ) -> list[Job]:
        raw_items = self.fetch_raw()
        # The first element is a legal/metadata notice, not a job.
        jobs = [self._to_job(r) for r in raw_items if r.get("id")]
        log.info("Fetched %s job postings", len(jobs))

        kw = keyword.lower() if keyword else None
        tg = tag.lower() if tag else None
        loc = location.lower() if location else None

        filtered, seen = [], set()
        for job in jobs:
            if job.job_id in seen:
                continue
            if kw and kw not in job.position.lower() and kw not in job.company.lower():
                continue
            if tg and tg not in job.tags:
                continue
            if loc and loc not in job.location.lower():
                continue
            seen.add(job.job_id)
            filtered.append(job)

        log.info("%s postings after filtering", len(filtered))
        return filtered


def export_json(jobs: list[Job], path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump([asdict(j) for j in jobs], fh, indent=2, ensure_ascii=False)
    log.info("Wrote JSON -> %s", path)


def export_csv(jobs: list[Job], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            ["job_id", "position", "company", "location", "tags",
             "salary_min", "salary_max", "date_posted", "apply_url"]
        )
        for j in jobs:
            writer.writerow(
                [j.job_id, j.position, j.company, j.location, ";".join(j.tags),
                 j.salary_min, j.salary_max, j.date_posted, j.apply_url]
            )
    log.info("Wrote CSV -> %s", path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape remote job listings.")
    parser.add_argument("--keyword", help="Filter by keyword in title/company.")
    parser.add_argument("--tag", help="Filter by a single tag, e.g. 'python'.")
    parser.add_argument("--location", help="Filter by location substring.")
    parser.add_argument("--csv", default="output/jobs.csv")
    parser.add_argument("--json", default="output/jobs.json")
    args = parser.parse_args()

    import os
    os.makedirs("output", exist_ok=True)

    scraper = JobScraper()
    jobs = scraper.scrape(keyword=args.keyword, tag=args.tag, location=args.location)
    if not jobs:
        log.warning("No jobs matched the given filters.")
        return
    export_csv(jobs, args.csv)
    export_json(jobs, args.json)


if __name__ == "__main__":
    main()
