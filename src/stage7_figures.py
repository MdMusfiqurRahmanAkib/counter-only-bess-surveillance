"""Stage 7a: result figures (600 dpi PNG). Usage: python stage7_figures.py [names...]; default all.

Names: ops heat dist anom inj cp deg fc cold shap risk abl
"""

import sys, json, pathlib, numpy as np, pandas as pd, glob
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.colors import LinearSegmentedColormap
from settings import OUT

FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
TAB = OUT / "tables"
plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["TeX Gyre Termes", "Liberation Serif"],
        "font.size": 8,
        "axes.titlesize": 8.5,
        "axes.labelsize": 8,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
        "axes.linewidth": 0.6,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "savefig.dpi": 600,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "legend.frameon": False,
        "mathtext.fontset": "stix",
    }
)
COL = {"U1": "#0072B2", "U2": "#D55E00", "U3": "#009E73"}
GREY = "#6b6b6b"
feat = pd.read_pickle(OUT / "feat.pkl")
det = pd.read_pickle(OUT / "detections.pkl")
risk = pd.read_pickle(OUT / "risk.pkl")
COMM = {k: pd.Timestamp(v) for k, v in json.load(open(OUT / "commissioning.json")).items()}
W2 = 7.0
which = sys.argv[1:] or ["all"]


def save(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=600, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def panel(ax, s, x=-0.08, y=1.04):
    ax.text(x, y, s, transform=ax.transAxes, fontweight="bold", fontsize=9, va="bottom", ha="left")


def datefmt(ax):
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))


def shade_plateau(ax, u, label=False):
    f = feat[feat.Unit == u]
    p = f.Plateau.to_numpy()
    d = f.Date.to_numpy()
    i = 0
    first = True
    while i < len(p):
        if p[i]:
            j = i
            while j + 1 < len(p) and p[j + 1]:
                j += 1
            ax.axvspan(
                d[i],
                d[j] + np.timedelta64(1, "D"),
                color="#f2d7a6",
                alpha=0.55,
                lw=0,
                zorder=0,
                label="Constant-value plateau" if (label and first) else None,
            )
            first = False
            i = j + 1
        else:
            i += 1


def go(n):
    return "all" in which or n in which


# Fig 2: daily mirrored operation
if go("ops"):
    fig, axs = plt.subplots(3, 1, figsize=(W2, 4.3), sharex=True)
    for ax, u, lab in zip(axs, ("U1", "U2", "U3"), "abc"):
        f = feat[feat.Unit == u]
        ax.bar(f.Date, f.Ec, width=1.0, color=COL[u], alpha=0.55, lw=0, label="Daily charge $E_{c}$")
        ax.bar(f.Date, -f.Ed, width=1.0, color=GREY, alpha=0.7, lw=0, label="Daily discharge $-E_{d}$")
        ax.plot(f.Date, f.Ec.rolling(30, min_periods=5).mean(), color=COL[u], lw=1.1, label="30-day mean $E_{c}$")
        ax.plot(f.Date, -f.Ed.rolling(30, min_periods=5).mean(), color="k", lw=1.0, label="30-day mean $-E_{d}$")
        shade_plateau(ax, u, label=(u == "U2"))
        ax.axvline(COMM[u], color="k", ls="--", lw=0.7)
        ax.axhline(0, color="k", lw=0.4)
        lo, hi = ax.get_ylim()
        ax.set_ylim(lo, hi * 1.32)
        ha, dx = ("right", -6) if u == "U3" else ("left", 6)
        ax.annotate(
            f"commissioning {COMM[u]:%d %b %Y}",
            (COMM[u], hi * 1.17),
            xytext=(dx, 0),
            textcoords="offset points",
            fontsize=6.5,
            va="center",
            ha=ha,
            bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none"),
            zorder=6,
        )
        ax.set_ylabel(f"{u} energy (kWh)")
        panel(ax, f"({lab})", -0.07, 0.98)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D

    hh = [
        Patch(color="#7f9fbf", label="Daily charge $E_{c}$ (unit colour)"),
        Patch(color=GREY, alpha=0.7, label="Daily discharge $-E_{d}$"),
        Line2D([], [], color="#336699", lw=1.1, label="30-day mean $E_{c}$"),
        Line2D([], [], color="k", lw=1.0, label="30-day mean $-E_{d}$"),
        Patch(color="#f2d7a6", label="Constant-value plateau"),
    ]
    axs[0].legend(handles=hh, ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.28))
    datefmt(axs[-1])
    axs[-1].set_xlim(feat.Date.min(), feat.Date.max())
    fig.align_ylabels(axs)
    save(fig, "fig02_daily_operation")

# Fig 3: monthly heatmaps
if go("heat"):
    f = feat[feat.Active == 1].copy()
    f["M"] = f.Date.dt.to_period("M")
    g = f.groupby(["Unit", "M"]).agg(T=("T", "sum"), Ec=("Ec", "sum"), Ed=("Ed", "sum")).reset_index()
    g["ERR"] = g.Ed / g.Ec
    months = pd.period_range(feat.Date.min(), feat.Date.max(), freq="M")
    fig, axs = plt.subplots(2, 1, figsize=(W2, 2.6))
    for ax, (v, lab, cm) in zip(
        axs, (("T", "Monthly throughput (kWh)", "viridis"), ("ERR", "Monthly energy-return ratio $\\rho$", "cividis"))
    ):
        M = g.pivot(index="Unit", columns="M", values=v).reindex(columns=months)
        im = ax.imshow(M.to_numpy(float), aspect="auto", cmap=cm, interpolation="nearest")
        ax.set_yticks(range(3))
        ax.set_yticklabels(M.index)
        ax.set_xticks(range(0, len(months), 3))
        ax.set_xticklabels([m.strftime("%b %y") for m in months[::3]], rotation=0)
        cb = fig.colorbar(im, ax=ax, pad=0.01, fraction=0.03)
        cb.set_label(lab, fontsize=7)
        cb.ax.tick_params(labelsize=6.5)
        for s in ax.spines.values():
            s.set_visible(False)
    panel(axs[0], "(a)", -0.06, 1.0)
    panel(axs[1], "(b)", -0.06, 1.0)
    fig.tight_layout(h_pad=0.6)
    save(fig, "fig03_monthly_heatmaps")

# Fig 4: distributions and charge-discharge coupling
if go("dist"):
    f = feat[feat.Active == 1]
    fig, axs = plt.subplots(1, 3, figsize=(W2, 2.05))
    for u in ("U1", "U2", "U3"):
        g = f[f.Unit == u]
        for ax, c, ls in ((axs[0], "Ec", "-"), (axs[1], "Ed", "-")):
            x = np.sort(g[c].values)
            ax.step(x, np.arange(1, len(x) + 1) / len(x), where="post", color=COL[u], lw=1.1, label=u)
        axs[2].scatter(g.Ec, g.Ed, s=4, alpha=0.45, color=COL[u], lw=0, label=u)
    axs[0].set_xlabel("Daily charge $E_{c}$ (kWh)")
    axs[1].set_xlabel("Daily discharge $E_{d}$ (kWh)")
    axs[0].set_ylabel("Empirical CDF")
    for ax in axs[:2]:
        ax.set_xscale("symlog", linthresh=0.5)
        ax.set_ylim(0, 1.01)
    axs[2].set_xlabel("$E_{c}$ (kWh)")
    axs[2].set_ylabel("$E_{d}$ (kWh)")
    axs[2].plot([0, 16], [0, 16], color="k", lw=0.5, ls=":")
    axs[0].legend(loc="lower right")
    for ax, l in zip(axs, "cde"):
        panel(ax, f"({l})", -0.2, 1.02)
    fig.tight_layout(w_pad=1.2)
    save(fig, "fig04_distributions")

# Fig 5: anomaly timeline + kappa
if go("anom"):
    fig = plt.figure(figsize=(W2, 4.6))
    gs = fig.add_gridspec(3, 4, hspace=0.45, wspace=0.6)
    for i, u in enumerate(("U1", "U2", "U3")):
        ax = fig.add_subplot(gs[i, :3])
        d = det[det.Unit == u].merge(feat[["Date", "Unit", "T"]], on=["Date", "Unit"])
        ax.plot(d.Date, d["T"], color=COL[u], lw=0.6, alpha=0.8)
        a = d[d.Majority == 1]
        ax.scatter(a.Date, a["T"], s=5, facecolor="none", edgecolor=GREY, lw=0.4, label="Majority vote ($\\geq$2 of 4)")
        c = d[d.Consensus == 1]
        ax.scatter(c.Date, c["T"], s=11, color="k", marker="x", lw=0.7, label="Cross-family consensus")
        ax.set_ylabel(f"{u} $T$ (kWh)")
        ax.set_xlim(feat.Date.min(), feat.Date.max())
        datefmt(ax)
        if i < 2:
            ax.set_xticklabels([])
        if i == 0:
            ax.legend(ncol=2, loc="upper center", bbox_to_anchor=(0.5, 1.32))
            panel(ax, "(a)", -0.1, 1.0)
    K = pd.read_csv(OUT / "tables/T_kappa.csv", index_col=0)
    ax = fig.add_subplot(gs[0:3, 3])
    im = ax.imshow(K.values, cmap="Greys", vmin=0, vmax=1)
    ax.set_xticks(range(4))
    ax.set_xticklabels(["HM", "IQR", "IF", "LOF"])
    ax.set_yticks(range(4))
    ax.set_yticklabels(["HM", "IQR", "IF", "LOF"])
    for a in range(4):
        for b in range(4):
            ax.text(
                b,
                a,
                f"{K.values[a, b]:.2f}",
                ha="center",
                va="center",
                fontsize=6.5,
                color="w" if K.values[a, b] > 0.55 else "k",
            )
    ax.set_title("Cohen's $\\kappa$")
    panel(ax, "(b)", -0.35, 1.04)
    for s in ax.spines.values():
        s.set_visible(False)
    save(fig, "fig05_anomaly_timeline")

if go("inj"):
    meth = ["Hampel", "IQR", "IForest", "LOF", "Majority", "Consensus", "Strong", "Risk40", "Risk60"]
    LAB_M = {
        "Hampel": "HM",
        "IQR": "IQR",
        "IForest": "IF",
        "LOF": "LOF",
        "Majority": "Maj.",
        "Consensus": "Cons.",
        "Strong": "Strong",
        "Risk40": "$R\\geq40$",
        "Risk60": "$R\\geq60$",
    }
    ev = pd.read_pickle(OUT / "inj_events_R.pkl")
    far = pd.read_csv(TAB / "inj_far_R.csv")
    A = pd.read_csv(TAB / "inj_auc_runs_R.csv")
    C = pd.read_csv(TAB / "T_operating_curves.csv")
    fig, axs = plt.subplots(1, 3, figsize=(W2, 2.55), gridspec_kw={"width_ratios": [1.1, 1, 1]})
    dm = ["Consensus", "Strong", "Risk40"]
    ty = ["F1", "F2", "F3", "F4"]
    pos, data, cols = [], [], []
    shade = {"Consensus": "k", "Strong": GREY, "Risk40": "#B22222"}
    for i, tp in enumerate(ty):
        for j, m in enumerate(dm):
            d = ev[(ev.Type == tp) & (ev[f"det_{m}"] == 1)][f"del_{m}"].dropna().values
            data.append(d if len(d) else np.array([np.nan]))
            pos.append(i * 4 + j)
            cols.append(shade[m])
    bp = axs[0].boxplot(
        data,
        positions=pos,
        widths=0.7,
        patch_artist=True,
        showfliers=False,
        medianprops=dict(color="w", lw=1.0),
        whiskerprops=dict(lw=0.6),
        capprops=dict(lw=0.6),
    )
    for p, c in zip(bp["boxes"], cols):
        p.set_facecolor(c)
        p.set_edgecolor(c)
    axs[0].set_xticks([1, 5, 9, 13])
    axs[0].set_xticklabels(["F1\nfade", "F2\ndropout", "F3\nspike", "F4\nERR drop"])
    axs[0].set_ylabel("Detection delay (days)")
    axs[0].legend(
        handles=[Patch(color=shade[m], label=LAB_M[m]) for m in dm],
        loc="upper center",
        ncol=3,
        fontsize=6.2,
        handlelength=1.0,
        columnspacing=0.8,
    )
    axs[0].set_ylim(-0.5, 21.5)
    axs[0].text(9, 0.8, "all 0 d", ha="center", fontsize=6.2)
    axs[0].set_title("Delay of detected events")
    panel(axs[0], "(a)", -0.2, 1.08)
    rec = pd.DataFrame({m: ev.groupby("Run")[f"det_{m}"].mean() for m in meth})
    fr = far.groupby("Run")[meth].mean()
    cs = {"Consensus_score": ("k", "-"), "Hampel_score": (GREY, "--"), "Risk": ("#B22222", ":")}
    for s_, (c, ls) in cs.items():
        g = C[C.Score == s_].sort_values("FAR")
        axs[1].plot(g.FAR, g.Recall, color=c, ls=ls, lw=0.8)
    for k in meth:
        c = "k" if k == "Consensus" else ("#B22222" if k.startswith("Risk") else GREY)
        axs[1].errorbar(
            fr[k].mean(),
            rec[k].mean(),
            xerr=fr[k].std(),
            yerr=rec[k].std(),
            fmt="o",
            ms=3.5,
            color=c,
            elinewidth=0.5,
            capsize=1.5,
            zorder=3,
        )
    POS = {
        "Consensus": (12.5, 0.43),
        "LOF": (12.5, 0.36),
        "Strong": (12.5, 0.29),
        "Risk40": (0.3, 0.72),
        "IForest": (12.5, 0.22),
        "Risk60": (3.5, 0.03),
        "Majority": (14.0, 0.95),
        "IQR": (21.0, 1.0),
        "Hampel": (27.0, 0.70),
    }
    for k in meth:
        axs[1].annotate(
            LAB_M[k],
            (fr[k].mean(), rec[k].mean()),
            xytext=POS[k],
            textcoords="data",
            fontsize=6.2,
            va="center",
            arrowprops=dict(arrowstyle="-", lw=0.4, color="#888888", shrinkA=1, shrinkB=2),
        )
    h = [
        Line2D(
            [],
            [],
            color=c,
            ls=ls,
            lw=0.8,
            label={"Consensus_score": "Consensus score", "Hampel_score": "HM score", "Risk": "Risk $R_t$"}[s_],
        )
        for s_, (c, ls) in cs.items()
    ]
    axs[1].legend(handles=h, loc="lower right", bbox_to_anchor=(1.02, 0.0), fontsize=6.0, handlelength=1.8)
    axs[1].set_xlim(-0.5, 30.5)
    axs[1].set_ylim(-0.02, 1.05)
    axs[1].set_xlabel("False alarms per 100 unit-days")
    axs[1].set_ylabel("Event recall")
    axs[1].set_title("Operating points")
    panel(axs[1], "(b)", -0.22, 1.08)
    sc = ["Hampel_score", "IQR_score", "IForest_score", "LOF_score", "Votes", "Consensus_score", "Risk"]
    nm = ["HM score", "IQR score", "IF score", "LOF score", "Votes", "Consensus score", "Risk $R_t$"]
    g = A.groupby("Score").ROC.agg(["mean", "std"]).reindex(sc)
    g2 = A.groupby("Score").PR.agg(["mean", "std"]).reindex(sc)
    y = np.arange(len(sc))
    axs[2].barh(
        y + 0.18, g["mean"], 0.34, xerr=g["std"], color=GREY, error_kw=dict(lw=0.5, capsize=1.5), label="ROC-AUC"
    )
    axs[2].barh(
        y - 0.18, g2["mean"], 0.34, xerr=g2["std"], color="k", error_kw=dict(lw=0.5, capsize=1.5), label="PR-AUC"
    )
    axs[2].axvline(0.5, color=GREY, ls=":", lw=0.6)
    axs[2].axvline(A.Prev.mean(), color="k", ls=":", lw=0.6)
    axs[2].set_yticks(y)
    axs[2].set_yticklabels(nm)
    axs[2].set_xlim(0, 1.0)
    axs[2].legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
    axs[2].set_xlabel("Score")
    axs[2].set_title("Day-level ranking")
    panel(axs[2], "(c)", -0.48, 1.08)
    fig.tight_layout(w_pad=1.0)
    save(fig, "fig06_injection_benchmark")

# Fig 7: change points (U1) and plateau-confounded U2
if go("cp"):
    CP = pd.read_csv(OUT / "tables/T_changepoints.csv", parse_dates=["Date"])
    fig, ax0 = plt.subplots(1, 1, figsize=(W2, 2.0))
    axs = [ax0]
    for ax, u, l in zip(axs, ("U1",), "a"):
        f = feat[(feat.Unit == u) & (feat.Active == 1)]
        d = det[det.Unit == u]
        if u == "U2":
            shade_plateau(ax, u, label=True)
        ax.plot(f.Date, f.T_mean7, color=COL[u], lw=0.9, label="7-day mean throughput")
        ax2 = ax.twinx()
        ax2.plot(f.Date, f.ERR_30, color="k", lw=0.7, alpha=0.8, label="30-day $\\rho$")
        ax2.set_ylabel("$\\rho_{30}$")
        ax2.spines["top"].set_visible(False)
        dens = d.set_index("Date").Consensus.rolling("14D").sum()
        ax.fill_between(dens.index, 0, dens.values, color="#B22222", alpha=0.3, lw=0, label="Consensus count (14 d)")
        if u == "U1":
            for k, x in enumerate(CP[CP.Unit == u].Date):
                ax.axvline(x, color=GREY, ls="--", lw=0.6, label="PELT change point" if k == 0 else None)
        ax.set_ylabel(f"{u} (kWh, count)")
        h1, l1 = ax.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.22), fontsize=6.3)
    axs[-1].set_xlim(COMM["U1"], feat.Date.max())
    datefmt(axs[-1])
    save(fig, "fig07_changepoints")

# Fig 8: degradation trends + power
if go("deg"):
    M = pd.read_csv(OUT / "tables/T_monthly.csv")
    M["M"] = pd.PeriodIndex(M.M, freq="M").to_timestamp()
    D = pd.read_csv(OUT / "tables/T_degradation.csv")
    P = pd.read_csv(OUT / "tables/T_trend_power.csv")
    fig, axs = plt.subplots(1, 3, figsize=(W2, 2.35))
    for k, (ax, ind, yl) in enumerate(zip(axs[:2], ("T", "ERR"), ("Mean daily throughput (kWh)", "Monthly $\\rho$"))):
        for u in ("U1", "U2"):
            g = M[M.Unit == u]
            r = D[(D.Unit == u) & (D.Indicator == ind)].iloc[0]
            x = np.arange(len(g))
            ax.plot(g.M, g[ind], "o", ms=2.5, color=COL[u], label=f"{u}")
            yy = np.median(g[ind].values - r.SenSlope * x) + r.SenSlope * x
            ax.plot(
                g.M, yy, color=COL[u], lw=1.0, ls="-" if r.p < 0.05 else "--", label=f"{u} Sen slope (p = {r.p:.3f})"
            )
        ax.set_ylabel(yl)
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
        ax.legend(fontsize=6)
        panel(ax, f'({"ab"[k]})', -0.2, 1.02)
    for u in ("U1", "U2"):
        g = P[P.Unit == u]
        axs[2].plot(g.FadePctYr, g.Power, "o-", ms=3, color=COL[u], lw=1.0, label=u)
    axs[2].axhline(0.8, color=GREY, ls=":", lw=0.6)
    axs[2].axhline(0.05, color=GREY, ls=":", lw=0.6)
    axs[2].set_xlabel("Imposed throughput fade (% yr$^{-1}$)")
    axs[2].set_ylabel("Detection power (MK-HR, $\\alpha$ = 0.05)")
    axs[2].legend()
    panel(axs[2], "(c)", -0.2, 1.02)
    fig.tight_layout(w_pad=1.0)
    save(fig, "fig08_degradation_trends")

if go("fc"):
    R = pd.read_csv(TAB / "T_forecast.csv")
    R = R[(R.Var == "R") & (R.NMIN == 30)]
    fig, axs = plt.subplots(1, 2, figsize=(W2, 2.6), sharey=True)
    mods = ["Ridge", "RandomForest", "ExtraTrees", "XGBoost", "LightGBM"]
    mk = {"A": "o", "B": "s", "C": "^"}
    off = {"U1": -0.22, "U2": 0, "U3": 0.22}
    for ax, tg, tt in zip(axs, ("y_Ec", "y_Ed"), ("Next-day charge $E_{c}(t+1)$", "Next-day discharge $E_{d}(t+1)$")):
        for u in ("U1", "U2", "U3"):
            for e in ("A", "B", "C"):
                g = R[(R.Target == tg) & (R.Unit == u) & (R.Exp == e)].set_index("Model").reindex(mods)
                ax.scatter(
                    np.arange(5) + off[u],
                    100 * g.Skill.clip(lower=-1.5),
                    marker=mk[e],
                    s=14,
                    facecolor=COL[u] if e == "B" else "none",
                    edgecolor=COL[u],
                    lw=0.8,
                )
        ax.axhline(0, color="k", lw=0.6)
        ax.set_xticks(range(5))
        ax.set_xticklabels(["Ridge", "RF", "ET", "XGB", "LGBM"])
        ax.set_title(tt)
        for x in np.arange(4) + 0.5:
            ax.axvline(x, color="#dddddd", lw=0.5)
    axs[0].set_ylabel("Skill vs persistence (%)\n(clipped at $-150$)")
    panel(axs[0], "(a)", -0.15, 1.04)
    panel(axs[1], "(b)", -0.05, 1.04)
    h = [Line2D([], [], color=COL[u], marker="s", ls="", ms=4, label=u) for u in COL] + [
        Line2D(
            [],
            [],
            color="k",
            marker=mk[e],
            ls="",
            ms=4,
            mfc="none" if e != "B" else "k",
            label={"A": "A: unit-specific", "B": "B: pooled", "C": "C: zero-shot LOUO"}[e],
        )
        for e in mk
    ]
    fig.legend(handles=h, ncol=6, loc="upper center", bbox_to_anchor=(0.5, 1.07))
    fig.tight_layout(w_pad=0.8)
    save(fig, "fig09_forecast_skill")

if go("cold"):
    P = pd.read_pickle(OUT / "forecasts_all.pkl")
    P = P[(P.Unit == "U3") & (P.Target == "y_Ec") & (P.Var == "R") & (P.NMIN == 30)]
    fig, axs = plt.subplots(1, 2, figsize=(W2, 2.4), gridspec_kw={"width_ratios": [1.7, 1]})
    act = P[(P.Exp == "Baseline") & (P.Model == "Persistence")].sort_values("Date")
    axs[0].plot(act.Date, act.y, color="k", lw=1.1, label="Measured")
    sty = {
        ("A", "ExtraTrees"): ("A: persistence, then ET", "#999999", ":"),
        ("B", "ExtraTrees"): ("B: pooled ET", COL["U3"], "-"),
        ("C", "ExtraTrees"): ("C: zero-shot ET", "#B22222", "--"),
    }
    for (e, m), (l, c, ls) in sty.items():
        g = P[(P.Exp == e) & (P.Model == m)].sort_values("Date")
        axs[0].plot(g.Date, g.yhat, color=c, ls=ls, lw=1.0, label=l)
        axs[1].plot(g.Date, (g.y - g.yhat).abs().cumsum(), color=c, ls=ls, lw=1.1, label=l)
    axs[1].plot(act.Date, (act.y - act.yhat).abs().cumsum(), color="k", lw=0.8, alpha=0.6, label="Persistence")
    sw = P[(P.Exp == "A") & (P.Model == "ExtraTrees") & (P.Fallback == 0)].Date.min()
    for ax in axs:
        ax.axvline(sw, color=GREY, ls="-.", lw=0.6)
    axs[0].text(sw, axs[0].get_ylim()[1] * 0.98, " switch to ET", fontsize=6.2, va="top", color=GREY)
    axs[0].set_ylabel("$E_{c}(t+1)$ of U3 (kWh)")
    axs[0].legend(ncol=2, fontsize=6.0, loc="lower left", bbox_to_anchor=(0.0, 1.0))
    axs[1].set_ylabel("Cumulative absolute error (kWh)")
    axs[1].legend(fontsize=6.0, loc="upper left", handlelength=1.6, borderaxespad=0.1)
    for ax in axs:
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    panel(axs[0], "(a)", -0.1, 1.16)
    panel(axs[1], "(b)", -0.2, 1.16)
    fig.tight_layout()
    save(fig, "fig10_cold_start")


# Fig 11: SHAP
if go("shap"):
    S = json.load(open(OUT / "shap_summary.json"))
    sv = np.load(OUT / "shap_y_Ec.npy")
    X = pd.read_pickle(OUT / "shapX_y_Ec.pkl")
    cols = [c for c in X.columns if c not in ("Unit", "Date")]
    imp = np.abs(sv).mean(0)
    top = np.argsort(-imp)[:12][::-1]
    fig, axs = plt.subplots(1, 2, figsize=(W2, 3.0), gridspec_kw={"width_ratios": [1.5, 1]})
    cm = LinearSegmentedColormap.from_list("bw", ["#2c7bb6", "#dddddd", "#d7191c"])
    rng = np.random.default_rng(0)
    for i, j in enumerate(top):
        v = X[cols[j]].to_numpy(float)
        lo, hi = np.nanpercentile(v, [5, 95])
        c = np.clip((v - lo) / (hi - lo + 1e-9), 0, 1)
        axs[0].scatter(sv[:, j], i + rng.uniform(-0.28, 0.28, len(v)), c=c, cmap=cm, s=3, lw=0, alpha=0.8)
    axs[0].set_yticks(range(12))
    axs[0].set_yticklabels([cols[j] for j in top], fontsize=6.5)
    axs[0].axvline(0, color="k", lw=0.5)
    axs[0].set_xlabel("SHAP value for $E_{c}(t+1)$ (kWh)")
    sm = plt.cm.ScalarMappable(cmap=cm)
    cb = fig.colorbar(sm, ax=axs[0], pad=0.01, fraction=0.04)
    cb.set_ticks([0, 1])
    cb.set_ticklabels(["low", "high"])
    cb.set_label("Feature value", fontsize=7)
    fams = ["Level", "Balance", "Rolling", "Lag", "Variability", "Calendar", "UnitID"]
    y = np.arange(len(fams))
    axs[1].barh(y + 0.18, [100 * S["y_Ec"]["family"][f] for f in fams], 0.34, color=GREY, label="$E_{c}(t+1)$")
    axs[1].barh(y - 0.18, [100 * S["y_Ed"]["family"][f] for f in fams], 0.34, color="k", label="$E_{d}(t+1)$")
    axs[1].set_yticks(y)
    axs[1].set_yticklabels(fams)
    axs[1].invert_yaxis()
    axs[1].set_xlabel("Share of mean |SHAP| (%)")
    axs[1].legend(loc="lower right")
    panel(axs[0], "(a)", -0.32, 1.02)
    panel(axs[1], "(b)", -0.3, 1.02)
    fig.tight_layout(w_pad=1.2)
    save(fig, "fig11_shap")

# Fig 12: risk index
if go("risk"):
    fig, axs = plt.subplots(3, 1, figsize=(W2, 4.6), sharex=True)
    comp = [
        ("C_A", "Anomaly evidence", "#4d4d4d"),
        ("C_F", "Forecast surprise", "#0072B2"),
        ("C_V", "Variability excess", "#E69F00"),
        ("C_D", "Throughput decline", "#CC79A7"),
        ("C_S", "Persistence", "#B22222"),
    ]
    for ax, u, l in zip(axs, ("U1", "U2", "U3"), "abc"):
        r = risk[risk.Unit == u].sort_values("Date")
        shade_plateau(ax, u, label=(u == "U2"))
        r7 = r.set_index("Date")[[c for c, _, _ in comp]].rolling(7, min_periods=1).mean()
        ax.stackplot(
            r7.index,
            *[r7[c].values for c, _, _ in comp],
            colors=[x[2] for x in comp],
            alpha=0.85,
            lw=0,
            labels=[x[1] for x in comp],
        )
        ax.plot(r.Date, r.Risk, color="k", lw=0.35, alpha=0.6, label="Daily $R_t$")
        h = r[r.Risk >= 60]
        ax.scatter(h.Date, h.Risk, s=12, marker="v", color="#B22222", zorder=5, label="High alert ($R_t\\geq60$)")
        for th in (40, 60):
            ax.axhline(th, color=GREY, ls=":", lw=0.6)
        ax.set_ylim(0, 80)
        ax.set_ylabel(f"{u} risk (0 to 100)")
        panel(ax, f"({l})", -0.07, 0.98)
    axs[0].legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.42))
    axs[-1].set_xlim(feat.Date.min(), feat.Date.max())
    datefmt(axs[-1])
    save(fig, "fig13_risk_index")

# Fig 13: ablation
if go("abl"):
    A = pd.read_csv(OUT / "tables/T_ablation.csv")
    fig, axs = plt.subplots(1, 2, figsize=(W2, 2.3))
    for ax, tg, tt in zip(axs, ("y_Ec", "y_Ed"), ("Next-day charge", "Next-day discharge")):
        for u in ("U1", "U2", "U3"):
            g = A[(A.Target == tg) & (A.Unit == u)].sort_values("Step")
            base = g.RMSE.iloc[0]
            ax.plot(g.Step, 100 * (g.RMSE / base - 1), "o-", ms=3, lw=1, color=COL[u], label=u)
        ax.axhline(0, color="k", lw=0.5)
        ax.set_xticks(range(1, 8))
        ax.set_xticklabels(["Level", "+Bal.", "+Roll.", "+Lag", "+Var.", "+Cal.", "+ID"], rotation=30)
        ax.set_title(tt)
        ax.set_ylabel("RMSE change vs Level set (%)")
    axs[0].legend()
    panel(axs[0], "(a)", -0.18, 1.02)
    panel(axs[1], "(b)", -0.18, 1.02)
    fig.tight_layout()
    save(fig, "fig12_ablation")
print("done", which)
