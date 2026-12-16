"""Figure 3: composite of the monthly panels and the daily distributions."""

from settings import OUT, ROOT

FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
from PIL import Image

a = Image.open(str(FIG / "fig03_monthly_heatmaps.png")).convert("RGB")
b = Image.open(str(FIG / "fig04_distributions.png")).convert("RGB")
W = max(a.size[0], b.size[0])
fit = lambda im: im.resize((W, int(im.size[1] * W / im.size[0])), Image.LANCZOS)
a, b = fit(a), fit(b)
gap = 60
S = Image.new("RGB", (W, a.size[1] + b.size[1] + gap), "white")
S.paste(a, (0, 0))
S.paste(b, (0, a.size[1] + gap))
S.save(str(FIG / "fig03_monthly_distributions.png"), dpi=(600, 600))
