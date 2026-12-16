"""Figure 4: signal-flow diagram of the framework (drawn with matplotlib)."""

from settings import OUT, ROOT

FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
import numpy as np, matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, FancyArrowPatch, Wedge

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["TeX Gyre Termes", "Liberation Serif"],
        "mathtext.fontset": "stix",
        "hatch.linewidth": 0.4,
    }
)
K, G1, G2 = "#000000", "#555555", "#bdbdbd"
fig = plt.figure(figsize=(7.2, 4.15))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 100)
ax.set_ylim(0, 57.5)
ax.axis("off")


def rect(x, y, w, h, lw=0.8, ls="-", fc="white", hatch=None, z=2):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=K, lw=lw, ls=ls, hatch=hatch, zorder=z))


def arr(p, q, ls="-", lw=0.8, col=K, ms=7):
    ax.add_patch(
        FancyArrowPatch(
            p, q, arrowstyle="-|>", mutation_scale=ms, lw=lw, color=col, ls=ls, shrinkA=0, shrinkB=0, zorder=3
        )
    )


def line(xs, ys, ls="-", lw=0.8, col=K, z=3):
    ax.plot(xs, ys, color=col, lw=lw, ls=ls, zorder=z, solid_capstyle="butt")


def t(x, y, s, size=6.6, ha="center", va="center", **kw):
    ax.text(x, y, s, fontsize=size, ha=ha, va=va, zorder=5, **kw)


# ---------------- field site glyph
X0 = 1.5
ax.add_patch(
    Polygon(
        [[X0 + 0.8, 47], [X0 + 10.5, 47], [X0 + 12, 53.5], [X0 + 2.3, 53.5]],
        closed=True,
        fc="white",
        ec=K,
        lw=0.8,
        zorder=2,
    )
)
for k in range(1, 4):
    a = k / 4
    line([X0 + 0.8 + 9.7 * a + 1.5 * 0, X0 + 2.3 + 9.7 * a], [47, 53.5], lw=0.4)
line([X0 + 1.55, X0 + 11.25], [50.25, 50.25], lw=0.4)
t(X0 + 6.4, 55.4, "PV array (5.2 kW)", 6.2)
for i, (yy, u) in enumerate(((40, "U1"), (34.5, "U2"), (29, "U3"))):
    rect(X0 + 2.5, yy, 7.0, 3.6, lw=0.8)
    rect(X0 + 9.5, yy + 1.1, 0.8, 1.4, lw=0.6, fc=K)
    for j in range(3):
        ax.add_patch(
            Rectangle(
                (X0 + 3.2 + j * 2.1, yy + 0.6), 1.5, 2.4, fc=G2 if j < 2 - i % 2 else "white", ec=G1, lw=0.4, zorder=3
            )
        )
    t(X0 + 1.2, yy + 1.8, u, 6.2, ha="right")
line([X0 + 6.4, X0 + 6.4], [47, 43.6], lw=0.6)
t(X0 + 6.0, 25.6, "Bhatiary, Chattogram", 6.0)
t(X0 + 6.0, 23.4, r"853 d $\times$ 3 units", 6.0)
# grid with load-shedding
t(X0 + 6.0, 20.6, "feeder with load-shedding", 5.6, style="italic", color=G1)

# ---------------- injection summing node and counters
arr((X0 + 11.3, 35.5), (17.6, 35.5))
ax.add_patch(Circle((19.0, 35.5), 1.4, fc="white", ec=K, lw=0.8, zorder=4))
t(19.0, 35.45, "+", 8)
arr((20.4, 35.5), (22.6, 35.5))
rect(22.6, 27.5, 10.6, 16.0)
t(27.9, 41.4, "Vendor counters", 6.6, weight="bold")
for k, s in enumerate(
    (r"$E_c(t),\ E_d(t)$", r"$E_c^{\mathrm{tot}}(t),\ E_d^{\mathrm{tot}}(t)$", r"no $V, I, T$, SOC", "no fault labels")
):
    t(27.9, 38.2 - 2.7 * k, s, 6.3, color=K if k < 2 else G1)

# ---------------- integrity operator with plateau sketch
arr((33.2, 35.5), (35.6, 35.5))
rect(35.6, 27.5, 14.8, 16.0)
t(43.0, 41.4, r"Integrity operator $\Gamma$", 6.6, weight="bold")
xs = np.linspace(37, 49, 60)
rng = np.random.default_rng(3)
ys = 35.2 + 1.6 * np.sin(xs * 1.7) * rng.uniform(0.4, 1, 60)
pl = (xs > 41.2) & (xs < 45.2)
ys[pl] = 36.4
ax.add_patch(Rectangle((41.2, 33.0), 4.0, 5.0, fc="none", ec=G1, lw=0.0, hatch="////", zorder=2))
line(xs, ys, lw=0.7)
line([37, 41.2, 41.2, 45.2, 45.2, 49], [30.4, 30.4, 31.7, 31.7, 30.4, 30.4], lw=0.7)
t(36.6, 31.0, r"$\pi_t$", 6.2, ha="left")
t(43.2, 39.0, "plateau", 5.6, color=G1)
t(43.0, 28.6, r"reconcile, $t_0$, mask $\pi_t$", 5.8)

# ---------------- feature map
arr((50.4, 35.5), (52.8, 35.5))
rect(52.8, 27.5, 9.6, 16.0)
t(57.6, 41.4, r"Causal map $\phi$", 6.6, weight="bold")
t(57.6, 37.6, r"$\mathbf{x}_t=\phi(E_{\leq t})$", 6.4)
t(57.6, 34.6, r"$\mathbf{x}_t\in\mathbb{R}^{157}$", 6.4)
t(57.6, 31.6, "7 families", 6.0, color=G1)
t(57.6, 29.2, r"windows end at $t$", 5.6, color=G1)

# ---------------- bus to branches
BX = 64.4
line([62.4, BX], [35.5, 35.5])
line([BX, BX], [20.4, 50.6])
ys_b = {"A": 50.6, "F": 35.5, "D": 20.4}
for k, y0 in ys_b.items():
    arr((BX, y0), (66.0, y0))
BW, BH = 15.4, 11.6
# branch A: consensus gate
yA = ys_b["A"] - BH / 2
rect(66.0, yA, BW, BH)
t(73.7, yA + BH - 1.4, "Cross-family consensus", 6.4, weight="bold")
rect(67.0, yA + 5.6, 4.6, 2.4, lw=0.6)
t(69.3, yA + 6.8, r"$h\vee q$", 6.0)
rect(67.0, yA + 1.6, 4.6, 2.4, lw=0.6)
t(69.3, yA + 2.8, r"$f\vee \ell$", 6.0)
gx, gy = 74.6, yA + 4.8
ax.add_patch(
    Polygon(
        [[gx, gy - 2.2], [gx + 2.0, gy - 2.2], [gx + 2.0, gy + 2.2], [gx, gy + 2.2]],
        closed=True,
        fc="white",
        ec=K,
        lw=0.7,
        zorder=3,
    )
)
ax.add_patch(Wedge((gx + 2.0, gy), 2.2, -90, 90, fc="white", ec=K, lw=0.7, zorder=3))
line([71.6, 73.2, 73.2, gx], [yA + 6.8, yA + 6.8, gy + 1.1, gy + 1.1], lw=0.6)
line([71.6, 73.2, 73.2, gx], [yA + 2.8, yA + 2.8, gy - 1.1, gy - 1.1], lw=0.6)
line([gx + 4.2, 80.6], [gy, gy], lw=0.6)
t(80.0, gy + 1.4, r"$C_t$", 6.0)
t(68.1, yA + 4.3, "distrib.", 4.9, color=G1, ha="left")
t(68.1, yA + 0.6, "context.", 4.9, color=G1, ha="left")
# branch F: forecaster
yF = ys_b["F"] - BH / 2
rect(66.0, yF, BW, BH)
t(73.7, yF + BH - 1.4, "Cross-unit forecaster", 6.4, weight="bold")
xx = np.linspace(67.2, 75.6, 40)
yy = yF + 4.6 + 1.4 * np.sin(xx * 1.3) + 0.5 * np.sin(xx * 4.1)
line(xx, yy, lw=0.7)
line(xx, yF + 4.6 + 1.25 * np.sin(xx * 1.3 - 0.25), lw=0.7, ls=(0, (2, 1.2)), col=G1)
t(78.6, yF + 6.3, "A | B | C", 6.0)
t(78.6, yF + 4.1, "zero-shot", 5.4, color=G1)
t(78.6, yF + 2.0, "TreeSHAP", 5.4, color=G1)
t(71.4, yF + 1.0, r"$\hat E(t{+}1)$ vs $E(t{+}1)$", 5.4, color=G1)
# branch D: regime and trend
yD = ys_b["D"] - BH / 2
rect(66.0, yD, BW, BH)
t(73.7, yD + BH - 1.4, "Regime and trend tests", 6.4, weight="bold")
xs2 = np.linspace(67.2, 80.4, 80)
lvl = np.where(xs2 < 71.2, 2.0, np.where(xs2 < 76.0, 4.6, 3.2))
yy2 = yD + 1.8 + lvl + 0.35 * np.sin(xs2 * 6)
line(xs2, yy2, lw=0.6)
for xc in (71.2, 76.0):
    line([xc, xc], [yD + 1.0, yD + 8.4], lw=0.6, ls=(0, (2, 1.5)), col=G1)
t(73.7, yD + 0.6, r"PELT, MK$_{HR}$, Theil$-$Sen", 5.4, color=G1)

# ---------------- weighted summation
SX, SY = 86.2, 35.5
ax.add_patch(Circle((SX, SY), 2.0, fc="white", ec=K, lw=0.9, zorder=4))
t(SX, SY, r"$\Sigma$", 8.4)
line([81.4, 83.6], [ys_b["A"], ys_b["A"]])
line([83.6, 83.6], [ys_b["A"], SY + 1.4])
arr((83.6, SY + 1.4), (SX - 1.45, SY + 1.4), ms=5)
arr((81.4, SY), (SX - 2.0, SY), ms=5)
line([81.4, 83.6], [ys_b["D"], ys_b["D"]])
line([83.6, 83.6], [ys_b["D"], SY - 1.4])
arr((83.6, SY - 1.4), (SX - 1.45, SY - 1.4), ms=5)
t(84.2, ys_b["A"] + 1.2, r"$c_A, c_S$", 5.8, ha="left")
t(82.5, SY + 0.95, r"$c_F$", 5.8, va="bottom")
t(84.2, ys_b["D"] + 1.2, r"$c_V, c_D$", 5.8, ha="left")
t(SX, SY + 3.0, r"$w_k$", 6.0)
# output alert with decomposition glyph
arr((SX + 2.0, SY), (90.4, SY), ms=6)
rect(90.4, 27.5, 8.4, 16.0)
t(94.6, 41.4, r"$R_t$", 7.4, weight="bold")
t(94.6, 39.1, "alert bands", 5.6, color=G1)
hs = [2.6, 2.0, 1.3, 0.9, 0.6]
pats = ["", "////", "....", "xxxx", "\\\\\\\\"]
y0 = 28.8
for hgt, pt in zip(hs, pats):
    ax.add_patch(Rectangle((92.6, y0), 2.4, hgt, fc="white" if pt else G2, ec=K, lw=0.5, hatch=pt or None, zorder=3))
    y0 += hgt
for th, lab in ((32.4, "40"), (34.8, "60")):
    line([92.0, 96.0], [th, th], lw=0.5, ls=(0, (1.5, 1)))
    t(96.3, th, lab, 5.0, ha="left")

# ---------------- validation loop (dashed)
rect(1.5, 1.8, 30.0, 9.6, ls=(0, (3, 2)), lw=0.8)
t(16.5, 9.2, r"Fault injection $\Phi_F$ (30 Monte Carlo runs)", 6.4, weight="bold")
for k, (lab, f) in enumerate(
    (("F1 fade", "ramp"), ("F2 dropout", "zero"), ("F3 spike", "spike"), ("F4 " + r"$\rho$" + " collapse", "half"))
):
    x0 = 3.2 + 7.2 * k
    xq = np.linspace(x0, x0 + 5.2, 30)
    if f == "ramp":
        yq = 5.6 - np.clip((xq - x0 - 1.5) / 3.2, 0, 1) * 1.6
    elif f == "zero":
        yq = np.where((xq > x0 + 1.8) & (xq < x0 + 3.6), 3.6, 5.6)
    elif f == "spike":
        yq = np.where(np.abs(xq - x0 - 2.6) < 0.2, 7.4, 5.6)
    else:
        yq = np.where(xq > x0 + 1.8, 4.6, 5.6)
    line(xq, yq, lw=0.7)
    t(x0 + 2.6, 2.9, lab, 5.4)
line([19.0, 19.0], [11.4, 34.1], ls=(0, (3, 2)))
arr((19.0, 30.0), (19.0, 34.1), ls=(0, (3, 2)))
t(19.6, 22.0, r"$\tilde E=E\oplus\Phi_F$", 5.8, ha="left", color=G1)
rect(66.0, 1.8, 32.8, 9.6, ls=(0, (3, 2)), lw=0.8)
t(82.4, 9.2, "Ground-truth benchmark", 6.4, weight="bold")
t(82.4, 6.3, "event recall, delay, false-alarm rate", 5.8)
t(82.4, 3.7, "day-level ROC-AUC and PR-AUC", 5.8)
line([31.5, 66.0], [6.6, 6.6], ls=(0, (3, 2)))
arr((60.0, 6.6), (66.0, 6.6), ls=(0, (3, 2)))
t(48.7, 7.6, "injected labels", 5.6, color=G1)
line([94.6, 94.6], [27.5, 11.4], ls=(0, (3, 2)))
arr((94.6, 14.0), (94.6, 11.4), ls=(0, (3, 2)))
t(95.2, 19.0, "alerts", 5.6, ha="left", color=G1)
# stage annotations
for x, s in (
    (1.5, "Field system"),
    (22.6, "Data validation"),
    (52.8, "Representation"),
    (66.0, "Label-free analytics"),
    (86.0, "Fusion"),
):
    t(x, 57.0, s, 5.8, ha="left", style="italic", color=G1)
fig.savefig(str(FIG / "fig04_framework.png"), dpi=600, bbox_inches="tight", pad_inches=0.03)
