import json
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

OUTPUT = Path("data/raw/test.json")

if OUTPUT.exists():
    print("Already saved, no request sent.")
    listings = json.loads(OUTPUT.read_text())
else:
    load_dotenv()
    response = requests.get(
        "https://api.rentcast.io/v1/listings/sale",
        headers={"X-Api-Key": os.environ["RENTCAST_API_KEY"]},
        params={"city": "Dallas", "state": "TX", "status": "Inactive",
                "propertyType": "Single Family", "limit": 5},
        timeout=30,
    )
    response.raise_for_status()
    listings = response.json()
    OUTPUT.write_text(json.dumps(listings, indent=2))

print(len(listings), "listings")
for home in listings:
    print(home.get("listedDate"), home.get("removedDate"),
          home.get("daysOnMarket"), home.get("price"))
