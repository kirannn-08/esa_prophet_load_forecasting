"""
holidays_india.py — Stage 4: Indian holiday and special-event calendar
======================================================================
Builds the custom holiday DataFrame that Prophet uses for the h(t) term:

    holiday | ds | lower_window | upper_window | scope

* national  — gazetted national holidays and festivals from the maintained
              open-source ``holidays`` package (Republic Day, Holi, Diwali,
              Eid, Dussehra, …). Festival dates follow the lunar calendar and
              change every year, which is why they are taken from a library
              rather than typed by hand.
* regional  — extra holidays of the target state, when the state can be
              mapped to a ``holidays`` subdivision code (e.g. Maharashtra -> MH).
* event     — one-off shocks such as the 2020 COVID-19 lockdown (optional).
* custom    — rows from config.EXTRA_HOLIDAYS_CSV (optional).

Prophet gives every holiday name (and every day offset inside its window)
its own coefficient, shrunk towards zero by ``holidays_prior_scale``.
"""
from __future__ import annotations

import re

import pandas as pd

import config
from src.utils import get_logger, save_table

log = get_logger()

# State name -> candidate subdivision codes. Codes differ between versions of
# the holidays package (e.g. Odisha OR/OD, Telangana TS/TG), so the first code
# supported by the INSTALLED version is used.
STATE_SUBDIV_CANDIDATES = {
    "andhra pradesh": ["AP"], "arunachal pradesh": ["AR"], "assam": ["AS"], "bihar": ["BR"],
    "chhattisgarh": ["CG", "CT"], "goa": ["GA"], "gujarat": ["GJ"], "haryana": ["HR"],
    "himachal pradesh": ["HP"], "jharkhand": ["JH"], "karnataka": ["KA"], "kerala": ["KL"],
    "madhya pradesh": ["MP"], "maharashtra": ["MH"], "manipur": ["MN"], "meghalaya": ["ML"],
    "mizoram": ["MZ"], "nagaland": ["NL"], "odisha": ["OD", "OR"], "orissa": ["OD", "OR"],
    "punjab": ["PB"], "rajasthan": ["RJ"], "sikkim": ["SK"], "tamil nadu": ["TN"],
    "telangana": ["TS", "TG"], "tripura": ["TR"], "uttar pradesh": ["UP"],
    "uttarakhand": ["UK", "UT"], "uttaranchal": ["UK", "UT"], "west bengal": ["WB"],
    "delhi": ["DL"], "jammu and kashmir": ["JK"], "jammu kashmir": ["JK"], "ladakh": ["LA"],
    "puducherry": ["PY"], "pondicherry": ["PY"], "chandigarh": ["CH"],
}


def normalise_name(name: str) -> str:
    """'Diwali (Deepavali) (estimated)' -> 'diwali_deepavali' (stable across years)."""
    name = re.sub(r"\((?:[^)]*estimated[^)]*)\)", "", str(name), flags=re.I).replace("*", "")
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def resolve_subdivision(state: str | None) -> str | None:
    """Map a state name (or code) to a subdivision code supported by the installed package."""
    import holidays

    if config.HOLIDAY_SUBDIV:
        return config.HOLIDAY_SUBDIV
    if not state:
        return None
    supported = set(getattr(holidays.India, "subdivisions", ()) or ())
    if str(state).upper() in supported:              # dataset already uses codes
        return str(state).upper()
    key = " ".join(re.sub(r"[^a-z]", " ", str(state).lower()).split())
    for name, codes in sorted(STATE_SUBDIV_CANDIDATES.items(), key=lambda kv: -len(kv[0])):
        if name == key or name in key:
            code = next((c for c in codes if c in supported), None)
            if code is None:
                log.warning("State '%s' has no subdivision in this holidays version; national only.", state)
            return code
    log.info("'%s' is not an Indian state name -> national holidays only.", state)
    return None


def _calendar_rows(cal, scope: str) -> list[dict]:
    rows = []
    for day, names in sorted(cal.items()):
        for nm in str(names).split(";"):          # several holidays on one date are joined by ';'
            nm = normalise_name(nm)
            if nm:
                rows.append({"holiday": nm, "ds": pd.Timestamp(day), "scope": scope})
    return rows


def build_holiday_frame(start: pd.Timestamp, end: pd.Timestamp, state: str | None = None) -> pd.DataFrame:
    """Holiday DataFrame covering [start, end] (end should include the forecast horizon)."""
    import holidays

    years = list(range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1))
    rows = _calendar_rows(holidays.country_holidays("IN", years=years), "national")

    code = resolve_subdivision(state)
    if code:
        national = {(r["ds"], r["holiday"]) for r in rows}
        regional = [r for r in _calendar_rows(holidays.country_holidays("IN", subdiv=code, years=years),
                                              "regional") if (r["ds"], r["holiday"]) not in national]
        rows += regional
        log.info("Regional calendar %s added %d extra holiday dates", code, len(regional))

    df = pd.DataFrame(rows)
    df["lower_window"], df["upper_window"] = 0, 0
    for fragment, (lo, up) in config.HOLIDAY_WINDOWS.items():
        hit = df["holiday"].str.contains(fragment, regex=False)
        df.loc[hit, ["lower_window", "upper_window"]] = [lo, up]

    # one-off events, e.g. the 2020 lockdown, as one multi-day "holiday"
    events = []
    if config.INCLUDE_COVID_LOCKDOWN:
        for name, a, b in config.COVID_LOCKDOWN_PERIODS:
            a, b = pd.Timestamp(a), pd.Timestamp(b)
            if b >= start and a <= end:
                events.append({"holiday": name, "ds": a, "scope": "event",
                               "lower_window": 0, "upper_window": int((b - a).days)})
    if config.EXTRA_HOLIDAYS_CSV:
        extra = pd.read_csv(config.EXTRA_HOLIDAYS_CSV, parse_dates=["ds"])
        extra["holiday"] = extra["holiday"].map(normalise_name)
        for col in ("lower_window", "upper_window"):
            extra[col] = extra.get(col, 0)
        extra["scope"] = "custom"
        events += extra[["holiday", "ds", "lower_window", "upper_window", "scope"]].to_dict("records")
    if events:
        df = pd.concat([df, pd.DataFrame(events)], ignore_index=True)

    lo_bound = pd.Timestamp(start).normalize() - pd.Timedelta(days=1)
    df = df[(df["ds"] >= lo_bound) & (df["ds"] <= pd.Timestamp(end))]
    df = df.drop_duplicates(["holiday", "ds"]).sort_values("ds").reset_index(drop=True)
    df[["lower_window", "upper_window"]] = df[["lower_window", "upper_window"]].astype(int)
    log.info("Holiday frame: %d rows, %d distinct holidays/events (%s)", len(df), df["holiday"].nunique(),
             ", ".join(f"{k}={v}" for k, v in df["scope"].value_counts().items()))

    summary = (df.groupby(["holiday", "scope"])
                 .agg(occurrences=("ds", "size"), first=("ds", "min"), last=("ds", "max"),
                      lower_window=("lower_window", "first"), upper_window=("upper_window", "first"))
                 .reset_index().sort_values(["scope", "holiday"]))
    save_table(summary, 4, "holiday_calendar",
               "Indian holidays and events supplied to Prophet (from the holidays package and config).")
    df.to_csv(config.TABLE_DIR / "holiday_dates_full.csv", index=False)
    return df


def prophet_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Only the columns Prophet expects."""
    return df[["holiday", "ds", "lower_window", "upper_window"]].copy()
