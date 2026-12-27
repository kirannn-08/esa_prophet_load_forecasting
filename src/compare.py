"""
compare.py — cross-series comparison of the models built by  main.py --all
==========================================================================
Each target in config.TARGETS is run as a separate, complete pipeline whose
results are stored in outputs/<target>/. This module only READS the tables
those runs wrote — nothing is recomputed or typed by hand — and collects them
into one comparison table in outputs/comparison/.

RMSE and MAE are in demand units and therefore scale with the size of the
series (the national total is roughly ten times a large state); MAPE, sMAPE,
R² and interval coverage are scale-free and are the fair basis of comparison.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

import config
from src.utils import df_to_markdown, get_logger, save_table, set_output_dir, slugify, write_indexes

log = get_logger()


def _table(root: Path, name: str) -> pd.DataFrame | None:
    """The single table_<chapter>_<nn>_<name>.csv written by a run, or None."""
    hits = sorted((root / "tables").glob(f"table_*_{name}.csv"))
    return pd.read_csv(hits[0]) if hits else None


def collect_run(target: str, root: Path) -> dict | None:
    """Key results of one finished run (None if the run produced no test metrics)."""
    test = _table(root, "test_metrics")
    if test is None:
        log.warning("No results for '%s' in %s — was the run successful?", target, root)
        return None
    row = {"series": target, **test.to_dict("records")[0]}   # records keep int columns as int

    split = _table(root, "data_split")
    if split is not None:
        t = split.set_index("subset").loc["Test"]
        row.update(test_start=str(t["start"])[:10], test_end=str(t["end"])[:10])

    best_path = root / "reports" / "best_params.json"
    if best_path.exists():
        best = json.loads(best_path.read_text(encoding="utf-8"))
        row.update({f"best_{k}": v for k, v in best.items()})

    run_cfg = root / "reports" / "run_config.json"
    if run_cfg.exists():
        row["selection"] = json.loads(run_cfg.read_text(encoding="utf-8")).get("TUNING_VALIDATION", "")

    ablation = _table(root, "holiday_ablation")
    col = f"{config.SELECTION_METRIC}_change_vs_without_%"
    if ablation is not None and col in ablation:
        row["val_holiday_effect_on_" + config.SELECTION_METRIC + "_%"] = \
            float(ablation.loc[ablation["model"] == "with holidays", col].iloc[0])

    folds = _table(root, "cv_folds")
    if folds is not None:
        row.update(cv_mean_MAPE_pct=folds["MAPE_%"].mean(), cv_mean_coverage_pct=folds["coverage_%"].mean())
    return row


def write_comparison(targets: list[str], base: Path) -> pd.DataFrame | None:
    """Comparison table across all targets -> outputs/comparison/."""
    rows = [r for t in targets if (r := collect_run(t, base / slugify(t))) is not None]
    if not rows:
        log.warning("No finished runs to compare.")
        return None
    table = pd.DataFrame(rows)

    set_output_dir(base / "comparison")
    for d in (config.TABLE_DIR, config.REPORT_DIR):
        Path(d).mkdir(parents=True, exist_ok=True)
    save_table(table, 7, "model_comparison",
               "Test-set performance and selected hyperparameters of the Prophet model for each series.")

    cols = [c for c in ["series", "selection", "test_start", "test_end", "n", "MAE", "RMSE", "MAPE_%", "sMAPE_%", "R2",
                        "coverage_%", "interval_width_%_of_mean", "negative_lower_bound_%",
                        "best_seasonality_mode", "best_changepoint_prior_scale", "best_growth",
                        "cv_mean_MAPE_pct"] if c in table]
    lines = ["# Model comparison", "",
             f"Series: {', '.join(table['series'])}. Values are read from each run's own tables in "
             "`outputs/<series>/tables/`.", "",
             "MAE and RMSE are in demand units and scale with series size; compare series on "
             "MAPE, sMAPE, R² and interval coverage (read together with interval width).", "",
             df_to_markdown(table[cols])]
    (Path(config.REPORT_DIR) / "model_comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    write_indexes()
    log.info("Comparison written to %s", config.REPORT_DIR / "model_comparison.md")
    return table
