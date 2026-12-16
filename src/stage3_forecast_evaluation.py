"""Stage 3b: forecast accuracy on day-resolved targets, Diebold-Mariano tests against persistence
(Harvey-Leybourne-Newbold correction) and Holm adjustment.

Holm adjustment is applied within each target over the unit x regime comparisons reported in the
forecasting table (best model per cell). Cold-start comparisons are reported for the most recently
commissioned unit.

Outputs: forecasts_all.pkl, tables/T_forecast.csv, tables/T_coldstart_pairs.csv
"""

import glob

import numpy as np
import pandas as pd
from scipy import stats

from settings import OUT


def dm_test(e1, e2, h=1):
    """Diebold-Mariano test on squared errors with the HLN small-sample correction; returns (statistic, p)."""
    d = e1**2 - e2**2
    n = len(d)
    g0 = np.var(d, ddof=0)
    if g0 == 0 or n < 3:
        return np.nan, np.nan
    s = d.mean() / np.sqrt(g0 / n) * np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    return s, 2 * stats.t.sf(abs(s), df=n - 1)


def holm(p):
    p = np.asarray(p, float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for k, i in enumerate(order):
        run = max(run, (m - k) * p[i])
        adj[i] = min(1.0, run)
    return adj


if __name__ == "__main__":
    P = pd.concat([pd.read_pickle(f) for f in glob.glob(str(OUT / "forecasts" / "fc_*.pkl"))], ignore_index=True)
    P = P[P.yPlateau == 0]
    P.to_pickle(OUT / "forecasts_all.pkl")
    base = P[(P.Exp == "Baseline") & (P.Var == "R")]
    rows = []
    for (var, nmin), Q in P[P.Exp != "Baseline"].groupby(["Var", "NMIN"]):
        Q = pd.concat([Q, base.assign(Var=var, NMIN=nmin)])
        for (tg, u), G in Q.groupby(["Target", "Unit"]):
            per = G[(G.Exp == "Baseline") & (G.Model == "Persistence")]
            rmse_p = np.sqrt(((per.y - per.yhat) ** 2).mean())
            for (ex, m), g in G.groupby(["Exp", "Model"]):
                e = g.y - g.yhat
                mg = per.merge(g, on="Date", suffixes=("_p", ""))
                s, p = dm_test((mg.y - mg.yhat).values, (mg.y_p - mg.yhat_p).values)
                rmse = np.sqrt((e**2).mean())
                rows.append(
                    dict(
                        Var=var,
                        NMIN=nmin,
                        Target=tg,
                        Unit=u,
                        Exp=ex,
                        Model=m,
                        N=len(g),
                        MAE=e.abs().mean(),
                        RMSE=rmse,
                        Skill=1 - rmse / rmse_p,
                        DM=s,
                        DM_p=p,
                        FallbackDays=int(g.Fallback.sum()),
                    )
                )
    R = pd.DataFrame(rows)
    for _, G in R[R.Exp.isin(["A", "B", "C"])].groupby(["Var", "NMIN", "Target"]):
        best = G.loc[G.groupby(["Unit", "Exp"]).RMSE.idxmin()]
        R.loc[best.index, "Best"] = 1
        R.loc[best.index, "DM_p_Holm"] = holm(best.DM_p.fillna(1).values)
    R.to_csv(OUT / "tables/T_forecast.csv", index=False)

    # cold start: most recently commissioned unit
    new_unit = sorted(P.Unit.unique())[-1]
    rows = []
    for (var, nmin), Q in P[(P.Unit == new_unit) & (P.Exp != "Baseline")].groupby(["Var", "NMIN"]):
        Q = pd.concat([Q, base[base.Unit == new_unit]])
        for tg in ("y_Ec", "y_Ed"):
            g = Q[Q.Target == tg]
            ser = lambda ex, m: g[(g.Exp == ex) & (g.Model == m)].set_index("Date")
            for a, b in [
                (("A", "ExtraTrees"), ("Baseline", "Persistence")),
                (("B", "ExtraTrees"), ("Baseline", "Persistence")),
                (("C", "ExtraTrees"), ("Baseline", "Persistence")),
                (("B", "ExtraTrees"), ("A", "ExtraTrees")),
            ]:
                j = ser(*a).join(ser(*b), lsuffix="_a", rsuffix="_b", how="inner")
                if len(j) == 0:
                    continue
                s, p = dm_test((j.y_a - j.yhat_a).values, (j.y_b - j.yhat_b).values)
                rows.append(
                    dict(
                        Unit=new_unit,
                        Var=var,
                        NMIN=nmin,
                        Target=tg,
                        A="/".join(a),
                        B="/".join(b),
                        N=len(j),
                        RMSE_A=np.sqrt(((j.y_a - j.yhat_a) ** 2).mean()),
                        RMSE_B=np.sqrt(((j.y_b - j.yhat_b) ** 2).mean()),
                        DM=s,
                        p=p,
                    )
                )
    pd.DataFrame(rows).to_csv(OUT / "tables/T_coldstart_pairs.csv", index=False)
    x = R[(R.Var == "R") & (R.NMIN == 30) & (R.Best == 1)]
    print(
        x[["Target", "Unit", "Exp", "Model", "N", "RMSE", "Skill", "DM_p", "DM_p_Holm", "FallbackDays"]]
        .round(4)
        .to_string()
    )
