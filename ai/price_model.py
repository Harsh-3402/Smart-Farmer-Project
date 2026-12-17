"""Market price forecasting - REAL trained ML model (scikit-learn Ridge regression).

The model is trained on the fly from the price history stored in MySQL for the
chosen crop + market.  Features: previous 7 daily prices + a time index.
Forecast is produced recursively for `horizon` days.

NOTE: if the history rows are sample rows (is_sample=1) the *model* is real but
the *data* is synthetic - the app labels this clearly in the UI.
"""
import math
from datetime import timedelta

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

LAGS = 7
MIN_POINTS = 30
TREND_THRESHOLD_PCT = 3.0


def _xy(y):
    X, t = [], []
    for i in range(LAGS, len(y)):
        X.append(list(y[i - LAGS:i]) + [i])
        t.append(y[i])
    return np.array(X, dtype=float), np.array(t, dtype=float)


def _model():
    return make_pipeline(StandardScaler(), Ridge(alpha=1.0))


def forecast(dates, prices, horizon=7, current_price=None, today=None):
    dates = list(dates)
    y = [float(p) for p in prices]
    if len(y) < MIN_POINTS:
        raise ValueError("not enough data")

    if current_price is not None:
        if today and dates[-1] < today:
            dates.append(today)
            y.append(float(current_price))
        else:
            y[-1] = float(current_price)

    X, t = _xy(y)
    model = _model().fit(X, t)

    # honest error estimate: train without the last k points, test on them
    k = max(5, min(14, len(t) // 4))
    holdout = _model().fit(X[:-k], t[:-k])
    mae = float(np.mean(np.abs(holdout.predict(X[-k:]) - t[-k:])))
    sigma = max(float(np.std(t - model.predict(X))), 0.01)

    hist = list(y)
    idx = len(y)
    preds = []
    for _ in range(horizon):
        x = np.array([hist[-LAGS:] + [idx]], dtype=float)
        p = max(float(model.predict(x)[0]), 0.5)
        preds.append(p)
        hist.append(p)
        idx += 1

    spread = [1.96 * sigma * math.sqrt(i + 1) * 0.6 for i in range(horizon)]
    lower = [max(p - s, 0.0) for p, s in zip(preds, spread)]
    upper = [p + s for p, s in zip(preds, spread)]

    ref = y[-1]
    change_pct = (preds[-1] - ref) / ref * 100 if ref else 0.0
    if change_pct >= TREND_THRESHOLD_PCT:
        trend, rec = "up", "rec_monitor"
    elif change_pct <= -TREND_THRESHOLD_PCT:
        trend, rec = "down", "rec_sell"
    else:
        trend, rec = "stable", "rec_stable"

    last = dates[-1]
    return {
        "hist_dates": [d.isoformat() for d in dates],
        "hist_prices": [round(v, 2) for v in y],
        "pred_dates": [(last + timedelta(days=i + 1)).isoformat() for i in range(horizon)],
        "pred_prices": [round(v, 2) for v in preds],
        "lower": [round(v, 2) for v in lower],
        "upper": [round(v, 2) for v in upper],
        "change_pct": round(change_pct, 2),
        "trend": trend,
        "recommendation": rec,
        "mae": round(mae, 2),
        "reference_price": round(ref, 2),
    }
