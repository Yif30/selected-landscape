"""Plot the two-panel Fig. 4 from the final figure_data/Fig4 tables."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
from matplotlib.lines import Line2D

from geo_common import OUT, ROOT, geo_source_path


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
BC = {
    "Digital production": "#587E98",
    "Performance": "#D6A071",
    "Consumption": "#E1BF86",
    "Social interaction": "#9A7060",
    "Rest": "#B8C9AD",
    "Movement": "#ACB9C6",
    "Other": "#D9D9D9",
}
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=OUT / "figure_data/Fig4")
    parser.add_argument("--output", type=Path, default=OUT / "figures")
    args = parser.parse_args()
    data_dir = args.data_dir.resolve()
    out_dir = args.output.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    scale = pd.read_csv(data_dir / "Fig4a_scale_grid.csv")
    b = pd.read_csv(data_dir / "Fig4b_candidates.csv")
    c = pd.read_csv(data_dir / "Fig4d_behavior_components.csv")
    net = pd.read_csv(data_dir / "Fig4c_net_effects.csv")
    xr = pd.read_csv(geo_source_path("geography_indicators.csv"), keep_default_na=False)
    xr = xr[xr["kind"].isin(["numeric", "categorical"])].copy()
    if scale.empty or b.empty or c.empty or net.empty:
        raise AssertionError("Fig. 4 input tables must be non-empty")
    if set(xr["term"]) != set(XL):
        raise AssertionError("indicator registry terms differ from Fig. 4 label mapping")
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

    W, H = 178, 208
    origin = 108
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))

    def ax(x, y, w, h):
        return fig.add_axes([x / W, 1 - (y - origin + h) / H, w / W, h / H])

    def text(x, y, s, size=7.5, **kw):
        return fig.text(x / W, 1 - (y - origin) / H, s, fontsize=size, va="top", **kw)

    def title(letter, x, y, s):
        text(x, y, letter, 10.5, weight="bold")
        text(x + 5, y + 0.2, s, 9, weight="bold")

    def bare(aa):
        for sp in aa.spines.values():
            sp.set_visible(False)
        aa.tick_params(length=0)

    # Joint and decomposition panels share the predictor column.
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
    title("a", 44, 112, "Multivariable associations")
    title("b", 115, 112, "Behavioral decomposition")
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
    if set(net["term"]) != set(rows) or set(c["term"]) != set(rows):
        raise AssertionError("decomposition tables do not cover all predictor rows")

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
    text(115 + 13.5, 119, "Focal figures\nMedia-oriented\nshare", 7.5, ha="center", weight="bold", linespacing=1.2)
    text(147 + 13.5, 119, "Background figures\nEveryday-practice\nshare", 7.5, ha="center", weight="bold", linespacing=1.2)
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
    csum = 0
    for i, outcome in enumerate(["focal_media_share", "background_everyday_share"]):
        ca = ax(115 + i * 32, top, 27, h)
        ca.set(xlim=(-10, 10), ylim=(nrows - 0.45, -0.45), yticks=[], xticks=[-10, 0, 10])
        ca.axvline(0, color="#9BA3A6", lw=0.5, zorder=0)
        ca.tick_params(axis="x", length=2, pad=2)
        for sp in ["left", "top", "right"]:
            ca.spines[sp].set_visible(False)
        for yy, g in headers:
            ca.axhspan(yy - 0.4, yy + 0.5, color="white", zorder=1)
        for t in rows:
            yy = cy[t]
            nn = net[net["term"].eq(t) & net["outcome"].eq(outcome)].iloc[0]
            dd = c[c["term"].eq(t) & c["outcome"].eq(outcome)]
            left = right = 0
            for r in dd.itertuples():
                v = r.effect_pp
                start = right if v >= 0 else left
                ca.barh(yy, v, left=start, height=0.5, color=BC[r.component], edgecolor="none", zorder=2)
                if v >= 0:
                    right += v
                else:
                    left += v
            if not (-10 <= left <= right <= 10 and nn.low_pp >= -10 and nn.high_pp <= 10):
                raise AssertionError(f"decomposition outside Fig. 4 axis: {outcome} {t}")
            ca.errorbar(
                nn.estimate_pp,
                yy - 0.05,
                xerr=[[nn.estimate_pp - nn.low_pp], [nn.high_pp - nn.estimate_pp]],
                fmt="D",
                mfc="#202020" if nn.q_global < 0.05 else "white",
                mec="#202020",
                mew=0.6,
                ms=2.5,
                lw=0.5,
                ecolor="#202020",
                capsize=0,
                zorder=5,
            )
            csum += 1
    text(144.5, 269, "Estimate (pp per SD / contrast)", 7.5, ha="center")
    fig.legend(
        [Patch(facecolor=v) for v in BC.values()]
        + [Line2D([], [], marker="D", mfc="white", mec="#202020", color="#202020", ms=3, lw=0.6)],
        list(BC) + ["Net + 95% CI"],
        loc="upper left",
        bbox_to_anchor=(112 / W, 1 - (275 - origin) / H),
        ncol=2,
        fontsize=7.5,
        handlelength=1,
        handletextpad=0.4,
        columnspacing=0.8,
        labelspacing=0.2,
        borderaxespad=0,
    )
    text(112, 290, r"Filled diamonds indicate $q$ < 0.05.", 7.5)
    text(3, 298, "a  Teal indicates a positive marginal effect and orange a negative one.", 7.5)
    fig.legend(
        [
            Line2D([], [], marker="o", mfc=POS, mec=POS, ls="", ms=3.5),
            Line2D([], [], marker="o", mfc="white", mec=POS, ls="", ms=3.5),
            Line2D([], [], marker="s", mfc="none", mec="#455157", ls="", ms=4.5),
            Line2D([], [], marker="*", mfc="white", mec="#455157", ls="", ms=5.5),
        ],
        [r"Retained: $q$ < 0.05, same sign", "Not retained", "Sign reversal", r"Reversal with $q$ < 0.05"],
        loc="upper left",
        bbox_to_anchor=(3 / W, 1 - (303 - origin) / H),
        ncol=4,
        columnspacing=1.2,
        fontsize=7.5,
        handlelength=1,
        handletextpad=0.4,
        labelspacing=0.2,
        borderaxespad=0,
    )
    text(3, 310, r"† Linear path is the reference. Morphology $q$ tests the full factor. All $q$ values use global FDR correction.", 7.5)

    # Drawing-time sanity checks derived from the tables themselves.
    if csum != len(rows) * 2:
        raise AssertionError("decomposition net-row count mismatch")
    err = (
        c.groupby(["term", "outcome"])["effect_pp"].sum()
        - net.set_index(["term", "outcome"])["estimate_pp"]
    ).abs().max()
    if err >= 1e-8:
        raise AssertionError(f"component additivity error too large: {err}")
    for ext in ["pdf", "svg", "png"]:
        fig.savefig(out_dir / f"Fig4.{ext}", dpi=600)
    plt.close(fig)
    print(
        "FIG4 SAVED",
        {
            "candidates": int(len(b)),
            "candidate_significant": int(bsig),
            "candidate_reversals": int(brev),
            "decomposition_net_rows": int(csum),
            "max_additivity_error_pp": float(err),
            "output": str(out_dir / "Fig4.pdf"),
        },
    )


if __name__ == "__main__":
    main()
