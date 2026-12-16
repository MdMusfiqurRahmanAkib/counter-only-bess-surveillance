"""Stage 7b: LaTeX table bodies generated from the result files (written to outputs/tables_tex)."""

import pandas as pd, numpy as np, json, pathlib
from settings import OUT as ROOT_OUT

OUT = ROOT_OUT / "tables"
T = ROOT_OUT / "tables_tex"
T.mkdir(parents=True, exist_ok=True)
f2 = lambda x: f"{x:.2f}"
f3 = lambda x: f"{x:.3f}"

# audit
A = pd.read_csv(OUT / "T_audit.csv")
feat = pd.read_pickle(ROOT_OUT / "feat.pkl")
pl = feat[feat.Active == 1].groupby("Unit").Plateau.sum()
rows = [
    ("Serial number", lambda r: r.Serial),
    ("Commissioning date", lambda r: r.Commissioning),
    ("Active window (days)", lambda r: str(r.ActiveWindowDays)),
    ("Idle days in active window", lambda r: str(r.IdleDaysPost)),
    ("Plateau days (share of active window)", lambda r: f"{pl[r.Unit]} ({100*pl[r.Unit]/r.ActiveWindowDays:.1f}\\%)"),
    ("Cumulative charge (kWh)", lambda r: f2(r.TotalCharge_kWh)),
    ("Cumulative discharge (kWh)", lambda r: f2(r.TotalDischarge_kWh)),
    ("Lifetime energy-return ratio $\\rho$", lambda r: f3(r.ERR_lifetime)),
    ("Mean $E_c$ on active days (kWh)", lambda r: f2(r.MeanEc_active)),
    ("Mean $E_d$ on active days (kWh)", lambda r: f2(r.MeanEd_active)),
    ("Maximum $E_c$ / $E_d$ (kWh)", lambda r: f"{r.MaxEc:.1f} / {r.MaxEd:.1f}"),
    ("Discharge-only days", lambda r: str(r.DischargeOnlyDays)),
    ("Max. reconciliation residual (kWh)", lambda r: f"{max(r.MaxRecon_Ec, r.MaxRecon_Ed):.2f}"),
]
s = "\\begin{tabular}{lccc}\n\\toprule\nAttribute & U1 & U2 & U3\\\\\n\\midrule\n"
for name, fn in rows:
    s += name + " & " + " & ".join(fn(r) for _, r in A.iterrows()) + "\\\\\n"
s += "\\bottomrule\n\\end{tabular}\n"
open(T / "tab_audit.tex", "w").write(s)

# detectors
C = pd.read_csv(OUT / "T_detector_counts.csv")
K = pd.read_csv(OUT / "T_kappa.csv", index_col=0)
names = [
    ("Hampel", "Hampel filter (HM)", "Distributional"),
    ("IQR", "Tukey fence (IQR)", "Distributional"),
    ("IForest", "Isolation forest (IF)", "Contextual"),
    ("LOF", "Local outlier factor (LOF)", "Contextual"),
    ("Majority", "Majority vote ($\\geq$2 of 4)", "Fusion"),
    ("Consensus", "Cross-family consensus", "Fusion"),
    ("Strong", "Strong vote ($\\geq$3 of 4)", "Fusion"),
]
s = "\\begin{tabular}{llcccccc}\n\\toprule\nDetector & Family & U1 (\\%) & U2 (\\%) & U3 (\\%) & All (\\%) & Flags & Scored days\\\\\n\\midrule\n"
for k, n, fam in names:
    g = C[C.Detector == k].set_index("Unit")
    s += (
        f"{n} & {fam} & "
        + " & ".join(f"{100*g.loc[u,'Rate']:.1f}" for u in ("U1", "U2", "U3", "All"))
        + f" & {int(g.loc['All','Flags'])} & {int(g.loc['All','Scored'])}\\\\\n"
    )
s += "\\bottomrule\n\\end{tabular}\n"
open(T / "tab_detectors.tex", "w").write(s)

# injection
meth = ["Hampel", "IQR", "IForest", "LOF", "Majority", "Consensus", "Strong", "Risk40", "Risk60"]
# table
TI = pd.read_csv(OUT / "T_injection_R.csv", index_col=0)
tl = {
    "Hampel": "HM",
    "IQR": "IQR",
    "IForest": "IF",
    "LOF": "LOF",
    "Majority": "Majority",
    "Consensus": "Consensus",
    "Strong": "Strong",
    "Risk40": "$R_t\\geq40$",
    "Risk60": "$R_t\\geq60$",
}
s = "\\begin{tabular}{lcccccccc}\n\\toprule\n & \\multicolumn{5}{c}{Event recall} & & & \\\\\n\\cmidrule(lr){2-6}\nMethod & F1 & F2 & F3 & F4 & All & Median delay (d) & FAR (per 100 d) & Fade at detection (\\%)\\\\\n\\midrule\n"
for m in meth:
    r = TI.loc[m]
    fade = "--" if not np.isfinite(r.Fade) else f"{100*r.Fade:.1f}"
    s += f"{tl[m]} & {r.F1:.2f} & {r.F2:.2f} & {r.F3:.2f} & {r.F4:.2f} & {r.All:.2f} & {r.Delay:.0f} & {r.FAR:.2f} $\\pm$ {r.FAR_sd:.2f} & {fade}\\\\\n"
    if m in ("LOF", "Strong"):
        s += "\\midrule\n"
s += "\\bottomrule\n\\end{tabular}\n"
open(T / "tab_injection.tex", "w").write(s)
print(s)


# forecasting
R = pd.read_csv(OUT / "T_forecast.csv")
R = R[(R.Var == "R") & (R.NMIN == 30)]
ab = {"RandomForest": "RF", "ExtraTrees": "ET", "XGBoost": "XGB", "LightGBM": "LGBM", "Ridge": "Ridge"}


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    run = 0
    for k, i in enumerate(o):
        run = max(run, (m - k) * p[i])
        adj[i] = min(1, run)
    return adj


s = "\\begin{tabular}{llcccccc}\n\\toprule\nTarget & Unit & $N$ & Persistence & A: unit-specific & B: pooled & C: zero-shot & Best skill (\\%)\\\\\n\\midrule\n"
for tg, tn in (("y_Ec", "$E_c(t{+}1)$"), ("y_Ed", "$E_d(t{+}1)$")):
    best = {}
    for u in ("U1", "U2", "U3"):
        g = R[(R.Target == tg) & (R.Unit == u)]
        for e in "ABC":
            best[(u, e)] = g[g.Exp == e].sort_values("RMSE").iloc[0]
    keys = list(best)
    adj = dict(zip(keys, holm([best[k].DM_p for k in keys])))
    for i, u in enumerate(("U1", "U2", "U3")):
        g = R[(R.Target == tg) & (R.Unit == u)]
        p = g[g.Model == "Persistence"].iloc[0]
        mn = min([p.RMSE] + [best[(u, e)].RMSE for e in "ABC"])

        def fmt(v):
            t = f"{v:.3f}"
            return f"\\textbf{{{t}}}" if abs(v - mn) < 1e-12 else t

        cells = [fmt(p.RMSE)]
        for e in "ABC":
            b = best[(u, e)]
            mark = ("$^{*\\dagger}$" if adj[(u, e)] < 0.05 else "$^{*}$") if b.DM_p < 0.05 else ""
            cells.append(f"{fmt(b.RMSE)} ({ab[b.Model]}{mark})")
        bs = max(best[(u, e)].Skill for e in "ABC")
        s += (tn if i == 0 else "") + f" & {u} & {int(p.N)} & " + " & ".join(cells) + f" & {100*bs:.1f}\\\\\n"
    if tg == "y_Ec":
        s += "\\midrule\n"
s += "\\bottomrule\n\\end{tabular}\n"
open(T / "tab_forecast.tex", "w").write(s)
print(s)


# degradation
G = pd.read_csv(OUT / "T_degradation.csv")
G = G[G.Indicator.isin(["T", "ERR"])]
s = "\\begin{tabular}{llcccccc}\n\\toprule\nUnit & Indicator & Months & Kendall $\\tau$ & $Z_{HR}$ & $p$ & Sen slope (95\\% CI) per month & Relative (\\% yr$^{-1}$)\\\\\n\\midrule\n"
for _, r in G.iterrows():
    ind = "Mean daily throughput $\\bar T$ (kWh)" if r.Indicator == "T" else "Energy-return ratio $\\rho$"
    s += f"{r.Unit} & {ind} & {r.Months} & {r.Tau:.3f} & {r.Z:.2f} & {r.p:.3f} & {r.SenSlope:.4f} ({r.CI_lo:.4f}, {r.CI_hi:.4f}) & {r.RelSlopePctYr:.1f}\\\\\n"
s += "\\bottomrule\n\\end{tabular}\n"
open(T / "tab_degradation.tex", "w").write(s)

# top risk episodes
Rk = pd.read_csv(OUT / "T_top_risk.csv")
CP = pd.read_csv(OUT / "T_changepoints.csv", parse_dates=["Date"])
s = "\\begin{tabular}{llcccccc}\n\\toprule\nDate & Unit & $R_t$ & $C_A$ & $C_F$ & $C_V$ & $C_D$ & $C_S$\\\\\n\\midrule\n"
for _, r in Rk.iterrows():
    s += f"{pd.Timestamp(r.Date):%d %b %Y} & {r.Unit} & {r.Risk:.1f} & {r.C_A:.1f} & {r.C_F:.1f} & {r.C_V:.1f} & {r.C_D:.1f} & {r.C_S:.1f}\\\\\n"
s += "\\bottomrule\n\\end{tabular}\n"
open(T / "tab_risk.tex", "w").write(s)
for f in sorted(T.glob("*.tex")):
    print(f.name)
    print(f.read_text())
