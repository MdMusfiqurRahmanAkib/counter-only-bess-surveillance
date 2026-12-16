"""Stage 6: robustness of the risk index and chronological replay of the field record.

Weight sensitivity: 1000 Dirichlet perturbations of the weights (concentration 20 w) on day-resolved days;
Kendall tau with the reference ranking, retention of the top 5 % of days, and stability of the alert bands.

Chronological replay: detectors, pooled forecasts and the risk index recomputed with the online plateau
rule (a run is masked from its fifth identical day; its first four days are scored provisionally), compared
with the reported retrospective results.

Outputs (tables/): T_weight_sensitivity.csv, T_band_stability.csv, T_top_risk.csv, replay_summary.json
"""

import json

import numpy as np
import pandas as pd
from scipy.stats import kendalltau
from sklearn.metrics import cohen_kappa_score

from settings import OUT, SEED, RISK_FORECAST_START, RISK_FORECAST_STEP_DAYS
from common import detect_unit, risk_index, known_mask, pooled_throughput_forecast, W

COMP = ["cA", "cF", "cV", "cD", "cS"]


def weight_sensitivity(r):
    w0 = np.array([W[k] for k in "AFVDS"])
    C = r[COMP].to_numpy()
    base = C @ w0
    band = lambda s: np.digitize(100 * s, [20, 40, 60])
    b0 = band(base)
    elev0 = b0 >= 2
    high0 = b0 == 3
    top = set(np.argsort(-base)[: int(0.05 * len(base))])
    rng = np.random.default_rng(42)
    rank_rows, band_rows = [], []
    for _ in range(1000):
        w = rng.dirichlet(w0 * 20)
        s2 = C @ w
        rank_rows.append(
            dict(tau=kendalltau(base, s2)[0], overlap=len(top & set(np.argsort(-s2)[: len(top)])) / len(top))
        )
        band_rows.append(
            dict(
                Agree=(band(s2) == b0).mean(),
                KappaW=cohen_kappa_score(b0, band(s2), weights="linear"),
                ElevRetained=(band(s2)[elev0] >= 2).mean(),
                HighRetained=(band(s2)[high0] == 3).mean() if high0.any() else np.nan,
                Shift2=(np.abs(band(s2) - b0) >= 2).mean(),
            )
        )
    return pd.DataFrame(rank_rows), pd.DataFrame(band_rows)


def replay(feat):
    """Online replay; returns a frame with reported (_r) and replayed (_p) outputs per day."""
    known = {}
    for u, g in feat.groupby("Unit"):
        g = g.sort_values("Date")
        mf, _ = known_mask(g.Ec.to_numpy())
        known[u] = (g.Date.reset_index(drop=True), mf, feat.index[feat.Unit == u])

    def ypl_known(d0):
        parts = []
        for u, (dates, mf, idx) in known.items():
            t = int((dates < d0).sum()) - 1
            y = np.zeros(len(dates), bool)
            if t >= 0:
                y[:t] = mf(t)[1 : t + 1]
            parts.append(pd.Series(y, index=idx))
        return pd.concat(parts)

    fc_r = pd.read_pickle(OUT / "fc_T_oos.pkl")
    fc_p = pooled_throughput_forecast(feat, RISK_FORECAST_START, RISK_FORECAST_STEP_DAYS, seed=SEED, ypl=ypl_known)
    rows = []
    for u in sorted(feat.Unit.unique()):
        f = feat[feat.Unit == u]
        dr, dp = detect_unit(f, "retro"), detect_unit(f, "prosp")
        rr = risk_index(dr, f, fc_r[fc_r.Unit == u])
        rp = risk_index(dp, f, fc_p[fc_p.Unit == u], mask_col="Online")
        rows.append(
            pd.DataFrame(
                {
                    "Date": dr.Date,
                    "Unit": u,
                    "Plateau": dr.Plateau,
                    "Online": dp.Online,
                    "Cons_r": dr.Consensus,
                    "Cons_p": dp.Consensus,
                    "Maj_r": dr.Majority,
                    "Maj_p": dp.Majority,
                    "Risk_r": rr.Risk.values,
                    "Risk_p": rp.Risk.values,
                    "Lev_r": rr.Level.astype(str).values,
                    "Lev_p": rp.Level.astype(str).values,
                }
            )
        )
    return pd.concat(rows, ignore_index=True)


if __name__ == "__main__":
    risk = pd.read_pickle(OUT / "risk.pkl")
    r = risk[risk.Risk.notna()].reset_index(drop=True)
    ranks, bands = weight_sensitivity(r)
    ranks.to_csv(OUT / "tables/T_weight_sensitivity.csv", index=False)
    bands.to_csv(OUT / "tables/T_band_stability.csv", index=False)
    r.sort_values("Risk", ascending=False)[["Date", "Unit", "Risk", "C_A", "C_F", "C_V", "C_D", "C_S"]].head(8).to_csv(
        OUT / "tables/T_top_risk.csv", index=False
    )
    print(
        "tau",
        ranks.tau.mean().round(3),
        np.percentile(ranks.tau, [2.5, 97.5]).round(3),
        "top-5% retained",
        ranks.overlap.mean().round(3),
    )
    print(bands.describe(percentiles=[0.025, 0.975]).T.round(3).to_string())

    D = replay(pd.read_pickle(OUT / "feat.pkl"))
    prov = D[(D.Plateau == 1) & (D.Online == 0)]
    res = D[D.Plateau == 0]
    key = lambda x, c: set(
        x.sort_values(c, ascending=False).head(8)[["Date", "Unit"]].astype(str).agg("|".join, axis=1)
    )
    summary = dict(
        provisional_days=len(prov),
        consensus_on_provisional=int(prov.Cons_p.sum()),
        majority_on_provisional=int(prov.Maj_p.sum()),
        elevated_on_provisional=int((prov.Risk_p >= 40).sum()),
        day_resolved_days=len(res),
        consensus_agreement=float((res.Cons_r == res.Cons_p).mean()),
        majority_agreement=float((res.Maj_r == res.Maj_p).mean()),
        band_agreement=float((res.Lev_r == res.Lev_p).mean()),
        kendall_tau=float(kendalltau(res.Risk_r, res.Risk_p, nan_policy="omit")[0]),
        top8_overlap=len(key(res, "Risk_r") & key(res, "Risk_p")),
    )
    json.dump(summary, open(OUT / "tables/replay_summary.json", "w"), indent=1)
    print(summary)
