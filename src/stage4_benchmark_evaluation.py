"""Stage 4b: scoring of the fault-injection benchmark.

Evaluation set: day-resolved active days on which all four detectors are defined.
  recall          detected events / placed events (an event is detected if an alarm falls in its window
                  extended by the three-day grace period)
  delay           onset to first alarm, detected events only
  FAR             alarms per 100 normal days (outside event windows and their seven-day buffers)
  ROC-AUC, PR-AUC event days against normal days, per run and unit
Matched operating points: thresholds of the continuous scores set to the pooled consensus FAR (recall at
matched FAR) or to the consensus recall (FAR at matched recall).
Uncertainty: cluster bootstrap (1000 resamples) over (unit, calendar month) blocks, which keeps together the
events and normal days that reuse the same part of the record across runs.

Outputs (tables/): T_injection_<variant>.csv, T_inj_auc_<variant>.csv, T_matched.csv, T_operating_curves.csv,
T_bootstrap_ci.csv; inj_events_<variant>.pkl, inj_far_<variant>.csv, inj_auc_runs_<variant>.csv
"""

import warnings

warnings.filterwarnings("ignore", category=RuntimeWarning)
import glob
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score
from settings import OUT

T_DIR = OUT / "tables"
D = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob(str(OUT / "injection" / "day_*.pkl")))], ignore_index=True)
E = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob(str(OUT / "injection" / "ev_*.pkl")))], ignore_index=True)
D["Risk40"] = (D.Risk >= 40).astype(int)
D["Risk60"] = (D.Risk >= 60).astype(int)
D["scored"] = D.Hampel_score.notna() & D.IForest_score.notna()
D["normal"] = D.scored & (D.lab == 0) & (D.excl == 0) & (D.win < 0)
METH = ["Hampel", "IQR", "IForest", "LOF", "Majority", "Consensus", "Strong", "Risk40", "Risk60"]
SCORES = ["Hampel_score", "IQR_score", "IForest_score", "LOF_score", "Votes", "Consensus_score", "Risk"]
E["Month"] = E.Onset.dt.to_period("M").astype(str)
E["cl"] = E.Unit + "|" + E.Month
D["cl"] = D.Unit + "|" + D.Date.dt.to_period("M").astype(str)
print("runs", D.Run.nunique(), "events", len(E), E.groupby(["Unit", "Type"]).size().unstack().to_dict())
out = {}
for var, V in D.groupby("Variant"):
    W = V[V.win >= 0]
    det = {m: W[W[m] == 1].sort_values("Date").groupby(["Run", "Unit", "win"]).Date.min() for m in METH}
    ev = E.set_index(["Run", "Unit", "evid"]).copy()
    for m in METH:
        hit = det[m].reindex(ev.index)
        ev[f"det_{m}"] = hit.notna().astype(int)
        ev[f"del_{m}"] = (hit - ev.Onset).dt.days
        ev[f"fade_{m}"] = np.where(
            (ev.Type == "F1") & hit.notna(), ev.Severity * np.minimum(ev[f"del_{m}"] + 1, ev.Length) / ev.Length, np.nan
        )
    for s in SCORES:
        ev[f"max_{s}"] = W.groupby(["Run", "Unit", "win"])[s].max().reindex(ev.index).values
    Nn = V[V.normal]
    far = Nn.groupby(["Run", "Unit"])[METH].mean() * 100
    rows = []
    for m in METH:
        r = dict(
            Method=m,
            **{t: ev.loc[ev.Type == t, f"det_{m}"].mean() for t in ("F1", "F2", "F3", "F4")},
            All=ev[f"det_{m}"].mean(),
            Delay=ev[f"del_{m}"].median(),
            FAR=far[m].mean(),
            FAR_sd=far[m].std(),
            FAR_pooled=Nn[m].mean() * 100,
            Fade=np.nanmedian(ev[f"fade_{m}"]),
            nDet=int(ev[f"det_{m}"].sum()),
        )
        rows.append(r)
    T = pd.DataFrame(rows).set_index("Method")
    auc = []
    for (run, u), g in V[V.scored & ((V.lab == 1) | V.normal)].groupby(["Run", "Unit"]):
        y = g.lab.values
        for s in SCORES:
            x = g[s].fillna(0).values
            auc.append(
                dict(Run=run, Unit=u, Score=s, ROC=roc_auc_score(y, x), PR=average_precision_score(y, x), Prev=y.mean())
            )
    A = pd.DataFrame(auc).groupby("Score")[["ROC", "PR", "Prev"]].agg(["mean", "std"])
    out[var] = (T, A, ev, Nn)
    ev.reset_index().to_pickle(OUT / f"inj_events_{var}.pkl")
    far.reset_index().to_csv(T_DIR / f"inj_far_{var}.csv", index=False)
    pd.DataFrame(auc).to_csv(T_DIR / f"inj_auc_runs_{var}.csv", index=False)
    T.to_csv(T_DIR / f"T_injection_{var}.csv")
    A.to_csv(T_DIR / f"T_inj_auc_{var}.csv")
    print("\n==", var, "normal days", len(Nn), "scored days", int(V.scored.sum()))
    print(T.round(3).to_string())
    print(A.round(3).to_string())

# matched operating points on the published configuration
T, A, ev, Nn = out["R"]
fstar = T.loc["Consensus", "FAR_pooled"]
rstar = T.loc["Consensus", "All"]


def at_far(s, f, evx=None, nn=None):
    evx = ev if evx is None else evx
    nn = Nn if nn is None else nn
    x = nn[s].fillna(-np.inf).values
    tau = np.quantile(x, 1 - f / 100, method="higher")
    return (evx[f"max_{s}"].fillna(-np.inf).values > tau).mean(), (x > tau).mean() * 100, tau


def at_rec(s, r, evx=None, nn=None):
    evx = ev if evx is None else evx
    nn = Nn if nn is None else nn
    m = evx[f"max_{s}"].fillna(-np.inf).values
    tau = np.quantile(m, 1 - r, method="lower")
    return (m > tau).mean(), (nn[s].fillna(-np.inf).values > tau).mean() * 100, tau


rows = []
for s in SCORES:
    rec_f, far_f, tf = at_far(s, fstar)
    rec_r, far_r, tr = at_rec(s, rstar)
    rows.append(
        dict(
            Score=s,
            RecallAtMatchedFAR=rec_f,
            FARrealised=far_f,
            Thr_F=tf,
            FARAtMatchedRecall=far_r,
            RecallRealised=rec_r,
            Thr_R=tr,
        )
    )
MT = pd.DataFrame(rows)
MT.to_csv(T_DIR / "T_matched.csv", index=False)
curves = []
for s_ in ("Hampel_score", "IQR_score", "LOF_score", "Consensus_score", "Risk"):
    for f in np.r_[np.linspace(0.25, 4, 16), np.linspace(4.5, 30, 52)]:
        rec, fr, tau = at_far(s_, f)
        curves.append(dict(Score=s_, FAR=fr, Recall=rec, Thr=tau))
pd.DataFrame(curves).to_csv(T_DIR / "T_operating_curves.csv", index=False)
print("\nmatched FAR", round(fstar, 3), "matched recall", round(rstar, 3))
print(MT.round(3).to_string())

# cluster bootstrap over (unit, calendar month) blocks
rng = np.random.default_rng(42)
B = 1000
ev = ev.reset_index()
cls = np.array(sorted(set(ev.cl) | set(Nn.cl)))
evg = {c: g for c, g in ev.groupby("cl")}
nng = {c: g for c, g in Nn.groupby("cl")}
bs = []
for b in range(B):
    pick = rng.choice(cls, len(cls), replace=True)
    eb = pd.concat([evg[c] for c in pick if c in evg])
    nb = pd.concat([nng[c] for c in pick if c in nng])
    r = {f"rec_{m}": eb[f"det_{m}"].mean() for m in ("Hampel", "IQR", "Majority", "Consensus", "Strong", "Risk40")}
    r.update({f"far_{m}": nb[m].mean() * 100 for m in ("Hampel", "IQR", "Majority", "Consensus", "Strong", "Risk40")})
    fs = nb.Consensus.mean() * 100
    for s in ("Hampel_score", "IQR_score", "LOF_score", "Consensus_score", "Risk"):
        r[f"mf_{s}"] = at_far(s, fs, eb, nb)[0]
    bs.append(r)
BS = pd.DataFrame(bs)
for m in ("Hampel", "IQR", "Majority", "Strong", "Risk40"):
    BS[f"drec_Consensus-{m}"] = BS["rec_Consensus"] - BS[f"rec_{m}"]
    BS[f"dfar_Consensus-{m}"] = BS["far_Consensus"] - BS[f"far_{m}"]
for s in ("Hampel_score", "IQR_score", "LOF_score", "Risk"):
    BS[f"dmf_Consensus_score-{s}"] = BS["mf_Consensus_score"] - BS[f"mf_{s}"]
CI = BS.quantile([0.025, 0.5, 0.975]).T
CI.to_csv(T_DIR / "T_bootstrap_ci.csv")
print("\nclusters", len(cls))
print(CI.round(3).to_string())
