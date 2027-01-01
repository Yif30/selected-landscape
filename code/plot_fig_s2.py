"""Draw the Fig. S2 multivariable association matrix for the SI caption."""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from geo_common import geo_source_path

ENV = [
    "Architecture",
    "Natural features",
    "Street infrastructure",
    "Landscape decoration",
    "Commercial signage",
    "Consumption interfaces",
    "Display facilities",
]
BEH = [
    "Digital production",
    "Performance",
    "Consumption",
    "Social interaction",
    "Rest",
    "Movement",
]
XL = {
    "log_density": "POI density",
    "diversity": "POI diversity",
    "commercial_share": "Commercial POI share",
    "tourism_share": "Tourism POI share",
    "impervious_share": "Impervious-surface share",
    "water_share": "Water share",
    "vegetation_water_share": "Vegetation + water share",
    "log_junction_density": "Junction density",
    "pedestrian_length_share": "Pedestrian-road share",
    "log_population_density": "Residential population density",
    "log_nightlight": "Nighttime light (1 km)",
    "building_coverage": "Building coverage",
    "log_median_building_area": "Median footprint area",
    "median_compactness": "Footprint compactness",
    "orientation_coherence4": "Orientation coherence",
    "log_area_heterogeneity": "Footprint-size heterogeneity",
    "log_building_density": "Building density",
    "median_elongation": "Footprint elongation",
    "log_nearest_centroid_distance": "Nearest-building distance",
    "elevation_relief_m": "Elevation relief",
    "mean_slope_deg": "Mean slope",
    "mean_elevation_m": "Mean elevation",
    "brand_share": "Listed-brand POI share",
    "morphology": "Block morphology",
    "city_log_gdp_total": "City GDP",
    "city_log_gdp_pc": "City GDP per capita",
    "city_log_population": "City population",
    "city_primary_share": "City primary-sector share",
    "city_secondary_share": "City secondary-sector share",
    "city_tertiary_share": "City tertiary-sector share",
    "city_urban_share": "City urbanization",
    "prov_log_gdp_total": "Provincial GDP",
    "prov_log_gdp_pc": "Provincial GDP per capita",
    "prov_log_population": "Provincial population",
    "prov_primary_share": "Provincial primary-sector share",
    "prov_secondary_share": "Provincial secondary-sector share",
    "prov_tertiary_share": "Provincial tertiary-sector share",
    "prov_urban_share": "Provincial urbanization",
    "prov_log_income_pc": "Provincial income per capita",
}
LAYERS = ["邻近环境", "城市背景", "省级背景"]
POS = "#2A7B76"
NEG = "#D27B2C"


def plot_s2(source: Path, out_dir: Path):
    b = pd.read_csv(source)
    assert len(b) == 75 and not b.duplicated(["outcome", "term"]).any()
    xr = pd.read_csv(geo_source_path("geography_indicators.csv"), keep_default_na=False)
    xr = xr[xr["kind"].isin(["numeric", "categorical"])].copy()
    if set(xr["term"]) != set(XL):
        raise AssertionError("indicator registry terms differ from Fig. S2 label mapping")
    xl = dict(XL)
    xl.update(
        {
            "shape_street_network": "Street network vs linear path †",
            "shape_node_cluster": "Node cluster vs linear path †",
        }
    )
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.size": 7.5,
            "mathtext.fontset": "custom",
            "mathtext.rm": "Arial",
            "mathtext.it": "Arial:italic",
            "mathtext.bf": "Arial:bold",
            "axes.labelsize": 7.5,
            "xtick.labelsize": 7.5,
            "ytick.labelsize": 7.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.6,
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
            "text.color": "#252A2D",
            "axes.labelcolor": "#252A2D",
            "legend.frameon": False,
            "savefig.facecolor": "white",
        }
    )

    W, H = 118, 187
    origin = 116
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))

    def ax(x, y, w, h):
        return fig.add_axes([x / W, 1 - (y - origin + h) / H, w / W, h / H])

    def text(x, y, s, size=7.5, **kw):
        return fig.text(x / W, 1 - (y - origin) / H, s, fontsize=size, va="top", **kw)

    def bare(aa):
        for sp in aa.spines.values():
            sp.set_visible(False)
        aa.tick_params(length=0)
    rows = []
    headers = []
    cy = {}
    y = 0
    for layer in LAYERS:
        headers.append(
            (y, {"邻近环境": "Neighborhood", "城市背景": "City", "省级背景": "Provincial"}[layer])
        )
        y += 1.1
        for t in xr[xr["layer"].eq(layer)]["term"]:
            for term in (["shape_street_network", "shape_node_cluster"] if t == "morphology" else [t]):
                rows.append(term)
                cy[term] = y
                y += 1
        y += 0.55
    nrows = y - 0.55
    top, bottom = 130, 263
    h = bottom - top
    bouts = (
        [f"scene_S{i}" for i in range(1, 5)]
        + ["environment_gini"]
        + [f"env_gini_{i}" for i in range(1, 8)]
        + [f"focal_behavior_{i}" for i in range(1, 7)]
        + [f"background_behavior_{i}" for i in range(1, 7)]
    )
    names = (
        ["S1 Local", "S2 Curated local", "S3 Glocal", "S4 Global"]
        + ["Overall"]
        + ENV
        + BEH
        + BEH
    )
    if set(b["outcome"]) - set(bouts):
        raise AssertionError(f"unexpected candidate outcomes: {set(b['outcome']) - set(bouts)}")
    if set(b["term"]) - set(cy):
        raise AssertionError(f"unexpected candidate terms: {set(b['term']) - set(cy)}")

    ba = ax(44, top, 64, h)
    bare(ba)
    ba.set(xlim=(-0.5, 23.5), ylim=(nrows - 0.45, -0.45), xticks=[], yticks=[])
    for i0, i1 in [(-0.5, 3.5), (3.5, 11.5), (11.5, 17.5), (17.5, 23.5)]:
        ba.add_patch(
            Rectangle((i0 + 0.08, -0.45), i1 - i0 - 0.16, nrows, facecolor="#F7F9F9", edgecolor="none", zorder=0)
        )
    for x, label in [
        (1.5, "Scene\nforms"),
        (7.5, "Environmental\nGini"),
        (14.5, "Focal-\nfigure\nbehaviors"),
        (20.5, "Background-\nfigure\nbehaviors"),
    ]:
        text(44 + (x + 0.5) / 24 * 64, 119, label, 7.5, ha="center", weight="bold", linespacing=1.05)
    for j, name in enumerate(names):
        fig.text(
            (44 + (j + 0.5) / 24 * 64) / W,
            1 - (265 - origin) / H,
            name,
            fontsize=7.5,
            rotation=-90,
            rotation_mode="anchor",
            ha="left",
            va="center",
        )
    for yy, g in headers:
        py = top + (yy + 0.45) / nrows * h
        text(42, py - 1, g, 8, ha="right", weight="bold", color="#43545C")
        ba.axhspan(yy - 0.4, yy + 0.5, color="white", zorder=1)
    for t in rows:
        text(
            42,
            top + (cy[t] + 0.45) / nrows * h - 1.15,
            xl[t],
            7.5,
            ha="right",
            weight="bold" if xl[t] in ["POI density", "Footprint-size heterogeneity", "City population"] else "normal",
        )
    bsig = 0
    brev = 0
    for r in b.itertuples():
        yy = cy[r.term]
        xx = bouts.index(r.outcome)
        color = POS if r.ame_joint > 0 else NEG
        sig = r.q_joint_global < 0.05
        rev = np.sign(r.ame_joint) != np.sign(r.ame_uni)
        if not (sig and rev):
            ba.plot(
                xx,
                yy,
                "o",
                mfc=color if sig and not rev else "white",
                mec=color,
                mew=0.75,
                ms=3.5,
                zorder=3,
            )
        if rev:
            ba.plot(xx, yy, "s", mfc="none", mec="#455157", mew=0.5, ms=6.3 if sig else 5.3, zorder=4)
            brev += 1
        if sig and rev:
            ba.plot(xx, yy, marker="*", ls="", mfc="white", mec=color, mew=0.6, ms=5.5, zorder=5)
        bsig += int(sig)
    assert bsig == 7 and brev == int((np.sign(b.ame_joint) != np.sign(b.ame_uni)).sum())
    for ext in ("pdf", "png"):
        fig.savefig(out_dir / f"FigS2.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
