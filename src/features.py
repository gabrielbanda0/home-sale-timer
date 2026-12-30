"""Turn listings into the numbers the model learns from.

The notebook, train.py and the API all use this one function, so training and
predicting always treat a home the same way.
"""
import numpy as np


def make_features(data):
    # Details about the home
    features = data[["price", "bedrooms", "bathrooms", "square_footage", "lot_size", "latitude", "longitude"]].copy()
    features["price_per_sqft"] = data["price"] / data["square_footage"]
    features["age"] = data["listed_date"].dt.year - data["year_built"]
    features["new_construction"] = (data["listing_type"] == "New Construction").astype(int)

    # Months are placed around a circle, so December and January are neighbors.
    angle = 2 * np.pi * data["listed_date"].dt.month / 12
    features["month_sin"] = np.sin(angle)
    features["month_cos"] = np.cos(angle)
    return features
