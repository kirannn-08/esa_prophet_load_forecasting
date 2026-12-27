"""
data_loader.py — Stage 1: dataset acquisition, inspection and loading
=====================================================================
1. ``download_from_zenodo``  downloads every file of Zenodo record 14983362
   through the public Zenodo REST API, verifies MD5 checksums and unzips
   archives. The record metadata is kept for the dataset citation.
2. ``inspect_dataset``       documents the raw files BEFORE any modelling
   decision is taken: columns, dtypes, detected column roles, states,
   period covered, time spacing and missing values.
   Output: outputs/reports/dataset_inspection.txt and Table 3.1.
3. ``load_dataset``          converts the raw files, whatever their layout,
   into one tidy table with the columns   ds | state | value.

Nothing about the dataset is hard-coded. Column roles are detected from
column names and contents and every detection can be overridden in config.py.

Supported layouts
-----------------
* LONG : one row per (timestamp, state)  -> e.g.  Date | State | Demand
* WIDE : one column per state            -> e.g.  Date | Hour | Maharashtra | Gujarat ...
* one file (or Excel sheet) per state    -> the file/sheet name becomes the state
Timestamps may be a single date-time column, a date column plus an hour or
15-minute block column (1-24, 0-23, 1-96, "00:00-01:00"), or Year/Month columns.
"""
from __future__ import annotations

import hashlib
import json
import re
import warnings
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

import config
from src.utils import get_logger, save_json, save_table

log = get_logger()

TABULAR_EXT = {".csv", ".tsv", ".txt", ".xlsx", ".xls", ".parquet"}
SOURCE = "__source__"  # helper column: the file or sheet each row came from

# Column-name fragments that hint at a column's role (matched case-insensitively)
DATETIME_HINTS = ("datetime", "timestamp", "date", "time", "period", "ds")
HOUR_HINTS = ("hour", "hr", "block", "slot", "interval")
STATE_HINTS = ("state", "region", "entity", "location", "area", "utility", "discom", "name")
DEMAND_HINTS = ("demand", "load", "consumption", "met", "requirement", "energy",
                "power", "mw", "mu", "value")
CALENDAR_COLS = {"year", "month", "day", "hour", "minute", "weekday", "dayofweek",
                 "day_of_week", "week", "quarter", "block", "slot"}
INDEX_LIKE = re.compile(r"^(unnamed.*|index|id|s_?no|sl_?no|sr_?no|serial.*)$")
TIME_OF_DAY_RE = re.compile(r"^\s*\d{1,2}:\d{2}")


@dataclass
class RawDataset:
    """Output of Stage 1."""
    tidy: pd.DataFrame        # ds | state | value — one row per raw observation
    roles: dict               # detected / configured column roles
    files: list[str]          # files that were read
    n_raw_rows: int           # rows before any cleaning
    n_bad_timestamps: int     # rows whose timestamp could not be parsed
    zenodo_meta: dict = field(default_factory=dict)


# =============================================================================
# Small helpers
# =============================================================================
def _norm(name) -> str:
    """'Peak Demand (MW)' -> 'peak_demand_mw'."""
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


def _has_hint(col, hints) -> bool:
    """True if a column name contains one of the hint words.

    Short hints (<= 3 characters, e.g. 'mw', 'mu', 'ds') must match a whole
    token so that 'mu' does not match 'Mumbai'; longer hints may match anywhere.
    """
    n = _norm(col)
    tokens = set(n.split("_"))
    return any((h in tokens) if len(h) <= 3 else (h in n) for h in hints)


def _is_text(s: pd.Series) -> bool:
    """Object or string dtype (pandas >= 3 uses a dedicated string dtype)."""
    return pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s)


def _to_numeric(s: pd.Series) -> pd.Series:
    """Numbers stored as text ('1,234.5', ' 980 ', '-') -> float; junk -> NaN."""
    if pd.api.types.is_numeric_dtype(s):
        return s.astype(float)
    cleaned = s.astype(str).str.replace(",", "", regex=False).str.strip()
    return pd.to_numeric(cleaned, errors="coerce")


def _is_numeric_like(s: pd.Series) -> bool:
    if pd.api.types.is_bool_dtype(s):
        return False
    if pd.api.types.is_numeric_dtype(s):
        return True
    if not _is_text(s) or s.notna().sum() == 0:
        return False
    return _to_numeric(s).notna().sum() >= 0.9 * s.notna().sum()


def _regularity(ts: pd.Series) -> float:
    """Share of time differences equal to the most common one (1.0 = perfectly regular)."""
    d = ts.dropna().drop_duplicates().sort_values().diff().dropna()
    return float(d.value_counts(normalize=True).iloc[0]) if len(d) else 0.0


def _mode_spacing(ts: pd.Series):
    d = ts.dropna().drop_duplicates().sort_values().diff().dropna()
    return d.mode().iloc[0] if len(d) else pd.NaT


# =============================================================================
# 1. Download from Zenodo
# =============================================================================
def _zenodo_file_entries(record: dict) -> list[dict]:
    """File descriptors of a Zenodo record (handles old and new API formats)."""
    files = record.get("files") or []
    if isinstance(files, dict):          # newer format: {"entries": {...}}
        files = files.get("entries", [])
        if isinstance(files, dict):
            files = list(files.values())
    return list(files)


def _md5(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _stream_download(urls: list[str], target: Path) -> None:
    """Download the first URL that returns file bytes (not a JSON metadata page)."""
    import requests

    for url in urls:
        if not url:
            continue
        with requests.get(url, stream=True, timeout=120) as r:
            if r.status_code != 200:
                continue
            is_json = "application/json" in r.headers.get("Content-Type", "")
            if is_json and target.suffix.lower() != ".json":
                continue  # this was the file's metadata endpoint -> try the next URL
            tmp = target.with_name(target.name + ".part")
            with open(tmp, "wb") as fh:
                for chunk in r.iter_content(1 << 20):
                    fh.write(chunk)
            tmp.replace(target)
            log.info("Downloaded %s (%.1f MB)", target.name, target.stat().st_size / 1e6)
            return
    raise RuntimeError(f"Could not download {target.name}; tried: {urls}")


def download_from_zenodo(overwrite: bool = False) -> list[Path]:
    """Download all files of the Zenodo record into config.RAW_DIR."""
    import requests

    dest = Path(config.RAW_DIR)
    dest.mkdir(parents=True, exist_ok=True)
    log.info("Querying Zenodo API: %s", config.ZENODO_API_URL)
    resp = requests.get(config.ZENODO_API_URL, timeout=60)
    resp.raise_for_status()
    record = resp.json()
    save_json(record, dest / "zenodo_record.json")   # raw metadata -> dataset citation

    entries = _zenodo_file_entries(record)
    if not entries:
        raise RuntimeError("The Zenodo record lists no files. Download them manually from "
                           f"{config.ZENODO_RECORD_URL} into {dest}")

    saved = []
    for entry in entries:
        name = entry.get("key") or entry.get("filename")
        links = entry.get("links", {})
        target = dest / name
        if target.exists() and not overwrite:
            log.info("Already present, skipping download: %s", name)
        else:
            _stream_download([links.get("content"), links.get("self"), links.get("download"),
                              f"{config.ZENODO_RECORD_URL}/files/{name}?download=1"], target)
        # Integrity check against the checksum published by Zenodo
        checksum = str(entry.get("checksum", ""))
        if checksum.startswith("md5:"):
            if _md5(target) != checksum.split(":", 1)[1]:
                raise RuntimeError(f"MD5 mismatch for {name}; delete it and download again.")
            log.info("MD5 checksum OK: %s", name)
        saved.append(target)
        if zipfile.is_zipfile(target):
            out = dest / target.stem
            with zipfile.ZipFile(target) as zf:
                zf.extractall(out)
            log.info("Extracted %s -> %s/", name, out.name)
    return saved


def read_zenodo_meta() -> dict:
    """Title, creators, DOI … of the record plus a ready IEEE-style dataset citation."""
    path = Path(config.RAW_DIR) / "zenodo_record.json"
    if not path.exists():
        return {}
    rec = json.loads(path.read_text(encoding="utf-8"))
    md = rec.get("metadata", {})
    creators = [c.get("name", "") for c in md.get("creators", [])]
    lic = md.get("license")
    meta = {
        "title": md.get("title", ""),
        "creators": creators,
        "publication_date": md.get("publication_date", ""),
        "doi": rec.get("doi") or md.get("doi", ""),
        "version": md.get("version", ""),
        "license": lic.get("id") if isinstance(lic, dict) else (lic or ""),
    }
    meta["ieee"] = _ieee_dataset_citation(meta)
    return meta


def _ieee_author(name: str) -> str:
    """'Surname, Given Names' -> 'G. N. Surname' (IEEE style)."""
    if "," in name:
        last, first = [p.strip() for p in name.split(",", 1)]
    else:
        parts = name.split()
        last, first = (parts[-1], " ".join(parts[:-1])) if parts else ("", "")
    initials = " ".join(f"{p[0]}." for p in re.split(r"[\s\-]+", first) if p)
    return f"{initials} {last}".strip()


def _ieee_dataset_citation(meta: dict) -> str:
    authors = [_ieee_author(n) for n in meta["creators"] if n]
    if len(authors) > 6:
        who = f"{authors[0]} et al."
    elif len(authors) == 2:
        who = f"{authors[0]} and {authors[1]}"
    elif len(authors) > 2:
        who = ", ".join(authors[:-1]) + ", and " + authors[-1]
    else:
        who = authors[0] if authors else "Anonymous"
    version = f", ver. {meta['version']}" if meta.get("version") else ""
    year = (meta.get("publication_date") or "")[:4]
    link = f"https://doi.org/{meta['doi']}" if meta.get("doi") else config.ZENODO_RECORD_URL
    return f'{who}, "{meta["title"]}," Zenodo{version}, {year}. [Online]. Available: {link}'


# =============================================================================
# 2. Reading files
# =============================================================================
def find_data_files() -> list[Path]:
    """Tabular files to load: config.DATA_FILE, or everything inside RAW_DIR."""
    root = Path(config.RAW_DIR)
    if config.DATA_FILE:
        p = Path(config.DATA_FILE)
        if p.is_file():
            return [p]
        if not p.is_dir():
            raise FileNotFoundError(f"config.DATA_FILE does not exist: {p}")
        root = p
    if not root.exists():
        return []
    for z in root.rglob("*.zip"):          # archives copied in by hand are unpacked once
        target = z.with_suffix("")
        if not target.exists():
            try:
                with zipfile.ZipFile(z) as zf:
                    zf.extractall(target)
                log.info("Extracted %s -> %s/", z.name, target.name)
            except zipfile.BadZipFile:
                log.warning("Could not unzip %s (corrupt or incomplete download?)", z.name)
    return sorted(
        p for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in TABULAR_EXT
        and not p.name.startswith((".", "~$"))
        and not re.search(r"readme|licen[cs]e", p.name, re.I)   # documentation, not data
    )


def _tidy_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip column names, drop empty rows/columns and pure row-number columns."""
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(axis=1, how="all").dropna(axis=0, how="all")
    row_numbers = [c for c in df.columns
                   if INDEX_LIKE.match(_norm(c)) and pd.api.types.is_integer_dtype(df[c])
                   and df[c].is_monotonic_increasing]
    return df.drop(columns=row_numbers)


def read_table(path: Path) -> list[tuple[str, pd.DataFrame]]:
    """Read one file -> list of (table name, DataFrame). Excel may yield several sheets."""
    ext = path.suffix.lower()
    if ext in {".xlsx", ".xls"}:
        if config.EXCEL_SHEET == "all":
            sheets = pd.read_excel(path, sheet_name=None)
            tables = [(f"{path.stem}:{name}", df) for name, df in sheets.items()]
        else:
            tables = [(path.stem, pd.read_excel(path, sheet_name=config.EXCEL_SHEET))]
    elif ext == ".parquet":
        tables = [(path.stem, pd.read_parquet(path))]
    else:
        df = pd.read_csv(path, sep="\t" if ext == ".tsv" else ",", low_memory=False)
        if df.shape[1] == 1:   # wrong delimiter -> let the CSV sniffer decide (e.g. ';')
            df = pd.read_csv(path, sep=None, engine="python")
        tables = [(path.stem, df)]
    return [(name, _tidy_columns(df)) for name, df in tables]


def load_raw_tables(files: list[Path]) -> pd.DataFrame:
    """Read all files; stack them when they share the same columns."""
    frames = []
    for path in files:
        for name, df in read_table(path):
            if df.shape[0] < 10 or df.shape[1] < 2:
                log.info("Skipping '%s' (not a data table, shape %s)", name, df.shape)
                continue
            frames.append(df.assign(**{SOURCE: name}))
    if not frames:
        raise FileNotFoundError("No usable data tables found. Run  python main.py --download  "
                                f"or copy the Zenodo files into {config.RAW_DIR}")
    if len(frames) == 1:
        return frames[0]
    if all(set(f.columns) == set(frames[0].columns) for f in frames):
        log.info("Stacking %d tables with identical columns", len(frames))
        return pd.concat(frames, ignore_index=True)
    # Different columns = different kinds of table (e.g. the Zenodo record mixes demand files
    # with per-state weather files). Guessing could silently model the wrong variable, so stop.
    groups: dict = {}
    for f in frames:
        groups.setdefault(tuple(sorted(c for c in f.columns if c != SOURCE)), []).append(f[SOURCE].iloc[0])
    listing = "\n".join(f"  - {len(names)} table(s), e.g. {', '.join(names[:3])}: columns "
                         f"{', '.join(cols[:5])}{' …' if len(cols) > 5 else ''}" for cols, names in groups.items())
    raise ValueError("The data files have different columns, so it is unclear which one holds demand:\n"
                     f"{listing}\nSet config.DATA_FILE (or --data) to the demand file.")


# =============================================================================
# 3. Detecting column roles
# =============================================================================
def parse_datetime(values: pd.Series, dayfirst=None) -> tuple[pd.Series, bool | None]:
    """Parse a column to datetime. Returns (parsed values, dayfirst setting used).

    For ambiguous text dates (e.g. 03-04-2021) both conventions are tried and
    the one that parses more values and yields the most regular spacing wins.
    Numeric columns are accepted as yyyymmdd integers or Excel serial dates.
    Time-zone aware stamps are converted to Indian Standard Time and made naive
    (Prophet requires naive timestamps).
    """
    s = values
    used = None
    if pd.api.types.is_datetime64_any_dtype(s):
        out = pd.to_datetime(s)
    elif pd.api.types.is_numeric_dtype(s):
        v = s.dropna()
        if len(v) and v.between(19000101, 21001231).all():
            out = pd.to_datetime(s.astype("Int64").astype(str), format="%Y%m%d", errors="coerce")
        elif len(v) and v.between(20000, 80000).all():
            out = pd.to_datetime(s, unit="D", origin="1899-12-30", errors="coerce")  # Excel serial
        else:
            return pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]"), None
    else:
        text = s.astype(str).str.strip()
        best, best_score = None, None
        for first in ([dayfirst] if dayfirst is not None else [False, True]):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                parsed = pd.to_datetime(text, errors="coerce", dayfirst=first)
            score = (round(float(parsed.notna().mean()), 3), _regularity(parsed))
            if best_score is None or score > best_score:
                best, best_score, used = parsed, score, first
        out = best
    if getattr(out.dt, "tz", None) is not None:
        out = out.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    return out, used


def _looks_like_time_of_day(s: pd.Series) -> bool:
    """Hour numbers (0-23 / 1-24), block numbers (1-96) or 'HH:MM' strings."""
    v = s.dropna()
    if v.empty:
        return False
    if pd.api.types.is_numeric_dtype(v):
        return bool((v % 1 == 0).all() and v.min() >= 0 and v.max() <= 96 and v.nunique() >= 12)
    return float(v.astype(str).str.match(TIME_OF_DAY_RE).mean()) > 0.9


def _time_offsets(s: pd.Series) -> pd.Series:
    """Convert an hour / block / 'HH:MM' column to a Timedelta from midnight.

    Numbering is detected from the range: 1..24 or 1..96 is 1-based (block 1 =
    00:00-01:00 or 00:00-00:15), 0..23 is 0-based. For 'HH:MM-HH:MM' labels the
    START of the interval is used.
    """
    if pd.api.types.is_numeric_dtype(s):
        v = pd.to_numeric(s, errors="coerce")
        lo, hi = v.min(), v.max()
        minutes = 60 if hi <= 24 else (30 if hi <= 48 else 15)
        per_day = 1440 // minutes
        base = 1 if (lo >= 1 and hi == per_day) else 0
        return pd.to_timedelta((v - base) * minutes, unit="m")
    first = s.astype(str).str.extract(r"(\d{1,2}:\d{2})")[0]
    return pd.to_timedelta(first + ":00", errors="coerce")


def _datetime_priority(col) -> int:
    n = _norm(col)
    if "datetime" in n or "timestamp" in n:
        return 0
    if "date" in n:
        return 1
    if "time" in n:
        return 2
    return 3


def detect_roles(df: pd.DataFrame) -> dict:
    """Work out which column is the timestamp, the state, the demand, …"""
    roles = {"datetime": None, "dayfirst": None, "time_of_day": None, "year_month": None,
             "layout": None, "state": None, "value": None, "series": [], "other_numeric": []}
    cols = [c for c in df.columns if c != SOURCE]
    sample = df.iloc[:: max(1, len(df) // 5000)]   # evenly spread sample -> fast detection

    # ---- 1. date / date-time column ----------------------------------------
    if config.DATETIME_COL:
        roles["datetime"] = config.DATETIME_COL
        _, roles["dayfirst"] = parse_datetime(sample[config.DATETIME_COL], config.DAYFIRST)
    else:
        named = sorted((c for c in cols if _has_hint(c, DATETIME_HINTS) and not _has_hint(c, HOUR_HINTS)),
                       key=_datetime_priority)
        unnamed = [c for c in cols if c not in named and _is_text(sample[c])]
        for c in named + unnamed:
            parsed, first = parse_datetime(sample[c], config.DAYFIRST)
            # must parse almost everywhere AND span more than one calendar day
            if parsed.notna().mean() >= 0.9 and parsed.dt.normalize().nunique() > 1:
                roles["datetime"], roles["dayfirst"] = c, first
                break
    if roles["datetime"] is None:
        year = next((c for c in cols if _norm(c) == "year"), None)
        month = next((c for c in cols if _norm(c) == "month"), None)
        if not (year and month):
            raise ValueError("No date/time column detected; set config.DATETIME_COL.")
        roles["year_month"] = (year, month, next((c for c in cols if _norm(c) == "day"), None))

    # ---- 2. separate time-of-day column (only if the date carries no time) -
    dt_col = roles["datetime"]
    if config.HOUR_COL:
        roles["time_of_day"] = config.HOUR_COL
    elif dt_col:
        parsed, _ = parse_datetime(sample[dt_col], roles["dayfirst"])
        p = parsed.dropna()
        if not (p != p.dt.normalize()).any():
            for c in cols:
                if c != dt_col and (_has_hint(c, HOUR_HINTS) or "time" in _norm(c)) \
                        and _looks_like_time_of_day(sample[c]):
                    roles["time_of_day"] = c
                    break

    reserved = {c for c in [dt_col, roles["time_of_day"], SOURCE, *(roles["year_month"] or ())] if c}
    numeric = [c for c in cols if c not in reserved and _is_numeric_like(sample[c])
               and _norm(c) not in CALENDAR_COLS and not INDEX_LIKE.match(_norm(c))]

    # ---- 3. state column -> long layout ------------------------------------
    state = config.STATE_COL
    if state is None and config.LAYOUT != "wide":
        text = [c for c in cols if c not in reserved and c not in numeric and _is_text(sample[c])]
        text.sort(key=lambda c: 0 if "state" in _norm(c) else (1 if _has_hint(c, STATE_HINTS) else 2))
        state = next((c for c in text if 2 <= df[c].nunique() <= 500), None)
        if state is None and df[SOURCE].nunique() > 1 and len(numeric) == 1:
            state = SOURCE     # one file / sheet per state, file name = state name

    # ---- 4. demand column(s) -------------------------------------------------
    if state is not None:
        roles["layout"], roles["state"] = "long", state
        value = config.DEMAND_COL or next((c for c in numeric if _has_hint(c, DEMAND_HINTS)), None) \
            or (numeric[0] if numeric else None)
        if value is None:
            raise ValueError("No numeric demand column found; set config.DEMAND_COL.")
        roles["value"] = value
        roles["other_numeric"] = [c for c in numeric if c != value]
    else:
        if not numeric:
            raise ValueError("No numeric demand columns detected; check the inspection report.")
        roles["layout"], roles["series"] = "wide", numeric
    return roles


def build_tidy(df: pd.DataFrame, roles: dict) -> tuple[pd.DataFrame, int]:
    """Raw table -> tidy (ds, state, value). Returns (tidy, n_unparseable_timestamps)."""
    if roles["datetime"]:
        ds, _ = parse_datetime(df[roles["datetime"]], roles["dayfirst"])
        if roles["time_of_day"]:
            ds = ds.dt.normalize() + _time_offsets(df[roles["time_of_day"]])
    else:
        y, m, d = roles["year_month"]
        year = pd.to_numeric(df[y], errors="coerce").astype("Int64").astype(str)
        day = df[d].astype(str) if d else "1"
        ds = pd.to_datetime(year + "-" + df[m].astype(str) + "-" + day, errors="coerce")
    n_bad = int(ds.isna().sum())

    if roles["layout"] == "long":
        tidy = pd.DataFrame({"ds": ds,
                             "state": df[roles["state"]].astype(str).str.strip(),
                             "value": _to_numeric(df[roles["value"]])})
    else:
        wide = df[roles["series"]].apply(_to_numeric)
        wide.insert(0, "ds", ds)
        tidy = wide.melt(id_vars="ds", var_name="state", value_name="value")
    tidy = tidy.dropna(subset=["ds"]).reset_index(drop=True)
    tidy["ds"] = tidy["ds"].astype("datetime64[ns]")
    return tidy, n_bad


# =============================================================================
# 4. Public entry points
# =============================================================================
def load_dataset(files: list[Path] | None = None) -> RawDataset:
    """Read, detect roles and return the tidy dataset."""
    files = files or find_data_files()
    raw = load_raw_tables(files)
    roles = detect_roles(raw)
    tidy, n_bad = build_tidy(raw, roles)
    tidy["state"] = tidy["state"].replace(config.SERIES_RENAME)   # e.g. "Total" -> "All India"
    log.info("Loaded %s raw rows -> %s tidy observations, %d series (%s layout)",
             f"{len(raw):,}", f"{len(tidy):,}", tidy["state"].nunique(), roles["layout"])
    return RawDataset(tidy, roles, [str(f) for f in files], len(raw), n_bad, read_zenodo_meta())


def state_overview(tidy: pd.DataFrame) -> pd.DataFrame:
    """Per-state coverage table (Table 3.1)."""
    rows = []
    for state, g in tidy.groupby("state", sort=True):
        obs = g.dropna(subset=["value"])
        rows.append({
            "state": state,
            "first_timestamp": obs["ds"].min(),
            "last_timestamp": obs["ds"].max(),
            "rows": len(g),
            "observed_values": len(obs),
            "missing_values_%": round(100 * (1 - len(obs) / max(len(g), 1)), 2),
            "spacing": str(_mode_spacing(obs["ds"])),
            "mean": obs["value"].mean(),
            "max": obs["value"].max(),
        })
    return pd.DataFrame(rows)


def inspect_dataset(files: list[Path] | None = None) -> RawDataset:
    """Write a plain-text inspection report of the raw dataset and return it loaded."""
    files = files or find_data_files()
    if not files:
        raise FileNotFoundError(f"No data files in {config.RAW_DIR}; run with --download first.")
    lines = ["DATASET INSPECTION REPORT", "=" * 72]

    meta = read_zenodo_meta()
    if meta:
        lines += [f"Title       : {meta['title']}",
                  f"Creators    : {'; '.join(meta['creators'])}",
                  f"Published   : {meta['publication_date']}   Version: {meta['version'] or '–'}",
                  f"DOI         : {meta['doi'] or '–'}   License: {meta['license'] or '–'}",
                  "IEEE citation:", f"  {meta['ieee']}", ""]

    lines.append("FILES AND COLUMNS")
    for path in files:
        lines.append(f"- {path.name}  ({path.stat().st_size / 1e6:.2f} MB)")
        try:
            for name, df in read_table(path):
                lines.append(f"  table '{name}': {df.shape[0]:,} rows x {df.shape[1]} columns")
                for c in df.columns[:60]:
                    s = df[c]
                    examples = ", ".join(map(str, s.dropna().unique()[:3]))[:60]
                    lines.append(f"    {str(c):<34} {str(s.dtype):<14} non-null {s.notna().mean():7.1%}"
                                 f"  unique {s.nunique():>9,}  e.g. {examples}")
                if df.shape[1] > 60:
                    lines.append(f"    … {df.shape[1] - 60} more columns")
        except Exception as exc:  # report unreadable files instead of stopping
            lines.append(f"  could not read: {exc}")

    data = load_dataset(files)
    r = data.roles
    lines += ["", "DETECTED COLUMN ROLES (override in config.py if any is wrong)",
              f"  layout          : {r['layout']}",
              f"  datetime column : {r['datetime'] or r['year_month']}   dayfirst: {r['dayfirst']}",
              f"  time-of-day col : {r['time_of_day']}",
              f"  state column    : {r['state']}",
              f"  demand column   : {r['value']}",
              f"  other numeric   : {r['other_numeric']}",
              f"  series columns  : {r['series'][:30]}{' …' if len(r['series']) > 30 else ''}"]

    overview = state_overview(data.tidy)
    with pd.option_context("display.width", 200, "display.max_columns", 20, "display.max_rows", 200):
        lines += ["", f"STATES / SERIES FOUND: {len(overview)}", overview.to_string(index=False)]
    lines += ["",
              f"Overall period          : {data.tidy['ds'].min()}  ->  {data.tidy['ds'].max()}",
              f"Most common spacing     : {_mode_spacing(data.tidy['ds'])}",
              f"Unparseable timestamps  : {data.n_bad_timestamps:,} of {data.n_raw_rows:,} raw rows"]

    text = "\n".join(lines)
    out = Path(config.REPORT_DIR) / "dataset_inspection.txt"
    out.write_text(text + "\n", encoding="utf-8")
    print(text)
    log.info("Inspection report written to %s", out)
    save_table(overview, 3, "dataset_overview",
               "Coverage and basic statistics of every state/series in the raw Zenodo dataset.")
    return data
