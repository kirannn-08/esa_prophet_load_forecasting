"""
splitting.py — Stage 5: chronological train / validation / test split
=====================================================================
Electricity demand is a time series: tomorrow's load depends on today's.
A random split would put future observations into the training set and let
the model "see" the period it is asked to forecast (data leakage), giving
optimistic errors that a load dispatch centre could never achieve.

The split is therefore strictly chronological:

    |------------- train -------------|--- validation ---|----- test -----|
      fit candidate models               choose            evaluate once
                                         hyperparameters   (final model)

* Hyperparameters are chosen on VALIDATION only.
* The chosen model is refitted on TRAIN + VALIDATION and evaluated ONCE on TEST.
* Rolling-origin cross-validation (evaluation.py) also uses train+validation only.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

import config
from src.utils import get_logger, save_table

log = get_logger()


@dataclass
class Split:
    train: pd.DataFrame
    val: pd.DataFrame
    test: pd.DataFrame

    @property
    def train_val(self) -> pd.DataFrame:
        return pd.concat([self.train, self.val], ignore_index=True)


def chronological_split(df: pd.DataFrame) -> Split:
    """Split the regular-grid series (ds, y) by time, never by random sampling."""
    data = df[["ds", "y"]].sort_values("ds").reset_index(drop=True)

    if config.TRAIN_END and config.VAL_END:          # explicit calendar boundaries
        t_end, v_end = pd.Timestamp(config.TRAIN_END), pd.Timestamp(config.VAL_END)
        train = data[data["ds"] <= t_end]
        val = data[(data["ds"] > t_end) & (data["ds"] <= v_end)]
        test = data[data["ds"] > v_end]
    else:                                            # fractions of the (regular) time grid
        n = len(data)
        n_test = int(round(n * config.TEST_FRACTION))
        n_val = int(round(n * config.VAL_FRACTION))
        train = data.iloc[: n - n_val - n_test]
        val = data.iloc[n - n_val - n_test: n - n_test]
        test = data.iloc[n - n_test:]

    split = Split(train.reset_index(drop=True), val.reset_index(drop=True), test.reset_index(drop=True))
    for name, part in (("train", split.train), ("validation", split.val), ("test", split.test)):
        if part["y"].notna().sum() < 10:
            raise ValueError(f"The {name} set has fewer than 10 observed values; adjust the split settings.")
    # guarantee strict time ordering -> no overlap, no leakage
    assert split.train["ds"].max() < split.val["ds"].min() < split.val["ds"].max() < split.test["ds"].min()
    log.info("Split  train %s → %s | val %s → %s | test %s → %s",
             split.train.ds.min(), split.train.ds.max(), split.val.ds.min(), split.val.ds.max(),
             split.test.ds.min(), split.test.ds.max())
    save_table(split_table(split), 5, "data_split", "Chronological train / validation / test partition.")
    return split


def split_table(split: Split) -> pd.DataFrame:
    rows = []
    for name, part in (("Train", split.train), ("Validation", split.val), ("Test", split.test)):
        rows.append({"subset": name, "start": part["ds"].min(), "end": part["ds"].max(),
                     "time_steps": len(part), "observed_values": int(part["y"].notna().sum()),
                     "days": round((part["ds"].max() - part["ds"].min()) / pd.Timedelta(days=1), 1)})
    return pd.DataFrame(rows)
