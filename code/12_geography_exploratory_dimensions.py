"""Exploratory joint tests of geographic dimensions for the behaviour outcomes.

This is a secondary, explicitly exploratory analysis: the seven geographic
dimension blocks are tested jointly (all block terms = 0) in the fitted
behaviour-system model, across the 12 focal/background behaviour outcomes.
The 84 tests form one BH-adjusted family and are reported separately from the
single-indicator sensitivity/priority results.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from fractional import _joint_wald, bh, fit_system, read_csv, save_csv, save_json, standardized_terms
from geo_common import read, result_dir


BLOCKS = [
    {
        "block_id": "nearby_facilities",
        "block_label": "邻近功能与设施",
        "layer": "邻近环境",
        "terms": ["log_density", "diversity", "commercial_share", "tourism_share", "brand_share"],
    },
    {
        "block_id": "nearby_road",
        "block_label": "邻近道路与步行网络",
        "layer": "邻近环境",
        "terms": ["log_junction_density", "pedestrian_length_share"],
    },
    {
        "block_id": "nearby_building",
        "block_label": "邻近建筑覆盖与形态",
        "layer": "邻近环境",
        "terms": [
            "building_coverage",
            "log_median_building_area",
            "median_compactness",
            "orientation_coherence4",
            "log_area_heterogeneity",
            "log_building_density",
            "median_elongation",
            "log_nearest_centroid_distance",
        ],
    },
    {
        "block_id": "nearby_landscape",
        "block_label": "邻近地表景观与地形",
        "layer": "邻近环境",
        "terms": [
            "impervious_share",
            "water_share",
            "vegetation_water_share",
            "elevation_relief_m",
            "mean_slope_deg",
            "mean_elevation_m",
        ],
    },
    {
        "block_id": "nearby_nightlight",
        "block_label": "邻近夜间背景",
        "layer": "邻近环境",
        "terms": ["log_nightlight"],
    },
    {
        "block_id": "city_context",
        "block_label": "城市社会经济背景",
        "layer": "城市背景",
        "terms": [
            "city_log_gdp_pc",
            "city_log_population",
            "city_secondary_share",
            "city_tertiary_share",
            "city_urban_share",
        ],
    },
    {
        "block_id": "prov_context",
        "block_label": "省级社会经济背景",
        "layer": "省级背景",
        "terms": [
            "prov_log_gdp_pc",
            "prov_log_population",
            "prov_secondary_share",
            "prov_tertiary_share",
            "prov_urban_share",
            "prov_log_income_pc",
        ],
    },
]


def joint_test_for_terms(fit: dict, outcome: str, terms: list[str]) -> dict:
    names = fit["names"][outcome]
    indices = [fit["starts"][outcome] + names.index(term) for term in terms]
    return _joint_wald(fit["beta"], fit["cov"], indices, fit["df"])


def main() -> None:
    models = result_dir("joint")
    payload = json.loads((models / "joint_model_specs.json").read_text(encoding="utf-8"))
    spec = next(item for item in payload["models"] if item["model_id"] == "behavior12")

    x = read("X_204.csv")
    y = read("Y_204.csv")
    ymeta = read("geography_outcomes.csv", keep_default_na=False).drop_duplicates("outcome").set_index("outcome")
    xmeta = read("geography_indicators.csv", keep_default_na=False).drop_duplicates("term").set_index("term")
    data = x.merge(y, on="block_id", validate="one_to_one")
    ids = read_csv(models / "joint_sample_behavior12.csv")["block_id"]
    sample = data[data["block_id"].isin(set(ids))].sort_values("block_id").reset_index(drop=True)
    if len(sample) != int(spec["n"]):
        raise AssertionError("behaviour12 sample changed")
    sample, _ = standardized_terms(sample, spec["terms"])
    fit = fit_system(
        sample,
        spec["outcomes"],
        spec["terms"],
        spec["controls_by_outcome"],
        covariance=True,
    )

    rows = []
    for block in BLOCKS:
        terms = [term for term in block["terms"] if term in spec["terms"]]
        if not terms:
            continue
        for outcome in spec["outcomes"]:
            test = joint_test_for_terms(fit, outcome, terms)
            rows.append(
                {
                    "model_id": "behavior12",
                    "block_id": block["block_id"],
                    "block_label": block["block_label"],
                    "layer": block["layer"],
                    "outcome": outcome,
                    "outcome_label": ymeta.loc[outcome, "label"] if outcome in ymeta.index else outcome,
                    "n_terms": len(terms),
                    "terms": "|".join(terms),
                    "term_labels": "|".join(str(xmeta.loc[t, "label"]) if t in xmeta.index else t for t in terms),
                    "n": int(spec["n"]),
                    "provinces": int(spec["provinces"]),
                    **test,
                }
            )
    tests = pd.DataFrame(rows)
    tests["q"] = bh(tests["p"].to_numpy())
    tests["q_bh_84"] = tests["q"]
    tests["family"] = "exploratory_geographic_dimensions_behavior12_7blocks_x_12outcomes"
    tests["adjustment"] = "BH across all 84 block-outcome joint Wald tests"
    tests["fixture_note"] = (
        "Terms in each block are intersected with the 21 core terms in the fitted behavior12 joint model; "
        "the model includes those 21 terms and the outcome-specific video-count control."
    )
    save_csv(tests, models / "exploratory_geographic_dimension_tests_84.csv")

    focus = tests[(tests["block_id"] == "city_context") & (tests["outcome"] == "focal_behavior_1")]
    manifest = {
        "created": datetime.now(timezone.utc).isoformat(),
        "model_id": "behavior12",
        "n": int(spec["n"]),
        "provinces": int(spec["provinces"]),
        "blocks": len(BLOCKS),
        "outcomes": len(spec["outcomes"]),
        "tests": int(len(tests)),
        "bh_family": "84 exploratory block-outcome joint Wald tests",
        "tests_with_q_lt_05": int((tests["q"] < 0.05).sum()),
        "p_lt_05": int((tests["p"] < 0.05).sum()),
        "focus_test": focus.drop(columns=["fixture_note"]).to_dict(orient="records"),
        "note": (
            "Exploratory geographic-dimension joint Wald tests; separate from the "
            "single-indicator sensitivity priority screen (84 priority associations)."
        ),
    }
    save_json(models / "exploratory_geographic_dimension_manifest.json", manifest)
    print(
        "EXPLORATORY DIMENSION TESTS COMPLETE",
        {
            "tests": int(len(tests)),
            "q_lt_05": int((tests["q"] < 0.05).sum()),
            "focus_p": float(focus["p"].iloc[0]),
            "focus_q": float(focus["q"].iloc[0]),
        },
    )


if __name__ == "__main__":
    main()
