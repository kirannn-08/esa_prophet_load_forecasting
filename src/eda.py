"""
eda.py — Stage 3: exploratory data analysis
===========================================
Produces the Chapter 3 figures and tables. Each plot is generated only when
the dataset supports it (e.g. a daily load profile needs sub-daily data):

    demand over time · daily load profile · hour x weekday heat-map ·
    weekly profile · monthly and seasonal box plots · year-wise trend ·
    distribution · correlation · data availability ·
    holiday vs non-holiday comparison (called from Stage 4)

All plots use the cleaned series ``y_filled`` (short gaps interpolated).
Every function also returns the key numbers it computed, so the results
report can quote them instead of anyone reading values off a chart.

Seasons follow the India Meteorological Department (IMD) definition:
Winter (Jan–Feb), Pre-monsoon (Mar–May), Monsoon (Jun–Sep), Post-monsoon (Oct–Dec).
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats as sstats

from src.preprocessing import ProcessedData
from src.utils import demand_label, get_logger, save_fig, save_table

log = get_logger()

SEASONS = {1: "Winter", 2: "Winter", 3: "Pre-monsoon", 4: "Pre-monsoon", 5: "Pre-monsoon",
           6: "Monsoon", 7: "Monsoon", 8: "Monsoon", 9: "Monsoon",
           10: "Post-monsoon", 11: "Post-monsoon", 12: "Post-monsoon"}
SEASON_ORDER = ["Winter", "Pre-monsoon", "Monsoon", "Post-monsoon"]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# -----------------------------------------------------------------------------
# helpers
# -----------------------------------------------------------------------------
def _series(proc: ProcessedData) -> pd.Series:
    return proc.df.set_index("ds")["y_filled"]


def _daily(proc: ProcessedData) -> pd.Series:
    """Daily mean demand (sub-daily data) or the series itself (daily data)."""
    s = _series(proc)
    return s.resample("D").mean() if proc.freq.is_subdaily else s


# -----------------------------------------------------------------------------
# statistics
# -----------------------------------------------------------------------------
def summary_statistics(proc: ProcessedData) -> dict:
    """Descriptive statistics of the cleaned target series (Table 3.x)."""
    s = _series(proc).dropna()
    st = {"observations": len(s), "mean": s.mean(), "std": s.std(), "min": s.min(),
          "p05": s.quantile(0.05), "p25": s.quantile(0.25), "median": s.median(),
          "p75": s.quantile(0.75), "p95": s.quantile(0.95), "max": s.max(),
          "skewness": s.skew(), "excess_kurtosis": s.kurt(),
          "coefficient_of_variation_%": 100 * s.std() / s.mean()}
    table = pd.DataFrame({"statistic": list(st), "value": [float(v) for v in st.values()]})
    save_table(table, 3, "descriptive_statistics",
               f"Descriptive statistics of cleaned {proc.freq.label} demand, {proc.target}.")
    return {k: float(v) for k, v in st.items()}


# -----------------------------------------------------------------------------
# plots
# -----------------------------------------------------------------------------
def plot_demand_over_time(proc: ProcessedData) -> None:
    """Full series with a rolling mean and removed outliers marked."""
    s = _series(proc)
    fig, ax = plt.subplots(figsize=(12, 4.5))
    ax.plot(s.index, s.values, lw=0.35 if proc.freq.is_subdaily else 0.8, color="steelblue",
            alpha=0.8, label=f"{proc.freq.label} demand", rasterized=True)
    if proc.freq.step <= pd.Timedelta(days=1):
        roll = s.rolling("30D", min_periods=int(15 * proc.freq.periods_per_day)).mean()
        roll_label = "30-day rolling mean"
    else:
        roll = s.rolling(12, center=True, min_periods=6).mean()
        roll_label = "12-month rolling mean"
    ax.plot(roll.index, roll.values, color="darkred", lw=1.8, label=roll_label)
    out = proc.df[proc.df["is_outlier"]]
    if len(out):
        ax.scatter(out["ds"], out["y_raw"], marker="x", color="orange", s=18, zorder=3,
                   label=f"outliers ({len(out)})")
    ax.set(title=f"Electricity demand over time — {proc.target}", xlabel="Date", ylabel=demand_label())
    ax.legend(loc="upper left")
    save_fig(fig, 3, "demand_over_time",
             f"{proc.freq.label.capitalize()} electricity demand of {proc.target} with {roll_label} "
             "and flagged outliers.")


def plot_daily_profile(proc: ProcessedData) -> dict:
    """Average intra-day load curve, overall and by IMD season."""
    s = _series(proc).dropna()
    frame = pd.DataFrame({"y": s.values, "hour": s.index.hour + s.index.minute / 60,
                          "season": s.index.month.map(SEASONS)})
    prof = frame.groupby("hour")["y"].agg(["mean", "std"])
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5), sharey=True)
    axes[0].plot(prof.index, prof["mean"], marker="o", ms=3, color="steelblue", label="mean")
    axes[0].fill_between(prof.index, prof["mean"] - prof["std"], prof["mean"] + prof["std"],
                         alpha=0.2, color="steelblue", label="±1 std")
    axes[0].set(title="(a) Average daily load profile", xlabel="Hour of day", ylabel=demand_label())
    axes[0].legend()
    for season in SEASON_ORDER:
        sub = frame[frame["season"] == season].groupby("hour")["y"].mean()
        if len(sub):
            axes[1].plot(sub.index, sub.values, marker=".", label=season)
    axes[1].set(title="(b) Daily profile by IMD season", xlabel="Hour of day")
    axes[1].legend()
    for ax in axes:
        ax.set_xticks(range(0, 25, 3))
    save_fig(fig, 3, "daily_load_profile",
             f"Average intra-day demand profile of {proc.target}: (a) overall mean ± 1 standard deviation, "
             "(b) by IMD season.")
    peak, trough = prof["mean"].idxmax(), prof["mean"].idxmin()
    return {"peak_hour": float(peak), "trough_hour": float(trough),
            "peak_to_trough_ratio": float(prof["mean"].max() / prof["mean"].min())}


def plot_hour_weekday_heatmap(proc: ProcessedData) -> None:
    """Mean demand by hour of day and day of week."""
    s = _series(proc).dropna()
    frame = pd.DataFrame({"y": s.values, "weekday": s.index.dayofweek,
                          "hour": s.index.hour + s.index.minute / 60})
    pivot = frame.pivot_table(index="weekday", columns="hour", values="y", aggfunc="mean")
    pivot.index = [WEEKDAYS[i] for i in pivot.index]
    pivot.columns = [f"{int(h):02d}:{int(round((h % 1) * 60)):02d}" for h in pivot.columns]
    fig, ax = plt.subplots(figsize=(13, 4))
    sns.heatmap(pivot, cmap="YlOrRd", ax=ax, cbar_kws={"label": demand_label()},
                xticklabels=max(1, len(pivot.columns) // 24))
    ax.set(title=f"Mean demand by hour and weekday — {proc.target}", xlabel="Time of day", ylabel="")
    save_fig(fig, 3, "hour_weekday_heatmap",
             f"Heat-map of mean demand by time of day and day of week, {proc.target}.")


def plot_weekly_profile(proc: ProcessedData) -> dict:
    """Mean daily demand per weekday with 95 % bootstrap confidence intervals."""
    d = _daily(proc).dropna()
    frame = pd.DataFrame({"y": d.values, "weekday": d.index.dayofweek})
    fig, ax = plt.subplots(figsize=(8, 4.5))
    sns.pointplot(data=frame, x="weekday", y="y", errorbar=("ci", 95), color="steelblue",
                  capsize=0.15, ax=ax)
    ax.set_xticks(range(7))
    ax.set_xticklabels(WEEKDAYS)
    ax.set(title=f"Weekly demand profile — {proc.target}", xlabel="Day of week",
           ylabel=f"Mean daily {demand_label().lower()}")
    save_fig(fig, 3, "weekly_profile",
             "Mean daily demand by day of week with 95 % bootstrap confidence intervals.")
    weekday = frame.loc[frame["weekday"] < 5, "y"].mean()
    sat = frame.loc[frame["weekday"] == 5, "y"].mean()
    sun = frame.loc[frame["weekday"] == 6, "y"].mean()
    return {"weekday_mean": float(weekday), "saturday_mean": float(sat), "sunday_mean": float(sun),
            "sunday_vs_weekday_%": float(100 * (sun / weekday - 1))}


def plot_monthly_seasonal(proc: ProcessedData) -> dict:
    """Box plots of daily demand by calendar month and by IMD season."""
    d = _daily(proc) if proc.freq.step <= pd.Timedelta(days=1) else _series(proc)
    d = d.dropna()
    frame = pd.DataFrame({"y": d.values, "month": d.index.month, "season": d.index.month.map(SEASONS)})
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.8), gridspec_kw={"width_ratios": [3, 1.4]}, sharey=True)
    sns.boxplot(data=frame, x="month", y="y", order=list(range(1, 13)), color="lightsteelblue",
                fliersize=2, ax=axes[0])
    axes[0].set_xticks(range(12))
    axes[0].set_xticklabels(MONTHS)
    axes[0].set(title="(a) By month", xlabel="Month", ylabel=demand_label())
    sns.boxplot(data=frame, x="season", y="y", order=SEASON_ORDER, color="navajowhite",
                fliersize=2, ax=axes[1])
    axes[1].set(title="(b) By IMD season", xlabel="")
    axes[1].tick_params(axis="x", rotation=20)
    unit = "daily mean" if proc.freq.step <= pd.Timedelta(days=1) else proc.freq.label
    save_fig(fig, 3, "monthly_seasonal_boxplots",
             f"Distribution of {unit} demand by calendar month and by IMD season, {proc.target}.")
    monthly = frame.groupby("month")["y"].mean()
    season = frame.groupby("season")["y"].mean().reindex(SEASON_ORDER)
    return {"highest_month": MONTHS[int(monthly.idxmax()) - 1], "lowest_month": MONTHS[int(monthly.idxmin()) - 1],
            "max_to_min_month_ratio": float(monthly.max() / monthly.min()),
            "season_means": {k: float(v) for k, v in season.dropna().items()}}


def plot_yearly_trend(proc: ProcessedData) -> dict:
    """Annual mean demand (complete vs partial years) and year-on-year growth."""
    s = _series(proc)
    years = sorted(set(s.index.year))
    expected = {y: len(pd.date_range(f"{y}-01-01", f"{y + 1}-01-01", freq=proc.freq.freq, inclusive="left"))
                for y in years}
    yearly = pd.DataFrame({"mean_demand": s.groupby(s.index.year).mean(),
                           "observations": s.notna().groupby(s.index.year).sum()})
    yearly["coverage_%"] = 100 * yearly["observations"] / pd.Series(expected)
    yearly["complete_year"] = yearly["coverage_%"] >= 90
    full = yearly[yearly["complete_year"]]
    growth = full["mean_demand"].pct_change() * 100
    consecutive = pd.Series(full.index, index=full.index).diff() == 1   # growth only for adjacent years
    yearly["yoy_growth_%"] = growth.where(consecutive)
    yearly.index.name = "year"

    fig, axes = plt.subplots(1, 2, figsize=(14, 4.8))
    colors = ["steelblue" if c else "lightgray" for c in yearly["complete_year"]]
    axes[0].bar(yearly.index.astype(str), yearly["mean_demand"], color=colors, edgecolor="k", lw=0.5)
    for i, (yr, row) in enumerate(yearly.iterrows()):
        if pd.notna(row["yoy_growth_%"]):
            axes[0].annotate(f"{row['yoy_growth_%']:+.1f}%", (i, row["mean_demand"]),
                             ha="center", va="bottom", fontsize=9)
    axes[0].set(title="(a) Annual mean demand (grey = partial year)", xlabel="Year", ylabel=demand_label())
    axes[0].set_ylim(0, yearly["mean_demand"].max() * 1.12)
    monthly = s.groupby([s.index.year, s.index.month]).mean().unstack(0)
    for yr in monthly.columns:
        axes[1].plot(monthly.index, monthly[yr], marker="o", ms=3, label=str(yr))
    axes[1].set_xticks(range(1, 13))
    axes[1].set_xticklabels(MONTHS, rotation=45)
    axes[1].set(title="(b) Monthly mean demand, one line per year", xlabel="Month", ylabel=demand_label())
    axes[1].legend(ncol=2, fontsize=8)
    save_fig(fig, 3, "yearly_trend",
             f"Year-wise demand of {proc.target}: annual mean with year-on-year growth, and monthly profile per year.")
    save_table(yearly.reset_index(), 3, "yearly_demand", "Annual mean demand, data coverage and year-on-year growth.")

    out = {"years": [int(y) for y in yearly.index]}
    if len(full) >= 2:
        n = full.index[-1] - full.index[0]
        ratio = full["mean_demand"].iloc[-1] / full["mean_demand"].iloc[0]
        out.update({"first_complete_year": int(full.index[0]), "last_complete_year": int(full.index[-1]),
                    "cagr_%": float(100 * (ratio ** (1 / n) - 1))})   # compound annual growth rate
    return out


def plot_distribution(proc: ProcessedData) -> None:
    """Histogram + kernel density estimate of demand."""
    s = _series(proc).dropna()
    fig, ax = plt.subplots(figsize=(8, 4.5))
    sns.histplot(s, bins=60, kde=True, stat="density", color="steelblue", ax=ax)
    ax.axvline(s.mean(), color="red", ls="--", label=f"mean = {s.mean():,.1f}")
    ax.axvline(s.median(), color="green", ls=":", label=f"median = {s.median():,.1f}")
    ax.text(0.98, 0.95, f"skewness = {s.skew():.2f}\nexcess kurtosis = {s.kurt():.2f}",
            transform=ax.transAxes, ha="right", va="top",
            bbox={"boxstyle": "round", "facecolor": "white", "alpha": 0.9})
    ax.set(title=f"Demand distribution — {proc.target}", xlabel=demand_label(), ylabel="Density")
    ax.legend(loc="upper left")
    save_fig(fig, 3, "demand_distribution", f"Histogram and kernel density of {proc.freq.label} demand, {proc.target}.")


def plot_correlation(proc: ProcessedData) -> dict:
    """Correlation between states (if several) — otherwise lag autocorrelation."""
    panel = proc.panel
    if panel.shape[1] >= 2:
        p = panel.resample("D").mean() if proc.freq.is_subdaily else panel
        keep = list(p.notna().sum().sort_values(ascending=False).index[:25])
        if proc.target not in keep:
            keep = [proc.target] + keep[:24]
        corr = p[keep].corr(min_periods=30)
        size = max(6.0, 0.45 * len(keep))
        fig, ax = plt.subplots(figsize=(size + 1.5, size))
        sns.heatmap(corr, cmap="coolwarm", vmin=-1, vmax=1, annot=len(keep) <= 12, fmt=".2f",
                    square=True, ax=ax, cbar_kws={"shrink": 0.8, "label": "Pearson r"})
        ax.set_title("Correlation of daily demand between states")
        save_fig(fig, 3, "state_correlation",
                 "Pearson correlation of daily demand between states (levels; shared trend and "
                 "season contribute to high values).")
        others = corr[proc.target].drop(proc.target).dropna().sort_values(ascending=False)
        return {"most_correlated_with_target": {k: float(v) for k, v in others.head(5).items()}}

    s = _series(proc)
    if proc.freq.is_subdaily:
        ppd = int(round(proc.freq.periods_per_day))
        lags = {"1 step": 1, "1 day": ppd, "1 week": 7 * ppd, "1 year": int(365 * ppd)}
    elif proc.freq.label == "daily":
        lags = {"1 day": 1, "1 week": 7, "30 days": 30, "1 year": 365}
    else:
        lags = {"1 step": 1, "3 steps": 3, "6 steps": 6, "12 steps": 12}
    ac = {k: s.autocorr(v) for k, v in lags.items() if v < len(s)}
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(list(ac), list(ac.values()), color="steelblue")
    ax.set(title="Autocorrelation of demand at selected lags", ylabel="Pearson r", ylim=(-1, 1))
    save_fig(fig, 3, "lag_correlation", "Autocorrelation of demand at physically meaningful lags.")
    return {"lag_autocorrelation": {k: float(v) for k, v in ac.items()}}


def plot_data_availability(proc: ProcessedData) -> None:
    """Share of non-missing values per state and year (data availability)."""
    panel = proc.panel
    cov = 100 * panel.notna().groupby(panel.index.year).mean().T
    cov = cov.loc[cov.mean(axis=1).sort_values(ascending=False).index[:40]]
    fig, ax = plt.subplots(figsize=(max(6, 0.8 * cov.shape[1] + 3), max(2.5, 0.32 * len(cov) + 1.5)))
    sns.heatmap(cov, cmap="Greens", vmin=0, vmax=100, annot=cov.size <= 150, fmt=".0f", ax=ax,
                cbar_kws={"label": "% non-missing"})
    ax.set(title="Data availability by state and year", xlabel="Year", ylabel="")
    save_fig(fig, 3, "data_availability", "Percentage of non-missing observations per state and year.")


# -----------------------------------------------------------------------------
# holiday comparison (needs the holiday calendar from Stage 4)
# -----------------------------------------------------------------------------
def holiday_comparison(proc: ProcessedData, holidays_df: pd.DataFrame) -> dict:
    """Compare holiday and non-holiday daily demand.

    Raw levels are confounded by trend, season and weekday, so the main measure
    is each day's deviation from a SAME-WEEKDAY baseline: the mean of the days
    7 days before and after (neighbouring holidays excluded):

        deviation_% = 100 * (d_t / mean(d_{t-7}, d_{t+7}) - 1)

    A two-sided Mann–Whitney U test checks whether holiday deviations differ
    from those of ordinary days. Days inside one-off event windows (e.g. the
    2020 lockdown) are excluded.
    """
    d = _daily(proc)
    cal = holidays_df[holidays_df["scope"].isin(["national", "regional", "custom"])]
    names = cal.groupby(cal["ds"].dt.normalize())["holiday"].agg(lambda x: " / ".join(sorted(set(x))))
    is_hol = d.index.isin(names.index)

    excluded = pd.Series(False, index=d.index)
    for _, ev in holidays_df[holidays_df["scope"] == "event"].iterrows():
        excluded |= (d.index >= ev["ds"]) & (d.index <= ev["ds"] + pd.Timedelta(days=int(ev["upper_window"])))

    # baseline days must be ordinary: no holidays and nothing inside an event window
    ordinary = d.where(~is_hol & ~excluded.to_numpy())
    baseline = pd.concat([ordinary.shift(7), ordinary.shift(-7)], axis=1).mean(axis=1)
    frame = pd.DataFrame({"demand": d, "deviation_%": 100 * (d / baseline - 1),
                          "group": np.where(is_hol, "Holiday", "Non-holiday")})
    frame = frame[~excluded].dropna()
    hol, non = frame[frame["group"] == "Holiday"], frame[frame["group"] == "Non-holiday"]
    if len(hol) < 3:
        log.warning("Fewer than 3 holiday days with data — holiday comparison skipped.")
        return {}
    test = sstats.mannwhitneyu(hol["deviation_%"], non["deviation_%"], alternative="two-sided")

    per = hol.assign(holiday=names.reindex(hol.index).values).groupby("holiday")["deviation_%"] \
        .agg(["mean", "count"]).sort_values("mean")
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8), gridspec_kw={"width_ratios": [1, 1, 1.6], "wspace": 0.6})
    sns.boxplot(data=frame, x="group", y="demand", order=["Non-holiday", "Holiday"],
                color="lightsteelblue", ax=axes[0])
    axes[0].set(title="(a) Daily demand", xlabel="", ylabel=f"Daily mean {demand_label().lower()}")
    sns.boxplot(data=frame, x="group", y="deviation_%", order=["Non-holiday", "Holiday"],
                color="navajowhite", ax=axes[1])
    axes[1].axhline(0, color="k", lw=0.8)
    axes[1].set(title="(b) Deviation from same-weekday baseline", xlabel="", ylabel="Deviation (%)")
    top = per.reindex(per["mean"].abs().sort_values(ascending=False).index[:15]).sort_values("mean")
    axes[2].barh([f"{n.replace('_', ' ')} (n={c})" for n, c in zip(top.index, top["count"])], top["mean"],
                 color=["indianred" if v < 0 else "seagreen" for v in top["mean"]])
    axes[2].axvline(0, color="k", lw=0.8)
    axes[2].set(title="(c) Mean deviation by holiday", xlabel="Deviation (%)")
    axes[2].tick_params(axis="y", labelsize=8)
    fig.suptitle(f"Holiday vs non-holiday demand — Mann–Whitney U p = {test.pvalue:.3g}", y=1.02)
    save_fig(fig, 3, "holiday_vs_nonholiday",
             "Holiday versus non-holiday demand: (a) levels, (b) deviation from a same-weekday baseline, "
             "(c) mean deviation per holiday.")
    save_table(per.reset_index().rename(columns={"mean": "mean_deviation_%", "count": "days"}), 3,
               "holiday_deviation", "Mean deviation of holiday demand from the same-weekday baseline.")
    return {"holiday_days": int(len(hol)), "nonholiday_days": int(len(non)),
            "holiday_mean_deviation_%": float(hol["deviation_%"].mean()),
            "holiday_median_deviation_%": float(hol["deviation_%"].median()),
            "nonholiday_mean_deviation_%": float(non["deviation_%"].mean()),
            "mannwhitney_p_value": float(test.pvalue)}


# -----------------------------------------------------------------------------
# entry point
# -----------------------------------------------------------------------------
def run_eda(proc: ProcessedData) -> dict:
    """Run every EDA step the data frequency supports; return the computed numbers."""
    out = {"summary": summary_statistics(proc)}
    plot_demand_over_time(proc)
    if proc.freq.is_subdaily:
        out["daily_profile"] = plot_daily_profile(proc)
        plot_hour_weekday_heatmap(proc)
    else:
        log.info("Daily profile skipped: %s data contain no intra-day information.", proc.freq.label)
    if proc.freq.step <= pd.Timedelta(days=1):
        out["weekly_profile"] = plot_weekly_profile(proc)
    out["monthly_seasonal"] = plot_monthly_seasonal(proc)
    out["yearly"] = plot_yearly_trend(proc)
    plot_distribution(proc)
    out["correlation"] = plot_correlation(proc)
    plot_data_availability(proc)
    return out
