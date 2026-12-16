"""Paths and fixed settings shared by all stages.

The input file is chosen in this order:
  1. the path in the environment variable BESS_DATA, if set;
  2. data/Bhatiary_PV_BESS_Dataset_2024-05_to_2026-08.xlsx, if present (field record, not distributed);
  3. data/synthetic_counters.csv (synthetic stand-in shipped with the repository).
"""

import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(os.environ.get("BESS_OUT", ROOT / "outputs"))
FIELD_FILE = ROOT / "data" / "Bhatiary_PV_BESS_Dataset_2024-05_to_2026-08.xlsx"
SYNTHETIC_FILE = ROOT / "data" / "synthetic_counters.csv"


def data_file():
    if os.environ.get("BESS_DATA"):
        return pathlib.Path(os.environ["BESS_DATA"])
    return FIELD_FILE if FIELD_FILE.exists() else SYNTHETIC_FILE


SEED = 42  # model fitting
FORECAST_START = "2026-02-28"  # first feature date of the forecast test period (first target 1 March 2026)
FORECAST_STEP_DAYS = 31  # refit interval of the rolling-origin evaluation
RISK_FORECAST_START = "2024-08-01"  # first block of the out-of-sample pooled forecasts used by the risk index
RISK_FORECAST_STEP_DAYS = 30
COLD_START_MIN_DAYS = 30  # active training days before a unit-specific model replaces persistence
INJECTION_RUNS = int(os.environ.get("BESS_INJECTION_RUNS", 30))
INJECTION_PLACEMENT_SEED0 = 1000  # run r uses default_rng(1000 + r) for event placement
INJECTION_MODEL_SEED0 = 42  # run r fits models with seed 42 + r


def ensure_dirs():
    for d in ("tables", "figures", "tables_tex", "injection"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    return OUT
