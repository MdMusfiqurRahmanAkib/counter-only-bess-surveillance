"""Stage 3: rolling-origin next-day forecasting of daily charge and discharge.

Regimes
  A  unit-specific model, trained on the unit alone; until the unit has COLD_START_MIN_DAYS active
     day-resolved training days it is forecast by persistence (cold-start rule)
  B  pooled model over all units, with unit indicators
  C  zero-shot leave-one-unit-out model, trained on the other units without unit indicators
Baselines: persistence and the seven-day seasonal naive forecast.

Training and evaluation use the active window only; plateau targets are excluded from training
and from evaluation. Refits every FORECAST_STEP_DAYS days from FORECAST_START.

Usage: python stage3_forecasting.py            (all experiments used in the paper)
Outputs: forecasts/fc_<variant>_<target>_<regime>_<nmin>.pkl
"""

import sys

import numpy as np
import pandas as pd

from settings import OUT, FORECAST_START, FORECAST_STEP_DAYS, COLD_START_MIN_DAYS
from common import make_models, families

(OUT / "forecasts").mkdir(exist_ok=True)


def run(feat, target, exp, nmin):
    fam = families(feat)
    all_cols = [c for v in fam.values() for c in v]
    no_id = [c for k, v in fam.items() if k != "UnitID" for c in v]
    units = sorted(feat.Unit.unique())
    src = "Ec" if target == "y_Ec" else "Ed"
    act = feat[(feat.Active == 1) & feat[target].notna()]
    start = pd.Timestamp(FORECAST_START)

    def frame(te, p, model, fb=0):
        return pd.DataFrame(
            {
                "Date": te.Date.values + np.timedelta64(1, "D"),
                "Unit": te.Unit.values,
                "Model": model,
                "y": te[target].values,
                "yhat": p,
                "yPlateau": te.yPlateau.values,
                "Fallback": fb,
            }
        )

    out = []
    if exp == "Base":
        te = act[act.Date >= start]
        return pd.concat(
            [frame(te, te[src].values, "Persistence"), frame(te, te[f"{src}_lag6"].values, "SeasonalNaive7")]
        )
    d0 = start
    while d0 <= feat.Date.max():
        d1 = d0 + pd.Timedelta(days=FORECAST_STEP_DAYS)
        te_all = act[(act.Date >= d0) & (act.Date < d1)]
        hist = act[(act.Date + pd.Timedelta(days=1) < d0) & (act.yPlateau == 0)]
        for name in make_models():
            if exp == "B":
                m = make_models()[name].fit(hist[all_cols], hist[target])
                out.append(frame(te_all, np.clip(m.predict(te_all[all_cols]), 0, None), name))
                continue
            for u in units:
                te = te_all[te_all.Unit == u]
                if len(te) == 0:
                    continue
                tr = hist[hist.Unit == u] if exp == "A" else hist[hist.Unit != u]
                if exp == "A" and len(tr) < nmin:
                    out.append(frame(te, te[src].values, name, 1))
                    continue
                m = make_models()[name].fit(tr[no_id], tr[target])
                out.append(frame(te, np.clip(m.predict(te[no_id]), 0, None), name))
        d0 = d1
    return pd.concat(out, ignore_index=True)


if __name__ == "__main__":
    feats = {"R": pd.read_pickle(OUT / "feat.pkl"), "M": pd.read_pickle(OUT / "feat_masked.pkl")}
    plan = [("R", t, e, COLD_START_MIN_DAYS) for t in ("y_Ec", "y_Ed") for e in ("Base", "A", "B", "C")]
    plan += [("R", t, "A", n) for t in ("y_Ec", "y_Ed") for n in (14, 60)]
    plan += [("M", t, "B", COLD_START_MIN_DAYS) for t in ("y_Ec", "y_Ed")]
    for var, target, exp, nmin in plan:
        P = run(feats[var], target, exp, nmin)
        P = P.assign(Exp=exp if exp != "Base" else "Baseline", Target=target, Var=var, NMIN=nmin)
        P.to_pickle(OUT / "forecasts" / f"fc_{var}_{target}_{exp}_{nmin}.pkl")
        print(var, target, exp, nmin, P.shape, flush=True)
