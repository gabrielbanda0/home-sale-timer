"""A small API that predicts how long a Dallas home will stay on the market.

Start it from the project folder, then open http://127.0.0.1:8000/docs

    uvicorn api:app --app-dir src
"""
from datetime import date

import joblib
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, Field

from features import make_features

app = FastAPI(title="Dallas Home Market Time Predictor")
model = joblib.load("models/model.joblib")


class Home(BaseModel):
    """What the user sends. The limits reject typos and homes outside Dallas."""
    price: float = Field(ge=50_000, examples=[450_000])
    bedrooms: int = Field(ge=0, le=15, examples=[3])
    bathrooms: float = Field(ge=1, le=15, examples=[2])
    square_footage: float = Field(ge=400, examples=[1900])
    latitude: float = Field(ge=32.6, le=33.05, examples=[32.82])
    longitude: float = Field(ge=-97.05, le=-96.45, examples=[-96.75])
    lot_size: float = Field(ge=500, examples=[7500])
    year_built: int = Field(ge=1870, examples=[1965])
    new_construction: bool = False
    listed_date: date = Field(default_factory=date.today)


# Shown on the docs page as a sample answer.
EXAMPLE = {"within_30_days": "30.5%", "31_to_60_days": "24.9%", "longer_than_60_days": "44.6%"}


@app.post("/predict", responses={200: {"content": {"application/json": {"example": EXAMPLE}}}})
def predict(home: Home):
    # Build a one-row table with the same columns the model was trained on.
    row = pd.DataFrame([home.model_dump()])
    row["listed_date"] = pd.to_datetime(row["listed_date"])
    row["listing_type"] = "New Construction" if home.new_construction else "Standard"

    probabilities = model.predict_proba(make_features(row))[0]
    chances = {label: f"{p:.1%}" for label, p in zip(model.classes_, probabilities)}
    return {
        "within_30_days": chances["within_30"],
        "31_to_60_days": chances["31_to_60"],
        "longer_than_60_days": chances["later"],
    }
