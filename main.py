"""
main.py — end-to-end pipeline
=============================
Electricity Load Forecasting Using Facebook Prophet: Modelling Trend,
Multiple Seasonalities, Holidays, and Changepoints for Indian State
Electricity Demand (ESA term paper).

Stages (logged with timings; outputs go to ./outputs):
    0  methodology block diagram
    1  dataset download, inspection and loading            (data_loader.py)
    2  preprocessing                                         (preprocessing.py)
    3  exploratory data analysis                             (eda.py)
    4  holiday / event calendar                              (holidays_india.py)
    5  chronological train / validation / test split         (splitting.py)
    6  hyperparameter experiments (train+validation only)    (tuning.py, model.py)
    7  final model + forecast generation                     (model.py)
    8  performance evaluation incl. rolling-origin CV        (evaluation.py)
    9  component, changepoint and holiday interpretation     (model.py, visualization.py)
    10 operational forecast + auto-generated results report  (report.py)

Usage
-----
    python main.py --download --inspect   # 1st: fetch data, look at its structure
    python main.py --quick                # fast trial run (small grid, 3 CV folds)
    python main.py                        # full experiment
    python main.py --state "Maharashtra"  # choose the state to forecast
    python main.py --all                  # one model per series in config.TARGETS + comparison
"""
from __future__ import annotations

import argparse
import importlib.metadata as md
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import config
from src import compare, data_loader, eda, evaluation, holidays_india, model, preprocessing, report, splitting, tuning
from src import visualization as viz
from src.utils import (add_file_log, ensure_dirs, get_logger, save_json, save_table, selection_label, set_output_dir,
                       set_plot_style, slugify, stage, write_indexes)
from src.workflow_diagram import draw_workflow

log = get_logger()


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Prophet electricity load forecasting pipeline")
    p.add_argument("--download", action="store_true", help="download the dataset files from Zenodo")
    p.add_argument("--inspect", action="store_true", help="only inspect the dataset, then stop")
    p.add_argument("--data", type=Path, help="data file or folder (overrides config.DATA_FILE)")
    p.add_argument("--state", help="target state / column (overrides config.TARGET_STATE)")
    p.add_argument("--quick", action="store_true", help="small grid and 3 CV folds for a fast trial run")
    p.add_argument("--tuning", choices=["oat", "grid", "none"], help="override config.TUNING_STRATEGY")
    p.add_argument("--skip-cv", action="store_true", help="skip rolling-origin cross-validation")
    p.add_argument("--selection", choices=["cv", "holdout"], help="override config.TUNING_VALIDATION")
    p.add_argument("--out", type=Path, help="output folder (overrides config.OUTPUT_DIR)")
    p.add_argument("--all", action="store_true",
                   help="build one model per series in config.TARGETS, then write a comparison table")
    return p.parse_args()


def package_versions() -> dict:
    out = {}
    for pkg in ("prophet", "pandas", "numpy", "scikit-learn", "matplotlib", "seaborn", "holidays", "cmdstanpy"):
        try:
            out[pkg] = md.version(pkg)
        except md.PackageNotFoundError:
            pass
    return out


def run_all(args: argparse.Namespace) -> None:
    """Run the full pipeline once per series in config.TARGETS, then compare them.

    Each series runs in its own Python process, so figure/table numbering and
    model state start fresh, and a failure in one series does not stop the others.
    """
    passthrough = [f for f, on in (("--quick", args.quick), ("--skip-cv", args.skip_cv)) if on]
    if args.tuning:
        passthrough += ["--tuning", args.tuning]
    if args.data:
        passthrough += ["--data", str(args.data)]
    if args.selection:
        passthrough += ["--selection", args.selection]
    if args.out:
        passthrough += ["--out", str(args.out)]
    failed = []
    for target in config.TARGETS:
        log.info("#" * 72)
        log.info("Series: %s  ->  %s/", target, Path(config.OUTPUT_DIR) / slugify(target))
        log.info("#" * 72)
        code = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--state", target, *passthrough]).returncode
        if code != 0:
            failed.append(target)
            log.error("Run for '%s' failed (exit code %d); see %s", target, code,
                      Path(config.OUTPUT_DIR) / slugify(target) / "reports" / "run.log")
    compare.write_comparison(config.TARGETS, Path(config.OUTPUT_DIR))
    if failed:
        log.error("Failed series: %s", ", ".join(failed))
        sys.exit(1)


def main() -> None:
    args = parse_args()
    if args.out:
        set_output_dir(args.out)
    if args.selection:
        config.TUNING_VALIDATION = args.selection
    if args.all:
        run_all(args)
        return
    # ---- command-line overrides of config.py --------------------------------
    if args.data:
        config.DATA_FILE = args.data
    if args.state:
        config.TARGET_STATE = args.state
    if args.tuning:
        config.TUNING_STRATEGY = args.tuning
    if args.skip_cv:
        config.RUN_CV = False
    grid = config.QUICK_PARAM_GRID if args.quick else config.PARAM_GRID
    # each series gets its own outputs/<series>/ folder (the inspection report stays in outputs/)
    if config.OUTPUT_PER_TARGET and config.TARGET_STATE and not args.inspect:
        set_output_dir(Path(config.OUTPUT_DIR) / slugify(config.TARGET_STATE))
    if args.quick:
        config.CV_N_CUTOFFS = min(config.CV_N_CUTOFFS, 3)
        config.UNCERTAINTY_SAMPLES = min(config.UNCERTAINTY_SAMPLES, 300)

    ensure_dirs()
    add_file_log(config.REPORT_DIR / "run.log")
    set_plot_style()
    np.random.seed(config.RANDOM_SEED)
    ctx: dict = {"versions": package_versions()}

    with stage("Stage 0 · Methodology block diagram"):
        draw_workflow()

    # ---- 1. data -------------------------------------------------------------
    with stage("Stage 1 · Dataset download, inspection and loading"):
        if args.download or not data_loader.find_data_files():
            data_loader.download_from_zenodo()
        raw = data_loader.inspect_dataset()
        ctx.update(files=raw.files, roles=raw.roles, zenodo=raw.zenodo_meta)
    if args.inspect:
        write_indexes()
        log.info("Inspection only. Check outputs/reports/dataset_inspection.txt, adjust config.py, then run again.")
        return

    # ---- 2. preprocessing ----------------------------------------------------
    with stage("Stage 2 · Preprocessing"):
        proc = preprocessing.preprocess(raw)
        freq = proc.freq
        ctx.update(target=proc.target, freq=freq, prep=proc.report)
        log.info("Frequency support: %s", freq.as_dict())

    # ---- 3. EDA ---------------------------------------------------------------
    with stage("Stage 3 · Exploratory data analysis"):
        ctx["eda"] = eda.run_eda(proc)

    # ---- 4. holidays -----------------------------------------------------------
    with stage("Stage 4 · Holiday and event preparation"):
        holidays_df = None
        if config.USE_HOLIDAYS and freq.allow_holidays:
            end = proc.df["ds"].max() + evaluation.future_horizon(freq)
            holidays_df = holidays_india.build_holiday_frame(proc.df["ds"].min(), end, proc.target)
            ctx["eda"]["holiday_test"] = eda.holiday_comparison(proc, holidays_df)
        else:
            log.info("Holiday effects not modelled (USE_HOLIDAYS=%s, %s data).", config.USE_HOLIDAYS, freq.label)
        ctx["holidays"] = holidays_df

    # ---- 5. split ---------------------------------------------------------------
    with stage("Stage 5 · Chronological train / validation / test split"):
        split = splitting.chronological_split(proc.df)
        viz.plot_split(proc.df, split, freq, proc.target)
        ctx["split_table"] = splitting.split_table(split)

    # ---- 6. experiments ------------------------------------------------------------
    with stage("Stage 6 · Hyperparameter experiments (train + validation only, never test)"):
        tune = tuning.run_tuning(split, freq, holidays_df, grid=grid)
        ctx["tuning"] = tune
        save_table(tune.table, 6, "hyperparameter_experiments",
                   f"{selection_label().capitalize()} metrics of the hyperparameter experiments ({tune.strategy}).")
        save_table(tune.growth_table, 6, "growth_comparison",
                   f"Linear versus logistic trend ({selection_label()}).")
        viz.plot_tuning_results(tune.table, tune.strategy, tune.metric)
        viz.plot_cps_sensitivity(tune.cps_trends, split.train_val, freq,
                                 tune.best_params["changepoint_prior_scale"], split.val["ds"].min())
        if tune.ablation_table is not None:
            save_table(tune.ablation_table, 6, "holiday_ablation",
                       f"{selection_label().capitalize()} metrics with and without holiday effects.")
            viz.plot_holiday_ablation(tune.ablation_table)
        save_json(tune.best_params, config.REPORT_DIR / "best_params.json")

    # ---- 7. final model + forecasts -------------------------------------------------
    with stage("Stage 7 · Final model (train+validation) and test forecast"):
        best = tune.best_params
        final = model.build_model(best, freq, holidays_df)
        model.fit_model(final, split.train_val)
        np.random.seed(config.RANDOM_SEED)
        fc_test = model.predict(final, split.test["ds"])                       # with prediction intervals
        all_ds = pd.concat([split.train_val["ds"], split.test["ds"]])
        fc_all = model.predict(final, all_ds, with_uncertainty=False)           # components over the full span
        fc_test.to_csv(config.TABLE_DIR / "test_forecast.csv", index=False)
        model.save_model(final, config.MODEL_DIR / "prophet_final_train_val.json")
        viz.plot_prophet_forecast(final, fc_all, split.test, proc.target)
        viz.plot_components(final, fc_all)
        viz.plot_test_forecast(split.train_val, split.test, fc_test, freq, proc.target)
        zoom = pd.Timedelta(days=14) if freq.is_subdaily else (pd.Timedelta(days=90) if freq.label == "daily" else None)
        if zoom is not None:
            viz.plot_test_forecast(split.train_val, split.test, fc_test, freq, proc.target, zoom=zoom)

    # ---- 8. evaluation ------------------------------------------------------------
    with stage("Stage 8 · Performance evaluation"):
        merged = evaluation.merge_actuals(split.test, fc_test)
        test_metrics = evaluation.compute_metrics(merged["y"], merged["yhat"],
                                                  merged["yhat_lower"], merged["yhat_upper"])
        log.info("TEST: %s", {k: round(v, 4) if isinstance(v, float) else v for k, v in test_metrics.items()})
        # interval sanity: width relative to the level, and physically impossible (negative) lower bounds
        test_metrics["interval_width_%_of_mean"] = float(100 * test_metrics["interval_width"] / merged["y"].mean())
        test_metrics["negative_lower_bound_%"] = float(100 * (merged["yhat_lower"] < 0).mean())
        save_table(pd.DataFrame([test_metrics]), 6, "test_metrics", "Test-set performance of the final Prophet model.")
        horizon_table = evaluation.horizon_metrics(merged, freq, split.test["ds"].min())
        save_table(horizon_table, 6, "horizon_metrics", "Test-set performance for increasing forecast horizons.")
        viz.plot_residual_distribution(merged)
        viz.plot_residuals_over_time(merged, freq)
        viz.plot_residual_diagnostics(merged, freq)
        viz.plot_error_profile(merged, freq)
        viz.plot_horizon_metrics(horizon_table)
        cv = None
        if config.RUN_CV:
            cv = evaluation.rolling_origin_cv(best, split.train_val, freq, holidays_df)
            if cv:
                save_table(cv["folds"], 6, "cv_folds", "Rolling-origin cross-validation: metrics per forecast origin.")
                perf = cv["performance"].copy()
                perf["horizon"] = perf["horizon"].astype(str)
                save_table(perf, 6, "cv_by_horizon", "Rolling-origin cross-validation metrics by horizon (Prophet).")
                viz.plot_cv_metrics(cv["performance"], freq)
        ctx.update(test_metrics=test_metrics, horizon_table=horizon_table, cv=cv)

    # ---- 9. interpretation -------------------------------------------------------------
    with stage("Stage 9 · Trend, seasonality, holiday and changepoint interpretation"):
        hist_fc = fc_all[fc_all["ds"] <= split.train_val["ds"].max()]          # in-sample part only
        cp = model.changepoint_table(final)
        amps = model.seasonality_amplitudes(final, hist_fc)
        effects = model.holiday_effects(final, hist_fc, holidays_df)
        trend = model.trend_summary(hist_fc)
        save_table(cp, 6, "changepoints", "Candidate changepoints with fitted trend-rate changes (final model).")
        save_table(amps, 6, "seasonal_amplitudes", "Peak-to-trough amplitude of each seasonal component.")
        if not effects.empty:
            save_table(effects, 6, "holiday_effects", "Fitted holiday/event effects of the final model.")
        viz.plot_changepoint_deltas(cp)
        viz.plot_holiday_effects(effects)
        ctx.update(changepoints=cp, amplitudes=amps, holiday_effects=effects, trend=trend)

    # ---- 10. operational forecast + report ------------------------------------------
    with stage("Stage 10 · Operational forecast and results report"):
        data_all = proc.df[["ds", "y"]]
        full = model.build_model(best, freq, holidays_df)
        model.fit_model(full, data_all)
        n_future = int(round(evaluation.future_horizon(freq) / freq.step))
        future_ds = full.make_future_dataframe(periods=n_future, freq=freq.freq, include_history=False)["ds"]
        np.random.seed(config.RANDOM_SEED)
        fc_future = model.predict(full, future_ds)
        fpath = config.TABLE_DIR / "future_forecast.csv"
        fc_future[["ds", "yhat", "yhat_lower", "yhat_upper"]].to_csv(fpath, index=False)
        model.save_model(full, config.MODEL_DIR / "prophet_final_all_data.json")
        viz.plot_future_forecast(data_all, fc_future, freq, proc.target)
        ctx["future"] = {"start": str(fc_future["ds"].min()), "end": str(fc_future["ds"].max()), "file": str(fpath)}
        report.write_results_summary(ctx)

    write_indexes()
    run_cfg = {k: getattr(config, k) for k in dir(config) if k.isupper()}
    run_cfg.update(versions=ctx["versions"], frequency=freq.as_dict(), target=proc.target)
    save_json(run_cfg, config.REPORT_DIR / "run_config.json")
    log.info("All done. Start with %s", config.REPORT_DIR / "results_summary.md")


if __name__ == "__main__":
    main()
