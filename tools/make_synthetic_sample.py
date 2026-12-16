"""Generate a synthetic counter dataset with the structure of the vendor-portal export.

The field record analysed in the paper cannot be redistributed. This script produces a
stand-in file with the same columns, calendar span and qualitative features (staggered
commissioning, seasonal charge, outage-driven zero-inflated discharge, idle days and
month-long constant-value plateaus), so that the complete pipeline can be executed end to
end. The values are drawn from simple parametric processes chosen by hand; they are not
derived from, and do not reproduce, the field data. Results obtained from this file will
differ from those reported in the paper.

Usage
-----
    python tools/make_synthetic_sample.py            # writes data/synthetic_counters.csv
"""

import pathlib
import numpy as np
import pandas as pd

SEED = 2024
START, END = "2024-05-01", "2026-08-31"

# Per-unit settings: commissioning date, mean daily charge on active days (kWh),
# typical discharge per outage day (kWh), and months registered as constant-value plateaus.
UNITS = {
    "SYN-UNIT-A": dict(comm="2024-05-20", charge=2.7, discharge=1.6, plateaus=["2025-02", "2025-09"]),
    "SYN-UNIT-B": dict(
        comm="2024-10-05",
        charge=3.6,
        discharge=1.1,
        plateaus=["2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12", "2026-01"],
    ),
    "SYN-UNIT-C": dict(comm="2026-05-28", charge=3.3, discharge=0.9, plateaus=[]),
}


def simulate_unit(dates, cfg, rng):
    n = len(dates)
    doy = dates.dayofyear.to_numpy()
    # Seasonal factor: lower charge in the monsoon months (June to September).
    season = 1.0 - 0.25 * np.exp(-0.5 * ((doy - 210) / 35.0) ** 2)
    # Slowly varying operating level (AR(1) on the log scale).
    level = np.zeros(n)
    for t in range(1, n):
        level[t] = 0.97 * level[t - 1] + rng.normal(0, 0.06)
    ec = cfg["charge"] * season * np.exp(level) * rng.lognormal(0.0, 0.45, n)
    # Outage-driven discharge: an outage occurs with a seasonal probability.
    p_out = 0.35 + 0.25 * np.exp(-0.5 * ((doy - 180) / 40.0) ** 2)
    outage = rng.random(n) < p_out
    ed = np.where(outage, rng.gamma(1.6, cfg["discharge"] / 1.6, n), 0.0)
    # Occasional idle days.
    idle = rng.random(n) < 0.004
    ec[idle] = 0.0
    ed[idle] = 0.0
    active = dates >= pd.Timestamp(cfg["comm"])
    ec[~active] = 0.0
    ed[~active] = 0.0
    ec, ed = np.round(ec, 1), np.round(ed, 1)
    # Month-level registration: every day of a plateau month carries the monthly mean.
    month = dates.to_period("M").astype(str)
    for m in cfg["plateaus"]:
        sel = (month == m) & active
        if sel.any():
            ec[sel] = np.round(ec[sel].mean(), 2)
            ed[sel] = np.round(ed[sel].mean(), 2)
    return ec, ed


def main():
    rng = np.random.default_rng(SEED)
    dates = pd.date_range(START, END, freq="D")
    frames = []
    for device, cfg in UNITS.items():
        ec, ed = simulate_unit(dates, cfg, rng)
        frames.append(
            pd.DataFrame(
                {
                    "Date": dates,
                    "Device_ID": device,
                    "eChargeToday_kWh": ec,
                    "eDischargeToday_kWh": ed,
                    "eChargeTotal_kWh": np.round(np.cumsum(ec), 2),
                    "eDischargeTotal_kWh": np.round(np.cumsum(ed), 2),
                }
            )
        )
    out = pathlib.Path(__file__).resolve().parents[1] / "data" / "synthetic_counters.csv"
    pd.concat(frames, ignore_index=True).to_csv(out, index=False, date_format="%Y-%m-%d")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
