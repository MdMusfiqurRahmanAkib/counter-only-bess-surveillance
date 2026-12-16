"""Stage 5b: detectability of throughput trends from monthly counters.

Linear throughput fades of 0 to 30 % per year are superimposed on circular block-bootstrap replicates of
each unit's monthly mean daily throughput, and the rejection rate of the Hamed-Rao Mann-Kendall test
(decreasing trend, alpha = 0.05) is recorded (600 replicates).

Reference setting: 3-month blocks (tables/T_trend_power.csv).
Sensitivity: block lengths of 2, 3, 4 and 6 months, on the observed series and after removal of the
Theil-Sen trend (tables/T_power_sensitivity.csv).
"""

import warnings

warnings.filterwarnings("ignore", category=RuntimeWarning)
import numpy as np
import pandas as pd
import pymannkendall as mk
from scipy import stats

from settings import OUT

REPLICATES = 600


def power(y, rate, block, rng):
    n = len(y)
    t = np.arange(n)
    hits = 0
    for _ in range(REPLICATES):
        idx = np.concatenate([np.arange(s, s + block) % n for s in rng.integers(0, n, int(np.ceil(n / block)))])[:n]
        r = mk.hamed_rao_modification_test(y[idx] * (1 - rate / 100 * t / 12))
        hits += r.p < 0.05 and r.trend == "decreasing"
    return hits / REPLICATES


if __name__ == "__main__":
    M = pd.read_csv(OUT / "tables/T_monthly.csv")
    rng = np.random.default_rng(42)
    rows = [
        dict(Unit=u, FadePctYr=rate, Power=power(g["T"].to_numpy(), rate, 3, rng))
        for u, g in M.groupby("Unit")
        for rate in (0, 5, 10, 15, 20, 30)
    ]
    P = pd.DataFrame(rows)
    P.to_csv(OUT / "tables/T_trend_power.csv", index=False)
    print(P.pivot(index="FadePctYr", columns="Unit", values="Power"))

    rng = np.random.default_rng(7)
    rows = []
    for u, g in M.groupby("Unit"):
        y0 = g["T"].to_numpy()
        t = np.arange(len(y0))
        detrended = y0 - stats.theilslopes(y0).slope * (t - t.mean())
        for series, y in (("as observed", y0), ("detrended", detrended)):
            for block in (2, 3, 4, 6):
                for rate in (0, 5, 10, 15, 20, 25, 30):
                    rows.append(
                        dict(Unit=u, Series=series, Block=block, FadePctYr=rate, Power=power(y, rate, block, rng))
                    )
    S = pd.DataFrame(rows)
    S.to_csv(OUT / "tables/T_power_sensitivity.csv", index=False)
    print(S.pivot_table(index=["Series", "Block"], columns=["Unit", "FadePctYr"], values="Power").round(2).to_string())
