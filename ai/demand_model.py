"""Demand forecasting.

REAL ML part : LinearRegression trained on the demand/sales numbers the farmer enters.
ASSUMPTION   : SEASON_FACTOR is a small hand-written table (NOT learned from data).
               It nudges the forecast up/down for the chosen season.
Location     : stored for the farmer's records only; it does not affect the maths.
"""
import numpy as np
from sklearn.linear_model import LinearRegression

MIN_PERIODS, MAX_PERIODS = 3, 36
FORECAST_PERIODS = 4
WASTAGE_BUFFER = 1.10

# crop -> season -> multiplier.  Demonstration assumptions only.
SEASON_FACTOR = {
    "Tomato": {"kharif": 0.95, "rabi": 1.10, "summer": 0.92},
    "Onion": {"kharif": 1.00, "rabi": 1.05, "summer": 1.08},
    "Potato": {"kharif": 0.95, "rabi": 1.08, "summer": 0.95},
    "Brinjal": {"kharif": 1.00, "rabi": 1.05, "summer": 0.95},
    "Soybean": {"kharif": 1.05, "rabi": 1.00, "summer": 0.95},
    "Wheat": {"kharif": 0.95, "rabi": 1.10, "summer": 0.95},
}


def predict(crop, season, history):
    h = np.array([float(v) for v in history], dtype=float)
    n = len(h)
    if n < MIN_PERIODS or n > MAX_PERIODS or np.any(h < 0):
        raise ValueError("invalid history")

    X = np.arange(n).reshape(-1, 1)
    model = LinearRegression().fit(X, h)
    future_x = np.arange(n, n + FORECAST_PERIODS).reshape(-1, 1)
    factor = SEASON_FACTOR.get(crop, {}).get(season, 1.0)
    future = np.maximum(model.predict(future_x) * factor, 0.0)

    mean_hist = float(h.mean()) or 1.0
    ratio = float(future.mean()) / mean_hist
    level = "high" if ratio >= 1.15 else "low" if ratio <= 0.85 else "medium"

    return {
        "history": [round(float(v), 2) for v in h],
        "forecast": [round(float(v), 2) for v in future],
        "predicted_total": round(float(future.sum()), 2),
        "level": level,
        "ratio": round(ratio, 3),
        "season_factor": factor,
        "suggested_production": round(float(future.sum()) * WASTAGE_BUFFER, 2),
        "slope_per_period": round(float(model.coef_[0]), 3),
    }
