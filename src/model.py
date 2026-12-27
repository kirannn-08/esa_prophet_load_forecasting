"""
model.py — Stage 6: Prophet model development and interpretation
================================================================
Prophet (Taylor & Letham, 2018) is a decomposable additive regression model

    y(t) = g(t) + s(t) + h(t) + ε(t)

g(t)  trend — piecewise linear (or logistic) with S candidate changepoints:
          g(t) = (k + a(t)ᵀδ) t + (m + a(t)ᵀγ)
      δ_j ~ Laplace(0, τ),  τ = changepoint_prior_scale  (small τ -> stiff trend)
s(t)  seasonality — Fourier series for each period P (1, 7 or 365.25 days):
          s(t) = Σ_{n=1..N} [a_n cos(2πnt/P) + b_n sin(2πnt/P)]
      β ~ Normal(0, σ²),  σ = seasonality_prior_scale
h(t)  holidays — one indicator per holiday and window day,
      κ ~ Normal(0, ν²),  ν = holidays_prior_scale
ε(t)  i.i.d. Gaussian noise.

With seasonality_mode="multiplicative":  y(t) = g(t)·(1 + s(t) + h(t)) + ε(t).
Parameters are MAP estimates obtained with Stan's L-BFGS optimiser.
Prediction intervals are simulated: future trend changes are drawn from the
fitted changepoint rate/magnitude, and observation noise is added.

This module builds/fits models and extracts interpretable quantities
(changepoints, seasonal amplitudes, holiday effects, trend change).
"""
from __future__ import annotations

import logging
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd
from prophet import Prophet
from prophet.serialize import model_to_json

import config
from src import holidays_india
from src.preprocessing import FrequencyInfo
from src.utils import get_logger

log = get_logger()

# cmdstanpy attaches its own INFO-level handler when Prophet imports it,
# which prints two lines per fit. Silence it AFTER the import.
_stan_log = logging.getLogger("cmdstanpy")
_stan_log.setLevel(logging.WARNING)
for _h in _stan_log.handlers:
    _h.setLevel(logging.WARNING)


# =============================================================================
# Building, fitting, predicting
# =============================================================================
def build_model(params: dict, freq: FrequencyInfo, holidays_df: pd.DataFrame | None = None,
                uncertainty_samples: int | None = None) -> Prophet:
    """Create an (unfitted) Prophet model.

    Built-in automatic seasonalities are switched off and added explicitly,
    so that ONLY seasonalities the data frequency/length can identify are used
    (daily needs sub-daily data, weekly needs daily data, yearly >= 2 years).
    """
    m = Prophet(
        growth=params.get("growth", "linear"),
        changepoint_prior_scale=float(params["changepoint_prior_scale"]),
        seasonality_prior_scale=float(params["seasonality_prior_scale"]),
        holidays_prior_scale=float(params.get("holidays_prior_scale", 10.0)),
        seasonality_mode=params.get("seasonality_mode", "additive"),
        n_changepoints=config.N_CHANGEPOINTS,
        changepoint_range=config.CHANGEPOINT_RANGE,
        interval_width=config.INTERVAL_WIDTH,
        uncertainty_samples=config.UNCERTAINTY_SAMPLES if uncertainty_samples is None else uncertainty_samples,
        holidays=None if holidays_df is None or holidays_df.empty else holidays_india.prophet_frame(holidays_df),
        yearly_seasonality=False, weekly_seasonality=False, daily_seasonality=False,
    )
    if freq.allow_daily:
        m.add_seasonality(name="daily", period=1, fourier_order=config.FOURIER_ORDER["daily"])
    if freq.allow_weekly:
        m.add_seasonality(name="weekly", period=7, fourier_order=config.FOURIER_ORDER["weekly"])
    if freq.allow_yearly:
        m.add_seasonality(name="yearly", period=365.25, fourier_order=config.FOURIER_ORDER["yearly"])
    return m


def fit_model(m: Prophet, df: pd.DataFrame) -> Prophet:
    """Fit on OBSERVED values only (Prophet treats missing rows as simply absent).

    Logistic growth needs a carrying capacity 'cap'; it is set from the
    training data only (LOGISTIC_CAP_FACTOR x training maximum).
    """
    train = df.loc[df["y"].notna(), ["ds", "y"]].copy()
    if m.growth == "logistic":
        m.esa_cap = config.LOGISTIC_CAP_FACTOR * train["y"].max()
        train["cap"] = m.esa_cap
    m.fit(train)
    return m


@contextmanager
def no_uncertainty(m: Prophet):
    """Temporarily disable interval simulation (much faster, for point forecasts/plots)."""
    saved = m.uncertainty_samples
    m.uncertainty_samples = 0
    try:
        yield m
    finally:
        m.uncertainty_samples = saved


def predict(m: Prophet, ds, with_uncertainty: bool = True) -> pd.DataFrame:
    """Forecast for the given timestamps (adds 'cap' for logistic models)."""
    future = pd.DataFrame({"ds": pd.to_datetime(pd.Series(ds)).drop_duplicates().sort_values().values})
    if m.growth == "logistic":
        future["cap"] = m.esa_cap
    if with_uncertainty:
        return m.predict(future)
    with no_uncertainty(m):
        return m.predict(future)


def save_model(m: Prophet, path: Path) -> None:
    """Serialise the fitted model to JSON (reload with prophet.serialize.model_from_json)."""
    Path(path).write_text(model_to_json(m), encoding="utf-8")
    log.info("Model saved to %s", path)


# =============================================================================
# Interpretation
# =============================================================================
def changepoint_table(m: Prophet) -> pd.DataFrame:
    """Changepoint dates, fitted rate changes δ and the trend slope after each one.

    Prophet works on scaled data (y / y_scale, time in [0, 1]); the slopes are
    converted back to demand units per year. |δ| >= 0.01 is the same
    'significant' threshold that prophet.plot.add_changepoints_to_plot uses.
    For logistic growth k and δ change the growth RATE of a logistic curve,
    not a linear slope, so the per-year columns are left empty (NaN).
    """
    if m.changepoints is None or len(m.changepoints) == 0:
        return pd.DataFrame(columns=["changepoint", "delta_scaled", "rate_change_per_year",
                                     "slope_after_per_year", "significant"])
    delta = np.nanmean(np.atleast_2d(m.params["delta"]), axis=0)
    k = float(np.nanmean(m.params["k"]))
    to_units_per_year = m.y_scale / (m.t_scale / pd.Timedelta(days=1)) * 365.25
    table = pd.DataFrame({
        "changepoint": pd.to_datetime(m.changepoints).values,
        "delta_scaled": delta,
        "rate_change_per_year": delta * to_units_per_year,
        "slope_after_per_year": (k + np.cumsum(delta)) * to_units_per_year,
    })
    if m.growth != "linear":
        table[["rate_change_per_year", "slope_after_per_year"]] = np.nan
    table["significant"] = table["delta_scaled"].abs() >= 0.01
    return table


def seasonality_amplitudes(m: Prophet, fc: pd.DataFrame) -> pd.DataFrame:
    """Peak-to-trough amplitude of each fitted seasonal component.

    Additive components are in demand units; multiplicative ones are relative
    to the trend. Both are reported in absolute units and as % of the mean
    trend level so components can be compared ("which seasonality dominates").
    """
    trend_mean = fc["trend"].mean()
    rows = []
    for name, spec in m.seasonalities.items():
        if name not in fc:
            continue
        comp = fc[name]
        span = comp.max() - comp.min()
        if spec["mode"] == "multiplicative":
            pct, absolute = 100 * span, span * trend_mean
        else:
            pct, absolute = 100 * span / trend_mean, span
        rows.append({"component": name, "period_days": spec["period"], "fourier_order": spec["fourier_order"],
                     "mode": spec["mode"], "peak_to_trough": absolute, "peak_to_trough_%_of_trend": pct})
    return pd.DataFrame(rows).sort_values("peak_to_trough_%_of_trend", ascending=False).reset_index(drop=True)


def holiday_effects(m: Prophet, fc: pd.DataFrame, holidays_df: pd.DataFrame | None) -> pd.DataFrame:
    """Average fitted effect of each holiday on the days it is active."""
    if holidays_df is None or m.holidays is None:
        return pd.DataFrame()
    mode = getattr(m, "holidays_mode", None) or m.seasonality_mode
    scope = holidays_df.groupby("holiday")["scope"].first()
    rows = []
    for name in sorted(holidays_df["holiday"].unique()):
        if name not in fc:
            continue
        active = fc[name].abs() > 1e-12
        if not active.any():
            continue
        val, trend = fc.loc[active, name], fc.loc[active, "trend"]
        if mode == "multiplicative":
            pct, absolute = 100 * val.mean(), (val * trend).mean()
        else:
            absolute, pct = val.mean(), 100 * (val / trend).mean()
        rows.append({"holiday": name, "scope": scope.get(name, ""), "days_in_history":
                     int(fc.loc[active, "ds"].dt.normalize().nunique()),
                     "mean_effect": absolute, "mean_effect_%_of_trend": pct})
    if not rows:
        return pd.DataFrame()
    out = pd.DataFrame(rows)
    return out.reindex(out["mean_effect_%_of_trend"].abs().sort_values(ascending=False).index).reset_index(drop=True)


def trend_summary(fc: pd.DataFrame) -> dict:
    """Change of the fitted trend g(t) over the fitted history."""
    t = fc[["ds", "trend"]].dropna()
    start, end = t["trend"].iloc[0], t["trend"].iloc[-1]
    years = (t["ds"].iloc[-1] - t["ds"].iloc[0]) / pd.Timedelta(days=365.25)
    return {"start_date": str(t["ds"].iloc[0]), "end_date": str(t["ds"].iloc[-1]),
            "trend_start": float(start), "trend_end": float(end),
            "change_%": float(100 * (end / start - 1)), "years": float(years),
            "mean_change_per_year": float((end - start) / years) if years > 0 else float("nan")}
