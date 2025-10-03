import requests
import os
from dotenv import load_dotenv
import csv
import time

load_dotenv()
POLYGON_API_KEY = os.getenv("POLYGON_API_KEY")

url = f'https://api.polygon.io/v3/reference/tickers?market=stocks&active=true&order=asc&limit=100&sort=ticker&apiKey={POLYGON_API_KEY}'



# CSV schema derived from example_ticker
FIELDNAMES = [
    "ticker",
    "name",
    "market",
    "locale",
    "primary_exchange",
    "type",
    "active",
    "currency_name",
    "composite_figi",
    "share_class_figi",
    "last_updated_utc",
]



if not POLYGON_API_KEY:
    raise SystemExit("POLYGON_API_KEY is not set. Create a .env with POLYGON_API_KEY=your_key")

# Stream results directly to CSV to avoid high memory usage
max_pages_env = os.getenv("MAX_PAGES")
MAX_PAGES = int(max_pages_env) if (max_pages_env and max_pages_env.isdigit()) else 0  # 0 means unlimited

with open("tickers.csv", mode="w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=FIELDNAMES, extrasaction="ignore")
    writer.writeheader()

    page_count = 0
    total_written = 0
    while url:
        # Basic retry loop to handle transient errors and rate limits
        retries = 5
        backoff = 1.0
        while True:
            response = requests.get(url, timeout=30)
            if response.status_code == 429 and retries > 0:
                # Respect Retry-After header when available
                retry_after = response.headers.get("Retry-After")
                sleep_time = float(retry_after) if retry_after and retry_after.isdigit() else backoff
                print(f"Rate limited (429). Sleeping for {sleep_time:.1f}s and retrying...")
                time.sleep(sleep_time)
                retries -= 1
                backoff = min(backoff * 2, 60)
                continue
            # Raise other HTTP errors (or after retries exhausted)
            response.raise_for_status()
            break

        data = response.json()

        results = data.get("results", [])
        for ticker in results:
            # Map only expected fields; default to empty string if missing
            row = {key: ticker.get(key, "") for key in FIELDNAMES}
            writer.writerow(row)
            total_written += 1
            if total_written % 500 == 0:
                print(f"Wrote {total_written} rows so far...")

        # Pagination
        page_count += 1
        if MAX_PAGES and page_count >= MAX_PAGES:
            print(f"Reached MAX_PAGES={MAX_PAGES}. Stopping early after writing {total_written} rows.")
            break

        url = data.get("next_url")
        if url:
            url = url + f"&apiKey={POLYGON_API_KEY}"

# Reference schema for CSV rows (not executed)
# example_ticker = {
#     "ticker": "AFIX",
#     "name": "Allspring Broad Market Core Bond ETF",
#     "market": "stocks",
#     "locale": "us",
#     "primary_exchange": "ARCX",
#     "type": "ETF",
#     "active": True,
#     "currency_name": "usd",
#     "composite_figi": "BBG01QVK6KB9",
#     "share_class_figi": "BBG01QVK6L54",
#     "last_updated_utc": "2025-10-03T06:05:45.890542861Z"
# }