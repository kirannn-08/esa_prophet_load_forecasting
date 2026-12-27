"""
visualization.py — Stage 9: figures for Chapters 5 and 6
========================================================
Split overview, forecast vs actual with prediction intervals, Prophet
components, changepoints and their sensitivity to changepoint_prior_scale,
residual diagnostics, error profiles, horizon and cross-validation curves,
hyperparameter comparisons, holiday effects and the operational forecast.
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from prophet.plot import add_changepoints_to_plot
from scipy import stats as sstats

import config
from src.model import no_uncertainty
from src.utils import demand_label, save_fig, selection_label

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PI = f"{int(round(config.INTERVAL_WIDTH * 100))}%"


def _lw(freq) -> float:
    return 0.5 if freq.is_subdaily else 1.0


# -----------------------------------------------------------------------------
# Chapter 5
# -----------------------------------------------------------------------------
def plot_split(df: pd.DataFrame, split, freq, target: str) -> None:
    s = df.set_index("ds")["y_filled"]
    fig, ax = plt.subplots(figsize=(12, 4))
    for part, color, name in ((split.train, "tab:blue", "Train"), (split.val, "tab:orange", "Validation"),
                              (split.test, "tab:green", "Test")):
        seg = s.loc[part["ds"].min(): part["ds"].max()]
        ax.plot(seg.index, seg.values, color=color, lw=_lw(freq), rasterized=True,
                label=f"{name}: {part['ds'].min():%Y-%m-%d} → {part['ds'].max():%Y-%m-%d}")
    for b in (split.val["ds"].min(), split.test["ds"].min()):
        ax.axvline(b, color="k", ls="--", lw=1)
    ax.set(title=f"Chronological data split — {target}", xlabel="Date", ylabel=demand_label())
    ax.legend(loc="upper left")
    save_fig(fig, 5, "train_val_test_split",
             "Chronological split into training, validation (model selection) and test (final evaluation) periods.")


# -----------------------------------------------------------------------------
# Forecasts
# -----------------------------------------------------------------------------
def plot_test_forecast(train_val: pd.DataFrame, test: pd.DataFrame, fc: pd.DataFrame, freq,
                       target: str, zoom: pd.Timedelta | None = None) -> None:
    """Actual vs predicted on the test period with the prediction interval."""
    origin = test["ds"].min()
    if zoom is not None:
        end = origin + zoom
        hist = train_val[train_val["ds"] >= origin - zoom / 4]
        test = test[test["ds"] < end]
        fc = fc[fc["ds"] < end]
    else:
        hist = train_val[train_val["ds"] >= origin - (test["ds"].max() - origin) * 0.3]
    fig, ax = plt.subplots(figsize=(12, 4.6))
    ax.plot(hist["ds"], hist["y"], color="gray", lw=_lw(freq), label="Actual (train/validation)")
    ax.plot(test["ds"], test["y"], color="black", lw=_lw(freq), label="Actual (test)")
    ax.plot(fc["ds"], fc["yhat"], color="tab:blue", lw=_lw(freq) * 1.4, label="Prophet forecast")
    if "yhat_lower" in fc:
        ax.fill_between(fc["ds"], fc["yhat_lower"], fc["yhat_upper"], color="tab:blue", alpha=0.2,
                        label=f"{PI} prediction interval")
    ax.axvline(origin, color="red", ls="--", lw=1, label="Forecast origin")
    what = f"first {zoom.days} days of the test period" if zoom is not None else "test period"
    ax.set(title=f"Actual vs forecast demand — {what}", xlabel="Date", ylabel=demand_label())
    ax.legend(loc="upper left", fontsize=8, ncol=2)
    save_fig(fig, 6, "test_forecast_zoom" if zoom is not None else "test_forecast",
             f"Actual and Prophet-forecast demand of {target} over the {what}, with the {PI} prediction interval.")


def plot_prophet_forecast(m, fc: pd.DataFrame, test: pd.DataFrame, target: str) -> None:
    """Prophet's standard plot (fit + forecast) with significant changepoints."""
    with no_uncertainty(m):
        fig = m.plot(fc, xlabel="Date", ylabel=demand_label(), figsize=(12, 5))
    ax = fig.gca()
    add_changepoints_to_plot(ax, m, fc)
    ax.plot(test["ds"], test["y"], ".", color="tab:green", ms=1.5, alpha=0.6, label="Test actual")
    ax.axvline(test["ds"].min(), color="k", ls="--", lw=1)
    ax.set_title(f"Prophet fit, forecast and detected changepoints — {target}")
    ax.legend(loc="upper left", fontsize=8)
    save_fig(fig, 6, "prophet_fit_changepoints",
             "Prophet fit on train+validation and test forecast; red dashed lines are significant "
             "changepoints, the red line is the trend g(t).")


def plot_components(m, fc: pd.DataFrame) -> None:
    """Decomposition into trend, seasonalities and holidays."""
    with no_uncertainty(m):
        fig = m.plot_components(fc, figsize=(11, 2.6 * (2 + len(m.seasonalities))))
    fig.suptitle("Prophet components: trend g(t), seasonality s(t), holidays h(t)", y=1.01, fontweight="bold")
    save_fig(fig, 6, "prophet_components", "Fitted Prophet components of the final model.")


def plot_changepoint_deltas(cp: pd.DataFrame) -> None:
    if cp.empty:
        return
    fig, ax = plt.subplots(figsize=(12, 4))
    colors = np.where(cp["significant"], "indianred", "lightgray")
    # linear trend: δ in demand units per year; logistic trend: only the scaled δ is meaningful
    linear = cp["rate_change_per_year"].notna().any()
    col, ylabel, unit = (("rate_change_per_year", f"Δ slope ({demand_label()} / year)", "in demand units per year")
                         if linear else ("delta_scaled", "δ (scaled growth-rate change)", "on Prophet's scaled axis"))
    ax.bar(cp["changepoint"], cp[col], width=12, color=colors, edgecolor="k", lw=0.3)
    ax.axhline(0, color="k", lw=0.8)
    ax.set(title="Trend rate changes at candidate changepoints (red = significant, |δ| ≥ 0.01)",
           xlabel="Changepoint date", ylabel=ylabel)
    save_fig(fig, 6, "changepoint_magnitudes",
             f"Magnitude of the fitted trend-rate change δ at each candidate changepoint, {unit}.")


def plot_cps_sensitivity(trends: dict, train_val: pd.DataFrame, freq, best_cps, val_start) -> None:
    """Trend flexibility for each changepoint_prior_scale value (validation experiment)."""
    if not trends:
        return
    s = train_val.set_index("ds")["y"]
    s = s.resample("D").mean() if freq.is_subdaily else s
    fig, ax = plt.subplots(figsize=(12, 4.8))
    ax.plot(s.index, s.values, color="lightgray", lw=0.8, label="Actual (daily mean)" if freq.is_subdaily else "Actual")
    for (v, (trend, n_sig)), c in zip(sorted(trends.items()), sns.color_palette("viridis", len(trends))):
        ax.plot(trend["ds"], trend["trend"], color=c, lw=2.4 if v == best_cps else 1.4,
                label=f"cps = {v}  ({n_sig} significant changepoints)")
    ax.axvline(val_start, color="k", ls="--", lw=1, label="Start of validation")
    ax.set(title="Effect of changepoint_prior_scale on the fitted trend (fitted on train, extended over validation)",
           xlabel="Date", ylabel=demand_label())
    ax.legend(fontsize=8, loc="upper left")
    save_fig(fig, 6, "changepoint_prior_sensitivity",
             "Trend g(t) for different changepoint_prior_scale values: larger values give a more flexible trend.")


# -----------------------------------------------------------------------------
# Residuals
# -----------------------------------------------------------------------------
def plot_residual_distribution(merged: pd.DataFrame) -> None:
    r = merged["residual"]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    sns.histplot(r, bins=60, stat="density", color="steelblue", ax=ax, label="Residuals")
    x = np.linspace(r.min(), r.max(), 300)
    ax.plot(x, sstats.norm.pdf(x, r.mean(), r.std()), color="red", lw=1.5, label="Normal fit")
    ax.axvline(0, color="k", lw=0.8)
    ax.text(0.98, 0.95, f"mean = {r.mean():,.2f}\nstd = {r.std():,.2f}\nskew = {r.skew():.2f}",
            transform=ax.transAxes, ha="right", va="top", bbox={"boxstyle": "round", "facecolor": "white"})
    ax.set(title="Distribution of test residuals (actual − forecast)", xlabel=f"Residual ({demand_label()})")
    ax.legend(loc="upper left")
    save_fig(fig, 6, "residual_distribution", "Histogram of test-set residuals with a fitted normal density.")


def plot_residuals_over_time(merged: pd.DataFrame, freq) -> None:
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(merged["ds"], merged["residual"], lw=_lw(freq), color="steelblue", rasterized=True)
    if freq.step <= pd.Timedelta(days=1):
        roll = merged.set_index("ds")["residual"].rolling("7D").mean()
        ax.plot(roll.index, roll.values, color="darkred", lw=1.5, label="7-day rolling mean")
        ax.legend()
    ax.axhline(0, color="k", lw=0.8)
    ax.set(title="Test residuals over time", xlabel="Date", ylabel=f"Residual ({demand_label()})")
    save_fig(fig, 6, "residuals_over_time", "Test-set residuals over time; a drifting rolling mean indicates bias.")


def plot_residual_diagnostics(merged: pd.DataFrame, freq) -> None:
    """(a) residual autocorrelation, (b) actual vs predicted scatter."""
    r = merged.set_index("ds")["residual"]
    r = r.reindex(pd.date_range(r.index.min(), r.index.max(), freq=freq.freq))   # regular grid for lags
    nlags = int(min(len(r) // 4, 2 * freq.periods_per_day if freq.is_subdaily else 30))
    acf = [r.autocorr(k) for k in range(1, max(nlags, 1) + 1)]
    band = 1.96 / np.sqrt(r.notna().sum())
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
    axes[0].bar(range(1, len(acf) + 1), acf, color="steelblue")
    axes[0].axhspan(-band, band, color="red", alpha=0.15, label="95% white-noise band")
    axes[0].set(title="(a) Residual autocorrelation", xlabel="Lag (time steps)", ylabel="ACF")
    axes[0].legend()
    axes[1].scatter(merged["y"], merged["yhat"], s=4, alpha=0.35, color="steelblue")
    lims = [min(merged["y"].min(), merged["yhat"].min()), max(merged["y"].max(), merged["yhat"].max())]
    axes[1].plot(lims, lims, color="red", lw=1, label="Perfect forecast")
    axes[1].set(title="(b) Actual vs predicted", xlabel=f"Actual {demand_label()}", ylabel="Predicted")
    axes[1].legend()
    save_fig(fig, 6, "residual_diagnostics",
             "Residual diagnostics: (a) autocorrelation of test residuals, (b) actual versus predicted demand.")


def plot_error_profile(merged: pd.DataFrame, freq) -> None:
    """Where in the day / week / year the forecast errors are largest."""
    m = merged.assign(abs_err=merged["residual"].abs())
    if freq.is_subdaily:
        panels = [("hour", m["ds"].dt.hour, [f"{h}" for h in range(24)], "Hour of day"),
                  ("weekday", m["ds"].dt.dayofweek, WEEKDAYS, "Day of week")]
    elif freq.step <= pd.Timedelta(days=1):
        panels = [("weekday", m["ds"].dt.dayofweek, WEEKDAYS, "Day of week"),
                  ("month", m["ds"].dt.month - 1, MONTHS, "Month")]
    else:
        panels = [("month", m["ds"].dt.month - 1, MONTHS, "Month")]
    fig, axes = plt.subplots(1, len(panels), figsize=(6.5 * len(panels), 4), squeeze=False)
    for ax, (_, key, labels, xlabel) in zip(axes[0], panels):
        g = m.groupby(key)["abs_err"].mean()
        ax.bar([labels[i] for i in g.index], g.values, color="steelblue")
        ax.set(xlabel=xlabel, ylabel=f"MAE ({demand_label()})")
        ax.tick_params(axis="x", rotation=45 if len(g) > 12 else 0)
    fig.suptitle("Test MAE by calendar position", fontweight="bold")
    save_fig(fig, 6, "error_profile", "Mean absolute test error by calendar position.")


# -----------------------------------------------------------------------------
# Horizons and cross-validation
# -----------------------------------------------------------------------------
def plot_horizon_metrics(table: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    for ax, col in zip(axes, ["RMSE", "MAPE_%", "coverage_%"]):
        if col not in table:
            ax.set_visible(False)
            continue
        ax.plot(table["horizon"], table[col], marker="o", color="steelblue")
        if col == "coverage_%":
            ax.axhline(100 * config.INTERVAL_WIDTH, color="red", ls="--", label=f"nominal {PI}")
            ax.legend()
        ax.set(title=col.replace("_%", " (%)"), xlabel="Forecast horizon from origin")
        ax.tick_params(axis="x", rotation=30)
    fig.suptitle("Test performance versus forecasting horizon", fontweight="bold")
    save_fig(fig, 6, "horizon_performance",
             "Test-set error and interval coverage for increasing forecast horizons from the forecast origin.")


def plot_cv_metrics(perf: pd.DataFrame, freq) -> None:
    unit, div = ("hours", pd.Timedelta(hours=1)) if freq.is_subdaily else ("days", pd.Timedelta(days=1))
    h = perf["horizon"] / div
    cols = [c for c in ("rmse", "mape", "coverage") if c in perf]
    fig, axes = plt.subplots(1, len(cols), figsize=(5 * len(cols), 4), squeeze=False)
    for ax, col in zip(axes[0], cols):
        y = perf[col] * (100 if col in ("mape", "coverage") else 1)
        ax.plot(h, y, color="steelblue")
        if col == "coverage":
            ax.axhline(100 * config.INTERVAL_WIDTH, color="red", ls="--", label=f"nominal {PI}")
            ax.legend()
        ax.set(title={"rmse": "RMSE", "mape": "MAPE (%)", "coverage": "Interval coverage (%)"}[col],
               xlabel=f"Horizon ({unit})")
    fig.suptitle("Rolling-origin cross-validation (train+validation data)", fontweight="bold")
    save_fig(fig, 6, "cross_validation_horizon",
             "Rolling-origin cross-validation metrics as a function of forecast horizon (10 % rolling window).")


# -----------------------------------------------------------------------------
# Hyperparameters and holidays
# -----------------------------------------------------------------------------
def plot_tuning_results(table: pd.DataFrame, strategy: str, metric: str) -> None:
    if strategy == "oat":
        params = [p for p in config.PARAM_GRID if p in set(table["experiment"])]
        fig, axes = plt.subplots(1, len(params), figsize=(4.2 * len(params), 4), squeeze=False)
        for ax, p in zip(axes[0], params):
            sub = table[table["experiment"] == p]
            ax.plot(sub[p].astype(str), sub[metric], marker="o", color="steelblue")
            base = config.BASE_PARAMS[p]
            at_base = sub.loc[sub[p] == base, metric]
            if len(at_base):                      # the default may not be part of a reduced grid
                ax.scatter([str(base)], at_base.iloc[:1], s=90, facecolors="none",
                           edgecolors="red", zorder=3, label="Prophet default")
                ax.legend(fontsize=8)
            ax.set(title=p, xlabel="value", ylabel=f"{selection_label()} {metric}")
        fig.suptitle(f"One-at-a-time hyperparameter sensitivity ({selection_label()})", fontweight="bold")
        caption = (f"{selection_label().capitalize()} error when each hyperparameter is varied with the others "
                   "at Prophet's defaults.")
    else:
        top = table.nsmallest(min(15, len(table)), metric)
        labels = [f"cps={r.changepoint_prior_scale}, sps={r.seasonality_prior_scale}, "
                  f"hps={getattr(r, 'holidays_prior_scale', '-')}, {r.seasonality_mode[:4]}"
                  for r in top.itertuples()]
        fig, ax = plt.subplots(figsize=(10, 0.4 * len(top) + 1.5))
        ax.barh(labels[::-1], top[metric].values[::-1], color="steelblue")
        ax.set(title=f"Best configurations by {selection_label()} {metric}", xlabel=metric)
        caption = f"Best hyperparameter configurations ranked by {selection_label()} error."
    save_fig(fig, 6, "hyperparameter_comparison", caption)


def plot_holiday_ablation(ablation: pd.DataFrame) -> None:
    cols = [c for c in ("MAE", "RMSE", "MAPE_%") if c in ablation]
    fig, axes = plt.subplots(1, len(cols), figsize=(4 * len(cols), 3.8))
    for ax, col in zip(np.atleast_1d(axes), cols):
        ax.bar(ablation["model"], ablation[col], color=["seagreen", "gray"])
        ax.set(title=col.replace("_%", " (%)"))
        ax.tick_params(axis="x", rotation=15)
    fig.suptitle(f"Holiday ablation: {selection_label()} error with and without h(t)", fontweight="bold")
    save_fig(fig, 6, "holiday_ablation",
             f"{selection_label().capitalize()} error of the selected model with and without holiday effects.")


def plot_holiday_effects(effects: pd.DataFrame) -> None:
    if effects is None or effects.empty:
        return
    top = effects.head(20).sort_values("mean_effect_%_of_trend")
    fig, ax = plt.subplots(figsize=(9, 0.35 * len(top) + 1.5))
    ax.barh(top["holiday"], top["mean_effect_%_of_trend"],
            color=["indianred" if v < 0 else "seagreen" for v in top["mean_effect_%_of_trend"]])
    ax.axvline(0, color="k", lw=0.8)
    ax.set(title="Estimated holiday / event effects h(t)", xlabel="Mean effect (% of trend level)")
    save_fig(fig, 6, "holiday_effects", "Fitted holiday and event effects of the final model, as % of the trend level.")


def plot_future_forecast(history: pd.DataFrame, fc: pd.DataFrame, freq, target: str) -> None:
    h = fc["ds"].max() - fc["ds"].min()
    hist = history[history["ds"] >= history["ds"].max() - 3 * h]
    fig, ax = plt.subplots(figsize=(12, 4.5))
    ax.plot(hist["ds"], hist["y"], color="black", lw=_lw(freq), label="Observed")
    ax.plot(fc["ds"], fc["yhat"], color="tab:blue", lw=_lw(freq) * 1.4, label="Forecast")
    ax.fill_between(fc["ds"], fc["yhat_lower"], fc["yhat_upper"], color="tab:blue", alpha=0.2,
                    label=f"{PI} prediction interval")
    ax.set(title=f"Operational forecast beyond the data (model refitted on all data) — {target}",
           xlabel="Date", ylabel=demand_label())
    ax.legend(loc="upper left")
    save_fig(fig, 6, "future_forecast",
             "Out-of-sample forecast after refitting the selected model on the complete dataset.")
