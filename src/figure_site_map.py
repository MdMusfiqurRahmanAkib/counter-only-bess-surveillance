"""Figure 1: study-site map. Boundaries: geoBoundaries ADM3 for Bangladesh (CC BY 4.0), data/bangladesh_adm3.geojson."""

from settings import OUT, ROOT

FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
import json, numpy as np, matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Rectangle, FancyArrowPatch, ConnectionPatch
from shapely.geometry import shape, Point
from shapely.ops import unary_union

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["TeX Gyre Termes", "Liberation Serif"],
        "font.size": 8,
        "mathtext.fontset": "stix",
        "axes.linewidth": 0.6,
        "xtick.labelsize": 6.8,
        "ytick.labelsize": 6.8,
    }
)
GEO = ROOT / "data" / "bangladesh_adm3.geojson"
SEA = "#e8f1f8"
g = json.load(open(GEO))
F = [(f["properties"], shape(f["geometry"])) for f in g["features"]]
CTG_CITY = {
    "Bakalia",
    "Bayejid Bostami",
    "Chak Bazar",
    "Chandgaon",
    "Chittagong Port",
    "Double Mooring",
    "Halishahar",
    "Khulshi",
    "Pahartali",
    "Panchlaish",
    "Patenga",
    "Anowara",
}


def is_ctg(p):
    return p.get("district_name") == "Chattogram" or (
        not p.get("district_name") and p.get("source_name", p.get("name")) in CTG_CITY
    )


country = unary_union([s for _, s in F]).buffer(0)
ctg = unary_union([s for p, s in F if is_ctg(p)]).buffer(0)
sita = unary_union([s for p, s in F if p.get("name") == "Sitakunda"]).buffer(0)
SITE = (91.7506, 22.4281)  # Bhatiary union, Sitakunda Upazila
CITY = (91.8317, 22.3384)
print(
    "site in Sitakunda polygon:", sita.contains(Point(SITE)), " distance (deg):", round(sita.distance(Point(SITE)), 4)
)


def draw(ax, geom, **kw):
    geoms = getattr(geom, "geoms", [geom])
    for gg in geoms:
        ax.add_patch(MPoly(np.asarray(gg.exterior.coords), closed=True, **kw))
        for r in gg.interiors:
            ax.add_patch(
                MPoly(
                    np.asarray(r.coords),
                    closed=True,
                    fc=SEA,
                    ec=kw.get("ec", "k"),
                    lw=kw.get("lw", 0.4),
                    zorder=kw.get("zorder", 2),
                )
            )


def deg(ax):
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.1f}°E"))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.1f}°N"))
    ax.set_aspect(1 / np.cos(np.deg2rad(23.0)))


fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 3.55), gridspec_kw={"width_ratios": [1, 1.12]})
for ax in (a1, a2):
    ax.set_facecolor(SEA)
# (a) national context
draw(a1, country, fc="#f2f2f2", ec="#333333", lw=0.6, zorder=1)
for p, s in F:
    draw(a1, s, fc="none", ec="#c8c8c8", lw=0.15, zorder=2)
draw(a1, ctg, fc="#bdbdbd", ec="#333333", lw=0.5, zorder=3)
draw(a1, sita, fc="#d55e00", ec="#7a3300", lw=0.4, zorder=4)
BOX = (91.45, 22.12, 92.05, 22.92)
a1.add_patch(Rectangle(BOX[:2], BOX[2] - BOX[0], BOX[3] - BOX[1], fc="none", ec="k", lw=0.8, zorder=5))
a1.plot(90.4125, 23.8103, "s", ms=3.2, color="k", zorder=6)
a1.text(90.52, 23.81, "Dhaka", fontsize=6.8, va="center")
a1.text(89.3, 21.25, "Bay of Bengal", fontsize=7.2, style="italic", color="#3b6a8f")
a1.text(91.15, 21.55, "Chattogram\ndistrict", fontsize=6.5, ha="center", va="top")
a1.annotate("", xy=(91.62, 22.05), xytext=(91.25, 21.62), arrowprops=dict(arrowstyle="-", lw=0.4, color="#444444"))
a1.set_xlim(88.0, 92.75)
a1.set_ylim(20.55, 26.7)
deg(a1)
a1.set_xticks([88.5, 90.0, 91.5])
a1.set_yticks([21, 22.5, 24, 25.5])
a1.text(0.02, 0.98, "(a)", transform=a1.transAxes, fontweight="bold", fontsize=9, va="top")
# (b) zoom
for p, s in F:
    if s.intersects(Point((BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2).buffer(0.7)):
        fc = "#d55e00" if p.get("name") == "Sitakunda" else ("#e0e0e0" if is_ctg(p) else "#f7f7f7")
        draw(a2, s, fc=fc, ec="#8a8a8a", lw=0.35, zorder=2)
a2.plot(*SITE, marker="*", ms=13, mfc="white", mec="k", mew=0.9, zorder=7)
a2.plot(*CITY, "s", ms=3.5, color="k", zorder=7)
a2.annotate(
    "Study site, Bhatiary\n22.43°N, 91.75°E",
    SITE,
    xytext=(91.505, 22.30),
    fontsize=6.9,
    ha="left",
    zorder=8,
    arrowprops=dict(arrowstyle="-", lw=0.5, color="k", shrinkB=6),
    bbox=dict(boxstyle="square,pad=0.25", fc="white", ec="k", lw=0.5),
)
a2.text(CITY[0] + 0.02, CITY[1] - 0.025, "Chattogram city", fontsize=6.8, va="top")
a2.text(91.66, 22.64, "Sitakunda\nUpazila", fontsize=6.8, ha="center", color="white", fontweight="bold", zorder=6)
a2.text(91.47, 22.235, "Bay of Bengal", fontsize=7.0, style="italic", color="#3b6a8f")
a2.set_xlim(BOX[0], BOX[2])
a2.set_ylim(BOX[1], BOX[3])
deg(a2)
a2.set_xticks([91.5, 91.7, 91.9])
a2.set_yticks([22.2, 22.4, 22.6, 22.8])
# scale bar (10 km) and north arrow
km = 10 / (111.32 * np.cos(np.deg2rad(22.5)))
x0, y0 = 91.47, 22.155
a2.plot([x0, x0 + km], [y0, y0], color="k", lw=2.0, solid_capstyle="butt", zorder=8)
a2.text(x0 + km / 2, y0 + 0.012, "10 km", ha="center", fontsize=6.5, zorder=8)
a2.annotate(
    "N",
    xy=(92.01, 22.89),
    xytext=(92.01, 22.81),
    ha="center",
    fontsize=7.5,
    fontweight="bold",
    arrowprops=dict(arrowstyle="-|>", lw=0.8, color="k"),
    zorder=8,
)
a2.text(0.02, 0.98, "(b)", transform=a2.transAxes, fontweight="bold", fontsize=9, va="top", zorder=9)
for xy in ((BOX[2], BOX[3]), (BOX[2], BOX[1])):
    fig.add_artist(
        ConnectionPatch(
            xyA=xy,
            coordsA=a1.transData,
            xyB=(0, 1) if xy[1] == BOX[3] else (0, 0),
            coordsB=a2.transAxes,
            lw=0.5,
            color="#555555",
            ls=(0, (2, 1.5)),
        )
    )
fig.tight_layout(w_pad=2.2)
fig.savefig(str(FIG / "fig01_site_map.png"), dpi=600, bbox_inches="tight", pad_inches=0.03)
