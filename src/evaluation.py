"""
evaluation.py — Stage 8: performance evaluation
===============================================
Point-forecast metrics (e_t = y_t − ŷ_t, n observations):

    MAE   = (1/n) Σ |e_t|
    MSE   = (1/n) Σ e_t²
    RMSE  = √MSE                                   (same unit as demand)
    MAPE  = (100/n') Σ |e_t / y_t|   over |y_t| > ε  (ε = 1 % of mean |y|)
    sMAPE = (100/n) Σ 2|e_t| / (|y_t| + |ŷ_t|)      (bounded alternative to MAPE)
    R²    = 1 − Σ e_t² / Σ (y_t − ȳ)²

Near-zero actual values make MAPE explode, so they are excluded and the
number of excluded points is reported. R² is reported for completeness but
becomes uninformative (even negative) on short horizons with little variance.

Interval metrics:
    coverage = share of actuals inside [ŷ_lower, ŷ_upper]   (compare with the nominal 95 %)
    width    = mean(ŷ_upper − ŷ_lower)

Also implemented:
* horizon analysis on the test set (first 1 day, 7 days, … after the origin);
* rolling-origin cross-validation (Prophet's cross_validation) on
  train+validation only — the test set is never used for any choice.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

import config
from src.model import build_model, fit_model
from src.preprocessing import FrequencyInfo
from src.utils import get_logger

log = get_logger()


def compute_metrics(y_true, y_pred, lower=None, upper=None) -> dict:
    """All point and interval metrics on the positions where everything is finite."""
    yt = np.asarray(y_true, dtype=float)
    yp = np.asarray(y_pred, dtype=float)
    mask = np.isfinite(yt) & np.isfinite(yp)
    lo = hi = None
    if lower is not None and upper is not None:
        lo, hi = np.asarray(lower, dtype=float), np.asarray(upper, dtype=float)
        mask &= np.isfinite(lo) & np.isfinite(hi)
    yt, yp = yt[mask], yp[mask]
    if len(yt) == 0:
        return {"n": 0}
    err = yt - yp
    mse = mean_squared_error(yt, yp)
    eps = config.MAPE_EPS_FRACTION * np.mean(np.abs(yt))
    valid = np.abs(yt) > eps
    denom = np.abs(yt) + np.abs(yp)
    out = {
        "n": int(len(yt)),
        "MAE": float(mean_absolute_error(yt, yp)),
        "MSE": float(mse),
        "RMSE": float(np.sqrt(mse)),
        "MAPE_%": float(100 * np.mean(np.abs(err[valid]) / np.abs(yt[valid]))) if valid.any() else np.nan,
        "sMAPE_%": float(100 * np.mean(np.where(denom > 0, 2 * np.abs(err) / np.where(denom > 0, denom, 1), 0))),
        "R2": float(r2_score(yt, yp)) if len(yt) > 1 else np.nan,
        "mape_points_excluded": int((~valid).sum()),
    }
    if lo is not None:
        lo, hi = lo[mask], hi[mask]
        out["coverage_%"] = float(100 * np.mean((yt >= lo) & (yt <= hi)))
        out["interval_width"] = float(np.mean(hi - lo))
    return out


def merge_actuals(actual: pd.DataFrame, fc: pd.DataFrame) -> pd.DataFrame:
    """Join observed values with the forecast on ds; add residual = y − ŷ."""
    cols = ["ds", "yhat"] + [c for c in ("yhat_lower", "yhat_upper") if c in fc]
    merged = actual[["ds", "y"]].merge(fc[cols], on="ds", how="inner").dropna(subset=["y"])
    merged["residual"] = merged["y"] - merged["yhat"]
    return merged.reset_index(drop=True)


# -----------------------------------------------------------------------------
# horizons
# -----------------------------------------------------------------------------
def default_horizons(freq: FrequencyInfo) -> list[str]:
    if freq.is_subdaily:
        return ["1D", "7D", "14D", "30D", "90D", "180D", "365D"]
    if freq.label in ("daily", "weekly"):
        return ["7D", "14D", "30D", "90D", "180D", "365D"]
    return ["90D", "180D", "365D", "730D"]


def default_cv_horizon(freq: FrequencyInfo) -> pd.Timedelta:
    if freq.is_subdaily:
        return pd.Timedelta(days=14)
    if freq.label in ("daily", "weekly"):
        return pd.Timedelta(days=90)
    return pd.Timedelta(days=365)


def future_horizon(freq: FrequencyInfo) -> pd.Timedelta:
    """Length of the operational forecast produced after the data end."""
    if config.FUTURE_HORIZON:
        return pd.Timedelta(config.FUTURE_HORIZON)
    if freq.is_subdaily:
        return pd.Timedelta(days=14)
    if freq.label in ("daily", "weekly"):
        return pd.Timedelta(days=90)
    return pd.Timedelta(days=365)


def horizon_metrics(merged: pd.DataFrame, freq: FrequencyInfo, origin: pd.Timestamp) -> pd.DataFrame:
    """Metrics for the first H of the test period, for several horizons H.

    The model is fitted up to the end of validation, so 'H' is the lead time
    from the forecast origin (first test timestamp).
    """
    span = merged["ds"].max() - origin + freq.step
    rows = []
    for label in (config.HORIZONS or default_horizons(freq)):
        h = pd.Timedelta(label)
        if h > span:
            continue
        sub = merged[merged["ds"] < origin + h]
        if len(sub) >= 2:
            rows.append({"horizon": label, "horizon_days": h / pd.Timedelta(days=1),
                         **compute_metrics(sub["y"], sub["yhat"], sub.get("yhat_lower"), sub.get("yhat_upper"))})
    rows.append({"horizon": "full test", "horizon_days": span / pd.Timedelta(days=1),
                 **compute_metrics(merged["y"], merged["yhat"], merged.get("yhat_lower"), merged.get("yhat_upper"))})
    return pd.DataFrame(rows)


# -----------------------------------------------------------------------------
# rolling-origin cross-validation
# -----------------------------------------------------------------------------
def rolling_origin_cv(params: dict, data: pd.DataFrame, freq: FrequencyInfo,
                      holidays_df: pd.DataFrame | None) -> dict | None:
    """Expanding-window CV with evenly spaced forecast origins (cutoffs).

    For every cutoff c_i the model is refitted on data ≤ c_i and forecasts
    (c_i, c_i + H]. Only train+validation data are passed in.
    """
    from prophet.diagnostics import cross_validation, performance_metrics

    obs = data.dropna(subset=["y"])
    horizon = pd.Timedelta(config.CV_HORIZON) if config.CV_HORIZON else default_cv_horizon(freq)
    start, end = obs["ds"].min(), obs["ds"].max()
    first = start + (end - start) * config.CV_INITIAL_FRACTION
    last = end - horizon - freq.step
    if first >= last:
        log.warning("Not enough history for rolling-origin CV with horizon %s — skipped.", horizon)
        return None
    n = max(1, int(config.CV_N_CUTOFFS))
    cutoffs = list(pd.date_range(first, last, periods=n)) if n > 1 else [last]
    log.info("Rolling-origin CV: %d cutoffs from %s to %s, horizon %s", len(cutoffs), cutoffs[0], cutoffs[-1], horizon)

    m = build_model(params, freq, holidays_df, uncertainty_samples=config.CV_UNCERTAINTY_SAMPLES)
    fit_model(m, obs)
    np.random.seed(config.RANDOM_SEED)
    df_cv = cross_validation(m, horizon=horizon, cutoffs=cutoffs, disable_tqdm=True)
    perf = performance_metrics(df_cv, rolling_window=0.1)
    folds = pd.DataFrame([{"cutoff": c, **compute_metrics(g["y"], g["yhat"], g["yhat_lower"], g["yhat_upper"])}
                          for c, g in df_cv.groupby("cutoff")])
    return {"df_cv": df_cv, "performance": perf, "folds": folds, "horizon": horizon, "cutoffs": cutoffs}
