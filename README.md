# Job Listings Scraper

Collects remote job postings from the [RemoteOK](https://remoteok.com) public API,
filters them by **keyword**, **tag**, and **location**, de-duplicates the results,
and exports to **CSV** and **JSON**.

Demonstrates API-based data collection with production-grade error handling:
retries with exponential backoff, a normalized data model, and a flexible CLI.

> The listing → normalize → export pattern here maps directly onto real-estate
> or classifieds feeds; only the fetch call and field mapping change.

## Features

- API-based collection (fast and reliable — no HTML parsing needed)
- Retry with exponential backoff on network/parse failures
- Filtering by keyword, tag, and location
- Duplicate removal by job ID
- Normalized `dataclass` records with salary and posting date
- CSV + JSON export

## Install

```bash
pip install -r requirements.txt
```

## Usage

```bash
# All current remote listings
python scraper.py

# Only "dev"-tagged roles
python scraper.py --tag dev

# Keyword + location filter
python scraper.py --keyword engineer --location europe

# Custom outputs
python scraper.py --tag design --csv data/design_jobs.csv --json data/design_jobs.json
```

| Flag | Description |
|------|-------------|
| `--keyword` | Substring match on job title or company |
| `--tag` | Exact tag match (e.g. `python`, `dev`, `marketing`) |
| `--location` | Substring match on location |
| `--csv` / `--json` | Output paths |

## Sample output

See [`sample_output/`](sample_output/) for a trimmed CSV and JSON export.

## Notes

RemoteOK exposes a public JSON feed whose first element is a legal/metadata notice;
the scraper skips it automatically. Requests use a descriptive `User-Agent` and a
single call per run to stay well within polite-use limits.

## License

MIT
