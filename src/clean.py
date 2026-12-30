import json
from pathlib import Path

import pandas as pd

RAW = Path("data/raw")
OUTPUT = Path("data/process")


def clean(files, output):
    # 1. Read every home from the downloaded pages.
    homes = []
    for file in files:
        page = json.loads(file.read_text())
        homes.extend(page["listings"])

    # 2. Make one row per listing. A home's history holds its current listing and
    #    any earlier ones, so one home can give several rows.
    rows = []
    for home in homes:
        for listing in home["history"].values():
            rows.append({
                "home_id": home["id"],
                "listed_date": listing["listedDate"][:10],
                "price": listing["price"],
                "listing_type": listing["listingType"],
                "bedrooms": home.get("bedrooms"),
                "bathrooms": home.get("bathrooms"),
                "square_footage": home.get("squareFootage"),
                "lot_size": home.get("lotSize"),
                "year_built": home.get("yearBuilt"),
                "zip_code": home.get("zipCode"),
                "latitude": home.get("latitude"),
                "longitude": home.get("longitude"),
                "days_on_market": listing["daysOnMarket"],
            })

    table = pd.DataFrame(rows)
    print("All listings:", len(table))

    # 3. Remove duplicates.
    table = table.drop_duplicates(["home_id", "listed_date"])
    print("After removing duplicates:", len(table))

    # 4. Keep only dates we downloaded in full. 
    full_dates = {home["listedDate"][:10] for home in homes if home["status"] == "Inactive"}
    table = table[table["listed_date"].isin(full_dates)]
    print("After keeping full dates:", len(table))

    # 5. Drop bad rows. A home built well after it was listed was torn down and
    #    rebuilt, so its details describe a different house. Listings missing the
    #    lot size or year built are dropped because most of them came down within
    #    30 days, so the blanks themselves would give away the answer.
    listed_year = table["listed_date"].str[:4].astype(int)
    rebuilt = table["year_built"] > listed_year + 1
    bad_price = table["price"].isna() | (table["price"] < 50_000)
    bad_size = table["square_footage"].isna() | (table["square_footage"] <= 0)
    # A lot under 500 square feet is a typo, so it counts as missing too.
    incomplete = table["lot_size"].isna() | (table["lot_size"] < 500) | table["year_built"].isna()
    table = table[~(rebuilt | bad_price | bad_size | incomplete)].copy()
    print("After dropping bad rows:", len(table))

    # 6. Add the listing month and the answer we want to predict.
    table["listed_month"] = table["listed_date"].str[5:7].astype(int)
    table["label"] = pd.cut(
        table["days_on_market"],
        bins=[0, 30, 60, float("inf")],
        labels=["within_30", "31_to_60", "later"],
    )

    # 7. Add the latest mortgage and unemployment rates published before each listing
    #    date. merge_asof finds the closest earlier date for every row.
    table["listed_date"] = pd.to_datetime(table["listed_date"])
    table = table.sort_values(["listed_date", "home_id"])

    mortgage = pd.read_csv(RAW / "mortgage_rate.csv", parse_dates=["observation_date"])
    mortgage.columns = ["published", "mortgage_rate"]
    table = pd.merge_asof(table, mortgage, left_on="listed_date", right_on="published",
                          allow_exact_matches=False).drop(columns="published")

    # Unemployment comes out weeks after the month it describes, so use the date
    # each number was released (from the Bureau of Labor Statistics archive).
    unemployment = pd.read_csv(RAW / "unemployment.csv")
    unemployment.columns = ["month", "unemployment_rate"]
    releases = pd.read_csv("src/unemployment_release_dates.csv", parse_dates=["released"])
    unemployment = releases.merge(unemployment, on="month").drop(columns="month")
    table = pd.merge_asof(table, unemployment, left_on="listed_date", right_on="released",
                          allow_exact_matches=False).drop(columns="released")

    # 8. Remove days_on_market, because it gives away the answer, then save.
    table = table.drop(columns="days_on_market")
    output.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(output, index=False)

    print("Saved", len(table), "listings to", output)
    print(table["label"].value_counts(normalize=True).round(3).to_string())


# The October 2026 listings are kept apart, as a second check on the final model.
october = sorted(RAW.glob("*_days_062-089_offset_*.json"))
main = [file for file in sorted(RAW.glob("*_offset_*.json")) if file not in october]

clean(main, OUTPUT / "listings.csv")
print()
clean(october, OUTPUT / "october_listings.csv")
