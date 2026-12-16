"""Stage 5: regime changes, degradation trends, TreeSHAP attribution and feature-family ablation.

Usage: python stage5_regimes_trends.py {cp|deg|shap|abl}
  cp    PELT change points (RBF cost, minimum segment 14 days, penalties 5, 10, 20) on the standardised pair
        (7-day mean throughput, 30-day energy-return ratio) of the unmasked active record, and a permutation test
        (5000 random date sets) of consensus days within +-14 days of the breaks
  deg   monthly indicators (months with >= 25 active days), Hamed-Rao Mann-Kendall test and Theil-Sen slope
  shap  exact TreeSHAP of pooled LightGBM models trained on active days before the forecast test period
  abl   cumulative feature-family ablation of a pooled LightGBM model under the rolling origin (active window)
"""

import warnings

warnings.filterwarnings("ignore", category=RuntimeWarning)
import sys
import json
import numpy as np
import pandas as pd
import ruptures as rpt
import pymannkendall as mk
import lightgbm as lgb
from scipy import stats
from sklearn.preprocessing import StandardScaler
from settings import OUT, SEED, FORECAST_START
from common import families

feat = pd.read_pickle(OUT / "feat.pkl")
feat = feat[feat.Active == 1].copy()  # every analysis of this stage uses the active window only
det = pd.read_pickle(OUT / "detections.pkl")
FAM = families(feat)
UNITS = sorted(feat.Unit.unique())
part = sys.argv[1]

if part == "cp":
    rows, conv, sens = [], [], []
    rng = np.random.default_rng(SEED)
    for u in UNITS:
        f = feat[(feat.Unit == u) & (feat.Active == 1)].reset_index(drop=True)
        sig = f[["T_mean7", "ERR_30"]].ffill().bfill().fillna(0).to_numpy()
        s = StandardScaler().fit_transform(sig)
        n = len(s)
        for pen in (5, 10, 20):
            b = rpt.Pelt(model="rbf", min_size=14).fit(s).predict(pen=pen)
            sens.append(dict(Unit=u, Penalty=pen, ChangePoints=len(b) - 1))
        bk = rpt.Pelt(model="rbf", min_size=14).fit(s).predict(pen=10)[:-1]
        d = det[det.Unit == u].reset_index(drop=True)
        cons = d.Consensus.to_numpy()

        def cnt(idx):
            return np.array([cons[max(0, i - 14) : i + 15].sum() for i in idx])

        obs = cnt(bk) if len(bk) else np.array([])
        for i, c in zip(bk, obs):
            rows.append(dict(Unit=u, Date=f.Date[i].date().isoformat(), Index=int(i), ConsensusPM14=int(c)))
        if len(bk):
            null = np.array([cnt(rng.integers(14, n - 14, len(bk))).mean() for _ in range(5000)])
            conv.append(
                dict(
                    Unit=u,
                    nCP=len(bk),
                    MeanObs=obs.mean(),
                    MeanNull=null.mean(),
                    p=(1 + (null >= obs.mean()).sum()) / 5001,
                )
            )
    pd.DataFrame(rows).to_csv(OUT / "tables/T_changepoints.csv", index=False)
    pd.DataFrame(conv).to_csv(OUT / "tables/T_cp_convergence.csv", index=False)
    pd.DataFrame(sens).to_csv(OUT / "tables/T_cp_sensitivity.csv", index=False)
    print(pd.DataFrame(rows))
    print(pd.DataFrame(conv))
    print(pd.DataFrame(sens).pivot(index="Unit", columns="Penalty", values="ChangePoints"))

if part == "deg":
    rows, mon = [], []
    for u in UNITS[:2]:
        f = feat[(feat.Unit == u) & (feat.Active == 1)].copy()
        f["M"] = f.Date.dt.to_period("M")
        g = f.groupby("M").agg(
            n=("Ec", "size"),
            Ec=("Ec", "sum"),
            Ed=("Ed", "sum"),
            T=("T", "mean"),
            Idle=("Idle", "mean"),
            CV=("T", lambda x: x.std() / (x.mean() + 1e-3)),
        )
        g = g[g.n >= 25]
        g["ERR"] = g.Ed / g.Ec
        g["Unit"] = u
        mon.append(g.reset_index())
        for ind in ("ERR", "T", "Idle", "CV"):
            y = g[ind].to_numpy()
            r = mk.hamed_rao_modification_test(y)
            ts = stats.theilslopes(y)
            rows.append(
                dict(
                    Unit=u,
                    Indicator=ind,
                    Months=len(y),
                    Trend=r.trend,
                    Tau=r.Tau,
                    Z=r.z,
                    p=r.p,
                    SenSlope=ts.slope,
                    CI_lo=ts.low_slope,
                    CI_hi=ts.high_slope,
                    Mean=y.mean(),
                    RelSlopePctYr=12 * 100 * ts.slope / y.mean(),
                )
            )
    pd.DataFrame(rows).to_csv(OUT / "tables/T_degradation.csv", index=False)
    pd.concat(mon).to_csv(OUT / "tables/T_monthly.csv", index=False)
    print(pd.DataFrame(rows).round(4).to_string())

if part == "shap":
    import shap

    cols = [c for v in FAM.values() for c in v]
    out = {}
    for tg in ("y_Ec", "y_Ed"):
        tr = feat[(feat.Date < FORECAST_START) & feat[tg].notna() & (feat.yPlateau == 0)]
        te = feat[(feat.Date >= FORECAST_START) & feat[tg].notna() & (feat.yPlateau == 0)]
        m = lgb.LGBMRegressor(
            n_estimators=400,
            learning_rate=0.03,
            num_leaves=15,
            max_depth=5,
            min_child_samples=15,
            subsample=0.85,
            subsample_freq=1,
            colsample_bytree=0.7,
            reg_lambda=1.0,
            random_state=SEED,
            verbosity=-1,
            n_jobs=1,
        ).fit(tr[cols], tr[tg])
        ex = shap.TreeExplainer(m)
        sv = ex.shap_values(te[cols])
        np.save(OUT / f"shap_{tg}.npy", sv)
        te[cols + ["Unit", "Date"]].to_pickle(OUT / f"shapX_{tg}.pkl")
        imp = pd.Series(np.abs(sv).mean(0), index=cols).sort_values(ascending=False)
        fam = {k: float(imp[v].sum()) for k, v in FAM.items()}
        tot = sum(fam.values())
        out[tg] = dict(
            top=imp.head(15).round(4).to_dict(),
            family={k: v / tot for k, v in fam.items()},
            base=float(np.atleast_1d(ex.expected_value)[0]),
        )
        print(tg, imp.head(12).round(3).to_dict())
        print({k: round(v / tot, 3) for k, v in fam.items()})
    json.dump(out, open(OUT / "shap_summary.json", "w"), indent=1)

if part == "abl":
    order = ["Level", "Balance", "Rolling", "Lag", "Variability", "Calendar", "UnitID"]
    rows = []
    START = pd.Timestamp(FORECAST_START)
    for tg in ("y_Ec", "y_Ed"):
        for k in range(1, len(order) + 1):
            cols = [c for o in order[:k] for c in FAM[o]]
            P = []
            d0 = START
            while d0 <= feat.Date.max():
                d1 = d0 + pd.Timedelta(days=31)
                tr = feat[(feat.Date + pd.Timedelta(days=1) < d0) & feat[tg].notna() & (feat.yPlateau == 0)]
                te = feat[(feat.Date >= d0) & (feat.Date < d1) & feat[tg].notna() & (feat.yPlateau == 0)]
                m = lgb.LGBMRegressor(
                    n_estimators=300,
                    learning_rate=0.04,
                    num_leaves=15,
                    max_depth=5,
                    min_child_samples=15,
                    subsample=0.85,
                    subsample_freq=1,
                    colsample_bytree=0.7,
                    random_state=SEED,
                    verbosity=-1,
                    n_jobs=1,
                ).fit(tr[cols], tr[tg])
                P.append(
                    pd.DataFrame({"Unit": te.Unit.values, "e": te[tg].values - np.clip(m.predict(te[cols]), 0, None)})
                )
                d0 = d1
            P = pd.concat(P)
            for u, g in P.groupby("Unit"):
                rows.append(
                    dict(
                        Target=tg,
                        Config="+".join(order[:k]) if k == 1 else "+" + order[k - 1],
                        Step=k,
                        Unit=u,
                        RMSE=np.sqrt((g.e**2).mean()),
                        nFeat=len(cols),
                    )
                )
    R = pd.DataFrame(rows)
    R.to_csv(OUT / "tables/T_ablation.csv", index=False)
    print(R.pivot_table(index=["Target", "Step", "Config", "nFeat"], columns="Unit", values="RMSE").round(3))
