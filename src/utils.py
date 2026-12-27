"""
utils.py — shared helpers
=========================
Logging, output folders, figure/table saving with automatic chapter-wise
numbering (Fig. 3.1, 3.2 …, Table 6.1 …) and a small, dependency-free
DataFrame -> Markdown converter used by the auto-generated results report.
"""
from __future__ import annotations

import json
import logging
import re
import time
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write figures straight to files; no display window needed
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

import config  # noqa: E402

LOGGER_NAME = "esa_prophet"

# Prophet / cmdstanpy log every optimisation run; keep only real warnings.
# 'prophet.plot' only complains that the optional plotly package is missing.
# cmdstanpy only installs its own INFO handler if the logger has none, so a
# NullHandler added here (before the first fit) keeps it quiet.
logging.getLogger("cmdstanpy").addHandler(logging.NullHandler())
logging.getLogger("cmdstanpy").setLevel(logging.WARNING)
logging.getLogger("prophet").setLevel(logging.WARNING)
logging.getLogger("prophet.plot").setLevel(logging.CRITICAL)

# Every figure / table saved during a run is registered here, so an index
# with numbers and captions can be written for the term paper at the end.
FIGURES: list[dict] = []
TABLES: list[dict] = []
_fig_count: dict[int, int] = defaultdict(int)
_tab_count: dict[int, int] = defaultdict(int)


# -----------------------------------------------------------------------------
# Logging
# -----------------------------------------------------------------------------
def get_logger() -> logging.Logger:
    """Return the project logger (configured on first call)."""
    logger = logging.getLogger(LOGGER_NAME)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s", "%H:%M:%S"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


def add_file_log(path: Path) -> None:
    """Mirror the console log to a file so every run leaves an audit trail."""
    handler = logging.FileHandler(path, mode="w", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s"))
    get_logger().addHandler(handler)


@contextmanager
def stage(title: str):
    """Log the start, end and duration of one pipeline stage."""
    log = get_logger()
    log.info("=" * 72)
    log.info(title)
    log.info("=" * 72)
    t0 = time.perf_counter()
    yield
    log.info("%s — done in %.1f s", title.split("·")[0].strip(), time.perf_counter() - t0)


# -----------------------------------------------------------------------------
# Folders and plotting style
# -----------------------------------------------------------------------------
def set_output_dir(root: Path) -> None:
    """Point every output folder (figures, tables, reports, models) at a new root."""
    config.OUTPUT_DIR = Path(root)
    config.FIG_DIR = config.OUTPUT_DIR / "figures"
    config.TABLE_DIR = config.OUTPUT_DIR / "tables"
    config.REPORT_DIR = config.OUTPUT_DIR / "reports"
    config.MODEL_DIR = config.OUTPUT_DIR / "models"


def ensure_dirs() -> None:
    """Create every output folder used by the pipeline."""
    for d in (config.RAW_DIR, config.PROCESSED_DIR, config.FIG_DIR,
              config.TABLE_DIR, config.REPORT_DIR, config.MODEL_DIR):
        Path(d).mkdir(parents=True, exist_ok=True)


def set_plot_style() -> None:
    """One consistent, print-friendly style for every figure of the report."""
    sns.set_theme(style="whitegrid", context="paper", font_scale=1.15)
    plt.rcParams.update({
        "figure.dpi": 100,
        "savefig.dpi": config.FIG_DPI,
        "savefig.bbox": "tight",
        "axes.titleweight": "bold",
        "axes.titlesize": 12,
        "legend.frameon": True,
        "legend.framealpha": 0.9,
    })


def demand_label() -> str:
    """Y-axis label including the unit set in config.DEMAND_UNIT."""
    return f"Demand ({config.DEMAND_UNIT})" if config.DEMAND_UNIT else "Demand"


def selection_label() -> str:
    """Name of the model-selection scheme, for figure/table captions."""
    return "rolling-origin CV" if config.TUNING_VALIDATION == "cv" else "validation"


def slugify(text: str) -> str:
    """'Tamil Nadu' -> 'tamil_nadu' (safe for file names)."""
    return re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_") or "series"


# -----------------------------------------------------------------------------
# Saving figures and tables with report numbering
# -----------------------------------------------------------------------------
def save_fig(fig, chapter: int, name: str, caption: str) -> Path:
    """Save a figure as  fig_<chapter>_<nn>_<name>.png  and register its caption.

    Numbers are assigned per chapter in the order figures are produced, so
    the file name, the index and the report all use the same "Fig. 3.4".
    """
    _fig_count[chapter] += 1
    n = _fig_count[chapter]
    path = Path(config.FIG_DIR) / f"fig_{chapter}_{n:02d}_{name}.png"
    fig.savefig(path)
    plt.close(fig)
    FIGURES.append({"number": f"Fig. {chapter}.{n}", "file": path.name, "caption": caption})
    get_logger().info("Fig. %-5s -> %s", f"{chapter}.{n}", path.name)
    return path


def save_table(df: pd.DataFrame, chapter: int, name: str, caption: str, index: bool = False) -> Path:
    """Save a table as CSV ( table_<chapter>_<nn>_<name>.csv ) and register its caption."""
    _tab_count[chapter] += 1
    n = _tab_count[chapter]
    path = Path(config.TABLE_DIR) / f"table_{chapter}_{n:02d}_{name}.csv"
    df.to_csv(path, index=index)
    TABLES.append({"number": f"Table {chapter}.{n}", "file": path.name, "caption": caption})
    get_logger().info("Table %-5s -> %s", f"{chapter}.{n}", path.name)
    return path


def write_indexes() -> None:
    """Write figure_index.md and table_index.md (number | file | caption)."""
    for items, fname, title in ((FIGURES, "figure_index.md", "Figures"),
                                (TABLES, "table_index.md", "Tables")):
        lines = [f"# {title} generated by this run", "", "| Number | File | Caption |", "|---|---|---|"]
        lines += [f"| {i['number']} | {i['file']} | {i['caption']} |" for i in items]
        (Path(config.REPORT_DIR) / fname).write_text("\n".join(lines) + "\n", encoding="utf-8")


def save_json(obj, path: Path) -> None:
    """JSON dump that tolerates Timestamps, Paths and NumPy scalars."""
    def _default(o):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        return str(o)
    Path(path).write_text(json.dumps(obj, indent=2, default=_default), encoding="utf-8")


# -----------------------------------------------------------------------------
# Number formatting and Markdown tables
# -----------------------------------------------------------------------------
def fmt_num(v) -> str:
    """Human-readable formatting used in Markdown tables and report sentences."""
    if v is None:
        return "–"
    if isinstance(v, (bool, np.bool_)):
        return "yes" if v else "no"
    if isinstance(v, (int, np.integer)):
        return f"{int(v):,}"
    if isinstance(v, (float, np.floating)):
        if not np.isfinite(v):
            return "–"
        a = abs(v)
        if a >= 1000:
            return f"{v:,.1f}"
        if a >= 1:
            return f"{v:.3f}"
        if a == 0:
            return "0"
        return f"{v:.4g}"
    if isinstance(v, pd.Timestamp):
        return v.strftime("%Y-%m-%d %H:%M") if (v.hour or v.minute) else v.strftime("%Y-%m-%d")
    return str(v)


def df_to_markdown(df: pd.DataFrame, index: bool = False) -> str:
    """Convert a DataFrame to a GitHub-style Markdown table (no extra packages)."""
    d = df.reset_index() if index else df
    header = "| " + " | ".join(map(str, d.columns)) + " |"
    sep = "|" + "|".join(["---"] * len(d.columns)) + "|"
    rows = ["| " + " | ".join(fmt_num(v) for v in row) + " |" for row in d.itertuples(index=False)]
    return "\n".join([header, sep, *rows])
