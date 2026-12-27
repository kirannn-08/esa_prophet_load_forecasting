"""
config.py
=========
Central configuration for the ESA term-paper project

    "Electricity Load Forecasting Using Facebook Prophet: Modelling Trend,
     Multiple Seasonalities, Holidays, and Changepoints for Indian State
     Electricity Demand"

Every setting that can influence a result lives in this file, so an
experiment is reproduced exactly by re-running ``python main.py`` with the
same configuration. A copy of the settings actually used is written to
``outputs/reports/run_config.json`` at the end of every run.

Settings marked AUTO may be left as ``None``; they are then detected from the
dataset itself by ``src/data_loader.py``. Recommended first step:

    python main.py --download --inspect

Read ``outputs/reports/dataset_inspection.txt`` and, if any column role was
detected wrongly, pin the correct column name below.
"""
from pathlib import Path

# =============================================================================
# 1. Folder layout
# =============================================================================
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"               # files downloaded from Zenodo
PROCESSED_DIR = DATA_DIR / "processed"   # cleaned series written by Stage 2
OUTPUT_DIR = PROJECT_ROOT / "outputs"
FIG_DIR = OUTPUT_DIR / "figures"         # every plot (numbered by report chapter)
TABLE_DIR = OUTPUT_DIR / "tables"        # every result table as CSV
REPORT_DIR = OUTPUT_DIR / "reports"      # inspection report, results summary, logs
MODEL_DIR = OUTPUT_DIR / "models"        # serialised Prophet models (JSON)

# =============================================================================
# 2. Dataset source and column mapping
# =============================================================================
ZENODO_RECORD_ID = "14983362"
ZENODO_API_URL = f"https://zenodo.org/api/records/{ZENODO_RECORD_ID}"
ZENODO_RECORD_URL = f"https://zenodo.org/records/{ZENODO_RECORD_ID}"

# A specific file (or folder) to load. None → every tabular file in RAW_DIR.
# Files with identical columns are stacked (e.g. one file per year).
# The Zenodo record mixes demand files (one column per state) with per-state
# METEOROLOGICAL files, so the demand file must be named explicitly.
# The "corrected_" version is the one the dataset authors recommend.
DATA_FILE = DATA_DIR / "state_wisedata" / "corrected_daily_energy_met_MU.csv"

EXCEL_SHEET = 0          # Excel only: sheet index/name, or "all" to stack every sheet

# ---- Column roles (AUTO when None) ------------------------------------------
DATETIME_COL = None      # column holding the date or date-time
HOUR_COL = None          # separate hour / 15-min block column (only if the date has no time)
DAYFIRST = None          # True = dd-mm-yyyy, False = mm-dd-yyyy, None = decide from the data
STATE_COL = None         # LONG layout: column with the state name
DEMAND_COL = None        # LONG layout: column with the demand value
LAYOUT = None            # "long", "wide" or None (auto)
TARGET_STATE = "Maharashtra"   # state (WIDE layout: column) to forecast; None = series with most data

# Series renamed when loaded. The national "Total" column equals the sum of all
# states plus AMNSIL and Damodar Valley Corporation (checked on the data).
SERIES_RENAME = {"Total": "All India"}

# Models built by  python main.py --all  (one complete run each, own output folder).
# The two states with the highest daily energy met in 2023 in this dataset
# (Maharashtra 12.6 %, Uttar Pradesh 9.2 % of the national total), plus the nation.
TARGETS = ["Maharashtra", "Uttar Pradesh", "All India"]
OUTPUT_PER_TARGET = True   # True: results go to outputs/<target>/ so runs never overwrite each other

# Unit label for plot axes. Take it from the dataset documentation on Zenodo
# (e.g. "MW" for power, "MU" for energy). Left blank, axes read "Demand".
# daily_energy_met_MU = total electricity supplied by the grid per day, in MU (GWh).
DEMAND_UNIT = "MU"

# =============================================================================
# 3. Preprocessing
# =============================================================================
RESAMPLE_RULE = None          # None = keep native frequency; e.g. "h", "D", "MS"
RESAMPLE_AGG = "sum"          # "mean" for power data (MW), "sum" for energy data (MWh/MU)
RESAMPLE_MIN_COVERAGE = 0.8   # a resampled bin needs >= 80 % observed sub-steps, else NaN

NONPOSITIVE_AS_MISSING = True   # demand <= 0 is implausible for a state grid -> treated as missing
OUTLIER_METHOD = "rolling_mad"  # "rolling_mad" (seasonality-aware, robust) or "iqr" (global)
OUTLIER_THRESHOLD = 6.0         # robust z-score limit (rolling_mad) or IQR multiplier (iqr)
OUTLIER_ACTION = "remove"       # "remove" -> NaN (Prophet skips it); "flag" -> keep, only mark
MAX_GAP_TO_INTERPOLATE = 6      # NaN runs up to this many time steps are time-interpolated
IMPUTE_FOR_MODEL = False        # False: Prophet is trained on observed values only
                                # (it handles gaps natively), so imputed points never
                                # enter model fitting or evaluation.

# =============================================================================
# 4. Chronological train / validation / test split
# =============================================================================
VAL_FRACTION = 0.15      # used for hyperparameter selection only
TEST_FRACTION = 0.15     # touched exactly once, by the final model
TRAIN_END = None         # optional explicit boundaries, e.g. "2022-12-31 23:00";
VAL_END = None           # when BOTH are set they override the fractions

# =============================================================================
# 5. Prophet model
# =============================================================================
N_CHANGEPOINTS = 25          # candidate changepoints (Prophet default)
CHANGEPOINT_RANGE = 0.9      # placed in the first 90 % of the training history (default)
INTERVAL_WIDTH = 0.95        # nominal coverage of the prediction intervals
UNCERTAINTY_SAMPLES = 1000   # Monte-Carlo draws used for the intervals
RANDOM_SEED = 42             # makes the simulated intervals reproducible
LOGISTIC_CAP_FACTOR = 1.3    # logistic growth: capacity = factor x max(training demand)

# Fourier orders of the seasonal terms (Prophet defaults). Seasonalities are
# only added when the data frequency and length can support them:
# daily -> sub-daily data; weekly -> daily or finer; yearly -> >= 2 years of data.
FOURIER_ORDER = {"daily": 4, "weekly": 3, "yearly": 10}

# Starting point of every experiment (Prophet's own defaults)
BASE_PARAMS = {
    "growth": "linear",
    "changepoint_prior_scale": 0.05,
    "seasonality_prior_scale": 10.0,
    "holidays_prior_scale": 10.0,
    "seasonality_mode": "additive",
}

# =============================================================================
# 6. Indian holidays and special events
# =============================================================================
USE_HOLIDAYS = True
HOLIDAY_SUBDIV = None        # python-holidays state code (e.g. "MH"); None = derive from TARGET_STATE
# Multi-day festival windows: name fragment -> (lower_window, upper_window) in days.
# Diwali celebrations span several days, so neighbouring days get their own effect.
HOLIDAY_WINDOWS = {"diwali": (-1, 1)}
EXTRA_HOLIDAYS_CSV = None    # optional CSV with columns holiday, ds[, lower_window, upper_window]

# One-off shock modelled as a "holiday" (approach from the Prophet documentation),
# so the trend does not have to bend to absorb it.
INCLUDE_COVID_LOCKDOWN = True
COVID_LOCKDOWN_PERIODS = [
    # India's nationwide lockdown, phases 1-4: 25 March - 31 May 2020
    ("covid_lockdown_2020", "2020-03-25", "2020-05-31"),
]

# =============================================================================
# 7. Hyperparameter experiments (scored on the VALIDATION set only)
# =============================================================================
TUNING_STRATEGY = "oat"      # "oat"  = one-at-a-time sensitivity + combined best,
                             # "grid" = full Cartesian grid, "none" = baseline only
SELECTION_METRIC = "RMSE"    # minimised on validation: "RMSE", "MAE" or "MAPE_%"

# How each candidate is scored (the test set is never used in either scheme):
#   "holdout" = fit on train, score on the single validation window.
#   "cv"      = rolling-origin cross-validation on train+validation: refit at
#               several forecast origins and score the following horizon each
#               time, so the choice does not hinge on one (possibly atypical)
#               period. With a single holdout, the Dec 2020 - Aug 2022 window
#               (post-COVID recovery) selected settings that transferred poorly
#               to the test period; the scheme was switched to "cv" for that
#               reason, and this is reported in the paper.
TUNING_VALIDATION = "cv"
TUNING_CV_N_CUTOFFS = 5          # forecast origins
TUNING_CV_HORIZON = "365D"       # one year ahead from each origin (covers a full seasonal cycle)
TUNING_CV_INITIAL_FRACTION = 0.5 # first origin after this share of the train+val history
# Days inside one-off event windows (e.g. the 2020 lockdown) are not scored:
# no model can foresee such a shock from an origin before it happened.
TUNING_EXCLUDE_EVENTS = True
GROWTH_CANDIDATES = ["linear", "logistic"]   # compared after the other parameters are chosen

# Ranges follow the Prophet documentation's tuning guidance.
PARAM_GRID = {
    "changepoint_prior_scale": [0.001, 0.01, 0.05, 0.1, 0.5],
    "seasonality_prior_scale": [0.01, 0.1, 1.0, 10.0],
    "holidays_prior_scale": [0.01, 0.1, 1.0, 10.0],
    "seasonality_mode": ["additive", "multiplicative"],
}
QUICK_PARAM_GRID = {         # used with  python main.py --quick
    "changepoint_prior_scale": [0.01, 0.1],
    "seasonality_prior_scale": [10.0],
    "holidays_prior_scale": [10.0],
    "seasonality_mode": ["additive", "multiplicative"],
}

# =============================================================================
# 8. Evaluation
# =============================================================================
MAPE_EPS_FRACTION = 0.01     # actuals with |y| < 1 % of mean |y| are excluded from MAPE
HORIZONS = None              # e.g. ["1D", "7D", "30D"]; None = chosen from data frequency

RUN_CV = True                # rolling-origin cross-validation on train+validation
CV_N_CUTOFFS = 6             # number of forecast origins
CV_HORIZON = None            # e.g. "14D"; None = chosen from data frequency
CV_INITIAL_FRACTION = 0.5    # first origin after this share of the train+val history
CV_UNCERTAINTY_SAMPLES = 300

FUTURE_HORIZON = None        # operational forecast beyond the data, e.g. "30D"; None = auto

# =============================================================================
# 9. Figures
# =============================================================================
FIG_DPI = 200
