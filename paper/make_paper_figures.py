"""
make_paper_figures.py — figures and extra numbers for the IEEE paper
====================================================================
Builds the multi-series figures of paper/main.tex. Nothing is refitted: every
value is read from files that  python main.py --all  (and the holdout run)
already wrote to outputs/ and data/processed/.

    python paper/make_paper_figures.py

Writes paper/figures/*.pdf and paper/tables/paper_numbers.csv (test bias and
2023 demand shares quoted in the text, so each of those numbers is traceable).
"""
from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
FIG = ROOT / "paper" / "figures"
TAB = ROOT / "paper" / "tables"

SERIES = {"Maharashtra": "maharashtra", "Uttar Pradesh": "uttar_pradesh", "All India": "all_india"}
COLOR = {"Maharashtra": "#2a78d6", "Uttar Pradesh": "#eb6834", "All India": "#1baf7a"}
MARKER = {"Maharashtra": "o", "Uttar Pradesh": "s", "All India": "^"}   # identity never by colour alone
FORECAST, BAND, ACTUAL = "#2a78d6", "#b7d3f6", "#1a1a19"

COL1, COL2 = 3.5, 7.16   # IEEE single- and double-column widths (in)

# Existing per-series figures reused in the paper (copied unchanged).
COPY = {
    "all_india/figures/fig_3_01_demand_over_time.png": "all_india_demand.png",
    "all_india/figures/fig_6_05_prophet_components.png": "all_india_components.png",
}


def ieee_style() -> None:
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "STIXGeneral", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8,
        "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
        "axes.linewidth": 0.6, "axes.edgecolor": "#55554f",
        "axes.grid": True, "grid.color": "#e3e2dc", "grid.linewidth": 0.5,
        "axes.spines.top": False, "axes.spines.right": False,
        "legend.frameon": False, "savefig.bbox": "tight", "savefig.dpi": 300,
    })


def actuals(slug: str) -> pd.Series:
    """Observed (cleaned, not imputed) daily demand of one series."""
    p = pd.read_csv(ROOT / "data" / "processed" / f"{slug}_daily_processed.csv", parse_dates=["ds"])
    return p.set_index("ds")["y"]


def table(slug: str, name: str, root: Path = OUT) -> pd.DataFrame:
    return pd.read_csv(next((root / slug / "tables").glob(f"table_*_{name}.csv")))


def fig_test_forecasts() -> list[dict]:
    """Three stacked panels: actual vs forecast over the test period. Returns bias per series."""
    fig, axes = plt.subplots(3, 1, figsize=(COL2, 4.3), sharex=True)
    bias, quarterly = [], []
    for ax, (name, slug) in zip(axes, SERIES.items()):
        fc = pd.read_csv(OUT / slug / "tables" / "test_forecast.csv", parse_dates=["ds"]).set_index("ds")
        y = actuals(slug).reindex(fc.index)
        ax.fill_between(fc.index, fc["yhat_lower"], fc["yhat_upper"], color=BAND, lw=0, label="95 % interval")
        ax.plot(fc.index, y, color=ACTUAL, lw=0.8, label="Actual")
        ax.plot(fc.index, fc["yhat"], color=FORECAST, lw=1.2, label="Prophet forecast")
        ax.set_ylabel(f"{name}\n(MU/day)")
        err = (y - fc["yhat"]).dropna()
        bias.append({"series": name, "test_mean_error_MU": err.mean(),
                     "test_mean_error_%_of_mean_actual": 100 * err.mean() / y.dropna().mean(),
                     "test_share_of_days_under_forecast_%": 100 * (err > 0).mean(),
                     "first_30_days_mean_error_MU": err.iloc[:30].mean(),
                     "days_31_to_90_mean_error_MU": err.iloc[30:90].mean()})
        q = err.groupby(err.index.to_period("Q"))
        quarterly.append(pd.DataFrame({"series": name, "quarter": q.mean().index.astype(str),
                                       "mean_error_MU": q.mean().values, "MAE_MU": q.apply(lambda e: e.abs().mean()).values}))
    pd.concat(quarterly).to_csv(TAB / "test_error_by_quarter.csv", index=False)
    axes[0].legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3)
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    fig.align_ylabels(axes)
    fig.savefig(FIG / "test_forecasts.pdf")
    plt.close(fig)
    return bias


def fig_horizon() -> None:
    """MAPE and interval coverage against the length of the window from the forecast origin."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(COL2, 2.3))
    for name, slug in SERIES.items():
        h = table(slug, "horizon_metrics")
        h = h[h["horizon"] != "full test"]
        kw = dict(color=COLOR[name], marker=MARKER[name], ms=4, lw=1.4, label=name)
        a.plot(h["horizon_days"], h["MAPE_%"], **kw)
        b.plot(h["horizon_days"], h["coverage_%"], **kw)
    b.axhline(95, color="#55554f", lw=0.8, ls="--")
    b.text(40, 93.5, "nominal 95 %", ha="center", va="top", fontsize=7, color="#55554f")
    for ax, lab in ((a, "MAPE (%)"), (b, "Interval coverage (%)")):
        ax.set_xscale("log")
        ax.set_xticks([7, 14, 30, 90, 180, 365], ["7", "14", "30", "90", "180", "365"])
        ax.minorticks_off()
        ax.set_xlabel("Days from forecast origin")
        ax.set_ylabel(lab)
    a.set_title("(a) Error", loc="left")
    b.set_title("(b) Calibration", loc="left")
    a.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG / "horizon.pdf")
    plt.close(fig)


def fig_selection() -> None:
    """Test MAPE and coverage of the holdout-tuned vs CV-tuned models."""
    cv = pd.read_csv(next((OUT / "comparison" / "tables").glob("table_*_model_comparison.csv")))
    ho = pd.read_csv(next((OUT / "holdout_selection" / "comparison" / "tables").glob("table_*_model_comparison.csv")))
    names = list(SERIES)
    x = range(len(names))
    w = 0.36
    fig, (a, b) = plt.subplots(1, 2, figsize=(COL2, 2.2))
    for ax, col, lab in ((a, "MAPE_%", "Test MAPE (%)"), (b, "coverage_%", "Test coverage (%)")):
        hv = ho.set_index("series").loc[names, col]
        cvv = cv.set_index("series").loc[names, col]
        ax.bar([i - w / 2 - 0.01 for i in x], hv, w, color="#9c9a92", label="Single holdout")
        ax.bar([i + w / 2 + 0.01 for i in x], cvv, w, color=FORECAST, label="Rolling-origin CV")
        for i, (v1, v2) in enumerate(zip(hv, cvv)):
            # value labels sit inside the bar tops, clear of the 95 % reference line
            ax.text(i - w / 2, v1 * 0.97, f"{v1:.1f}", ha="center", va="top", fontsize=6.5, color="white")
            ax.text(i + w / 2, v2 * 0.97, f"{v2:.1f}", ha="center", va="top", fontsize=6.5, color="white")
        ax.set_xticks(list(x), names)
        ax.set_ylabel(lab)
        ax.grid(axis="x", visible=False)
    b.axhline(95, color="#55554f", lw=0.8, ls="--")
    a.set_title("(a) Error (lower is better)", loc="left")
    b.set_title("(b) Coverage (nominal 95 %)", loc="left")
    a.legend(loc="upper right")
    b.set_ylim(0, 105)
    fig.tight_layout()
    fig.savefig(FIG / "selection_comparison.pdf")
    plt.close(fig)


def fig_future() -> None:
    """Last 120 observed days and the 90-day operational forecast of each series."""
    fig, axes = plt.subplots(1, 3, figsize=(COL2, 2.0))
    for ax, (name, slug) in zip(axes, SERIES.items()):
        fut = pd.read_csv(OUT / slug / "tables" / "future_forecast.csv", parse_dates=["ds"])
        y = actuals(slug)
        y = y[y.index > y.index.max() - pd.Timedelta(days=120)]
        ax.fill_between(fut["ds"], fut["yhat_lower"], fut["yhat_upper"], color=BAND, lw=0)
        ax.plot(y.index, y, color=ACTUAL, lw=0.8, label="Observed")
        ax.plot(fut["ds"], fut["yhat"], color=FORECAST, lw=1.1, label="Forecast")
        ax.set_title(name, loc="left")
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7]))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    axes[0].set_ylabel("Demand (MU/day)")
    axes[0].legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(FIG / "future_forecasts.pdf")
    plt.close(fig)


def demand_shares_2023() -> list[dict]:
    """Share of each modelled state in the 2023 national energy met (justifies the state choice)."""
    raw = pd.read_csv(ROOT / "data" / "state_wisedata" / "corrected_daily_energy_met_MU.csv")
    raw["Date"] = pd.to_datetime(raw["Date"])
    daily = raw.groupby("Date").mean(numeric_only=True)       # conflicting duplicates averaged, as in preprocessing
    y23 = daily[daily.index.year == 2023].sum()
    states = y23.drop(labels=[c for c in ("Total", "AMNSIL", "DVC") if c in y23.index])
    top = states.sort_values(ascending=False).head(5)
    return [{"series": s, "share_of_2023_total_%": 100 * v / y23["Total"], "rank_2023": i + 1}
            for i, (s, v) in enumerate(top.items())]


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    for src, dst in COPY.items():
        shutil.copyfile(OUT / src, FIG / dst)
    ieee_style()
    bias = fig_test_forecasts()
    fig_horizon()
    fig_selection()
    fig_future()
    rows = bias + demand_shares_2023()
    pd.DataFrame(rows).to_csv(TAB / "paper_numbers.csv", index=False)
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
