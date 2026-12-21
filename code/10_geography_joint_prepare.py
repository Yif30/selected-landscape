"""Prepare the three outcome systems, candidate pairs, and common samples.

Inputs are the public block-level geography tables and the results of
08_geography_single_indicator.py / 09_geography_sensitivity.py.  Outputs are
written under ``results/geography/joint`` in the run output directory.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from fractional import (
    build_sample,
    read_csv,
    save_csv,
    save_json,
    vif_table,
)
from geo_common import read, read_result, result_dir


MODEL_SPECS = [
    {
        "model_id": "scenes",
        "label": "S1–S4 场景份额",
        "outcomes": ["scene_S1", "scene_S2", "scene_S3", "scene_S4"],
        "controls_by_outcome": {
            "scene_S1": ["videos_scene"],
            "scene_S2": ["videos_scene"],
            "scene_S3": ["videos_scene"],
            "scene_S4": ["videos_scene"],
        },
        "composition_roles": {
            "场景形式": ["scene_S1", "scene_S2", "scene_S3", "scene_S4"]
        },
    },
    {
        "model_id": "gini8",
        "label": "总体与七类要素曝光 Gini",
        "outcomes": [
            "environment_gini",
            "env_gini_1",
            "env_gini_2",
            "env_gini_3",
            "env_gini_4",
            "env_gini_5",
            "env_gini_6",
            "env_gini_7",
        ],
        "controls_by_outcome": {
            "environment_gini": ["videos_environment"],
            "env_gini_1": ["videos_environment"],
            "env_gini_2": ["videos_environment"],
            "env_gini_3": ["videos_environment"],
            "env_gini_4": ["videos_environment"],
            "env_gini_5": ["videos_environment"],
            "env_gini_6": ["videos_environment"],
            "env_gini_7": ["videos_environment"],
        },
        "composition_roles": {},
    },
    {
        "model_id": "behavior12",
        "label": "焦点与背景人物十二类行为份额",
        "outcomes": [
            "focal_behavior_1",
            "focal_behavior_2",
            "focal_behavior_3",
            "focal_behavior_4",
            "focal_behavior_5",
            "focal_behavior_6",
            "background_behavior_1",
            "background_behavior_2",
            "background_behavior_3",
            "background_behavior_4",
            "background_behavior_5",
            "background_behavior_6",
        ],
        "controls_by_outcome": {
            "focal_behavior_1": ["videos_focal"],
            "focal_behavior_2": ["videos_focal"],
            "focal_behavior_3": ["videos_focal"],
            "focal_behavior_4": ["videos_focal"],
            "focal_behavior_5": ["videos_focal"],
            "focal_behavior_6": ["videos_focal"],
            "background_behavior_1": ["videos_background"],
            "background_behavior_2": ["videos_background"],
            "background_behavior_3": ["videos_background"],
            "background_behavior_4": ["videos_background"],
            "background_behavior_5": ["videos_background"],
            "background_behavior_6": ["videos_background"],
        },
        "composition_roles": {
            "焦点人物": [
                "focal_behavior_1",
                "focal_behavior_2",
                "focal_behavior_3",
                "focal_behavior_4",
                "focal_behavior_5",
                "focal_behavior_6",
            ],
            "背景人物": [
                "background_behavior_1",
                "background_behavior_2",
                "background_behavior_3",
                "background_behavior_4",
                "background_behavior_5",
                "background_behavior_6",
            ],
        },
    },
]


def sha_ids(ids: list[str]) -> str:
    return hashlib.sha256("|".join(ids).encode("utf-8")).hexdigest()


def fnum(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


def main() -> None:
    models = result_dir("joint")
    x = read("X_204.csv")
    y = read("Y_204.csv")
    xreg = read("geography_indicators.csv", keep_default_na=False)
    yreg = read("geography_outcomes.csv", keep_default_na=False)
    result = read_result("single_indicator_all.csv", keep_default_na=False)
    priority = read_result("sensitivity_priority.csv", keep_default_na=False)

    if len(x) != 204 or x["block_id"].nunique() != 204:
        raise AssertionError("X_204 must contain 204 unique blocks")
    if len(y) != 204 or y["block_id"].nunique() != 204:
        raise AssertionError("Y_204 must contain 204 unique blocks")
    data = x.merge(y, on="block_id", validate="one_to_one")
    if len(data) != 204:
        raise AssertionError("X/Y merge did not preserve 204 blocks")
    if data["province"].nunique() != 31:
        raise AssertionError("expected 31 province-level units")

    xreg["core_bool"] = xreg["core"].astype(str).str.lower().eq("true")
    core_terms = set(xreg.loc[xreg["core_bool"], "term"])
    if len(core_terms) != 33:
        raise AssertionError(f"expected 33 core X, got {len(core_terms)}")

    single = result[result["panel"].eq("own_available")].copy()
    single["q_global_num"] = pd.to_numeric(single["q_global"], errors="coerce")
    single["p_num"] = pd.to_numeric(single["p"], errors="coerce")
    if len(single) < 2000:
        raise AssertionError("single-indicator table unexpectedly small")
    supported = single[single["q_global_num"].lt(0.05)].copy()
    supported = supported.drop_duplicates(["outcome", "term"])
    priority_pairs = set(zip(priority["outcome"], priority["term"]))

    xreg = xreg.drop_duplicates("term").copy()
    xreg["term_order"] = np.arange(len(xreg))
    yreg = yreg.drop_duplicates("outcome").copy()
    yreg["outcome_order"] = np.arange(len(yreg))
    xmeta = xreg.set_index("term")
    ymeta = yreg.set_index("outcome")

    specs_out = []
    all_pair_rows = []
    vif_rows = []
    sample_audit_rows = []

    for spec in MODEL_SPECS:
        model_id = spec["model_id"]
        outcomes = spec["outcomes"]
        controls = sorted(
            {control for values in spec["controls_by_outcome"].values() for control in values}
        )
        candidate = supported[
            supported["outcome"].isin(outcomes) & supported["term"].isin(core_terms)
        ].copy()
        candidate["outcome_order"] = candidate["outcome"].map(ymeta["outcome_order"])
        candidate["term_order"] = candidate["term"].map(xmeta["term_order"])
        candidate = candidate.sort_values(["outcome_order", "term_order"]).reset_index(drop=True)
        terms = (
            candidate[["term", "term_order"]]
            .drop_duplicates()
            .sort_values("term_order")["term"]
            .tolist()
        )
        if len(terms) != candidate["term"].nunique():
            raise AssertionError(f"{model_id}: candidate term order mismatch")

        sample, info = build_sample(data, outcomes, terms, controls)
        if len(sample) < 100 or sample["province"].nunique() < 20:
            raise AssertionError(f"{model_id}: sample below 100 blocks / 20 provinces")

        sample_ids = info.pop("sample_block_ids")
        info["sample_ids_sha256"] = sha_ids(sample_ids)
        info["sample_block_ids"] = "|".join(sample_ids)
        info["excluded_block_ids"] = "|".join(
            sorted(set(data["block_id"].astype(str)) - set(sample_ids))
        )
        info["terms"] = terms
        info["controls"] = controls
        info["candidate_pairs"] = int(len(candidate))
        sample_audit_rows.append({"model_id": model_id, **info})

        sample_out = sample[["block_id", "province", "city_id"]].copy()
        save_csv(sample_out, models / f"joint_sample_{model_id}.csv")

        vif = vif_table(sample, terms)
        vif.insert(0, "model_id", model_id)
        vif_rows.append(vif)

        priority_count = sum(
            (outcome, term) in priority_pairs
            for outcome, term in zip(candidate["outcome"], candidate["term"])
        )
        specs_out.append(
            {
                "model_id": model_id,
                "label": spec["label"],
                "outcomes": outcomes,
                "terms": terms,
                "controls": controls,
                "controls_by_outcome": spec["controls_by_outcome"],
                "composition_roles": spec["composition_roles"],
                "n": info["n_sample"],
                "provinces": info["provinces"],
                "cities": info["cities"],
                "candidate_pairs": int(len(candidate)),
                "priority_candidate_pairs": int(priority_count),
                "sample_ids_sha256": info["sample_ids_sha256"],
                "missing_counts": info["missing_counts"],
            }
        )

        for row in candidate.itertuples():
            all_pair_rows.append(
                {
                    "model_id": model_id,
                    "model_label": spec["label"],
                    "outcome": row.outcome,
                    "outcome_label": ymeta.loc[row.outcome, "label"],
                    "term": row.term,
                    "term_label": xmeta.loc[row.term, "label"],
                    "layer": xmeta.loc[row.term, "layer"],
                    "family": xmeta.loc[row.term, "family"],
                    "is_core": True,
                    "priority": (row.outcome, row.term) in priority_pairs,
                    "q_global_original": float(row.q_global_num),
                    "p_original": float(row.p_num),
                    "effect_original": fnum(row.effect),
                    "low_original": fnum(row.low),
                    "high_original": fnum(row.high),
                    "standardized_beta_original": fnum(row.standardized_beta),
                    "prediction_R2_original": fnum(row.prediction_R2_vs_control),
                }
            )

        # Non-core candidates are preserved for the extended audit.
        noncore = supported[
            supported["outcome"].isin(outcomes) & ~supported["term"].isin(core_terms)
        ].copy()
        noncore["outcome_order"] = noncore["outcome"].map(ymeta["outcome_order"])
        noncore["term_order"] = noncore["term"].map(xmeta["term_order"])
        noncore = noncore.sort_values(["outcome_order", "term_order"])
        for row in noncore.itertuples():
            all_pair_rows.append(
                {
                    "model_id": model_id,
                    "model_label": spec["label"],
                    "outcome": row.outcome,
                    "outcome_label": ymeta.loc[row.outcome, "label"],
                    "term": row.term,
                    "term_label": xmeta.loc[row.term, "label"],
                    "layer": xmeta.loc[row.term, "layer"],
                    "family": xmeta.loc[row.term, "family"],
                    "is_core": False,
                    "priority": (row.outcome, row.term) in priority_pairs,
                    "q_global_original": float(row.q_global_num),
                    "p_original": float(row.p_num),
                    "effect_original": fnum(row.effect),
                    "low_original": fnum(row.low),
                    "high_original": fnum(row.high),
                    "standardized_beta_original": fnum(row.standardized_beta),
                    "prediction_R2_original": fnum(row.prediction_R2_vs_control),
                }
            )

    pairs = pd.DataFrame(all_pair_rows)
    pairs = pairs.sort_values(
        ["model_id", "is_core", "outcome", "term"], ascending=[True, False, True, True]
    )
    save_csv(pairs, models / "joint_candidates_total.csv")
    save_csv(pairs[pairs["is_core"]], models / "joint_candidates_main.csv")
    save_csv(pairs[~pairs["is_core"]], models / "joint_candidates_noncore.csv")
    save_csv(pairs[pairs["priority"] & pairs["is_core"]], models / "joint_candidates_priority.csv")
    save_csv(pd.concat(vif_rows, ignore_index=True), models / "joint_collinearity_vif.csv")
    save_csv(pd.DataFrame(sample_audit_rows), models / "joint_sample_audit.csv")

    # Outcome constraints and boundary values.
    constraint_rows = []
    for spec in MODEL_SPECS:
        outcomes = spec["outcomes"]
        sub = data[outcomes].astype(float)
        row_sums = sub.sum(axis=1)
        constraint_rows.append(
            {
                "model_id": spec["model_id"],
                "outcomes": "|".join(outcomes),
                "n": len(sub),
                "min_row_sum": float(row_sums.min()),
                "max_row_sum": float(row_sums.max()),
                "max_abs_row_sum_minus_1": float(np.max(np.abs(row_sums - 1))),
                "zeros": int((sub == 0).sum().sum()),
                "ones": int((sub == 1).sum().sum()),
            }
        )
    constraints = pd.DataFrame(constraint_rows)
    save_csv(constraints, models / "joint_outcome_constraints.csv")

    save_json(models / "joint_model_specs.json", {"models": specs_out, "seed": 20261124})
    save_json(
        models / "joint_candidate_manifest.json",
        {
            "global_supported_pairs": int(len(supported)),
            "priority_pairs": int(len(priority)),
            "core_supported_pairs": int(pairs["is_core"].sum()),
            "noncore_supported_pairs": int((~pairs["is_core"]).sum()),
            "primary_candidate_pairs": int(len(pairs[pairs["is_core"]])),
            "model_counts": {
                model_id: int(len(pairs[(pairs["model_id"] == model_id) & pairs["is_core"]]))
                for model_id in ["scenes", "gini8", "behavior12"]
            },
            "priority_model_counts": {
                model_id: int(len(pairs[(pairs["model_id"] == model_id) & pairs["is_core"] & pairs["priority"]]))
                for model_id in ["scenes", "gini8", "behavior12"]
            },
            "noncore_model_counts": {
                model_id: int(len(pairs[(pairs["model_id"] == model_id) & ~pairs["is_core"]]))
                for model_id in ["scenes", "gini8", "behavior12"]
            },
        },
    )
    print(
        "PREPARED",
        {
            "models": len(specs_out),
            "primary_pairs": int(pairs["is_core"].sum()),
            "all_pairs": len(pairs),
            "by_model": {
                m: int(len(pairs[(pairs["model_id"] == m) & pairs["is_core"]]))
                for m in ["scenes", "gini8", "behavior12"]
            },
        },
    )


if __name__ == "__main__":
    main()
