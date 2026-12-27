"""
preprocessing.py — Stage 2: data cleaning and regularisation
============================================================
Turns the tidy raw table (ds | state | value) into a clean, regularly spaced
univariate series for the target state. Every step is counted, and the
counts form Table 3.2 of the term paper.

Order of operations
-------------------
1. Duplicates   — exact duplicate rows are dropped; remaining duplicates of
                  the same (timestamp, state) are averaged.
2. Reshape      — panel with one column per state; the target state is picked.
3. Frequency    — the most common spacing is inferred (hourly / daily / …)
                  and the series is placed on a complete time grid, so that
                  missing timestamps become explicit NaN values.
4. Resampling   — optional (config.RESAMPLE_RULE), with a coverage rule.
5. Plausibility — demand <= 0 -> NaN (a state grid never has zero load).
6. Outliers     — rolling-median robust z-score (default) or global IQR.
7. Missing data — short gaps are interpolated in time for EDA; long gaps stay
                  NaN. By default Prophet is fitted on OBSERVED values only
                  (it handles gaps natively), so imputed values never enter
                  model fitting or evaluation and cannot leak information.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

import config
from src.data_loader import RawDataset
from src.utils import get_logger, save_table, slugify

log = get_logger()


# =============================================================================
# Frequency description
# =============================================================================
@dataclass
class FrequencyInfo:
    """Sampling frequency of the series and what it allows the model to learn."""
    freq: object          # pandas offset used for the regular grid
    step: pd.Timedelta    # nominal spacing (30.44 days for monthly data)
    label: str            # "hourly", "daily", "monthly", …
    start: pd.Timestamp
    end: pd.Timestamp

    @property
    def calendar(self) -> bool:          # month / year steps have unequal lengths
        return self.label in ("monthly", "yearly")

    @property
    def span_days(self) -> float:
        return (self.end - self.start) / pd.Timedelta(days=1)

    @property
    def is_subdaily(self) -> bool:
        return self.step < pd.Timedelta(days=1)

    @property
    def periods_per_day(self) -> float:
        return pd.Timedelta(days=1) / self.step

    # A seasonality is only modelled when the data can actually identify it:
    @property
    def allow_daily(self) -> bool:       # needs several observations within each day
        return self.is_subdaily and self.span_days >= 2

    @property
    def allow_weekly(self) -> bool:      # needs daily (or finer) data over >= 2 weeks
        return self.step <= pd.Timedelta(days=1) and self.span_days >= 14

    @property
    def allow_yearly(self) -> bool:      # Prophet's own rule: >= 2 full years
        return self.step <= pd.Timedelta(days=31) and self.span_days >= 730

    @property
    def allow_holidays(self) -> bool:    # single-day effects need daily resolution
        return self.step <= pd.Timedelta(days=1)

    def as_dict(self) -> dict:
        return {"label": self.label, "step": str(self.step), "start": str(self.start),
                "end": str(self.end), "span_days": round(self.span_days, 1),
                "daily_seasonality": self.allow_daily, "weekly_seasonality": self.allow_weekly,
                "yearly_seasonality": self.allow_yearly, "holidays": self.allow_holidays}


def infer_frequency(index) -> FrequencyInfo:
    """Infer the sampling frequency from the most common gap between timestamps."""
    idx = pd.DatetimeIndex(pd.Series(index).dropna().drop_duplicates().sort_values())
    if len(idx) < 3:
        raise ValueError("At least three timestamps are needed to infer a frequency.")
    step = idx.to_series().diff().dropna().mode().iloc[0]
    if step >= pd.Timedelta(days=360):
        return FrequencyInfo("YS", pd.Timedelta(days=365.25), "yearly", idx[0], idx[-1])
    if step >= pd.Timedelta(days=28):
        return FrequencyInfo("MS", pd.Timedelta(days=30.44), "monthly", idx[0], idx[-1])
    names = {pd.Timedelta(hours=1): "hourly", pd.Timedelta(days=1): "daily", pd.Timedelta(days=7): "weekly"}
    if step in names:
        label = names[step]
    elif step < pd.Timedelta(hours=1):
        label = f"sub-hourly ({step})"
    else:
        label = f"sub-daily ({step})"
    return FrequencyInfo(pd.tseries.frequencies.to_offset(step), step, label, idx[0], idx[-1])


# =============================================================================
# Processed data container
# =============================================================================
@dataclass
class ProcessedData:
    """Output of Stage 2.

    df columns
        ds          timestamp on a complete, regular grid
        y_raw       value after duplicate handling / regularisation, before cleaning
        y           model input (cleaned; NaN where missing or removed)
        y_filled    y with short gaps interpolated (used for EDA plots)
        is_outlier  flagged by the outlier detector
        was_imputed value filled by interpolation
    """
    df: pd.DataFrame
    panel: pd.DataFrame      # all states (one column each), for correlation analysis
    target: str
    freq: FrequencyInfo
    report: dict


# =============================================================================
# Individual cleaning steps
# =============================================================================
def handle_duplicates(tidy: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Drop exact duplicates; average conflicting values of the same (ds, state)."""
    n_exact = int(tidy.duplicated().sum())
    tidy = tidy.drop_duplicates()
    key_dup = tidy.duplicated(["ds", "state"], keep=False)
    n_conflicting = int(tidy.loc[key_dup, ["ds", "state"]].drop_duplicates().shape[0])
    if n_conflicting:
        tidy = tidy.groupby(["ds", "state"], as_index=False)["value"].mean()
    log.info("Duplicates: %d exact rows dropped, %d (timestamp, state) keys averaged", n_exact, n_conflicting)
    return tidy, {"exact_duplicate_rows": n_exact, "conflicting_duplicate_keys": n_conflicting}


def choose_target(panel: pd.DataFrame) -> str:
    """config.TARGET_STATE (case-insensitive, partial match allowed) or the most complete series."""
    if config.TARGET_STATE:
        want = str(config.TARGET_STATE).lower()
        exact = [c for c in panel.columns if str(c).lower() == want]
        partial = [c for c in panel.columns if want in str(c).lower()]
        if exact:
            return exact[0]
        if len(partial) == 1:
            return partial[0]
        raise ValueError(f"TARGET_STATE '{config.TARGET_STATE}' not found or ambiguous. "
                         f"Available: {list(panel.columns)}")
    target = panel.notna().sum().idxmax()
    log.info("TARGET_STATE not set -> using the series with most observations: '%s'", target)
    return target


def regularize(s: pd.Series, freq: FrequencyInfo) -> tuple[pd.Series, int]:
    """Place observations on a complete grid. Returns (series, n_timestamps_absent)."""
    kwargs = {} if freq.calendar else {"origin": "start"}
    present = pd.Series(1, index=s.index).resample(freq.freq, **kwargs).sum() > 0
    grid = s.resample(freq.freq, **kwargs).mean()
    return grid, int((~present).sum())


def resample_series(s: pd.Series, rule: str) -> tuple[pd.Series, FrequencyInfo]:
    """Aggregate to a coarser frequency; bins with too few observations become NaN."""
    grouped = s.resample(rule)
    mean, count, size = grouped.mean(), grouped.count(), grouped.size()
    coverage = count / size.replace(0, np.nan)
    # 'sum' is rebuilt from the observed mean so partially covered bins are not biased low
    out = mean * size if config.RESAMPLE_AGG == "sum" else mean
    out = out.where(coverage >= config.RESAMPLE_MIN_COVERAGE)
    freq = infer_frequency(out.dropna().index)
    log.info("Resampled to %s (%s); %d bins below the coverage rule set to NaN",
             rule, config.RESAMPLE_AGG, int((coverage < config.RESAMPLE_MIN_COVERAGE).sum()))
    return out, freq


def _outlier_window(freq: FrequencyInfo) -> int:
    """Centred window (odd number of steps) of about one week, or one year for monthly data."""
    if freq.is_subdaily:
        w = int(round(7 * freq.periods_per_day))
    elif freq.label == "daily":
        w = 15
    elif freq.label == "weekly":
        w = 9
    elif freq.label == "monthly":
        w = 13
    else:
        w = 5
    return w + 1 if w % 2 == 0 else w


def detect_outliers(s: pd.Series, freq: FrequencyInfo) -> pd.Series:
    """Boolean mask of outliers.

    rolling_mad : residual from a centred rolling median, scaled by the median
                  absolute deviation (robust z = 0.6745·(r - median(r)) / MAD).
                  The local median follows trend and seasonal level, so genuine
                  summer peaks are not flagged — only isolated spikes / drops.
    iqr         : values outside [Q1 - k·IQR, Q3 + k·IQR] of the whole series.
    """
    k = config.OUTLIER_THRESHOLD
    if config.OUTLIER_METHOD == "iqr":
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        iqr = q3 - q1
        return ((s < q1 - k * iqr) | (s > q3 + k * iqr)).fillna(False)
    w = _outlier_window(freq)
    resid = s - s.rolling(w, center=True, min_periods=max(3, w // 4)).median()
    centre = resid.median()
    mad = (resid - centre).abs().median()
    if not np.isfinite(mad) or mad == 0:
        return pd.Series(False, index=s.index)
    robust_z = 0.6745 * (resid - centre) / mad
    return (robust_z.abs() > k).fillna(False)


def interpolate_short_gaps(s: pd.Series, max_gap: int) -> tuple[pd.Series, pd.Series]:
    """Time-interpolate NaN runs of length <= max_gap; longer gaps stay NaN.

    (pandas' own 'limit' argument would partially fill long gaps, which is
    not wanted, so run lengths are computed explicitly.)
    """
    is_na = s.isna()
    run_id = (is_na != is_na.shift()).cumsum()
    run_len = is_na.groupby(run_id).transform("sum")
    candidate = s.interpolate(method="time", limit_area="inside")
    fill = is_na & (run_len <= max_gap) & candidate.notna()
    return s.where(~fill, candidate), fill


def _longest_gap(s: pd.Series) -> int:
    is_na = s.isna()
    if not is_na.any():
        return 0
    return int(is_na.groupby((is_na != is_na.shift()).cumsum()).sum().max())


# =============================================================================
# Main entry point
# =============================================================================
def preprocess(raw: RawDataset) -> ProcessedData:
    """Run the complete cleaning pipeline for the target state."""
    rep: dict = {"raw_rows": raw.n_raw_rows, "unparseable_timestamps": raw.n_bad_timestamps}

    # 1. duplicates --------------------------------------------------------
    tidy, dup = handle_duplicates(raw.tidy)
    rep.update(dup)

    # 2. panel and target ----------------------------------------------------
    panel_raw = tidy.pivot(index="ds", columns="state", values="value").sort_index()
    target = choose_target(panel_raw)
    s_all = panel_raw[target]
    first, last = s_all.first_valid_index(), s_all.last_valid_index()
    window = s_all.loc[first:last]
    rep["target_state"] = target
    rep["reported_missing_values"] = int(window.isna().sum())   # rows present, value empty

    # 3. frequency and complete grid ----------------------------------------
    obs = window.dropna()
    freq = infer_frequency(obs.index)
    s, n_absent = regularize(obs, freq)
    rep.update(native_frequency=freq.label, start=str(s.index.min()), end=str(s.index.max()),
               grid_points=len(s), absent_timestamps=n_absent)
    log.info("Target '%s': %s data, %s -> %s, %s grid points, %d timestamps absent",
             target, freq.label, s.index.min(), s.index.max(), f"{len(s):,}", n_absent)

    # 4. optional resampling --------------------------------------------------
    if config.RESAMPLE_RULE:
        s, freq = resample_series(s, config.RESAMPLE_RULE)
        rep["resampled_to"] = freq.label
        rep["grid_points_after_resampling"] = len(s)
    rep["missing_before_cleaning"] = int(s.isna().sum())
    y_raw = s.copy()

    # 5. physically implausible values -------------------------------------
    nonpos = (s <= 0) if config.NONPOSITIVE_AS_MISSING else pd.Series(False, index=s.index)
    s = s.mask(nonpos)
    rep["nonpositive_set_missing"] = int(nonpos.sum())

    # 6. outliers -----------------------------------------------------------
    outliers = detect_outliers(s, freq)
    rep["outliers_flagged"] = int(outliers.sum())
    rep["outlier_rule"] = f"{config.OUTLIER_METHOD}, threshold {config.OUTLIER_THRESHOLD}, action {config.OUTLIER_ACTION}"
    if config.OUTLIER_ACTION == "remove":
        s = s.mask(outliers)

    # 7. missing values -------------------------------------------------------
    y_filled, imputed = interpolate_short_gaps(s, config.MAX_GAP_TO_INTERPOLATE)
    rep.update(missing_after_cleaning=int(s.isna().sum()),
               missing_after_cleaning_pct=round(100 * s.isna().mean(), 3),
               short_gap_values_interpolated=int(imputed.sum()),
               remaining_missing_long_gaps=int(y_filled.isna().sum()),
               longest_gap_steps=_longest_gap(s),
               model_uses_imputed_values=config.IMPUTE_FOR_MODEL)

    df = pd.DataFrame({
        "ds": s.index,
        "y_raw": y_raw.to_numpy(),
        "y": (y_filled if config.IMPUTE_FOR_MODEL else s).to_numpy(),
        "y_filled": y_filled.to_numpy(),
        "is_outlier": outliers.to_numpy(),
        "was_imputed": imputed.to_numpy(),
    })

    panel = panel_raw.where(panel_raw > 0) if config.NONPOSITIVE_AS_MISSING else panel_raw

    # save processed data + report table ----------------------------------------
    out = config.PROCESSED_DIR / f"{slugify(target)}_{slugify(freq.label)}_processed.csv"
    df.to_csv(out, index=False)
    rep["processed_file"] = str(out)
    log.info("Processed series written to %s", out)
    table = pd.DataFrame({"step": list(rep.keys()), "value": [str(v) for v in rep.values()]})
    save_table(table, 3, "preprocessing_summary",
               f"Preprocessing summary for {target}: duplicates, missing values and outliers.")
    return ProcessedData(df=df, panel=panel, target=target, freq=freq, report=rep)
