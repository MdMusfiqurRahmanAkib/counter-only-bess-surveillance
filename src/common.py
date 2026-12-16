"""Shared building blocks of the counter-only surveillance framework.

Every quantity indexed by day t is computed from observations up to and including t:
rolling windows end at t, forecasts for t+1 never see t+1, and every model is fitted on data
that precede the block it is applied to.

Contents
--------
plateau_flags, run_bounds, known_mask   integrity operator (retrospective and online plateau mask)
build_unit_features, build_features     157-dimensional causal feature map
build_unit_features_masked              mask-aware variant (plateau values excluded from windows)
families                                feature families used for attribution and ablation
detect_unit                             Hampel, Tukey, isolation forest, LOF and the fusion rules
make_models                             forecasting models
risk_index                              additive operational risk index with exact attribution
"""

import warnings

import numpy as np
import pandas as pd
import lightgbm as lgb
import xgboost as xgb
from sklearn.ensemble import IsolationForest, ExtraTreesRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler, StandardScaler

from settings import SEED

warnings.filterwarnings("ignore")
EPS = 1e-9
L_MIN = 5  # minimum run length of a constant-value plateau (days)


# ---------------------------------------------------------------------------------------------
# Integrity operator
# ---------------------------------------------------------------------------------------------
def plateau_flags(ec, ed=None, min_run=L_MIN):
    """Retrospective plateau mask: True for every day in a run of at least `min_run` consecutive
    days with identical non-zero daily charge at the 0.01 kWh register resolution."""
    v = np.round(np.asarray(ec, float), 2)
    out = np.zeros(len(v), bool)
    s = 0
    for i in range(1, len(v) + 1):
        if i == len(v) or v[i] != v[s]:
            if i - s >= min_run and v[s] > 0:
                out[s:i] = True
            s = i
    return out


def run_bounds(ec):
    """Rounded values and, for every day, the first and last index of the run of identical values containing it."""
    v = np.round(np.asarray(ec, float), 2)
    n = len(v)
    s = np.zeros(n, int)
    e = np.zeros(n, int)
    a = 0
    for i in range(1, n + 1):
        if i == n or v[i] != v[a]:
            s[a:i] = a
            e[a:i] = i - 1
            a = i
    return v, s, e


def known_mask(ec, min_run=L_MIN):
    """Online plateau mask.

    Returns
    -------
    m : callable
        m(t) gives the plateau status of days 0..t as it can be identified at the end of day t.
    online : ndarray of bool
        Status of each day on the day it is received: a run is identifiable only from its
        `min_run`-th identical value onwards, so its first days are scored provisionally.
    """
    v, s, e = run_bounds(ec)

    def m(t):
        i = np.arange(t + 1)
        return (np.minimum(e[i], t) - s[i] + 1 >= min_run) & (v[i] > 0)

    online = np.array([(i - s[i] + 1 >= min_run) and v[i] > 0 for i in range(len(v))])
    return m, online


# ---------------------------------------------------------------------------------------------
# Causal feature map
# ---------------------------------------------------------------------------------------------
def _slope(y):
    y = np.asarray(y, float)
    m = np.isfinite(y)
    if m.sum() < 5:
        return np.nan
    x = np.arange(len(y))[m]
    return np.polyfit(x, y[m], 1)[0]


def _entropy(x, bins=8):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < 4 or np.std(x) == 0:
        return 0.0
    h, _ = np.histogram(x, bins=min(bins, len(x)))
    p = h[h > 0] / h.sum()
    return float(-(p * np.log2(p)).sum())


def build_unit_features(g, comm):
    """Feature table of one unit.

    g    : DataFrame with columns Date, Unit, Ec, Ed (daily charge and discharge, kWh)
    comm : commissioning date of the unit
    All windows end at day t. Targets y_Ec and y_Ed are the values of day t+1.
    """
    g = g.sort_values("Date").reset_index(drop=True)
    F = {"Date": g.Date, "Unit": g.Unit, "Ec": g.Ec, "Ed": g.Ed}
    T = g.Ec + g.Ed
    F["T"] = T
    F["Net"] = g.Ec - g.Ed
    idle = ((g.Ec == 0) & (g.Ed == 0)).astype(int)
    F["Idle"] = idle
    F["Age"] = (g.Date - comm).dt.days.clip(lower=-1)
    F["Active"] = (g.Date >= comm).astype(int)
    F["CumT"] = g.Ec.cumsum() + g.Ed.cumsum()
    # bounded windowed energy-return ratio, evaluated only when the charged energy is meaningful
    for w in (7, 30):
        sc = g.Ec.rolling(w, min_periods=max(2, w // 2)).sum()
        sd = g.Ed.rolling(w, min_periods=max(2, w // 2)).sum()
        F[f"ERR_{w}"] = pd.Series(np.where(sc >= 0.5 * w / 7, sd / (sc + EPS), np.nan)).clip(0, 3)
    for c, s in (("Ec", g.Ec), ("Ed", g.Ed), ("T", T)):
        for w in (3, 7, 14, 30):
            r = s.rolling(w, min_periods=2)
            F[f"{c}_mean{w}"] = r.mean()
            F[f"{c}_std{w}"] = r.std()
            F[f"{c}_med{w}"] = r.median()
            F[f"{c}_max{w}"] = r.max()
            F[f"{c}_min{w}"] = r.min()
        F[f"{c}_ewm7"] = s.ewm(span=7, adjust=False).mean()
        F[f"{c}_ewm30"] = s.ewm(span=30, adjust=False).mean()
        F[f"{c}_slope14"] = s.rolling(14, min_periods=7).apply(_slope, raw=True)
        F[f"{c}_slope30"] = s.rolling(30, min_periods=10).apply(_slope, raw=True)
        for L in list(range(1, 8)) + [14, 21, 28]:
            F[f"{c}_lag{L}"] = s.shift(L)
        for w in (7, 14, 30):
            r = s.rolling(w, min_periods=4)
            F[f"{c}_cv{w}"] = r.std() / (r.mean().abs() + 1e-3)
            F[f"{c}_mad{w}"] = r.apply(lambda x: np.median(np.abs(x - np.median(x))), raw=True)
            F[f"{c}_iqr{w}"] = r.quantile(0.75) - r.quantile(0.25)
            F[f"{c}_ent{w}"] = r.apply(_entropy, raw=True)
    streak, n = [], 0
    for v in idle:
        n = n + 1 if v else 0
        streak.append(n)
    F["IdleStreak"] = pd.Series(streak)
    F["IdleRate30"] = idle.rolling(30, min_periods=5).mean()
    F["dow"] = g.Date.dt.dayofweek
    F["month"] = g.Date.dt.month
    F["doy_sin"] = np.sin(2 * np.pi * g.Date.dt.dayofyear / 365.25)
    F["doy_cos"] = np.cos(2 * np.pi * g.Date.dt.dayofyear / 365.25)
    F["weekend"] = (g.Date.dt.dayofweek >= 4).astype(int)  # Friday to Sunday indicator
    F["y_Ec"] = g.Ec.shift(-1)
    F["y_Ed"] = g.Ed.shift(-1)
    pl = plateau_flags(g.Ec, g.Ed)
    F["Plateau"] = pl.astype(int)
    F["yPlateau"] = pd.Series(pl).shift(-1).fillna(False).astype(int)
    return pd.DataFrame(F)


def build_unit_features_masked(g, comm):
    """Mask-aware variant: plateau days are set to missing before any rolling, lag or variability
    window is formed. Levels, cumulative throughput, targets and the plateau flags come from the raw record."""
    g = g.sort_values("Date").reset_index(drop=True)
    pl = plateau_flags(g.Ec, g.Ed)
    gm = g.copy()
    gm.loc[pl, ["Ec", "Ed"]] = np.nan
    F = build_unit_features(gm, comm)
    base = build_unit_features(g, comm)
    for c in ("Ec", "Ed", "T", "Net", "Idle", "CumT", "Age", "Active", "y_Ec", "y_Ed", "Plateau", "yPlateau"):
        F[c] = base[c]
    return F


def build_features(raw, comm, builder=build_unit_features):
    feat = pd.concat([builder(g, comm[u]) for u, g in raw.groupby("Unit")], ignore_index=True)
    for u in sorted(feat.Unit.unique()):
        feat[f"is_{u}"] = (feat.Unit == u).astype(int)
    return feat


def families(feat):
    """Partition of the 157 features into the seven families of the paper."""
    return {
        "Level": ["Ec", "Ed", "T", "Net", "Idle", "CumT", "Age"],
        "Balance": ["ERR_7", "ERR_30"],
        "Rolling": [
            c for c in feat if any(k in c for k in ("_mean", "_std", "_med", "_max", "_min", "_ewm", "_slope"))
        ],
        "Lag": [c for c in feat if "_lag" in c],
        "Variability": [c for c in feat if any(k in c for k in ("_cv", "_mad", "_iqr", "_ent"))]
        + ["IdleStreak", "IdleRate30"],
        "Calendar": ["dow", "month", "doy_sin", "doy_cos", "weekend"],
        "UnitID": [c for c in feat if c.startswith("is_U")],
    }


# ---------------------------------------------------------------------------------------------
# Label-free anomaly detection
# ---------------------------------------------------------------------------------------------
SIGS = ["Ec", "Ed", "T", "ERR_7"]  # signals of the distributional detectors
FLOOR = {"Ec": 0.25, "Ed": 0.15, "T": 0.3, "ERR_7": 0.03}  # scale floors (sigma_0,s)
MV = ["Ec", "Ed", "ERR_7", "T_cv7", "IdleStreak", "dEc", "dEd"]  # state of the contextual detectors


def detect_unit(f, mode="retro", win=30, warm_uni=14, warm_mv=30, refit=15, train_len=120, q=0.975, seed=SEED):
    """Detectors on one unit's active window.

    mode='retro' uses the retrospective plateau mask (results reported in the paper);
    mode='prosp' uses at every day only the plateau status identifiable from data up to that day.

    Output columns: binary flags Hampel, IQR (Tukey), IForest, LOF; their continuous scores;
    Votes, Avail, Majority (>=2 of 4), Consensus ((Hampel or Tukey) and (IF or LOF)), Strong (>=3 of 4);
    Consensus_score, the minimum of the normalised distributional and contextual scores, which
    exceeds 1 exactly when the consensus rule fires.
    """
    f = f[f.Active == 1].reset_index(drop=True).copy()
    n = len(f)
    res = pd.DataFrame({"Date": f.Date, "Unit": f.Unit})
    pl_retro = f.Plateau.to_numpy() == 1
    if mode == "prosp":
        mfun, online = known_mask(f.Ec.to_numpy())
    else:

        def mfun(t):
            return pl_retro[: t + 1]

        online = pl_retro
    raw = {s: f[s].to_numpy(float) for s in SIGS}
    hz = np.full(n, np.nan)
    iq = np.full(n, np.nan)
    hz_s = np.full(n, np.nan)
    iq_s = np.full(n, np.nan)
    for t in range(warm_uni, n):
        if online[t]:
            continue
        mk = mfun(t)
        a = max(0, t - win)
        zmax, imax, iflag = 0.0, 0.0, 0
        for s in SIGS:
            h = raw[s][a:t][~mk[a:t]]
            h = h[np.isfinite(h)]
            x = raw[s][t]
            if len(h) < 7 or not np.isfinite(x):
                continue
            med = np.median(h)
            mad = 1.4826 * np.median(np.abs(h - med))
            sc = max(mad, FLOOR[s] + 0.1 * abs(med))
            zmax = max(zmax, abs(x - med) / sc)
            q1, q3 = np.percentile(h, [25, 75])
            r = max(q3 - q1, FLOOR[s] + 0.1 * abs(med))
            imax = max(imax, (q1 - x) / r, (x - q3) / r)
            if x < q1 - 1.5 * r or x > q3 + 1.5 * r:
                iflag = 1
        hz_s[t] = zmax
        hz[t] = int(zmax > 3.5)
        iq[t] = iflag
        iq_s[t] = max(imax, 0.0)
    res["Hampel"] = hz
    res["Hampel_score"] = hz_s
    res["IQR"] = iq
    res["IQR_score"] = iq_s

    M = f.copy()
    M["dEc"] = f.Ec - f.Ec_ewm7.shift(1)
    M["dEd"] = f.Ed - f.Ed_ewm7.shift(1)
    Z = M[MV].replace([np.inf, -np.inf], np.nan)
    ifl = np.full(n, np.nan)
    lfl = np.full(n, np.nan)
    ifs = np.full(n, np.nan)
    lfs = np.full(n, np.nan)
    t = warm_mv
    while t < n:  # refit every `refit` days on the trailing window
        a = max(0, t - train_len)
        mk = mfun(t - 1)[a:t]
        tr = Z.iloc[a:t][~mk]
        if len(tr) < 20:
            tr = Z.iloc[a:t]
        med = tr.median()
        trf = tr.fillna(med).fillna(0).to_numpy()
        sc = RobustScaler().fit(trf)
        trs = sc.transform(trf)
        b = min(n, t + refit)
        te = sc.transform(Z.iloc[t:b].fillna(med).fillna(0).to_numpy())
        iso = IsolationForest(n_estimators=300, random_state=seed).fit(trs)
        thr = np.quantile(-iso.score_samples(trs), q)
        s_te = -iso.score_samples(te)
        ifl[t:b] = (s_te > thr).astype(int)
        ifs[t:b] = s_te / (thr + EPS)
        k = int(min(20, max(5, len(trs) // 3)))
        lof = LocalOutlierFactor(n_neighbors=k, novelty=True).fit(trs)
        thr2 = np.quantile(-lof.score_samples(trs), q)
        s2 = -lof.score_samples(te)
        lfl[t:b] = (s2 > thr2).astype(int)
        lfs[t:b] = s2 / (thr2 + EPS)
        t = b
    res["IForest"] = ifl
    res["IForest_score"] = ifs
    res["LOF"] = lfl
    res["LOF_score"] = lfs
    for c in ("Hampel", "Hampel_score", "IQR", "IQR_score", "IForest", "IForest_score", "LOF", "LOF_score"):
        res.loc[online, c] = np.nan
    res["Plateau"] = pl_retro.astype(int)
    res["Online"] = online.astype(int)
    D = res[["Hampel", "IQR", "IForest", "LOF"]]
    res["Votes"] = D.sum(axis=1, min_count=1).fillna(0)
    res["Avail"] = D.notna().sum(axis=1)
    res["Majority"] = ((res.Votes >= 2) & (res.Avail >= 2)).astype(int)
    uni = (res.Hampel == 1) | (res.IQR == 1)
    mv = (res.IForest == 1) | (res.LOF == 1)
    res["Consensus"] = (uni & mv).astype(int)
    res["Strong"] = (res.Votes >= 3).astype(int)
    res["Consensus_score"] = np.fmin(
        np.fmax(res.Hampel_score / 3.5, res.IQR_score / 1.5), np.fmax(res.IForest_score, res.LOF_score)
    )
    return res


# ---------------------------------------------------------------------------------------------
# Forecasting models
# ---------------------------------------------------------------------------------------------
def make_models(seed=SEED):
    imp = lambda: SimpleImputer(strategy="median")
    return {
        "Ridge": Pipeline([("i", imp()), ("s", StandardScaler()), ("m", Ridge(alpha=10.0))]),
        "RandomForest": Pipeline(
            [
                ("i", imp()),
                (
                    "m",
                    RandomForestRegressor(
                        n_estimators=400,
                        max_depth=10,
                        min_samples_leaf=3,
                        max_features="sqrt",
                        random_state=seed,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "ExtraTrees": Pipeline(
            [
                ("i", imp()),
                (
                    "m",
                    ExtraTreesRegressor(
                        n_estimators=400,
                        max_depth=12,
                        min_samples_leaf=3,
                        max_features=0.5,
                        random_state=seed,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "XGBoost": Pipeline(
            [
                ("i", imp()),
                (
                    "m",
                    xgb.XGBRegressor(
                        n_estimators=400,
                        max_depth=4,
                        learning_rate=0.03,
                        subsample=0.85,
                        colsample_bytree=0.7,
                        reg_lambda=2.0,
                        min_child_weight=3,
                        random_state=seed,
                        n_jobs=4,
                        verbosity=0,
                    ),
                ),
            ]
        ),
        "LightGBM": Pipeline(
            [
                ("i", imp()),
                (
                    "m",
                    lgb.LGBMRegressor(
                        n_estimators=400,
                        learning_rate=0.03,
                        num_leaves=15,
                        max_depth=5,
                        min_child_samples=15,
                        subsample=0.85,
                        subsample_freq=1,
                        colsample_bytree=0.7,
                        reg_lambda=1.0,
                        random_state=seed,
                        verbosity=-1,
                        n_jobs=4,
                    ),
                ),
            ]
        ),
    }


def pooled_throughput_forecast(feat, start, step, seed=SEED, ypl=None):
    """Out-of-sample pooled LightGBM forecast of daily throughput T(t) used by the risk index.
    Refitted every `step` days on rows whose target date precedes the block. `ypl`, if given,
    replaces the retrospective target plateau flag (online replay)."""
    fam = families(feat)
    cols = [c for v in fam.values() for c in v]
    out = []
    for d0 in pd.date_range(start, feat.Date.max(), freq=f"{step}D"):
        d1 = d0 + pd.Timedelta(days=step)
        te = feat[(feat.Date >= d0) & (feat.Date < d1)]
        mask = (feat.yPlateau == 1) if ypl is None else ypl(d0).reindex(feat.index)
        pr = {}
        for tg in ("y_Ec", "y_Ed"):
            tr = feat[(feat.Date + pd.Timedelta(days=1) < d0) & feat[tg].notna() & (~mask.astype(bool))]
            m = lgb.LGBMRegressor(
                n_estimators=200,
                learning_rate=0.05,
                num_leaves=15,
                max_depth=5,
                min_child_samples=15,
                subsample=0.85,
                subsample_freq=1,
                colsample_bytree=0.7,
                random_state=seed,
                verbosity=-1,
                n_jobs=1,
            )
            m.fit(tr[cols], tr[tg])
            pr[tg] = np.clip(m.predict(te[cols]), 0, None)
        out.append(
            pd.DataFrame(
                {
                    "Date": te.Date.values + np.timedelta64(1, "D"),
                    "Unit": te.Unit.values,
                    "That": pr["y_Ec"] + pr["y_Ed"],
                }
            )
        )
    return pd.concat(out, ignore_index=True)


# ---------------------------------------------------------------------------------------------
# Operational risk index
# ---------------------------------------------------------------------------------------------
W = {"A": 0.30, "F": 0.25, "V": 0.20, "D": 0.15, "S": 0.10}
BANDS = [-np.inf, 20, 40, 60, np.inf]
BAND_NAMES = ["Normal", "Low", "Elevated", "High"]


def risk_index(det, f, fc, weights=W, mask_col="Plateau"):
    """Additive risk index R_t = 100 * sum_k w_k c_k(t) with components
    A (anomaly votes), F (forecast surprise), V (variability excess), D (throughput decline), S (persistence).

    det : detector output of one unit (detect_unit)
    f   : feature table of the unit
    fc  : out-of-sample throughput forecasts with columns Date, That
    The exact contribution of each component is returned as C_A ... C_S.
    """
    d = det.merge(f[["Date", "T", "T_cv30", "T_slope30"]], on="Date", how="left")
    d = d.merge(fc[["Date", "That"]], on="Date", how="left")
    r = d["T"] - d["That"]
    mad = r.abs().shift(1).rolling(30, min_periods=10).median()
    d["cF"] = (r.abs() / (1.4826 * mad + 0.3)).clip(0, 5).fillna(0) / 5
    d["cA"] = (d.Votes / d.Avail.replace(0, np.nan)).fillna(0)
    cv = d["T_cv30"]
    med = cv.shift(1).rolling(90, min_periods=20).median()
    iqr = cv.shift(1).rolling(90, min_periods=20).quantile(0.75) - cv.shift(1).rolling(90, min_periods=20).quantile(
        0.25
    )
    d["cV"] = ((cv - med) / (iqr + 0.05)).clip(0, 3).fillna(0) / 3
    m90 = d["T"].shift(1).rolling(90, min_periods=20).mean()
    d["cD"] = (-30 * d["T_slope30"] / np.maximum(m90, 0.5)).clip(0, 1).fillna(0)
    streak, n = [], 0
    for v in d.Consensus:
        n = n + 1 if v else 0
        streak.append(n)
    d["cS"] = np.minimum(np.array(streak), 7) / 7
    for k in weights:
        d[f"C_{k}"] = 100 * weights[k] * d[f"c{k}"]
    d["Risk"] = d[[f"C_{k}" for k in weights]].sum(axis=1)
    d.loc[d[mask_col] == 1, [f"C_{k}" for k in weights] + ["Risk"]] = np.nan
    d["Level"] = pd.cut(d.Risk, BANDS, labels=BAND_NAMES)
    return d
