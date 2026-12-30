# Dallas Home Market Time Predictor

**How long will a Dallas home stay on the market at its asking price?**

Given a home's asking price, details, location and listing date, this project predicts the chance that its listing stays up for:

- 30 days or less
- 31 to 60 days
- longer than 60 days

It covers the whole process: collecting data from an API, cleaning it, comparing models, and serving predictions through a FastAPI endpoint.

## Results

The final model (gradient boosted trees) was tested on listings newer than the ones it learned from. The baseline always guesses the most common answer, "longer than 60 days".

| Test | Listings | Model accuracy | Baseline accuracy | Model log loss | Baseline log loss |
|---|---|---|---|---|---|
| Final test, June to October 2026 | 2,458 | **52.6%** | 51.0% | **1.002** | 1.026 |
| Second check, October 2026 | 867 | **58.2%** | 56.4% | **0.972** | 1.013 |

Log loss measures how good the probabilities are, and lower is better. The accuracy gain is small. The better probabilities are the stronger result, so the API returns all three instead of a single answer.

The full analysis, with charts, is in [notebooks/model.ipynb](notebooks/model.ipynb).

## Try it

You need Python 3.10. The trained model is included, so you don't need any data or API keys.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn api:app --app-dir src
```

The first start can take a minute or two. Once it says `Uvicorn running`, open http://127.0.0.1:8000/docs, or send a request from another terminal:

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"price": 450000, "bedrooms": 3, "bathrooms": 2, "square_footage": 1900,
       "lot_size": 7500, "year_built": 1965, "latitude": 32.82, "longitude": -96.75,
       "listed_date": "2027-04-10"}'
```

```json
{"within_30_days": "34.0%", "31_to_60_days": "23.4%", "longer_than_60_days": "42.6%"}
```

## What I tried that didn't make it

Mortgage and unemployment rates, prices of similar homes nearby, how fast nearby homes came down, a home's past listings, and different model settings. None gave a clear, reliable improvement.

## Limitations

- **Coming down doesn't mean sold.** The data shows when a listing ended, not why. Some homes are withdrawn, expire, or are relisted within days.
- **Some listings are missing.** RentCast returns each home's latest listing, plus its history. Homes that are still for sale are included, because leaving them out would make the market look faster than it is. Some older listings of relisted homes are still missed.
- **Prices may include later cuts.** RentCast gives the last asking price, not always the original one.
- **It can't recommend a price.** The model has learned that expensive Dallas homes often move quickly. That doesn't mean raising a price speeds up a sale.
- **It rarely picks "31 to 60 days".** That group is the smallest and hardest to separate from the others.
- **Dallas single-family homes only,** listed from November 2024 to October 2026.
- **Downloads won't match exactly.** Date ranges count back from the day of the request, and this data was collected on December 30, 2026.

## Data sources

- Listings: [RentCast](https://www.rentcast.io/)
- Mortgage rate: Freddie Mac, 30-Year Fixed Rate Mortgage Average ([MORTGAGE30US](https://fred.stlouisfed.org/series/MORTGAGE30US)), from FRED
- Unemployment rate: U.S. Bureau of Labor Statistics, Dallas-Fort Worth-Arlington ([DALL148URN](https://fred.stlouisfed.org/series/DALL148URN)), from FRED
