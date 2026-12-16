"""Write docs/FEATURES.md: name, family and definition of each of the 157 features."""

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
import pandas as pd
from common import build_features, families

SIG = {"Ec": "daily charge E_c", "Ed": "daily discharge E_d", "T": "daily throughput T = E_c + E_d"}
STAT = {
    "mean": "rolling mean",
    "std": "rolling standard deviation",
    "med": "rolling median",
    "max": "rolling maximum",
    "min": "rolling minimum",
    "cv": "rolling coefficient of variation (std / (|mean| + 0.001))",
    "mad": "rolling median absolute deviation",
    "iqr": "rolling interquartile range",
    "ent": "rolling histogram entropy (8 bins, bits)",
}
FIXED = {
    "Ec": "daily charge energy E_c(t), kWh",
    "Ed": "daily discharge energy E_d(t), kWh",
    "T": "throughput E_c(t) + E_d(t), kWh",
    "Net": "net energy E_c(t) - E_d(t), kWh",
    "Idle": "1 if E_c(t) = E_d(t) = 0",
    "CumT": "cumulative throughput since the start of the record, kWh",
    "Age": "days since commissioning (-1 before commissioning)",
    "ERR_7": "7-day energy-return ratio sum(E_d)/sum(E_c), evaluated when sum(E_c) >= 0.5 kWh, clipped to [0, 3]",
    "ERR_30": "30-day energy-return ratio, evaluated when sum(E_c) >= 2.14 kWh, clipped to [0, 3]",
    "IdleStreak": "current run length of idle days",
    "IdleRate30": "share of idle days in the last 30 days",
    "dow": "day of week (0 = Monday)",
    "month": "calendar month",
    "doy_sin": "sin(2 pi day-of-year / 365.25)",
    "doy_cos": "cos(2 pi day-of-year / 365.25)",
    "weekend": "1 for Friday to Sunday",
}


def define(c):
    if c in FIXED:
        return FIXED[c]
    if c.startswith("is_"):
        return f"indicator of unit {c[3:]}"
    m = re.match(r"(Ec|Ed|T)_(mean|std|med|max|min|cv|mad|iqr|ent)(\d+)$", c)
    if m:
        return f"{STAT[m.group(2)]} of {SIG[m.group(1)]} over the last {m.group(3)} days (including day t)"
    m = re.match(r"(Ec|Ed|T)_ewm(\d+)$", c)
    if m:
        return f"exponentially weighted mean of {SIG[m.group(1)]}, span {m.group(2)} days"
    m = re.match(r"(Ec|Ed|T)_slope(\d+)$", c)
    if m:
        return f"least-squares slope of {SIG[m.group(1)]} over the last {m.group(2)} days, kWh per day"
    m = re.match(r"(Ec|Ed|T)_lag(\d+)$", c)
    if m:
        return f"{SIG[m.group(1)]} {m.group(2)} days earlier"
    raise ValueError(c)


if __name__ == "__main__":
    d = pd.date_range("2024-01-01", periods=40)
    raw = pd.concat([pd.DataFrame({"Date": d, "Unit": u, "Ec": 1.0, "Ed": 0.5}) for u in ("U1", "U2", "U3")])
    feat = build_features(raw, {u: d[0] for u in ("U1", "U2", "U3")})
    fam = families(feat)
    lines = [
        "# Feature dictionary",
        "",
        "All windows end at day t and use only observations up to and including t. Rolling statistics require at least",
        "two observations (four for the variability family, seven or ten for the 14- and 30-day slopes).",
        "",
        "| # | Feature | Family | Definition |",
        "|---|---|---|---|",
    ]
    k = 0
    for f, cols in fam.items():
        for c in cols:
            k += 1
            lines.append(f"| {k} | `{c}` | {f} | {define(c)} |")
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "FEATURES.md").write_text("\n".join(lines) + "\n")
    print(k, "features written")
