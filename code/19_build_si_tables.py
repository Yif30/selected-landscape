"""Build public SI Tables S2-S6 support tables from archived / recomputed results.

Table S1 is produced by 15_manual_review_summary.py from restricted review exports
(aggregate only). Tables S2-S6 here are derived entirely from public repository
tables:

  TableS2  results/S2_scene_form_validation/summary.csv
  TableS3  data/geography/geography_indicator_groups.csv
  TableS4  results/geography/scale_comparison.csv (15 displayed outcomes of 63)
  TableS5  results/geography/joint/joint_model_specs.json
  TableS6  results/geography/joint/joint_candidate_univariate_vs_joint.csv

Display formatting follows the SI: signed changes in percent with one decimal,
q values to three decimals (four below 0.01) in Table S4, four decimals in Table S6,
and Table S6 effects expressed with the outcome's display multiplier
(100 for shares -> percentage points; 1 for Gini coefficients -> Gini units).
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("LANDSCAPE_OUTPUT_DIR", str(ROOT))).resolve()
MINUS = "−"

S2_ROWS = [
    ("Blocks, full-sample ranking", "50%", "A_original", 0.5),
    ("Blocks, full-sample ranking", "80%", "A_original", 0.8),
    ("Blocks, full-sample ranking", "95%", "A_original", 0.95),
    ("Blocks, full-sample ranking", "100%", "A_original", 1.0),
    ("Blocks, training-only ranking", "80%", "B_train_only", 0.8),
    ("Blocks, training-only ranking", "100%", "B_train_only", 1.0),
    ("Provinces", "80%", "C_province", 0.8),
    ("Provinces", "100%", "C_province", 1.0),
    ("Provinces, shared videos excluded", "80%", "D_province_purged", 0.8),
    ("Provinces, shared videos excluded", "100%", "D_province_purged", 1.0),
]

S4_OUTCOMES = [
    ("scene_S1", "Local scenes (S1)"),
    ("scene_S2", "Curated local scenes (S2)"),
    ("scene_S3", "Glocal scenes (S3)"),
    ("scene_S4", "Global scenes (S4)"),
    ("environment_gini", "Overall exposure Gini"),
    ("env_share_1", "Architecture"),
    ("env_share_2", "Natural features"),
    ("env_share_5", "Commercial signage"),
    ("env_gini_3", "Street infrastructure Gini"),
    ("env_gini_5", "Commercial signage Gini"),
    ("focal_media_share", "Focal media orientation"),
    ("focal_behavior_1", "Focal digital production"),
    ("focal_behavior_2", "Focal performance"),
    ("background_everyday_share", "Background everyday practice"),
    ("background_behavior_6", "Background movement"),
]
LAYERS = ["邻近环境", "城市背景", "省级背景"]
LAYER_COLS = {"邻近环境": "neighborhood", "城市背景": "city", "省级背景": "province"}

S5_MODELS = [("scenes", "4 scene shares"), ("gini8", "8 exposure Gini coefficients"),
             ("behavior12", "12 behavior shares by role")]

S6_ORDER = [
    ("scene_S3", "log_density"),
    ("scene_S3", "log_nightlight"),
    ("scene_S4", "log_density"),
    ("env_gini_3", "pedestrian_length_share"),
    ("env_gini_3", "building_coverage"),
    ("env_gini_5", "log_area_heterogeneity"),
    ("background_behavior_2", "impervious_share"),
]
S6_OUTCOME_DISPLAY = {
    "scene_S3": "Glocal scenes",
    "scene_S4": "Global scenes",
    "env_gini_3": "Street infrastructure Gini",
    "env_gini_5": "Commercial signage Gini",
    "background_behavior_2": "Background performance",
}
S6_TERM_DISPLAY = {
    "log_density": "POI density",
    "log_nightlight": "Nighttime light",
    "pedestrian_length_share": "Pedestrian road share",
    "building_coverage": "Building coverage",
    "log_area_heterogeneity": "Footprint-size heterogeneity",
    "impervious_share": "Impervious-surface share",
}


def read(name: str, **kw) -> pd.DataFrame:
    for base in ([OUT, ROOT] if OUT != ROOT else [ROOT]):
        p = base / name
        if p.exists():
            return pd.read_csv(p, encoding="utf-8-sig", **kw)
    raise FileNotFoundError(name)


def read_json(name: str):
    for base in ([OUT, ROOT] if OUT != ROOT else [ROOT]):
        p = base / name
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    raise FileNotFoundError(name)


def signed(x: float, digits: int, plus: bool = True, minus_unicode: bool = True) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return ""
    r = round(float(x), digits)
    s = f"{abs(r):.{digits}f}"
    if r < 0:
        return ("−" if minus_unicode else "-") + s
    return ("+" if plus and r > 0 else "") + s


def fmt_q4(x: float) -> str:
    return f"{float(x):.3f}" if float(x) >= 0.01 else f"{float(x):.4f}"


def build_s2(out: Path) -> dict:
    s = read("results/S2_scene_form_validation/summary.csv", dtype=str)
    rows = []
    for display, exposure, exp, q in S2_ROWS:
        m = s[s["experiment"].eq(exp) & np.isclose(s["q"].astype(float), q)]
        assert len(m) == 1, (exp, q, len(m))
        r = m.iloc[0]
        f1 = float(r["f1_mean"])
        gain = float(r["recovery_mean"]) * 100
        rows.append({
            "test_design": display,
            "exposure": exposure,
            "macro_f1": f1,
            "macro_f1_display": f"{f1:.3f}",
            "gain_retained_pct": gain,
            "gain_retained_display": f"{gain:.1f}%",
            "macro_f1_sd": float(r["f1_sd"]),
            "accuracy_mean": float(r["accuracy_mean"]),
            "features_mean": float(r["features_mean"]),
            "source_experiment": exp,
            "source_q": q,
        })
    df = pd.DataFrame(rows)
    assert df["test_design"].tolist() == [r[0] for r in S2_ROWS]
    df.to_csv(out / "TableS2_scene_form_validation.csv", index=False, encoding="utf-8-sig")
    return {"rows": len(df), "source": "results/S2_scene_form_validation/summary.csv",
            "note": "Full archived run: 100 block-held-out repeats (A/B) and 10 province-held-out repeats (C/D); csv built by code/16_scene_form_sensitivity.py."}


def build_s3(out: Path) -> dict:
    g = read("data/geography/geography_indicator_groups.csv", dtype=str, keep_default_na=False)
    g.to_csv(out / "TableS3_geography_indicator_groups.csv", index=False, encoding="utf-8-sig")
    return {"rows": len(g), "source": "data/geography/geography_indicator_groups.csv"}


def build_s4(out: Path) -> dict:
    sc = read("results/geography/scale_comparison.csv")
    rows = []
    for outcome, disp in S4_OUTCOMES:
        rec = {"row_type": "outcome", "outcome": outcome, "outcome_display": disp}
        for layer in LAYERS:
            col = LAYER_COLS[layer]
            m = sc[sc["outcome"].eq(outcome) & sc["layer"].eq(layer)]
            assert len(m) == 1, (outcome, layer, len(m))
            r = m.iloc[0]
            pct = float(r["prediction_R2_vs_control"]) * 100
            q = float(r["q_layer_global"])
            txt = f"{signed(pct, 1)}% ({fmt_q4(q)})"
            rec[f"{col}_pct"] = pct
            rec[f"{col}_q"] = q
            rec[f"{col}_display"] = txt
            rec[f"{col}_n"] = int(float(r["n"]))
            rec[f"{col}_provinces"] = int(float(r["provinces"]))
            rec[f"{col}_predictors"] = int(float(r["predictors"]))
        rows.append(rec)
    df = pd.DataFrame(rows)
    # Two summary rows exactly as in the SI table
    best = sc.loc[sc.groupby("outcome")["prediction_R2_vs_control"].idxmax()].copy()
    first = best["layer"].value_counts()
    pos = best.loc[best["prediction_R2_vs_control"] > 0, "layer"].value_counts()
    for name, counts in [("Ranked first out of 63", first), ("First and above baseline", pos)]:
        rec = {"row_type": "summary", "outcome": "", "outcome_display": name}
        for layer in LAYERS:
            rec[f"{LAYER_COLS[layer]}_display"] = str(int(counts.get(layer, 0)))
        rows.append(rec)
    out_df = pd.DataFrame(rows).fillna("")
    for c in [c for c in out_df.columns if c.endswith(("_n", "_provinces", "_predictors"))]:
        out_df[c] = out_df[c].map(lambda v: "" if str(v) == "" else str(int(float(v))))
    out_df.to_csv(out / "TableS4_scale_comparison_display.csv", index=False, encoding="utf-8-sig")
    # consistency: 15 displayed outcomes, 63 estimated outcomes in the full grid
    assert sc["outcome"].nunique() == 63 and len(sc) == 189
    return {"rows": int(len(out_df)), "displayed_outcomes": len(S4_OUTCOMES),
            "full_grid_outcomes": int(sc["outcome"].nunique()),
            "full_grid_rows": int(len(sc)),
            "summary_counts": {
                "ranked_first": {LAYER_COLS[k]: int(v) for k, v in first.items()},
                "first_above_baseline": {LAYER_COLS[k]: int(v) for k, v in pos.items()},
            },
            "source": "results/geography/scale_comparison.csv",
            "note": "Value is prediction R2 relative to the control-only model (%); q is the global within-layer wild-bootstrap q. Full 63-outcome grid is in results/geography/scale_comparison.csv and figure_data/Fig4/Fig4a_scale_grid.csv."}


def build_s5(out: Path) -> dict:
    sp = read_json("results/geography/joint/joint_model_specs.json")
    models = {m["model_id"]: m for m in sp["models"]}
    rows = []
    for mid, disp in S5_MODELS:
        m = models[mid]
        rows.append({
            "model_id": mid,
            "model_display": disp,
            "outcomes_count": len(m["outcomes"]),
            "predictors_count": len(m["terms"]),
            "blocks": int(m["n"]),
            "provinces": int(m["provinces"]),
            "pairs_tested": int(m["candidate_pairs"]),
            "priority_pairs": int(m["priority_candidate_pairs"]),
            "cities": int(m["cities"]),
        })
    df = pd.DataFrame(rows)
    df.to_csv(out / "TableS5_joint_model_candidates_summary.csv", index=False, encoding="utf-8-sig")
    return {"rows": len(df), "source": "results/geography/joint/joint_model_specs.json"}


def build_s6(out: Path) -> dict:
    cs = read("results/geography/joint/joint_candidate_univariate_vs_joint.csv", dtype=str, keep_default_na=False)
    cs["q_num"] = pd.to_numeric(cs["q_joint_global"], errors="coerce")
    sig = cs.loc[cs["q_num"] < 0.05].copy()
    got = list(zip(sig["outcome"], sig["term"]))
    assert set(got) == set(S6_ORDER), (set(got) ^ set(S6_ORDER))
    assert len(got) == len(S6_ORDER) == 7
    cs = cs.set_index(["outcome", "term"])
    rows = []
    for i, key in enumerate(S6_ORDER, 1):
        outcome, term = key
        r = cs.loc[key]
        if isinstance(r, pd.DataFrame):
            r = r.iloc[0]
        mult = 100.0 if r["model_id"] in ("scenes", "behavior12") else 1.0
        est = float(r["ame_joint"]) * mult
        low = float(r["ame_low_joint_pp"]) / 100.0 * mult
        high = float(r["ame_high_joint_pp"]) / 100.0 * mult
        q = float(r["q_joint_global"])
        if mult == 100.0:
            est_d = signed(est, 2)
            ci_d = f"[{signed(low, 2)}, {signed(high, 2)}]"
        else:
            est_d = signed(est, 3, plus=False)
            ci_d = f"[{signed(low, 3)}, {signed(high, 3)}]"
        status = r["status"]
        rows.append({
            "order": i,
            "model_id": r["model_id"],
            "outcome": outcome,
            "outcome_display": S6_OUTCOME_DISPLAY[outcome],
            "term": term,
            "predictor_display": S6_TERM_DISPLAY[term],
            "estimate": est,
            "ci_low": low,
            "ci_high": high,
            "display_multiplier": mult,
            "estimate_display": est_d,
            "ci_display": ci_d,
            "estimate_ci_display": f"{est_d} {ci_d}",
            "q": q,
            "q_display": f"{q:.4f}",
            "status": status,
            "status_display_en": "retained" if status == "保留" else "reversed_after_conditioning",
            "layer": r["layer"],
            "family": r["family"],
            "n": int(float(r["n"])),
            "provinces": int(float(r["provinces"])),
        })
    df = pd.DataFrame(rows)
    assert df["status"].eq("保留").sum() == 6 and df["status"].eq("不保留—反转").sum() == 1
    df.to_csv(out / "TableS6_joint_retained_and_reversed.csv", index=False, encoding="utf-8-sig")
    return {"rows": len(df), "retained": int(df["status"].eq("保留").sum()),
            "reversed": int(df["status"].eq("不保留—反转").sum()),
            "source": "results/geography/joint/joint_candidate_univariate_vs_joint.csv",
            "note": "Six retained associations plus one reversal significant before but reversed after adjustment. Estimate is the average marginal effect per 1 SD of the predictor: percentage points (x100) for share outcomes and Gini units (x1) for Gini outcomes; q is q_joint_global."}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-dir", default="results/SI")
    args = ap.parse_args()
    out = (OUT / args.output_dir) if not Path(args.output_dir).is_absolute() else Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "tables": {
            "TableS2_scene_form_validation": build_s2(out),
            "TableS3_geography_indicator_groups": build_s3(out),
            "TableS4_scale_comparison_display": build_s4(out),
            "TableS5_joint_model_candidates_summary": build_s5(out),
            "TableS6_joint_retained_and_reversed": build_s6(out),
        },
        "note": "Table S1 is produced separately by code/15_manual_review_summary.py from restricted manual-review exports; only anonymous aggregates are redistributed.",
    }
    (out / "SI_tables_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
