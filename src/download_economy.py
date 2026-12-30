"""Download the mortgage rate and Dallas unemployment rate from FRED."""
from pathlib import Path

import requests

RAW = Path("data/raw")

# file name: FRED series
SERIES = {
    "mortgage_rate.csv": "MORTGAGE30US",  # US 30-year fixed rate, weekly
    "unemployment.csv": "DALL148URN",  # Dallas-Fort Worth area, monthly
}

RAW.mkdir(parents=True, exist_ok=True)

for file_name, series in SERIES.items():
    output = RAW / file_name

    if output.exists():
        print("Already saved:", file_name)
        continue

    response = requests.get(
        "https://fred.stlouisfed.org/graph/fredgraph.csv",
        params={"id": series, "cosd": "2024-01-01"},  # start date
        timeout=60,
    )
    response.raise_for_status()
    output.write_text(response.text)
    print("Downloaded:", file_name)
