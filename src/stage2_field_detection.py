"""Stage 2: field anomaly detection, out-of-sample pooled throughput forecasts and the risk index.

Outputs: detections.pkl, risk.pkl, fc_T_oos.pkl,
tables/T_detector_counts.csv (day-resolved active days, with the eligible days of each detector),
tables/T_kappa.csv, fleiss.json, tables/T_field_masked.csv (standard versus mask-aware features).
"""

import json

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

from settings import OUT, SEED, RISK_FORECAST_START, RISK_FORECAST_STEP_DAYS
from common import detect_unit, risk_index, pooled_throughput_forecast

DETECTORS = ("Hampel", "IQR", "IForest", "LOF", "Majority", "Consensus", "Strong")


def fleiss_kappa(M):
    M = np.asarray(M, int)
    n, N = M.shape[1], M.shape[0]
    cnt = np.stack([(M == 0).sum(1), (M == 1).sum(1)], 1)
    P = ((cnt**2).sum(1) - n) / (n * (n - 1))
    pj = cnt.sum(0) / (N * n)
    return (P.mean() - (pj**2).sum()) / (1 - (pj**2).sum())


def flag_rates(det):
    """Flag rate of each detector on day-resolved active days; `Scored` is the number of eligible days."""
    s = det[det.Plateau == 0]
    rows = []
    for u, g in list(s.groupby("Unit")) + [("All", s)]:
        for m in DETECTORS:
            x = g[m].dropna()
            rows.append(dict(Unit=u, Detector=m, Scored=len(x), Flags=int(x.sum()), Rate=x.mean()))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    feat = pd.read_pickle(OUT / "feat.pkl")
    units = sorted(feat.Unit.unique())
    fc = pooled_throughput_forecast(feat, RISK_FORECAST_START, RISK_FORECAST_STEP_DAYS, seed=SEED)
    dets, risks = [], []
    for u in units:
        f = feat[feat.Unit == u]
        d = detect_unit(f, seed=SEED)
        dets.append(d)
        risks.append(risk_index(d, f, fc[fc.Unit == u]))
    det = pd.concat(dets, ignore_index=True)
    risk = pd.concat(risks, ignore_index=True)
    det.to_pickle(OUT / "detections.pkl")
    risk.to_pickle(OUT / "risk.pkl")
    fc.to_pickle(OUT / "fc_T_oos.pkl")

    C = flag_rates(det)
    C.to_csv(OUT / "tables/T_detector_counts.csv", index=False)
    D = det[det.Plateau == 0][["Hampel", "IQR", "IForest", "LOF"]].dropna().astype(int)
    K = pd.DataFrame(index=D.columns, columns=D.columns, dtype=float)
    for a in D:
        for b in D:
            K.loc[a, b] = 1.0 if a == b else cohen_kappa_score(D[a], D[b])
    K.to_csv(OUT / "tables/T_kappa.csv")
    json.dump({"fleiss": float(fleiss_kappa(D.values)), "N": int(len(D))}, open(OUT / "fleiss.json", "w"))

    # sensitivity: detectors computed from the mask-aware feature map
    fm = pd.read_pickle(OUT / "feat_masked.pkl")
    dm = pd.concat([detect_unit(fm[fm.Unit == u], seed=SEED) for u in units], ignore_index=True)
    S = pd.concat([flag_rates(det).assign(Features="standard"), flag_rates(dm).assign(Features="mask-aware")])
    S[S.Unit == "All"].to_csv(OUT / "tables/T_field_masked.csv", index=False)

    print(K.round(3))
    print("Fleiss", round(fleiss_kappa(D.values), 3), "N", len(D))
    print(C.pivot(index="Detector", columns="Unit", values="Rate").round(3))
    r = risk[risk.Risk.notna()]
    print(r.groupby("Unit").Level.value_counts().unstack())
