"""Fit the three joint fractional-response systems and compare candidate pairs.

Reads the public block-level X/Y tables and the prepared candidate/sample files
from 10_geography_joint_prepare.py.  Writes joint model outputs under
``results/geography/joint`` in the run output directory.
"""

from __future__ import annotations

import hashlib
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy.stats import t as t_dist

from fractional import (
    ame_table,
    bh,
    coefficient_table,
    composition_diagnostics,
    equation_omnibus_tests,
    fit_metrics,
    fit_system,
    model_omnibus_test,
    read_csv,
    save_csv,
    save_json,
    standardized_terms,
    term_joint_tests,
)
from geo_common import geo_source_path, read, result_dir


SEED = 20261124


def univariate_baseline(
    sample: pd.DataFrame,
    outcome: str,
    term: str,
    controls: list[str],
) -> dict:
    fit = fit_system(
        sample,
        [outcome],
        [term],
        {outcome: controls},
        covariance=True,
    )
    coef = coefficient_table(fit, [term])
    ame = ame_table(fit, [term])
    c = coef[coef["parameter"].eq(term)].iloc[0]
    a = ame[ame["term"].eq(term)].iloc[0]
    return {
        "beta_uni": float(c["beta"]),
        "se_uni": float(c["se"]),
        "p_uni": float(c["p"]),
        "ame_uni": float(a["ame"]),
        "ame_uni_pp": float(a["ame_pp_per_sd"]),
        "ame_se_uni": float(a["ame_se"]),
        "ame_low_uni_pp": float(a["ame_low_pp_per_sd"]),
        "ame_high_uni_pp": float(a["ame_high_pp_per_sd"]),
        "p_ame_uni": float(a["p_ame"]),
    }


def status_for(row: pd.Series) -> tuple[str, str]:
    if not np.isfinite(row["beta_joint"]) or not np.isfinite(row["beta_uni"]):
        return "不可估计", "模型或单变量基准不可估计"
    same_sign = np.sign(row["beta_joint"]) == np.sign(row["beta_uni"])
    if not same_sign:
        return "不保留—反转", "联合模型方向与单变量相反"
    if np.isfinite(row["q_joint_global"]) and row["q_joint_global"] < 0.05:
        note = "联合模型保留"
        if np.isfinite(row["attenuation_pct"]) and row["attenuation_pct"] >= 50:
            note += "；效应衰减≥50%"
        return "保留", note
    return "不保留—衰减", "同方向但联合模型未通过FDR"


def _sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    started = time.time()
    models = result_dir("joint")
    spec_payload = json.loads((models / "joint_model_specs.json").read_text(encoding="utf-8"))
    specs = spec_payload["models"]
    x_path = geo_source_path("X_204.csv")
    y_path = geo_source_path("Y_204.csv")
    xreg_path = geo_source_path("geography_indicators.csv")
    yreg_path = geo_source_path("geography_outcomes.csv")
    x = read_csv(x_path)
    y = read_csv(y_path)
    data = x.merge(y, on="block_id", validate="one_to_one")
    xreg = read_csv(xreg_path, keep_default_na=False).drop_duplicates("term")
    yreg = read_csv(yreg_path, keep_default_na=False).drop_duplicates("outcome")
    xmeta = xreg.set_index("term")
    ymeta = yreg.set_index("outcome")
    pair_frame = read_csv(models / "joint_candidates_main.csv", keep_default_na=False)
    vif = read_csv(models / "joint_collinearity_vif.csv", keep_default_na=False)
    vif["vif"] = pd.to_numeric(vif["vif"], errors="coerce")

    coef_rows = []
    ame_rows = []
    variable_rows = []
    equation_rows = []
    model_rows = []
    fit_rows = []
    composition_rows = []
    pair_rows = []
    standardization_rows = []

    for spec in specs:
        model_id = spec["model_id"]
        label = spec["label"]
        outcomes = spec["outcomes"]
        terms = spec["terms"]
        controls_by_outcome = spec["controls_by_outcome"]
        sample_ids = read_csv(models / f"joint_sample_{model_id}.csv")
        sample = data[data["block_id"].isin(set(sample_ids["block_id"]))].copy()
        sample = sample.sort_values("block_id").reset_index(drop=True)
        if len(sample) != int(spec["n"]):
            raise AssertionError(f"{model_id}: sample size changed")
        sample, standardization = standardized_terms(sample, terms)
        standardization.insert(0, "model_id", model_id)
        standardization.insert(1, "model_label", label)
        standardization["n"] = len(sample)
        standardization["scale"] = "common_sample_population_sd_ddof0"
        standardization["term_label"] = standardization["term"].map(xmeta["label"])
        standardization_rows.append(standardization)

        fit = fit_system(
            sample,
            outcomes,
            terms,
            controls_by_outcome,
            covariance=True,
        )
        coef = coefficient_table(fit, terms)
        coef["model_id"] = model_id
        coef["model_label"] = label
        coef["term"] = coef["parameter"].where(coef["is_term"])
        coef["term_label"] = coef["parameter"].map(
            lambda value: xmeta.loc[value, "label"] if value in xmeta.index else ""
        )
        coef["layer"] = coef["parameter"].map(
            lambda value: xmeta.loc[value, "layer"] if value in xmeta.index else ""
        )
        coef["family"] = coef["parameter"].map(
            lambda value: xmeta.loc[value, "family"] if value in xmeta.index else ""
        )
        coef["outcome_label"] = coef["outcome"].map(ymeta["label"])
        coef["q_coef_within_model"] = np.nan
        term_mask = coef["is_term"].to_numpy()
        coef.loc[term_mask, "q_coef_within_model"] = bh(coef.loc[term_mask, "p"])
        coef["effect_unit"] = "logit coefficient per 1 SD of X"
        coef_rows.append(coef)

        ame = ame_table(fit, terms)
        ame["model_id"] = model_id
        ame["model_label"] = label
        ame["term_label"] = ame["term"].map(xmeta["label"])
        ame["layer"] = ame["term"].map(xmeta["layer"])
        ame["outcome_label"] = ame["outcome"].map(ymeta["label"])
        ame["q_ame_within_model"] = bh(ame["p_ame"])
        ame["effect_unit"] = "percentage points per 1 SD of X"
        ame_rows.append(ame)

        vt = term_joint_tests(fit, terms)
        vt["model_id"] = model_id
        vt["model_label"] = label
        vt["term_label"] = vt["term"].map(xmeta["label"])
        vt["layer"] = vt["term"].map(xmeta["layer"])
        vt["q_variable_within_model"] = bh(vt["p"])
        variable_rows.append(vt)

        eo = equation_omnibus_tests(fit, terms)
        eo["model_id"] = model_id
        eo["model_label"] = label
        eo["outcome_label"] = eo["outcome"].map(ymeta["label"])
        eo["q_equation_within_model"] = bh(eo["p"])
        equation_rows.append(eo)

        mo = model_omnibus_test(fit, terms)
        mo["model_id"] = model_id
        mo["model_label"] = label
        mo["equations_p_lt_05"] = int((eo["p"] < 0.05).sum())
        mo["equations_tested"] = int(len(eo))
        mo["min_equation_p"] = float(eo["p"].min())
        mo["model_signal_bonferroni_p"] = (
            min(1.0, len(eo) * mo["min_equation_p"])
            if np.isfinite(mo["min_equation_p"])
            else np.nan
        )
        model_rows.append(mo)

        fm = fit_metrics(
            sample,
            outcomes,
            terms,
            controls_by_outcome,
            fit,
        )
        fm["model_id"] = model_id
        fm["model_label"] = label
        fm["outcome_label"] = fm["outcome"].map(ymeta["label"])
        fit_rows.append(fm)

        cd = composition_diagnostics(fit, spec["composition_roles"])
        cd["model_id"] = model_id
        cd["model_label"] = label
        composition_rows.append(cd)

        candidates = pair_frame[pair_frame["model_id"].eq(model_id)].copy()
        if len(candidates) != int(spec["candidate_pairs"]):
            raise AssertionError(f"{model_id}: candidate count changed")
        for row in candidates.itertuples():
            control = controls_by_outcome[row.outcome]
            uni = univariate_baseline(sample, row.outcome, row.term, control)
            joint_coef = coef[
                coef["outcome"].eq(row.outcome)
                & coef["parameter"].eq(row.term)
                & coef["is_term"]
            ]
            joint_ame = ame[
                ame["outcome"].eq(row.outcome) & ame["term"].eq(row.term)
            ]
            if len(joint_coef) != 1 or len(joint_ame) != 1:
                raise AssertionError(f"missing joint estimate: {model_id} {row.outcome} {row.term}")
            jc = joint_coef.iloc[0]
            ja = joint_ame.iloc[0]
            pair_rows.append(
                {
                    "model_id": model_id,
                    "model_label": label,
                    "outcome": row.outcome,
                    "outcome_label": row.outcome_label,
                    "term": row.term,
                    "term_label": row.term_label,
                    "layer": row.layer,
                    "family": row.family,
                    "priority": str(row.priority).lower() == "true",
                    "q_global_original": float(row.q_global_original),
                    "effect_original_pp": 100 * float(row.effect_original),
                    "standardized_beta_original": float(row.standardized_beta_original),
                    **uni,
                    "beta_joint": float(jc["beta"]),
                    "se_joint": float(jc["se"]),
                    "p_joint_beta": float(jc["p"]),
                    "beta_low_joint": float(jc["low"]),
                    "beta_high_joint": float(jc["high"]),
                    "ame_joint": float(ja["ame"]),
                    "ame_joint_pp": float(ja["ame_pp_per_sd"]),
                    "ame_se_joint": float(ja["ame_se"]),
                    "ame_low_joint_pp": float(ja["ame_low_pp_per_sd"]),
                    "ame_high_joint_pp": float(ja["ame_high_pp_per_sd"]),
                    "p_ame_joint": float(ja["p_ame"]),
                    "beta_uni_unit": "logit coefficient per 1 SD of X",
                    "ame_unit": "percentage points per 1 SD of X",
                    "n": int(spec["n"]),
                    "provinces": int(spec["provinces"]),
                }
            )

        print(f"FITTED {model_id}: n={len(sample)}, equations={len(outcomes)}, terms={len(terms)}", flush=True)

    coefs = pd.concat(coef_rows, ignore_index=True)
    ames = pd.concat(ame_rows, ignore_index=True)
    variables = pd.concat(variable_rows, ignore_index=True)
    equations = pd.concat(equation_rows, ignore_index=True)
    model_tests = pd.DataFrame(model_rows)
    fit_diag = pd.concat(fit_rows, ignore_index=True)
    compositions = pd.concat(composition_rows, ignore_index=True)
    pairs = pd.DataFrame(pair_rows)

    coefs["q_coef_global"] = np.nan
    coefs.loc[coefs["is_term"], "q_coef_global"] = bh(coefs.loc[coefs["is_term"], "p"])
    ames["q_ame_global"] = bh(ames["p_ame"])
    variables["q_variable_global"] = bh(variables["p"])
    model_tests["q_model_global"] = bh(model_tests["p"])
    model_tests["q_model_signal_bonferroni"] = bh(model_tests["model_signal_bonferroni_p"])

    merged = coefs.merge(
        ames[
            [
                "model_id",
                "outcome",
                "term",
                "ame",
                "ame_pp_per_sd",
                "ame_se",
                "ame_se_pp_per_sd",
                "ame_low_pp_per_sd",
                "ame_high_pp_per_sd",
                "p_ame",
                "q_ame_within_model",
                "q_ame_global",
            ]
        ],
        on=["model_id", "outcome", "term"],
        how="left",
    )

    pairs["q_joint_within_model"] = np.nan
    for model_id, idx in pairs.groupby("model_id").groups.items():
        pairs.loc[idx, "q_joint_within_model"] = bh(pairs.loc[idx, "p_joint_beta"])
    pairs["q_joint_global"] = bh(pairs["p_joint_beta"])
    pairs["q_ame_joint_global"] = bh(pairs["p_ame_joint"])
    pairs["attenuation_pct"] = np.where(
        np.abs(pairs["ame_uni_pp"]) > 1e-12,
        100 * (1 - np.abs(pairs["ame_joint_pp"]) / np.abs(pairs["ame_uni_pp"])),
        np.nan,
    )
    pairs["sign_consistency"] = np.sign(pairs["beta_joint"]) == np.sign(pairs["beta_uni"])
    statuses = pairs.apply(status_for, axis=1)
    pairs["status"] = [item[0] for item in statuses]
    pairs["status_note"] = [item[1] for item in statuses]
    pairs = pairs.merge(
        vif[["model_id", "term", "vif"]],
        on=["model_id", "term"],
        how="left",
    )
    pairs["n_candidate_pairs_total"] = len(pairs)
    pairs["n_candidate_pairs_model"] = pairs.groupby("model_id")["outcome"].transform("size")

    retained = pairs[pairs["status"].eq("保留")].copy()
    retained = retained.sort_values(["model_id", "layer", "outcome", "term"]).reset_index(drop=True)

    counts = pairs.groupby(["model_id", "status"]).size().unstack(fill_value=0)
    for model_id in pairs["model_id"].unique():
        if model_id not in counts.index:
            counts.loc[model_id] = 0
    counts = counts.reindex(columns=["保留", "不保留—衰减", "不保留—反转", "不可估计"], fill_value=0)
    # Keep English mirror columns for public documentation while preserving source labels.
    counts_out = counts.reset_index()
    counts_out = counts_out.rename(columns={"index": "model_id"})
    save_csv(counts_out, models / "joint_candidate_status_counts.csv")

    model_tests = model_tests.merge(
        counts.reset_index(),
        on="model_id",
        how="left",
    )
    model_tests = model_tests.merge(
        compositions.groupby("model_id")["max_abs_deviation"].max().reset_index(),
        on="model_id",
        how="left",
    )
    model_tests["n"] = model_tests["model_id"].map(
        {spec["model_id"]: spec["n"] for spec in specs}
    )
    model_tests["provinces"] = model_tests["model_id"].map(
        {spec["model_id"]: spec["provinces"] for spec in specs}
    )
    model_tests["equations"] = model_tests["model_id"].map(
        {spec["model_id"]: len(spec["outcomes"]) for spec in specs}
    )
    model_tests["terms"] = model_tests["model_id"].map(
        {spec["model_id"]: len(spec["terms"]) for spec in specs}
    )
    model_tests["candidate_pairs"] = model_tests["model_id"].map(
        {spec["model_id"]: spec["candidate_pairs"] for spec in specs}
    )

    save_csv(coefs, models / "joint_coefficients.csv")
    save_csv(ames, models / "joint_ame.csv")
    save_csv(merged, models / "joint_coefficients_ame.csv")
    save_csv(pairs, models / "joint_candidate_univariate_vs_joint.csv")
    save_csv(retained, models / "joint_retained.csv")
    save_csv(variables, models / "joint_term_tests.csv")
    save_csv(equations, models / "joint_equation_tests.csv")
    save_csv(model_tests, models / "joint_model_tests.csv")
    save_csv(fit_diag, models / "joint_fit_diagnostics.csv")
    save_csv(compositions, models / "joint_composition_consistency.csv")
    save_csv(
        pd.concat(standardization_rows, ignore_index=True),
        models / "joint_standardized_parameters.csv",
    )

    input_files = {
        "X_204": x_path,
        "Y_204": y_path,
        "geography_indicators": xreg_path,
        "geography_outcomes": yreg_path,
        "joint_model_specs": models / "joint_model_specs.json",
        "joint_candidates_main": models / "joint_candidates_main.csv",
        "joint_sample_scenes": models / "joint_sample_scenes.csv",
        "joint_sample_gini8": models / "joint_sample_gini8.csv",
        "joint_sample_behavior12": models / "joint_sample_behavior12.csv",
    }
    manifest = {
        "created": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "models": len(specs),
        "equations_total": int(sum(len(spec["outcomes"]) for spec in specs)),
        "candidate_pairs": int(len(pairs)),
        "retained_pairs": int(len(retained)),
        "standardization": (
            "Numeric X standardized within each model's common complete-case "
            "sample using the population SD (ddof=0); outcomes and video-count "
            "controls are unchanged. One-unit coefficients and AMEs therefore "
            "refer to a one-SD increase in X."
        ),
        "status_counts": {
            status: int((pairs["status"] == status).sum())
            for status in ["保留", "不保留—衰减", "不保留—反转", "不可估计"]
        },
        "sign_reversal_pairs": int((pairs["status"] == "不保留—反转").sum()),
        "all_equations_converged": bool(fit_diag["converged"].all()),
        "runtime_seconds": float(time.time() - started),
        "inputs": {key: {"filename": Path(path).name, "sha256": _sha256(path)} for key, path in input_files.items()},
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scipy": scipy.__version__,
        },
        "run_parameters": {
            "family": "fractional_logit_bernoulli_quasi_likelihood",
            "link": "logit",
            "max_iter": 250,
            "tolerance": 1e-9,
            "covariance": "province_clustered_CR1_stacked_equations",
            "coefficient_df": "G_minus_1",
            "standardization": "common_sample_population_sd_ddof0",
        },
        "model_overview": model_tests.to_dict(orient="records"),
    }
    save_json(models / "joint_model_manifest.json", manifest)
    print(
        "JOINT MODELS COMPLETE",
        {
            "candidate_pairs": len(pairs),
            "retained": len(retained),
            "status": manifest["status_counts"],
        },
        flush=True,
    )


if __name__ == "__main__":
    main()
