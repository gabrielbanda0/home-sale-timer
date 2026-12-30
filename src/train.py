"""Train the final model and save it for the API."""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, log_loss

from features import make_features

OUTPUT = Path("models/model.joblib")

listings = pd.read_csv("data/process/listings.csv", parse_dates=["listed_date"])

# Same split as the notebook: learn from older listings, test on newer ones.
test = listings[listings["listed_date"] >= "2026-06-14"]
train = listings[listings["listed_date"] < "2026-04-10"]
train = train[~train["home_id"].isin(test["home_id"])]

model = HistGradientBoostingClassifier(max_iter=100, learning_rate=0.05, max_leaf_nodes=8, random_state=0)
model.fit(make_features(train), train["label"])

X = make_features(test)
print("Accuracy:", round(accuracy_score(test["label"], model.predict(X)), 3))
print("Log loss:", round(log_loss(test["label"], model.predict_proba(X), labels=model.classes_), 3))

OUTPUT.parent.mkdir(exist_ok=True)
joblib.dump(model, OUTPUT)
print("Saved the model to", OUTPUT)
