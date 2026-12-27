"""
tuning.py — hyperparameter experiments (train + validation only)
================================================================
Every candidate is scored without ever touching the test set, so the final
test error is an honest estimate. Two scoring schemes (config.TUNING_VALIDATION):

"holdout" : fit on TRAIN, score on the single VALIDATION window.
"cv"      : rolling-origin cross-validation on TRAIN + VALIDATION. For each
            origin c_i the model is refitted on data <= c_i and scored on
            (c_i, c_i + H]; errors are pooled over all origins. Days in
            one-off event windows (2020 lockdown) are not scored. A logistic
            capacity is derived from each fold's own history only.

Strategies (config.TUNING_STRATEGY)
-----------------------------------
"oat"  : one-at-a-time sensitivity analysis. Starting from Prophet's defaults
         (config.BASE_PARAMS), each hyperparameter is varied over its grid
         while the others stay fixed. This shows the effect of EACH parameter
         (one table/figure per parameter for the report) at low cost. The best
         value of every parameter is then combined and scored as well.
"grid" : full Cartesian grid (captures interactions; much more expensive).
"none" : baseline only.

Afterwards:
* growth comparison   — linear vs logistic trend, with the chosen parameters;
* holiday ablation    — same model with and without h(t), to test whether
                        holidays measurably improve accuracy;
* trend flexibility   — the trend of each changepoint_prior_scale candidate
                        is kept for the changepoint-sensitivity figure.
"""
from __future__ import annotations

import itertools
import time
from dataclasses import dataclass, field

import pandas as pd

import config
from src.evaluation import compute_metrics, merge_actuals
from src.model import build_model, changepoint_table, fit_model, predict
from src.preprocessing import FrequencyInfo
from src.splitting import Split
from src.utils import get_logger, selection_label

log = get_logger()


@dataclass
class TuningResult:
    table: pd.DataFrame                 # one row per evaluated configuration
    best_params: dict
    strategy: str
    metric: str
    growth_table: pd.DataFrame | None = None
    ablation_table: pd.DataFrame | None = None
    cps_trends: dict = field(default_factory=dict)   # cps value -> (trend DataFrame, n significant)
    scheme: str = ""                                  # how candidates were scored (holdout / rolling-origin CV)


def _py(v):
    """NumPy scalar -> plain Python value (for clean dicts / JSON)."""
    return v.item() if hasattr(v, "item") else v


def tuning_cutoffs(data: pd.DataFrame, freq: FrequencyInfo) -> tuple[list[pd.Timestamp], pd.Timedelta]:
    """Evenly spaced forecast origins inside train+validation, each followed by a full horizon."""
    obs = data.dropna(subset=["y"])
    horizon = pd.Timedelta(config.TUNING_CV_HORIZON)
    start, end = obs["ds"].min(), obs["ds"].max()
    first = start + (end - start) * config.TUNING_CV_INITIAL_FRACTION
    last = end - horizon
    if first >= last:
        raise ValueError(f"Not enough history for tuning CV with horizon {horizon}; "
                         "use TUNING_VALIDATION = 'holdout' or a shorter TUNING_CV_HORIZON.")
    n = max(1, int(config.TUNING_CV_N_CUTOFFS))
    cutoffs = list(pd.date_range(first, last, periods=n).normalize()) if n > 1 else [last]
    return cutoffs, horizon


def event_mask(ds: pd.Series, holidays_df: pd.DataFrame | None) -> pd.Series:
    """True for timestamps inside a one-off event window (scope 'event', e.g. the lockdown)."""
    mask = pd.Series(False, index=ds.index)
    if holidays_df is None:
        return mask
    for _, ev in holidays_df[holidays_df["scope"] == "event"].iterrows():
        end = ev["ds"] + pd.Timedelta(days=int(ev["upper_window"]) + 1)
        mask |= (ds >= ev["ds"]) & (ds < end)
    return mask


class ValidationRunner:
    """Score a configuration without the test set; results are cached per configuration."""

    def __init__(self, split: Split, freq: FrequencyInfo, holidays_df: pd.DataFrame | None):
        self.split, self.freq, self.holidays = split, freq, holidays_df
        self.cache: dict = {}
        self.cv = config.TUNING_VALIDATION == "cv"
        if self.cv:
            self.cutoffs, self.horizon = tuning_cutoffs(split.train_val, freq)
            log.info("Tuning by rolling-origin CV: %d origins %s … %s, horizon %s",
                     len(self.cutoffs), self.cutoffs[0].date(), self.cutoffs[-1].date(), self.horizon)
        elif config.TUNING_VALIDATION != "holdout":
            raise ValueError(f"Unknown TUNING_VALIDATION '{config.TUNING_VALIDATION}'")

    def _score_holdout(self, params: dict, holidays) -> tuple[pd.DataFrame, object]:
        m = build_model(params, self.freq, holidays, uncertainty_samples=0)
        fit_model(m, self.split.train)
        fc = predict(m, self.split.val["ds"], with_uncertainty=False)
        return merge_actuals(self.split.val, fc), m

    def _score_cv(self, params: dict, holidays) -> tuple[pd.DataFrame, object]:
        data = self.split.train_val
        parts, m = [], None
        for c in self.cutoffs:
            m = build_model(params, self.freq, holidays, uncertainty_samples=0)
            fit_model(m, data[data["ds"] <= c])               # history up to the origin only
            future = data[(data["ds"] > c) & (data["ds"] <= c + self.horizon)]
            parts.append(merge_actuals(future, predict(m, future["ds"], with_uncertainty=False)))
        merged = pd.concat(parts, ignore_index=True)
        if config.TUNING_EXCLUDE_EVENTS:
            merged = merged[~event_mask(merged["ds"], self.holidays)]
        return merged, m          # m = model of the last (longest-history) origin

    def __call__(self, params: dict, use_holidays: bool = True, keep_trend: bool = False):
        use_holidays = use_holidays and self.holidays is not None
        key = (tuple(sorted(params.items())), use_holidays)
        if key in self.cache and (self.cache[key][1] is not None or not keep_trend):
            return dict(self.cache[key][0]), self.cache[key][1]

        t0 = time.perf_counter()
        # uncertainty_samples=0: intervals are not needed to rank point forecasts (much faster)
        holidays = self.holidays if use_holidays else None
        merged, m = self._score_cv(params, holidays) if self.cv else self._score_holdout(params, holidays)
        row = {**params, "holidays": use_holidays,
               **compute_metrics(merged["y"], merged["yhat"]),
               "significant_changepoints": int(changepoint_table(m)["significant"].sum()),
               "fit_seconds": round(time.perf_counter() - t0, 1)}
        trend = None
        if keep_trend:          # trend flexibility figure: fitted on train, extended over validation
            mt = m
            if self.cv:
                mt = build_model(params, self.freq, holidays, uncertainty_samples=0)
                fit_model(mt, self.split.train)
            trend = predict(mt, self.split.train_val["ds"], with_uncertainty=False)[["ds", "trend"]]
        self.cache[key] = (row, trend)
        log.info("  %s | holidays=%s -> RMSE=%.4g  MAPE=%.3f%%  (%.1fs)",
                 ", ".join(f"{k}={v}" for k, v in params.items() if k != "growth" or v != "linear"),
                 use_holidays, row["RMSE"], row["MAPE_%"], row["fit_seconds"])
        return dict(row), trend


def run_tuning(split: Split, freq: FrequencyInfo, holidays_df: pd.DataFrame | None,
               strategy: str | None = None, grid: dict | None = None) -> TuningResult:
    strategy = strategy or config.TUNING_STRATEGY
    grid = dict(grid or config.PARAM_GRID)
    metric = config.SELECTION_METRIC
    base = dict(config.BASE_PARAMS)
    if holidays_df is None:
        grid.pop("holidays_prior_scale", None)      # meaningless without holidays
    run = ValidationRunner(split, freq, holidays_df)
    rows, trends = [], {}

    log.info("Tuning strategy '%s', selection metric %s (%s)", strategy, metric, selection_label())
    if strategy == "none":
        row, _ = run(base)
        rows.append({"experiment": "baseline", **row})
    elif strategy == "oat":
        for param, values in grid.items():
            log.info("Experiment: %s", param)
            for v in values:
                row, trend = run({**base, param: v}, keep_trend=(param == "changepoint_prior_scale"))
                rows.append({"experiment": param, **row})
                if param == "changepoint_prior_scale":
                    trends[v] = (trend, row["significant_changepoints"])
        exp = pd.DataFrame(rows)
        combined = dict(base)
        for param in grid:
            sub = exp[exp["experiment"] == param]
            combined[param] = _py(sub.loc[sub[metric].idxmin(), param])
        log.info("Experiment: combination of the best value of each parameter")
        row, _ = run(combined)
        rows.append({"experiment": "combined_best", **row})
    elif strategy == "grid":
        keys = list(grid)
        combos = list(itertools.product(*grid.values()))
        log.info("Full grid: %d configurations", len(combos))
        for values in combos:
            row, _ = run({**base, **dict(zip(keys, values))})
            rows.append({"experiment": "grid", **row})
    else:
        raise ValueError(f"Unknown TUNING_STRATEGY '{strategy}'")

    table = pd.DataFrame(rows)
    best_row = table.loc[table[metric].idxmin()]
    best = {k: _py(best_row[k]) for k in base}
    log.info("Best by %s: %s (%s = %.4g)", selection_label(), best, metric, best_row[metric])

    # ---- growth: linear vs logistic ------------------------------------------
    growth_rows = []
    for g in config.GROWTH_CANDIDATES:
        row, _ = run({**best, "growth": g})
        growth_rows.append(row)
    growth_table = pd.DataFrame(growth_rows)
    best["growth"] = _py(growth_table.loc[growth_table[metric].idxmin(), "growth"])

    # ---- holiday ablation -------------------------------------------------------
    ablation = None
    if holidays_df is not None:
        with_h, _ = run(best, use_holidays=True)
        without_h, _ = run(best, use_holidays=False)
        ablation = pd.DataFrame([{"model": "with holidays", **with_h}, {"model": "without holidays", **without_h}])
        ablation[f"{metric}_change_vs_without_%"] = 100 * (ablation[metric] / without_h[metric] - 1)

    if run.cv:
        scheme = (f"rolling-origin CV on train+validation: {len(run.cutoffs)} origins "
                  f"({run.cutoffs[0].date()} … {run.cutoffs[-1].date()}), horizon {run.horizon.days} days"
                  + (", event-window days not scored" if config.TUNING_EXCLUDE_EVENTS else ""))
    else:
        scheme = "single holdout: fitted on train, scored on validation"
    return TuningResult(table=table, best_params=best, strategy=strategy, metric=metric,
                        growth_table=growth_table, ablation_table=ablation, cps_trends=trends, scheme=scheme)
