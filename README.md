# Electricity Load Forecasting Using Facebook Prophet

ESA term-paper project: *Modelling Trend, Multiple Seasonalities, Holidays, and
Changepoints for Indian State Electricity Demand.*
Dataset: Zenodo record 14983362 (https://zenodo.org/records/14983362).

## 1. Setup

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

If `pip install prophet` fails on Windows, use conda: `conda install -c conda-forge prophet`.

## 2. Put the dataset in place

The Zenodo record contains two kinds of file:

| Files | Content |
|---|---|
| `corrected_daily_energy_met_MU.csv`, `corrected_peak_met_MW.csv` (+ uncorrected versions), `peak_unmet_MW.csv` | **Demand data**: `Date` + one column per state (+ `AMNSIL`, `Damodar Valley Corporation`, `Total`), daily, 2013-01-01 → 2024-04-28 |
| `<State>.csv` (one per state), `weighted_daily_mean_utci_india.csv` | **Meteorological data** (not used by this pipeline) |

The files are expected in `data/state_wisedata/`, and `config.DATA_FILE` points at
`corrected_daily_energy_met_MU.csv` (energy supplied per day, MU = GWh; the corrected
version is the one the dataset authors recommend). `data/raw/zenodo_record.json` holds
the record metadata used for the dataset citation — keep it.
If files with different columns are loaded together, the loader stops with an error
instead of guessing which one holds demand.

## 3. Run

| Step | Command | What to do afterwards |
|---|---|---|
| 1. Inspect | `python main.py --inspect` | Read `outputs/reports/dataset_inspection.txt` and check the detected columns. |
| 2. Trial run | `python main.py --all --quick` | Small grid, 3 CV folds, all three series. Checks the whole pipeline in about a minute. |
| 3. Full run | `python main.py --all` | One complete experiment per series in `config.TARGETS`, then a comparison table. |

The three models (`config.TARGETS`): **Maharashtra** and **Uttar Pradesh** (the two states
with the highest daily energy met in 2023 in this dataset) and **All India** (the `Total`
column, renamed). A single series: `python main.py --state "Gujarat"`.

Other options: `--tuning oat|grid|none`, `--selection cv|holdout`, `--skip-cv`,
`--out folder`, `--data path/to/file`.

### Model selection
Hyperparameters are chosen by **rolling-origin cross-validation on train+validation**
(`TUNING_VALIDATION = "cv"`: 5 origins, 1-year horizon, 2020-lockdown days not scored).
A first run selected on the single validation window (Dec 2020 – Aug 2022, post-COVID
recovery), and those settings transferred poorly to the test period. For transparency,
that run is reproduced with
`python main.py --all --selection holdout --out outputs/holdout_selection`.
The test set is never used for any choice in either scheme.

## 4. Outputs

```
outputs/
├── reports/dataset_inspection.txt     raw-data structure, detected columns, IEEE dataset citation
├── maharashtra/ · uttar_pradesh/ · all_india/      one complete run each:
│   ├── figures/   fig_<chapter>_<nn>_<name>.png   (Fig. 3.x EDA, 4.1 method, 5.1 split, 6.x results)
│   ├── tables/    table_<chapter>_<nn>_<name>.csv + test_forecast.csv, future_forecast.csv
│   ├── models/    fitted Prophet models (JSON; reload with prophet.serialize.model_from_json)
│   └── reports/   results_summary.md (every computed number), figure_index.md, table_index.md,
│                  best_params.json, run_config.json (exact settings + package versions), run.log
├── comparison/reports/model_comparison.md   the three models side by side (read from their tables)
└── holdout_selection/ …                     see "Model selection" (holdout-tuned run, same layout)
```

## 5. Project structure

```
config.py                 every setting (paths, columns, cleaning, split, grid, holidays)
main.py                   runs stages 0–10 in order (--all: once per series, then compare)
src/data_loader.py        1  Zenodo download, inspection, layout/column detection
src/preprocessing.py      2  duplicates, regular grid, missing values, outliers
src/eda.py                3  EDA plots + holiday vs non-holiday test
src/holidays_india.py     4  national + state holidays, COVID-19 lockdown event
src/splitting.py          5  chronological train / validation / test split
src/tuning.py             6  hyperparameter experiments (validation only)
src/model.py              6–7 Prophet build/fit/predict, changepoints, components
src/evaluation.py         8  MAE, MSE, RMSE, MAPE, sMAPE, R², coverage; horizons; rolling-origin CV
src/visualization.py      9  result figures
src/report.py             10 auto-generated results summary
src/compare.py            comparison table across the series of a --all run
src/workflow_diagram.py   methodology block diagram (Fig. 4.1)
src/utils.py              logging, numbered figure/table saving
```

## 6. Methodology safeguards

- **Chronological split.** Hyperparameters are chosen on train+validation only (rolling-origin CV by default). The final model is refitted on train+validation and evaluated once on test. Cross-validation never touches the test set.
- **Seasonalities only when identifiable.** Daily seasonality needs sub-daily data; weekly needs daily data; yearly needs at least 2 years.
- **No imputed values in fitting or evaluation by default.** Prophet handles gaps natively (`IMPUTE_FOR_MODEL = False`).
- **MAPE excludes near-zero actuals** and reports how many points were excluded.
- **All reported numbers come from the run.** `results_summary.md` is generated from computed objects.

## 7. Runtime tips

Hourly data with several years means each Prophet fit takes 10–60 s.
- Use `--quick` first.
- The default one-at-a-time strategy (`oat`) needs about 15 fits; `grid` can need 100+.
- For a faster daily-level study, set `RESAMPLE_RULE = "D"` and `RESAMPLE_AGG` (`"mean"` for MW, `"sum"` for MU).
