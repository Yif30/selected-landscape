"""Build the final plotting tables for Fig. 4 from public repository inputs.

Panels:
  a  scale-comparison grid (189 outcome x layer estimates) + outcome coverage
  b  candidate-level univariate vs joint model comparison (75 candidates)
  c  same-sample linear decomposition of two role-function outcomes into
     six focal / background behaviour components (80 net effects, 320 parts)

All behaviour components are computed from the final public ``data/behaviors.csv``
and ``data/scenes.csv``; no internal provisional candidate table is read.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from fractional import read_csv
from geo_common import OUT, ROOT, read, read_result, result_dir


ENV_NAMES = {
    1: "Architecture",
    2: "Natural features",
    3: "Street infrastructure",
    4: "Landscape decoration",
    5: "Commercial signage",
    6: "Consumption interfaces",
    7: "Display facilities",
}
BEHAVIOUR_NAMES = {
    1: "Digital production",
    2: "Performance",
    3: "Consumption",
    4: "Social interaction",
    5: "Rest",
    6: "Movement",
}
SCENE_DISPLAY = {
    "scene_S1": "S1 Local",
    "scene_S2": "S2 Curated local",
    "scene_S3": "S3 Glocal",
    "scene_S4": "S4 Global",
}


def display_label(outcome: str) -> str:
    if outcome in SCENE_DISPLAY:
        return SCENE_DISPLAY[outcome]
    if outcome == "environment_gini":
        return "Overall Gini"
    if outcome == "environment_h80":
        return "Overall H80"
    if outcome.startswith("env_"):
        prefix, number = outcome.rsplit("_", 1)
        name = ENV_NAMES[int(number)]
        return {
            "env_share": f"Share: {name}",
            "env_gini": f"Gini: {name}",
            "env_h80": f"H80: {name}",
            "env_fdi": f"FDI: {name}",
        }[prefix]
    mapping = {
        "focal_media_share": "Focal media orientation",
        "background_everyday_share": "Background everyday practice",
        "focal_daily_3": "Focal everyday consumption",
        "background_daily_6": "Background everyday movement",
        "role_media_gap": "Focal minus background media",
    }
    if outcome in mapping:
        return mapping[outcome]
    for prefix, label in [("focal_behavior_", "Focal: "), ("background_behavior_", "Background: ")]:
        if outcome.startswith(prefix):
            return label + BEHAVIOUR_NAMES[int(outcome.rsplit("_", 1)[1])]
    for prefix, label in [("focal_persistence_", "Focal persistence: "), ("background_persistence_", "Background persistence: ")]:
        if outcome.startswith(prefix):
            return label + BEHAVIOUR_NAMES[int(outcome.rsplit("_", 1)[1])]
    raise KeyError(f"no display label mapping for {outcome}")


def main() -> None:
    fig4 = OUT / "figure_data/Fig4"
    fig4.mkdir(parents=True, exist_ok=True)
    models = result_dir("joint")

    x = read("X_204.csv")
    y = read("Y_204.csv")
    xr = read("geography_indicators.csv", keep_default_na=False)
    yr = read("geography_outcomes.csv", keep_default_na=False)
    scale = read_result("scale_comparison.csv")
    single = read_result("single_indicator_all.csv")
    single = single[single["panel"].eq("own_available")].copy()
    contrast = read_result("morphology_contrasts.csv")
    contrast = contrast[contrast["panel"].eq("own_available")].copy()

    # ---- panel a: 189-row scale grid and 69-outcome coverage ----
    grid = scale.copy()
    grid["display_label"] = grid["outcome"].map(display_label)
    desired_order = [
        "outcome", "layer", "label", "domain", "n", "provinces", "predictors",
        "effective_parameters", "baseline_R2", "R2", "adjusted_R2", "delta_adjusted_R2",
        "partial_R2", "partial_multiple_R", "p_wild", "wild_draws", "q_layer_global",
        "prediction_R2_vs_control", "province_RMSE_improvement", "block_RMSE_improvement",
        "province_equal_RMSE", "block_equal_RMSE", "display_label",
    ]
    missing = [c for c in desired_order if c not in grid.columns]
    if missing:
        raise AssertionError(f"scale grid missing columns: {missing}")
    grid = grid[desired_order]
    grid.to_csv(fig4 / "Fig4a_scale_grid.csv", index=False, encoding="utf-8-sig")

    scale_ok = set(scale["outcome"].unique())
    cov_rows = []
    for rr in yr.itertuples():
        distinct = str(getattr(rr, "distinct_Y")).lower() == "true"
        if not distinct:
            status = "duplicate_definition"
        elif rr.outcome in scale_ok:
            status = "estimated_3_scales"
        else:
            status = "insufficient_sample"
        cov_rows.append(
            {
                "outcome": rr.outcome,
                "label": rr.label,
                "domain": rr.domain,
                "distinct_Y": getattr(rr, "distinct_Y"),
                "scale_status": status,
            }
        )
    cov = pd.DataFrame(cov_rows)
    cov.to_csv(fig4 / "Fig4_outcome_coverage.csv", index=False, encoding="utf-8-sig")

    # ---- panel b: 75 candidate pairs with display status ----
    cand = read_result("joint/joint_candidate_univariate_vs_joint.csv", keep_default_na=False)
    same = np.sign(pd.to_numeric(cand["ame_joint"], errors="coerce")) == np.sign(
        pd.to_numeric(cand["ame_uni"], errors="coerce")
    )
    q = pd.to_numeric(cand["q_joint_global"], errors="coerce")
    cand["display_status"] = np.select(
        [q.lt(0.05) & same, q.lt(0.05) & ~same, ~same],
        ["Retained", "Significant reversal", "Nonsignificant reversal"],
        default="Nonsignificant same direction",
    )
    cand.to_csv(fig4 / "Fig4b_candidates.csv", index=False, encoding="utf-8-sig")

    # ---- panel c: same-sample linear decomposition ----
    d = x.merge(y, on="block_id", validate="one_to_one").set_index("block_id")
    scenes = pd.read_csv(
        ROOT / "data/scenes.csv",
        usecols=["scene_id", "block_id", "duration_seconds"],
        dtype={"scene_id": str, "block_id": str, "video_id": str},
    )
    beh = pd.read_csv(
        ROOT / "data/behaviors.csv",
        dtype={"behavior_id": str, "scene_id": str, "role": str, "behavior_subtype": str, "function": str},
        keep_default_na=False,
    )
    beh = beh[beh["role"].eq("focal")].copy()
    beh["behavior_code"] = beh["behavior_code"].astype(int)
    beh = beh.merge(scenes, on="scene_id", validate="many_to_one")
    den = beh.groupby("block_id")["duration_seconds"].sum()
    media_parts = {}
    for code, name in [(1, "Digital production"), (2, "Performance")]:
        part = (
            beh[beh["behavior_code"].eq(code) & beh["function"].eq("media_oriented")]
            .groupby("block_id")["duration_seconds"]
            .sum()
            .reindex(den.index, fill_value=0)
            / den
        )
        media_parts[name] = part

    rows = []
    nets = []
    audit = []
    for outcome in ["focal_media_share", "background_everyday_share"]:
        rr = yr[yr["outcome"].eq(outcome)].iloc[0]
        controls = json.loads(rr["controls"])
        for xx in xr[xr["kind"].isin(["numeric", "categorical"])].itertuples():
            terms = [xx.term] if xx.kind == "numeric" else ["shape_street_network", "shape_node_cluster"]
            qframe = d.dropna(subset=[outcome] + controls + terms).copy()
            if xx.kind == "categorical":
                qframe = qframe[qframe["morphology"].isin(["linear_path", "street_network", "node_cluster"])]
            if not (len(qframe) >= 100 and qframe["province"].nunique() >= 20):
                raise AssertionError(f"panel c sample too small: {outcome} {xx.term}")
            c = np.column_stack(
                [np.ones(len(qframe))] + [np.log1p(qframe[k].to_numpy()) for k in controls]
            )
            raw = qframe[terms].to_numpy()
            z = (raw - raw.mean(axis=0)) / raw.std(axis=0, ddof=0)
            design = np.column_stack([c, z])
            target = qframe[outcome].to_numpy()
            if outcome == "focal_media_share":
                parts = {k: v.reindex(qframe.index).to_numpy() for k, v in media_parts.items()}
                parts["Other"] = target - sum(parts.values())
            else:
                parts = {}
                for code, name in [
                    (3, "Consumption"),
                    (4, "Social interaction"),
                    (5, "Rest"),
                    (6, "Movement"),
                ]:
                    parts[name] = qframe[f"background_daily_{code}"].to_numpy()
                parts["Other"] = target - sum(parts.values())
            if not all(np.isfinite(v).all() for v in parts.values()):
                raise AssertionError(f"non-finite component: {outcome} {xx.term}")
            coef = np.linalg.lstsq(
                design, np.column_stack([target] + list(parts.values())), rcond=None
            )[0]
            ref = single[single["outcome"].eq(outcome) & single["term"].eq(xx.term)]
            if len(ref) != 1:
                raise AssertionError(f"single-indicator reference missing/ambiguous: {outcome} {xx.term}")
            ref = ref.iloc[0]
            if int(ref["n"]) != len(qframe):
                raise AssertionError(f"sample mismatch: {outcome} {xx.term}")
            for j, term in enumerate(terms):
                vals = coef[len(c[0]) + j]
                scale_factor = 1 if xx.kind == "numeric" else 1 / raw[:, j].std(ddof=0)
                vals = vals * scale_factor
                r = (
                    ref
                    if xx.kind == "numeric"
                    else contrast[contrast["outcome"].eq(outcome) & contrast["contrast"].eq(term)].iloc[0]
                )
                error = abs(vals[0] - float(r["effect"]))
                closure = abs(vals[1:].sum() - vals[0])
                if not (error < 1e-8 and closure < 1e-8):
                    raise AssertionError(
                        f"decomposition check failed: {outcome} {xx.term} {term} error={error} closure={closure}"
                    )
                tag = {
                    "term": term,
                    "factor": xx.term,
                    "outcome": outcome,
                    "kind": xx.kind,
                    "layer": xx.layer,
                    "n": len(qframe),
                    "provinces": qframe["province"].nunique(),
                }
                nets.append(
                    tag
                    | {
                        "estimate_pp": 100 * vals[0],
                        "low_pp": 100 * float(r["low"]),
                        "high_pp": 100 * float(r["high"]),
                        "q_global": float(ref["q_global"]),
                        "q_scope": "factor_omnibus" if xx.kind == "categorical" else "single_indicator",
                        "unit": "pp versus linear-path" if xx.kind == "categorical" else "pp per SD",
                    }
                )
                for component, value in zip(parts, vals[1:]):
                    rows.append(tag | {"component": component, "effect_pp": 100 * value})
                audit.append(
                    tag
                    | {
                        "aggregate_reproduction_error": error,
                        "additivity_error": closure,
                        "sample_ids_sha256": hashlib.sha256(
                            "|".join(qframe.index.astype(str)).encode()
                        ).hexdigest(),
                    }
                )
    comps = pd.DataFrame(rows)
    net = pd.DataFrame(nets)
    audit_df = pd.DataFrame(audit)
    comps.to_csv(fig4 / "Fig4d_behavior_components.csv", index=False, encoding="utf-8-sig")
    net.to_csv(fig4 / "Fig4c_net_effects.csv", index=False, encoding="utf-8-sig")
    audit_df.to_csv(fig4 / "Fig4e_sample_audit.csv", index=False, encoding="utf-8-sig")

    # ---- data-driven summary and consistency checks ----
    add_err = float(
        (comps.groupby(["term", "outcome"])["effect_pp"].sum() - net.set_index(["term", "outcome"])["estimate_pp"]).abs().max()
    )
    if add_err >= 1e-10:
        raise AssertionError(f"component additivity error too large: {add_err}")
    best = scale.sort_values("prediction_R2_vs_control", ascending=False).groupby("outcome").first().reset_index()
    best_counts = {str(k): int(v) for k, v in best["layer"].value_counts().items()}
    pos = best[best["prediction_R2_vs_control"] > 0]
    pos_counts = {str(k): int(v) for k, v in pos["layer"].value_counts().items()}
    retained_mask = (
        pd.to_numeric(cand["q_joint_global"], errors="coerce").lt(0.05)
        & (
            np.sign(pd.to_numeric(cand["ame_joint"], errors="coerce"))
            == np.sign(pd.to_numeric(cand["ame_uni"], errors="coerce"))
        )
    )
    manifest = {
        "created": datetime.now(timezone.utc).isoformat(),
        "panel_a": {
            "rows": int(len(grid)),
            "distinct_outcomes": int(cov["scale_status"].eq("estimated_3_scales").sum()),
            "coverage": cov["scale_status"].value_counts().to_dict(),
            "best_layer_by_outcome": best_counts,
            "positive_prediction_gain_by_outcome": pos_counts,
            "q_layer_global_lt05_rows": int((pd.to_numeric(scale["q_layer_global"], errors="coerce") < 0.05).sum()),
            "all_distinct_outcomes_retained_in_grid": int(cov["scale_status"].eq("estimated_3_scales").sum()) == int(grid["outcome"].nunique()),
        },
        "panel_b": {
            "candidates": int(len(cand)),
            "display_status": {str(k): int(v) for k, v in cand["display_status"].value_counts().items()},
            "by_model": {str(k): int(v) for k, v in cand["model_id"].value_counts().items()},
            "q_joint_global_lt05": int(pd.to_numeric(cand["q_joint_global"], errors="coerce").lt(0.05).sum()),
            "retained": int(retained_mask.sum()),
        },
        "panel_c": {
            "net_rows": int(len(net)),
            "component_rows": int(len(comps)),
            "factors": int(net["factor"].nunique()),
            "outcomes": list(net["outcome"].unique()),
            "max_additivity_error_pp": add_err,
            "max_aggregate_reproduction_error": float(audit_df["aggregate_reproduction_error"].max()),
            "max_closure_error": float(audit_df["additivity_error"].max()),
            "net_q_lt05": int(net["q_global"].lt(0.05).sum()),
            "source_behaviour_rows": int(len(beh)),
            "source_scene_rows": int(len(scenes)),
        },
        "inputs": {
            "behaviors": "data/behaviors.csv",
            "scenes": "data/scenes.csv",
            "scale_comparison": "results/geography/scale_comparison.csv",
            "single_indicator_all": "results/geography/single_indicator_all.csv",
            "morphology_contrasts": "results/geography/morphology_contrasts.csv",
            "joint_candidates": "results/geography/joint/joint_candidate_univariate_vs_joint.csv",
        },
    }
    (fig4 / "Fig4_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "FIG4 DATA COMPLETE",
        {
            "panel_a_rows": len(grid),
            "panel_b_rows": len(cand),
            "panel_c_nets": len(net),
            "panel_c_components": len(comps),
            "max_additivity_error_pp": add_err,
        },
    )


if __name__ == "__main__":
    main()
