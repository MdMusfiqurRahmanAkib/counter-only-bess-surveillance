"""Stage 4: controlled fault-injection benchmark.

Each Monte Carlo run perturbs copies of the two units with the longest day-resolved histories
(U1 and U2) at the counter level and recomputes features, plateau mask, detectors, pooled forecasts
and the risk index end to end. Archetypes (counter-level signatures):
  F1  progressive throughput fade: Ec and Ed scaled linearly over 14 days to 1 - delta, delta ~ U(0.35, 0.55)
  F2  telemetry dropout: Ec = Ed = 0 for 3 to 6 days
  F3  single-day spike: Ec and Ed multiplied by U(2.5, 4.0)
  F4  energy-return collapse: Ed reduced by U(60, 80) % for 10 days at unchanged Ec
Placement: up to two events of each archetype per unit and run, onset at least 60 days after
commissioning and at least 20 days before the end of the record, events at least 30 days apart,
no plateau day from 7 days before to 3 days after an event; up to 500 random onsets per event,
an event that cannot be placed is omitted. Cumulative registers are rebuilt from the perturbed values.

Variants stored per run: R (retrospective plateau mask, as reported), P (online plateau mask),
M (mask-aware feature map).

Usage: python stage4_fault_injection.py [first_run last_run_exclusive]
Outputs: injection/day_<run>.pkl (day-level flags, scores and labels), injection/ev_<run>.pkl (events)
"""

import json
import sys
import time

import numpy as np
import pandas as pd

from settings import (
    OUT,
    INJECTION_RUNS,
    INJECTION_PLACEMENT_SEED0,
    INJECTION_MODEL_SEED0,
    RISK_FORECAST_START,
    RISK_FORECAST_STEP_DAYS,
)
from common import (
    build_unit_features,
    build_unit_features_masked,
    detect_unit,
    risk_index,
    plateau_flags,
    pooled_throughput_forecast,
)

TYPES = ["F1", "F2", "F3", "F4"]
GRACE, BUFFER = 3, 7  # detection grace after an event; recovery buffer excluded from normal days
TARGET_UNITS = ("U1", "U2")
KEEP = [
    "Date",
    "Unit",
    "Hampel",
    "IQR",
    "IForest",
    "LOF",
    "Majority",
    "Consensus",
    "Strong",
    "Votes",
    "Avail",
    "Hampel_score",
    "IQR_score",
    "IForest_score",
    "LOF_score",
    "Consensus_score",
    "Risk",
    "Plateau",
    "Online",
]


def inject(g, comm, rng, k_per_type=2, gap=30):
    """Perturb one unit's record; returns the perturbed copy and the table of placed events."""
    g = g.sort_values("Date").reset_index(drop=True).copy()
    idx0 = int(np.where(g.Date >= comm + pd.Timedelta(days=60))[0][0])
    idx1 = len(g) - 20
    pl = plateau_flags(g.Ec, g.Ed)
    types = TYPES * k_per_type
    rng.shuffle(types)
    ev, taken = [], []
    for t in types:
        L = {"F1": 14, "F2": int(rng.integers(3, 7)), "F3": 1, "F4": 10}[t]
        for _ in range(500):
            s = int(rng.integers(idx0, idx1 - L))
            if pl[max(0, s - 7) : s + L + 3].any():
                continue
            if all(s + L + gap <= a or s >= b + gap for a, b in taken):
                break
        else:
            continue
        taken.append((s, s + L))
        sev = None
        if t == "F1":
            sev = float(rng.uniform(0.35, 0.55))
            m = 1 - sev * np.linspace(1 / L, 1, L)
            g.loc[s : s + L - 1, "Ec"] *= m
            g.loc[s : s + L - 1, "Ed"] *= m
        elif t == "F2":
            g.loc[s : s + L - 1, ["Ec", "Ed"]] = 0.0
        elif t == "F3":
            sev = float(rng.uniform(2.5, 4.0))
            g.loc[s, ["Ec", "Ed"]] *= sev
        else:
            sev = float(rng.uniform(0.6, 0.8))
            g.loc[s : s + L - 1, "Ed"] *= 1 - sev
        ev.append(dict(Type=t, Onset=g.Date[s], Length=L, Severity=sev, s=s))
    g["EcTot"] = g.Ec.cumsum()
    g["EdTot"] = g.Ed.cumsum()
    return g, pd.DataFrame(ev)


def label(r, ev):
    """Event-day labels, detection windows (event plus grace) and post-event buffers."""
    lab = np.zeros(len(r), int)
    win = np.full(len(r), -1)
    excl = np.zeros(len(r), bool)
    for k, e in ev.iterrows():
        end = e.Onset + pd.Timedelta(days=int(e.Length) - 1)
        w1 = end + pd.Timedelta(days=GRACE)
        lab[((r.Date >= e.Onset) & (r.Date <= end)).values] = 1
        win[((r.Date >= e.Onset) & (r.Date <= w1)).values] = k
        excl |= ((r.Date > end) & (r.Date <= w1 + pd.Timedelta(days=BUFFER))).values
    return lab, win, excl


def monitor(feat, fc, u, mode, seed):
    f = feat[feat.Unit == u]
    d = detect_unit(f, mode=mode, seed=seed)
    rr = risk_index(d, f, fc[fc.Unit == u], mask_col="Online" if mode == "prosp" else "Plateau")
    d["Risk"] = rr["Risk"].values
    return d


if __name__ == "__main__":
    r0, r1 = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, INJECTION_RUNS)
    (OUT / "injection").mkdir(exist_ok=True)
    raw = pd.read_pickle(OUT / "raw.pkl")
    comm = {k: pd.Timestamp(v) for k, v in json.load(open(OUT / "commissioning.json")).items()}
    units = sorted(raw.Unit.unique())
    for run in range(r0, r1):
        t0 = time.time()
        rng = np.random.default_rng(INJECTION_PLACEMENT_SEED0 + run)
        seed = INJECTION_MODEL_SEED0 + run
        inj, evs = {}, {}
        for u in TARGET_UNITS:
            inj[u], evs[u] = inject(raw[raw.Unit == u], comm[u], rng)
        src = {u: inj.get(u, raw[raw.Unit == u]) for u in units}
        out, evrows = [], []
        for var, builder in (("R", build_unit_features), ("M", build_unit_features_masked)):
            feat = pd.concat([builder(src[u], comm[u]) for u in units], ignore_index=True)
            for u in units:
                feat[f"is_{u}"] = (feat.Unit == u).astype(int)
            fc = pooled_throughput_forecast(feat, RISK_FORECAST_START, RISK_FORECAST_STEP_DAYS, seed=seed)
            modes = (("R", "retro"), ("P", "prosp")) if var == "R" else (("M", "retro"),)
            for name, mode in modes:
                for u in TARGET_UNITS:
                    d = monitor(feat, fc, u, mode, seed)[KEEP].copy()
                    lab, win, excl = label(d, evs[u])
                    d["lab"] = lab
                    d["win"] = win
                    d["excl"] = excl.astype(int)
                    d["Run"] = run
                    d["Variant"] = name
                    out.append(d)
        for u in TARGET_UNITS:
            e = evs[u].copy()
            e["evid"] = np.arange(len(e))
            e["Unit"] = u
            e["Run"] = run
            evrows.append(e)
        pd.concat(out).to_pickle(OUT / "injection" / f"day_{run}.pkl")
        pd.concat(evrows).to_pickle(OUT / "injection" / f"ev_{run}.pkl")
        print(run, f"{time.time() - t0:.0f}s", flush=True)
