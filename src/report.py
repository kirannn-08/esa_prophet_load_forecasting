"""
report.py — Stage 10: results interpretation (auto-generated)
=============================================================
Writes outputs/reports/results_summary.md: every number in it is read from
objects computed during this run (no value is typed by hand), so it can be
used as the factual basis of Chapters 3 and 6 of the term paper.

The short "observations" are rule-based sentences built from those numbers
(e.g. interval coverage vs the nominal level). The engineering discussion of
WHY a result occurred is left to the author.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

import config
from src.utils import df_to_markdown, fmt_num, get_logger, selection_label

log = get_logger()

METRIC_COLS = ["n", "MAE", "MSE", "RMSE", "MAPE_%", "sMAPE_%", "R2", "coverage_%", "interval_width"]


def _metrics_table(d: dict) -> str:
    keys = [k for k in METRIC_COLS if k in d]
    return df_to_markdown(pd.DataFrame([{k: d[k] for k in keys}]))


def _cols(df: pd.DataFrame, wanted: list[str]) -> pd.DataFrame:
    return df[[c for c in wanted if c in df.columns]]


def write_results_summary(ctx: dict) -> Path:
    L: list[str] = []
    add = L.append
    freq, prep, eda, tune = ctx["freq"], ctx["prep"], ctx["eda"], ctx["tuning"]
    nominal = 100 * config.INTERVAL_WIDTH

    add(f"# Results summary — {ctx['target']}")
    add("")
    add(f"_Generated automatically on {datetime.now():%Y-%m-%d %H:%M} by `main.py`. "
        "Every value below was computed in this run._")
    add("")
    add("Package versions: " + ", ".join(f"{k} {v}" for k, v in ctx["versions"].items()))
    add("")

    # ---- 1. dataset ----------------------------------------------------------
    add("## 1. Dataset")
    meta = ctx.get("zenodo") or {}
    if meta:
        add(f"- Title: {meta.get('title', '')}")
        add(f"- DOI: {meta.get('doi', '–')}  ·  published {meta.get('publication_date', '–')}  ·  "
            f"license {meta.get('license', '–')}")
        add(f"- IEEE citation: {meta.get('ieee', '')}")
    add(f"- Files read: {', '.join(Path(f).name for f in ctx['files'])}")
    r = ctx["roles"]
    add(f"- Layout: {r['layout']}; datetime column `{r['datetime'] or r['year_month']}`; "
        f"time-of-day column `{r['time_of_day']}`; state column `{r['state']}`; demand column `{r['value']}`")
    add(f"- Target series: **{ctx['target']}**, {freq.label} data, {freq.start} → {freq.end} "
        f"({freq.span_days:,.0f} days)")
    add(f"- Seasonalities supported by the data: daily={freq.allow_daily}, weekly={freq.allow_weekly}, "
        f"yearly={freq.allow_yearly}; holiday effects={freq.allow_holidays}")
    add("")

    # ---- 2. preprocessing ------------------------------------------------------
    add("## 2. Preprocessing")
    add(df_to_markdown(pd.DataFrame({"step": list(prep), "value": [str(v) for v in prep.values()]})))
    add("")

    # ---- 3. EDA -----------------------------------------------------------------
    add("## 3. Exploratory findings")
    s = eda.get("summary", {})
    if s:
        add(f"- Mean demand {fmt_num(s['mean'])}, standard deviation {fmt_num(s['std'])}, "
            f"range {fmt_num(s['min'])} – {fmt_num(s['max'])}, skewness {fmt_num(s['skewness'])}.")
    if "daily_profile" in eda:
        dp = eda["daily_profile"]
        add(f"- Average daily profile: peak at hour {dp['peak_hour']:.2f}, trough at hour {dp['trough_hour']:.2f}; "
            f"peak/trough ratio {dp['peak_to_trough_ratio']:.3f}.")
    if "weekly_profile" in eda:
        w = eda["weekly_profile"]
        add(f"- Sunday mean daily demand differs from the Mon–Fri mean by {w['sunday_vs_weekday_%']:+.2f} %.")
    ms = eda.get("monthly_seasonal", {})
    if ms:
        add(f"- Highest mean month: {ms['highest_month']}; lowest: {ms['lowest_month']} "
            f"(ratio {ms['max_to_min_month_ratio']:.3f}). Season means: "
            + ", ".join(f"{k} {fmt_num(v)}" for k, v in ms["season_means"].items()) + ".")
    y = eda.get("yearly", {})
    if "cagr_%" in y:
        add(f"- Compound annual growth of mean demand {y['first_complete_year']}–{y['last_complete_year']}: "
            f"{y['cagr_%']:+.2f} % per year.")
    ht = eda.get("holiday_test")
    if ht:
        add(f"- Holidays ({ht['holiday_days']} days): mean deviation from same-weekday baseline "
            f"{ht['holiday_mean_deviation_%']:+.2f} % vs {ht['nonholiday_mean_deviation_%']:+.2f} % on ordinary days; "
            f"Mann–Whitney U p = {ht['mannwhitney_p_value']:.3g} "
            f"({'significant' if ht['mannwhitney_p_value'] < 0.05 else 'not significant'} at the 5 % level).")
    add("")

    # ---- 4. validation experiments -------------------------------------------------
    add("## 4. Hyperparameter experiments (train + validation only)")
    add(f"Strategy `{tune.strategy}`, selection metric **{tune.metric}** (lower is better), scored by "
        f"{tune.scheme}. The test set was not used.")
    add("")
    add(df_to_markdown(_cols(tune.table, ["experiment", "changepoint_prior_scale", "seasonality_prior_scale",
                                          "holidays_prior_scale", "seasonality_mode", "MAE", "RMSE", "MAPE_%",
                                          "R2", "significant_changepoints", "fit_seconds"])))
    add("")
    if tune.growth_table is not None:
        add("Growth comparison (selected parameters):")
        add("")
        add(df_to_markdown(_cols(tune.growth_table, ["growth", "MAE", "RMSE", "MAPE_%", "R2"])))
        add("")
    add(f"**Selected model:** {', '.join(f'{k} = {v}' for k, v in tune.best_params.items())}")
    add("")
    if tune.ablation_table is not None:
        ab = tune.ablation_table
        col = f"{tune.metric}_change_vs_without_%"
        add("Holiday ablation:")
        add("")
        add(df_to_markdown(_cols(ab, ["model", "MAE", "RMSE", "MAPE_%", col])))
        change = float(ab.loc[ab["model"] == "with holidays", col].iloc[0])
        add("")
        add(f"- Adding holiday effects changed {selection_label()} {tune.metric} by {change:+.2f} % "
            f"({'improvement' if change < 0 else 'no improvement'}).")
        add("")

    # ---- 5. test ------------------------------------------------------------------
    tm = ctx["test_metrics"]
    add("## 5. Test-set performance (final model, evaluated once)")
    add(_metrics_table(tm))
    add("")
    add(f"- MAPE points excluded (|y| near zero): {tm.get('mape_points_excluded', 0)}")
    add("")

    # ---- 6. horizons --------------------------------------------------------------
    add("## 6. Performance by forecast horizon (test set)")
    add(df_to_markdown(_cols(ctx["horizon_table"], ["horizon", "n", "MAE", "RMSE", "MAPE_%", "R2", "coverage_%"])))
    add("")

    # ---- 7. CV ----------------------------------------------------------------------
    cv = ctx.get("cv")
    add("## 7. Rolling-origin cross-validation (train + validation)")
    if cv:
        add(f"{len(cv['cutoffs'])} forecast origins, horizon {cv['horizon']}.")
        if config.TUNING_VALIDATION == "cv":
            add("")
            add("_Hyperparameters were also selected by rolling-origin CV on these data, so these CV errors are "
                "not independent of model selection; the test set (Section 5) is the independent estimate._")
        add("")
        add(df_to_markdown(_cols(cv["folds"], ["cutoff", "n", "MAE", "RMSE", "MAPE_%", "coverage_%"])))
        f = cv["folds"]
        add("")
        add(f"- Mean over folds: RMSE {fmt_num(f['RMSE'].mean())} (std {fmt_num(f['RMSE'].std())}), "
            f"MAPE {fmt_num(f['MAPE_%'].mean())} %, coverage {fmt_num(f['coverage_%'].mean())} %.")
    else:
        add("Not run (disabled or insufficient history).")
    add("")

    # ---- 8. interpretation --------------------------------------------------------------
    add("## 8. Model interpretation")
    t = ctx["trend"]
    add(f"- **Trend:** g(t) moved from {fmt_num(t['trend_start'])} to {fmt_num(t['trend_end'])} between "
        f"{t['start_date'][:10]} and {t['end_date'][:10]} ({t['change_%']:+.2f} %, "
        f"{fmt_num(t['mean_change_per_year'])} per year on average).")
    amp = ctx["amplitudes"]
    if not amp.empty:
        add(f"- **Seasonality:** largest component is `{amp.iloc[0]['component']}` "
            f"(peak-to-trough {amp.iloc[0]['peak_to_trough_%_of_trend']:.2f} % of the trend level).")
        add("")
        add(df_to_markdown(amp))
        add("")
    cp = ctx["changepoints"]
    if not cp.empty:
        sig = cp[cp["significant"]]
        add(f"- **Changepoints:** {len(sig)} of {len(cp)} candidates are significant (|δ| ≥ 0.01).")
        if len(sig):
            top = sig.reindex(sig["delta_scaled"].abs().sort_values(ascending=False).index).head(5)
            cols = ["changepoint", "delta_scaled"]
            if top["rate_change_per_year"].notna().any():          # per-year slopes exist for linear growth only
                cols += ["rate_change_per_year", "slope_after_per_year"]
            add("")
            add(df_to_markdown(_cols(top, cols)))
        add("")
    he = ctx["holiday_effects"]
    if he is not None and not he.empty:
        add("- **Holiday effects (largest 10, final model):**")
        add("")
        add(df_to_markdown(he.head(10)))
        add("")

    # ---- 9. uncertainty -------------------------------------------------------------
    add("## 9. Uncertainty calibration")
    if "coverage_%" in tm:
        c = tm["coverage_%"]
        verdict = ("close to the nominal level" if abs(c - nominal) <= 5 else
                   "below the nominal level — the intervals are too narrow" if c < nominal else
                   "above the nominal level — the intervals are wider than necessary")
        add(f"- Test coverage of the {nominal:.0f} % interval: **{c:.2f} %**, {verdict} (rule: ±5 points).")
        add(f"- Mean interval width: {fmt_num(tm['interval_width'])} "
            f"({tm['interval_width_%_of_mean']:.1f} % of mean test demand).")
        neg = tm.get("negative_lower_bound_%", 0.0)
        if neg > 0:
            add(f"- **Caution:** the lower bound is below zero on {neg:.1f} % of test days, which is physically "
                "impossible for demand. Coverage here is reached partly through implausibly wide intervals, so it "
                "does not by itself show good calibration (judge coverage together with width).")
    add("")

    # ---- 10. operational forecast -----------------------------------------------------
    fut = ctx.get("future")
    if fut:
        add("## 10. Operational forecast")
        add(f"- Model refitted on all data; forecast {fut['start']} → {fut['end']} "
            f"saved to `{Path(fut['file']).name}`.")
        add("")

    add("## Figures and tables")
    add("See `figure_index.md` and `table_index.md` in this folder for numbers, files and captions.")

    path = Path(config.REPORT_DIR) / "results_summary.md"
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
    log.info("Results summary written to %s", path)
    return path
