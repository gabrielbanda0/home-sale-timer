import json
import os
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

RAW = Path("data/raw")
MAX_REQUESTS = 40  # every saved file cost one request
PAGE_SIZE = 500  # the most RentCast returns at once

# Homes still for sale 90+ days after being listed. We don't know when they'll
# come down, but it's already past 60 days, so they count as "later".
WINDOWS = [("Active", 90, 440), ("Active", 455, 805)]

# Inactive homes: the first 21 days of every 30, starting 90 days
# ago, then the same weeks a year earlier (90 + 365 = 455).
for first_day, count in ((90, 12), (455, 11)):
    for i in range(count):
        start = first_day + 30 * i
        WINDOWS.append(("Inactive", start, start + 20))

# October 2026 listings, saved for a fresh final test. Starting at 62 days means
# homes still for sale have already passed 60.
WINDOWS += [("Active", 62, 89), ("Inactive", 62, 89)]

load_dotenv()
RAW.mkdir(parents=True, exist_ok=True)

for status, start, end in WINDOWS:
    offset = 0

    while True:
        output = RAW / f"{status.lower()}_days_{start:03}-{end:03}_offset_{offset:04}.json"

        if output.exists():
            page = json.loads(output.read_text())
            print("Already saved:", output.name)
        else:
            if len(list(RAW.glob("*.json"))) >= MAX_REQUESTS:
                raise SystemExit("Request limit reached.")

            params = {
                "city": "Dallas",
                "state": "TX",
                "propertyType": "Single Family",
                "status": status,
                "daysOld": f"{start}:{end}",
                "limit": PAGE_SIZE,
                "offset": offset,
                "includeTotalCount": "true",
            }
            response = requests.get(
                "https://api.rentcast.io/v1/listings/sale",
                headers={"X-Api-Key": os.environ["RENTCAST_API_KEY"]},
                params=params,
                timeout=60,
            )
            response.raise_for_status()

            page = {
                "requested_at": datetime.now(timezone.utc).isoformat(),
                "params": params,
                "total_count": response.headers.get("X-Total-Count"),
                "listings": response.json(),
            }
            output.write_text(json.dumps(page, indent=2))
            print("Downloaded:", output.name, len(page["listings"]), "listings")

        if len(page["listings"]) < PAGE_SIZE:
            break  # that was the last page of this window
        offset += PAGE_SIZE
