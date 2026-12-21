"""Consistency checks for the public PNAS 1219 data and code repository.

All reported quantities are computed from the repository's own public files.
The script exits non-zero if any check fails. It does not require restricted
manual-review exports, private text, model weights, or network access.
"""
from __future__ import annotations

import gzip
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FAILS: list[tuple[str, str]] = []
N = 0


def publishable_files():
    """Enumerate files intended for release, ignoring local runtime artifacts.

    In a Git checkout this is the union of tracked files and untracked files
    that are not ignored.  In an extracted ZIP without .git it is a directory
    walk that prunes caches, default figure output and virtual environments.
    The returned mapping also records whether a file is Git-tracked.
    """
    runtime_dirs = {
        "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
        ".ipynb_checkpoints", ".venv", "venv", ".tox", ".nox",
    }
    def ignored_runtime(rel: Path, path: Path) -> bool:
        if any(part in runtime_dirs for part in rel.parts[:-1]):
            return True
        if rel.parts and rel.parts[0] == "figures":
            return True
        if rel.name == ".DS_Store":
            return True
        parent = path.parent
        while parent != ROOT and parent.parent != parent:
            if (parent / "pyvenv.cfg").exists():
                return True
            parent = parent.parent
        return False

    top = None
    if (ROOT / ".git").exists():
        try:
            top_run = subprocess.run(
                ["git", "-C", str(ROOT), "rev-parse", "--show-toplevel"],
                check=True, capture_output=True, text=True,
            )
            if Path(top_run.stdout.strip()).resolve() == ROOT.resolve():
                top = ROOT
        except Exception:
            top = None
    if top is not None:
        try:
            def git_paths(*args):
                out = subprocess.run(
                    ["git", "-C", str(ROOT), "ls-files", "-z", *args],
                    check=True, capture_output=True,
                ).stdout
                return [ROOT / os.fsdecode(p) for p in out.split(b"\0") if p]
            files = {}
            for p in git_paths("--cached"):
                if p.is_file():
                    files[p] = True
            for p in git_paths("--others", "--exclude-standard"):
                if not p.is_file():
                    continue
                rel = p.relative_to(ROOT)
                if ignored_runtime(rel, p):
                    continue
                files.setdefault(p, False)
            return files
        except Exception:
            pass

    files = {}
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dp = Path(dirpath)
        kept = []
        for name in dirnames:
            full = dp / name
            rel = full.relative_to(ROOT)
            if name == ".git" or name in runtime_dirs:
                continue
            if dp == ROOT and name == "figures":
                continue
            if (full / "pyvenv.cfg").exists():
                continue
            kept.append(name)
        dirnames[:] = kept
        for name in filenames:
            p = dp / name
            if p.is_file():
                files[p] = False
    return files


def ok(name: str, cond: bool, detail: str = "") -> None:
    global N
    N += 1
    if not cond:
        FAILS.append((name, detail))
        print(f"FAIL {name} {detail}")
    else:
        print(f"ok   {name}")


def rnd(x, d):
    # round half away from zero like display formatting
    return float(f"{float(x):.{d}f}")


def read(rel, **kw):
    kw.setdefault("encoding", "utf-8-sig")
    return pd.read_csv(ROOT / rel, **kw)


def main() -> int:
    # ---------- required files ----------
    required = [
        "README.md", "README_zh.md", "CITATION.cff", "LICENSE_DATA.md", "LICENSE_CODE.txt",
        "requirements.txt", "config/analysis.json", "config/behavior_classifier.json",
        "code/common.py", "code/geo_common.py", "code/fractional.py", "code/run_all.py",
        "code/01_prepare_analysis.py", "code/02_descriptive.py", "code/03_role_models.py",
        "code/04_scene_element_models.py", "code/05_plot_figures.py",
        "code/06_build_geography_outcomes.py", "code/07_geography_scale_comparison.py",
        "code/08_geography_single_indicator.py", "code/09_geography_sensitivity.py",
        "code/10_geography_joint_prepare.py", "code/11_geography_joint_fit.py",
        "code/12_geography_exploratory_dimensions.py", "code/13_build_fig4_data.py",
        "code/14_plot_fig4.py", "code/15_manual_review_summary.py",
        "code/16_scene_form_sensitivity.py", "code/17_duplicate_video_sensitivity.py",
        "code/18_prepare_figs1_nanning.py", "code/19_build_si_tables.py",
        "code/behavior_classifier.py", "code/train_behavior_classifier.py",
        "code/predict_behavior_classifier.py",
        "data/blocks.csv", "data/videos.csv", "data/scenes.csv", "data/environment.csv",
        "data/behaviors.csv", "data/behavior_sources.csv.gz", "data/scenes.jsonl.gz",
        "data/dataset_summary.json", "dictionaries/behavior_subtype_function.csv",
        "dictionaries/element_dictionary.csv", "dictionaries/classification_codebook.csv",
        "dictionaries/data_fields.csv",
        "data/geography/X_204.csv", "data/geography/X_408.csv", "data/geography/Y_204.csv",
        "data/geography/Y_source_unique_204.csv", "data/geography/geography_indicators.csv",
        "data/geography/geography_outcomes.csv", "data/geography/geography_indicator_groups.csv",
        "results/geography/scale_comparison.csv", "results/geography/single_indicator_all.csv",
        "results/geography/sensitivity_classification.csv",
        "results/geography/sensitivity_priority.csv",
        "results/geography/joint/joint_model_specs.json",
        "results/geography/joint/joint_candidates_main.csv",
        "results/geography/joint/joint_candidate_univariate_vs_joint.csv",
        "results/geography/joint/exploratory_geographic_dimension_tests_84.csv",
        "results/S2_scene_form_validation/summary.csv",
        "results/S2_scene_form_validation/regions.csv",
        "figure_data/Fig4/Fig4a_scale_grid.csv", "figure_data/Fig4/Fig4b_candidates.csv",
        "figure_data/Fig4/Fig4c_net_effects.csv", "figure_data/Fig4/Fig4d_behavior_components.csv",
        "figure_data/Fig4/Fig4e_sample_audit.csv",
        "figure_data/FigS1/FigS1_Nanning_sources_public.csv",
        "figure_data/FigS1/FigS1_validation.json",
        "results/classification/model_evaluation_summary.json",
        "results/classification/split_summary.json",
        "results/classification/prediction_summary.json",
        "results/classification/threshold_grid_validation.csv",
        "prompts/P6_behavior_text_coding_Chinese.txt",
        "results/SI/TableS1_manual_review_summary.csv",
        "results/SI/TableS2_scene_form_validation.csv",
        "results/SI/TableS3_geography_indicator_groups.csv",
        "results/SI/TableS4_scale_comparison_display.csv",
        "results/SI/TableS5_joint_model_candidates_summary.csv",
        "results/SI/TableS6_joint_retained_and_reversed.csv",
        "results/SI/duplicate_video_sensitivity.csv",
    ]
    missing = [r for r in required if not (ROOT / r).exists()]
    ok("required files exist", not missing, str(missing[:5]))
    if missing:
        return 1

    # ---------- core tables ----------
    blocks = read("data/blocks.csv", dtype={"block_id": str})
    videos = read("data/videos.csv", dtype={"video_id": str, "block_id": str, "source_video_id": str}, keep_default_na=False)
    scenes = read("data/scenes.csv", dtype={"scene_id": str, "video_id": str, "block_id": str})
    env = read("data/environment.csv", dtype={"scene_id": str, "element_id": str})
    beh = read("data/behaviors.csv", dtype={"behavior_id": str, "scene_id": str}, keep_default_na=False)
    bs = read("data/behavior_sources.csv.gz", dtype=str)
    ed = read("dictionaries/element_dictionary.csv", dtype=str)
    cw = read("dictionaries/behavior_subtype_function.csv", dtype=str)
    summary = json.loads((ROOT / "data/dataset_summary.json").read_text(encoding="utf-8"))

    ok("blocks == 204", len(blocks) == 204, str(len(blocks)))
    ok("provinces == 31", blocks["province"].nunique() == 31, str(blocks["province"].nunique()))
    ok("videos == 45804", len(videos) == 45804, str(len(videos)))
    ok("retrieval records == 45582", videos["in_retrieval_index"].astype(str).eq("True").sum() == 45582)
    structured = videos["has_structured_scene"].astype(str).eq("True").sum()
    ok("structured videos == 42344", structured == 42344, str(structured))
    cc = pd.to_numeric(videos["classified_scene_count"], errors="coerce").fillna(0)
    ok("classified videos == 42076", int((cc > 0).sum()) == 42076, str(int((cc > 0).sum())))
    ok("classified scene count sums to scenes", int(cc.sum()) == len(scenes) == 459487)
    src = videos["source_video_id"].str.strip()
    matched = (cc > 0) & src.ne("")
    ok("matched classified records == 41856", int(matched.sum()) == 41856, str(int(matched.sum())))
    ok("matched distinct platform videos == 37894", videos.loc[matched, "source_video_id"].nunique() == 37894)
    ok("unmatched classified records == 220", int(((cc > 0) & src.eq("")).sum()) == 220)
    ok("missing source_video_id videos == 222", int(src.eq("").sum()) == 222)
    ok("missing source all structured and not in retrieval", bool(
        videos.loc[src.eq(""), "has_structured_scene"].astype(str).eq("True").all()
        and videos.loc[src.eq(""), "in_retrieval_index"].astype(str).eq("False").all()))
    ok("missing source with zero classified scenes == 2 and zero scene rows", int(((cc == 0) & src.eq("")).sum()) == 2 and int(scenes["video_id"].isin(videos.loc[(cc == 0) & src.eq(""), "video_id"]).sum()) == 0)
    ok("dataset_summary matches core counts", summary["street_blocks"] == 204 and summary["provinces"] == 31 and summary["retrieval_records"] == 45582 and summary["unique_source_video_ids"] == videos.loc[src.ne(""), "source_video_id"].nunique() and summary["structured_research_videos"] == 42344 and summary["classified_research_videos"] == 42076 and summary["scenes"] == 459487 and summary["scene_element_rows"] == 1064105 and summary["environment_elements"] == 42874 and summary["behavior_records"] == 597004 and summary["video_inventory_records"] == 45804)
    ok("scenes unique ids and foreign keys", scenes["scene_id"].is_unique and scenes["video_id"].isin(videos["video_id"]).all() and scenes["block_id"].isin(blocks["block_id"]).all())
    dur = scenes["duration_seconds"].astype(float)
    ok("scene duration hours == 898.1", rnd(dur.sum() / 3600, 1) == 898.1, f"{dur.sum()/3600:.3f}")
    ok("environment rows == 1064105 and unique pairs", len(env) == 1064105 and not env.duplicated(["scene_id", "element_id"]).any())
    ok("environment elements == 42874 and dictionary match", env["element_id"].nunique() == 42874 and len(ed) == 42874 and env["element_id"].isin(ed["element_id"]).all() and ed["element_id"].is_unique)
    ok("environment categories == 7", env["category"].nunique() == 7 and set(env["category"]) == {"Architecture", "Natural features", "Street infrastructure", "Landscape decoration", "Commercial signage", "Consumption interfaces", "Display facilities"})

    # duplicate-video sensitivity and element coverage
    ok("behaviors rows == 597004", len(beh) == 597004, str(len(beh)))
    roles = beh["role"].value_counts().to_dict()
    ok("behavior role counts 279451 / 317553", roles.get("focal") == 279451 and roles.get("background") == 317553, str(roles))
    ok("behavior functions valid", beh["function"].isin(["media_oriented", "everyday_practice"]).all() and beh["behavior_code"].isin(range(1, 7)).all())
    pairs = set(beh["behavior_code"].astype(str) + "|" + beh["behavior_subtype"].str.strip())
    ok("behavior pairs in crosswalk (265)", len(cw) == 265 and pairs <= set(cw["behavior_code"].str.strip() + "|" + cw["behavior_subtype"].str.strip()))
    bsrc = bs["source_class"].value_counts().to_dict()
    ok("behavior sources 359757 prior + 237247 backfill", len(bs) == 597004 and bsrc.get("prior_coding") == 359757 and bsrc.get("text_classifier_backfill") == 237247 and bs["behavior_id"].is_unique and set(bs["behavior_id"]) == set(beh["behavior_id"]), str(bsrc))
    # behavior scene foreign keys
    ok("behavior scene foreign keys valid", beh["scene_id"].isin(scenes["scene_id"]).all())

    # S2 share and element top80
    v = videos[["video_id", "block_id", "source_video_id"]].copy()
    v["src"] = v["source_video_id"].fillna("").str.strip()
    s = scenes.merge(v[["video_id", "block_id", "src"]].rename(columns={"block_id": "vb"}), on="video_id", how="left")
    ok("scene block matches video block", (s["block_id"] == s["vb"]).all())
    known = v["src"].ne("")
    grp = v.loc[known].groupby(["block_id", "src"]).size()
    rep = v.loc[known].set_index(["block_id", "src"]).index.map(grp).to_numpy(float)
    rep_map = pd.Series(1.0, index=v.index)
    rep_map.loc[known] = grp.reindex(pd.MultiIndex.from_frame(v.loc[known, ["block_id", "src"]])).to_numpy(float)
    s["rep"] = s["video_id"].map(dict(zip(v["video_id"], rep_map)))
    w = s["duration_seconds"].astype(float).to_numpy() / s["rep"].to_numpy(float)
    d = s["duration_seconds"].astype(float).to_numpy()
    s2 = s["scene"].eq("S2").to_numpy()
    matched_s = s["src"].ne("").to_numpy()
    s2_base = 100 * d[s2].sum() / d.sum()
    s2_adj = 100 * w[s2].sum() / w.sum()
    s2_excl = 100 * d[s2 & matched_s].sum() / d[matched_s].sum()
    ok("S2 share base 67.1", rnd(s2_base, 1) == 67.1, f"{s2_base:.4f}")
    ok("S2 share duplicate-weighted 67.2", rnd(s2_adj, 1) == 67.2, f"{s2_adj:.4f}")
    ok("S2 share exclude unmatched 67.1", rnd(s2_excl, 1) == 67.1, f"{s2_excl:.4f}")
    # top80 element exposure
    sidx = pd.Series(np.arange(len(scenes)), index=scenes["scene_id"].to_numpy())
    ei = env["scene_id"].map(sidx).to_numpy()
    eids = env["element_id"].to_numpy()
    ids, inv = np.unique(eids, return_inverse=True)
    exp = pd.Series(scenes["duration_seconds"].astype(float).to_numpy()[ei]).groupby(inv).sum().reindex(range(len(ids)), fill_value=0).to_numpy(float)
    order = np.lexsort((ids, -exp))
    cum = np.cumsum(exp[order]) / exp.sum()
    k80 = int(np.searchsorted(cum, 0.8)) + 1
    ok("top80 element count 1623 of 42874", k80 == 1623 and len(ids) == 42874 and rnd(100 * k80 / len(ids), 1) == 3.8, f"{k80}/{len(ids)}")
    dups = read("results/SI/duplicate_video_sensitivity.csv")
    dups_m = dict(zip(dups["metric"] + "|" + dups["scope"], dups["value"].astype(float)))
    ok("duplicate sensitivity table joins recomputation", abs(dups_m["s2_share_pct|base"] - s2_base) < 1e-9 and abs(dups_m["s2_share_pct|duplicate_weighted"] - s2_adj) < 1e-9 and abs(dups_m["s2_share_pct|exclude_unmatched"] - s2_excl) < 1e-9 and int(dups_m["top80_element_count|base"]) == k80)
    dnotes = json.loads((ROOT / "results/SI/duplicate_video_sensitivity_notes.json").read_text(encoding="utf-8"))
    ok("duplicate sensitivity notes 222/220/2", dnotes["videos_missing_source_video_id_by_classified_scene_count"]["gt0"] == 220 and dnotes["videos_missing_source_video_id_by_classified_scene_count"]["eq0"] == 2 and len(v) == 45804)

    # scenes.jsonl
    def grouped_frame_arrays(table, columns):
        ranks = table["scene_id"].map(sidx)
        if ranks.isna().any():
            return None, None
        ranks = ranks.to_numpy(dtype=np.int64)
        order = np.argsort(ranks, kind="stable")
        counts = np.bincount(ranks, minlength=len(scenes))
        bounds = np.concatenate(([0], np.cumsum(counts, dtype=np.int64)))
        return {c: table[c].to_numpy()[order] for c in columns}, bounds

    env_cols = ["element_id", "element", "category"]
    beh_cols = ["role", "behavior_code", "behavior_subtype", "function"]
    env_arr, env_bounds = grouped_frame_arrays(env, env_cols)
    beh_arr, beh_bounds = grouped_frame_arrays(beh, beh_cols)
    video_ids = scenes["video_id"].to_numpy()
    block_ids = scenes["block_id"].to_numpy()
    forms = scenes["scene"].to_numpy()
    starts = scenes["start_seconds"].to_numpy(dtype=float)
    durations = scenes["duration_seconds"].to_numpy(dtype=float)

    def flag_values(col):
        return scenes[col].astype(str).str.strip().str.lower().isin(["1", "true", "yes"]).to_numpy()

    has_focal = flag_values("has_focal")
    has_background = flag_values("has_background")
    for role, mask in [("focal", has_focal), ("background", has_background)]:
        mask |= scenes["scene_id"].isin(set(beh.loc[beh["role"].eq(role), "scene_id"])).to_numpy()

    expected_keys = {
        "scene_id", "video_id", "block_id", "start_seconds", "duration_seconds",
        "scene", "environment", "behavior", "has_focal", "has_background",
    }
    env_keys = set(env_cols)
    beh_keys = set(beh_cols)
    jsonl_n = 0
    total_env = 0
    total_beh = 0
    scene_ok = env_arr is not None and beh_arr is not None
    scene_detail = "" if scene_ok else "flat-table scene mapping failed"
    seen = np.zeros(len(scenes), dtype=bool)
    with gzip.open(ROOT / "data/scenes.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            jsonl_n = line_no
            if not scene_ok:
                continue
            try:
                rec = json.loads(line)
            except Exception as exc:
                scene_ok = False
                scene_detail = f"line {line_no}: invalid JSON ({exc})"
                continue
            bad = None
            sid = rec.get("scene_id") if isinstance(rec, dict) else None
            if not isinstance(rec, dict) or set(rec) != expected_keys:
                bad = "unexpected record keys"
            elif not isinstance(sid, str):
                bad = "scene_id is not a string"
            else:
                r = sidx.get(sid)
                if r is None:
                    bad = f"unknown scene_id {sid}"
                else:
                    r = int(r)
                    if seen[r]:
                        bad = f"duplicate scene_id {sid}"
                    else:
                        seen[r] = True
            if bad is None:
                if rec["video_id"] != video_ids[r] or rec["block_id"] != block_ids[r] or rec["scene"] != forms[r]:
                    bad = "scene metadata mismatch"
                elif not isinstance(rec["start_seconds"], (int, float)) or isinstance(rec["start_seconds"], bool) or abs(float(rec["start_seconds"]) - starts[r]) > 1e-9:
                    bad = "start_seconds mismatch"
                elif not isinstance(rec["duration_seconds"], (int, float)) or isinstance(rec["duration_seconds"], bool) or abs(float(rec["duration_seconds"]) - durations[r]) > 1e-9:
                    bad = "duration_seconds mismatch"
                elif type(rec["has_focal"]) is not bool or rec["has_focal"] != bool(has_focal[r]) or type(rec["has_background"]) is not bool or rec["has_background"] != bool(has_background[r]):
                    bad = "role flags mismatch"
            got_env = []
            if bad is None:
                elist = rec["environment"]
                if not isinstance(elist, list):
                    bad = "environment is not a list"
                else:
                    for item in elist:
                        if not isinstance(item, dict) or set(item) != env_keys:
                            bad = "environment entry schema mismatch"
                            break
                        vals = (item.get("element_id"), item.get("element"), item.get("category"))
                        if not all(isinstance(v, str) for v in vals):
                            bad = "environment entry type mismatch"
                            break
                        got_env.append(vals)
            if bad is None:
                got_beh = []
                blist = rec["behavior"]
                if not isinstance(blist, list):
                    bad = "behavior is not a list"
                else:
                    for item in blist:
                        if not isinstance(item, dict) or set(item) != beh_keys:
                            bad = "behavior entry schema mismatch"
                            break
                        vals = (item.get("role"), item.get("behavior_code"), item.get("behavior_subtype"), item.get("function"))
                        if not (isinstance(vals[0], str) and type(vals[1]) is int and isinstance(vals[2], str) and isinstance(vals[3], str)):
                            bad = "behavior entry type mismatch"
                            break
                        got_beh.append(vals)
            if bad is None:
                e0, e1 = int(env_bounds[r]), int(env_bounds[r + 1])
                b0, b1 = int(beh_bounds[r]), int(beh_bounds[r + 1])
                total_env += len(got_env)
                total_beh += len(got_beh)
                exp_env = Counter(
                    (str(env_arr["element_id"][j]), str(env_arr["element"][j]), str(env_arr["category"][j]))
                    for j in range(e0, e1)
                )
                exp_beh = Counter(
                    (str(beh_arr["role"][j]), int(beh_arr["behavior_code"][j]), str(beh_arr["behavior_subtype"][j]), str(beh_arr["function"][j]))
                    for j in range(b0, b1)
                )
                if Counter(got_env) != exp_env:
                    bad = f"environment multiset mismatch (json={len(got_env)}, flat={e1 - e0})"
                elif Counter(got_beh) != exp_beh:
                    bad = f"behavior multiset mismatch (json={len(got_beh)}, flat={b1 - b0})"
            if bad is not None:
                scene_ok = False
                scene_detail = f"line {line_no} scene {sid}: {bad}"
    if scene_ok:
        if not seen.all():
            scene_ok = False
            scene_detail = f"{int((~seen).sum())} scenes missing from JSONL"
        elif total_env != len(env) or total_beh != len(beh):
            scene_ok = False
            scene_detail = f"totals env={total_env}/{len(env)} behavior={total_beh}/{len(beh)}"
        elif jsonl_n != len(scenes):
            scene_ok = False
            scene_detail = f"line count {jsonl_n} != scenes {len(scenes)}"
    ok("scenes.jsonl.gz line count == 459487", jsonl_n == 459487, str(jsonl_n))
    ok("scenes.jsonl.gz matches flat tables per scene", scene_ok,
       scene_detail or f"scenes={len(scenes)}, environment_pairs={total_env}, behaviors={total_beh}")

    # ---------- Fig. 3 ----------
    rm = read("results/role_model_input.csv", dtype={"scene_id": str, "video_id": str, "block_id": str})
    rmc = rm["role"].value_counts().to_dict()
    ok("role_model_input 275767 / 264411", rmc.get("focal") == 275767 and rmc.get("background") == 264411, str(rmc))
    sd = scenes[["scene_id", "duration_seconds", "block_id"]].copy()
    sd["dur"] = sd["duration_seconds"].astype(float)
    bb = beh.merge(sd[["scene_id", "dur", "block_id"]], on="scene_id", how="left")
    fo = bb[bb["role"].eq("focal")]
    ba = bb[bb["role"].eq("background")]
    ok("focal media share count 53.1 / duration 59.0", rnd(100 * (fo["function"].eq("media_oriented")).mean(), 1) == 53.1 and rnd(100 * fo.loc[fo["function"].eq("media_oriented"), "dur"].sum() / fo["dur"].sum(), 1) == 59.0)
    ok("background everyday share count 79.1 / duration 77.2", rnd(100 * (ba["function"].eq("everyday_practice")).mean(), 1) == 79.1 and rnd(100 * ba.loc[ba["function"].eq("everyday_practice"), "dur"].sum() / ba["dur"].sum(), 1) == 77.2)
    eb = read("figure_data/Fig3/Fig3b_environment_ame_10pp.csv")
    disp = eb[eb["environment_category"].eq("Display facilities")].set_index("role")["change_percentage_points"].astype(float)
    ok("display facilities +10pp is +5.8 / +7.1 pp", rnd(disp.get("Focal", np.nan), 1) == 5.8 and rnd(disp.get("Background", np.nan), 1) == 7.1, str(disp.to_dict()))
    ft = read("figure_data/Fig3/Fig3c_focal_transition.csv")
    bt = read("figure_data/Fig3/Fig3c_background_transition.csv")
    ok("self-transitions 68.3 / 68.0 / 68.0", rnd(ft.loc[ft["origin"].astype(str).eq("1"), "1"].iloc[0] * 100, 1) == 68.3 and rnd(ft.loc[ft["origin"].astype(str).eq("2"), "2"].iloc[0] * 100, 1) == 68.0 and rnd(bt.loc[bt["origin"].astype(str).eq("6"), "6"].iloc[0] * 100, 1) == 68.0)
    fob = fo.groupby("block_id").apply(lambda z: z.loc[z["function"].eq("media_oriented"), "dur"].sum() / z["dur"].sum(), include_groups=False)
    ok("mean block focal media duration share 57.8", fob.index.nunique() == 204 and rnd(fob.mean() * 100, 1) == 57.8, f"{fob.mean():.4f}")
    pp = read("figure_data/Fig3/Fig3d_province_pair_behaviour_similarity.csv")
    ok("mean interprovincial behaviour TVD 0.141", rnd(pp["tvd"].astype(float).mean(), 3) == 0.141, f"{pp['tvd'].astype(float).mean():.4f}")
    fig3_files = sorted((ROOT / "figure_data/Fig3").glob("*.csv"))
    ok("nine Fig3 CSV inputs", len(fig3_files) == 9, str(len(fig3_files)))

    # ---------- S2 / S1 / SI ----------
    s2s = read("results/S2_scene_form_validation/summary.csv")
    s2r = read("results/S2_scene_form_validation/regions.csv")
    def s2val(exp, q, col="f1_mean"):
        r = s2s[s2s["experiment"].eq(exp) & np.isclose(s2s["q"].astype(float), q)]
        return float(r[col].iloc[0])
    ok("S2 summary 16 rows and 248 region rows", len(s2s) == 16 and len(s2r) == 248 and s2s["experiment"].nunique() == 4)
    ok("S2 macro-F1 gain 99.8 / 99.6", rnd(s2val("A_original", 0.8, "recovery_mean") * 100, 1) == 99.8 and rnd(s2val("D_province_purged", 0.8, "recovery_mean") * 100, 1) == 99.6)
    ts2 = read("results/SI/TableS2_scene_form_validation.csv")
    ok("Table S2 10 rows and display matches summary", len(ts2) == 10 and ts2["test_design"].tolist()[0] == "Blocks, full-sample ranking" and rnd(ts2.loc[0, "macro_f1"], 3) == 0.444 and ts2.loc[0, "gain_retained_display"] == "84.1%" and ts2.loc[1, "gain_retained_display"] == "99.8%" and ts2.loc[8, "gain_retained_display"] == "99.6%")
    ts1 = read("results/SI/TableS1_manual_review_summary.csv")
    t1n = json.loads((ROOT / "results/SI/TableS1_manual_review_notes.json").read_text(encoding="utf-8"))
    cov = t1n["coverage"]
    ok("Table S1 7 fields / anonymous coverage", len(ts1) == 7 and cov["videos"] == 400 and cov["street_blocks"] == 40 and cov["scene_positions"] == 4595 and cov["effective_scene_ratings"] == 9190 and cov["effective_video_ratings"] == 800)
    b_row = ts1[ts1["field"].eq("Scene boundary")].iloc[0]
    ok("Table S1 boundary display", f"{float(b_row['judged_correct_pct']):.2f}%" == t1n["display_values"]["Scene boundary"]["judged_correct"] and f"{float(b_row['cohen_kappa']):.3f}" == t1n["display_values"]["Scene boundary"]["cohen_kappa"])
    envm = ts1[ts1["field"].eq("Environmental category")].iloc[0]
    ok("Table S1 environmental metrics", f"{float(t1n['environment_metrics']['element_precision']['mean_pct']):.2f}%" == t1n["environment_metrics"]["element_precision"]["display"] and f"{float(envm['judged_correct_pct']):.2f}%" == t1n["display_values"]["Environmental category"]["judged_correct"])
    figS1 = read("figure_data/FigS1/FigS1_Nanning_sources_public.csv", dtype=str, keep_default_na=False)
    figS1v = json.loads((ROOT / "figure_data/FigS1/FigS1_validation.json").read_text(encoding="utf-8"))
    ok("Fig S1 public table 7 scenes no permission column", len(figS1) == 7 and "Publication permission" not in figS1.columns and figS1v["lantern_corridor_total_duration_seconds"] == 6.9 and all(figS1v["checks"].values()))

    # ---------- geography / Fig. 4 / S3-S6 ----------
    X204 = read("data/geography/X_204.csv", dtype={"block_id": str})
    X408 = read("data/geography/X_408.csv", dtype={"block_id": str})
    Y204 = read("data/geography/Y_204.csv", dtype={"block_id": str})
    Yuniq = read("data/geography/Y_source_unique_204.csv", dtype={"block_id": str})
    ok("geography inputs shapes", len(X204) == 204 and len(X408) == 408 and len(Y204) == 204 and len(Yuniq) == 204 and X204["province"].nunique() == 31)
    ind = read("data/geography/geography_indicators.csv", dtype=str, keep_default_na=False)
    outc = read("data/geography/geography_outcomes.csv", dtype=str, keep_default_na=False)
    preds = ind[ind["modelling_role"].eq("scale-model predictor")]
    ok("39 modelled indicators = 33 scale + 6 single", int(ind["modelling_role"].isin(["scale-model predictor", "single-indicator only"]).sum()) == 39 and len(preds) == 33 and preds["layer"].value_counts().to_dict() == {"邻近环境": 22, "城市背景": 5, "省级背景": 6})
    ok("69 outcome registry = 63 distinct + 6 aliases", len(outc) == 69 and outc["canonical_outcome"].nunique() == 63 and int(outc["distinct_Y"].eq("True").sum()) == 63 and int(outc["outcome"].ne(outc["canonical_outcome"]).sum()) == 6)
    sc = read("results/geography/scale_comparison.csv")
    ok("scale grid 189 rows / 63 outcomes / 3 layers", len(sc) == 189 and sc["outcome"].nunique() == 63 and set(sc["layer"]) == {"邻近环境", "城市背景", "省级背景"})
    best = sc.loc[sc.groupby("outcome")["prediction_R2_vs_control"].idxmax()]
    bl = best["layer"].value_counts().to_dict()
    blp = best.loc[best["prediction_R2_vs_control"] > 0, "layer"].value_counts().to_dict()
    ok("best layer 38/18/7 and above baseline 30/6/3", bl == {"邻近环境": 38, "城市背景": 18, "省级背景": 7} and blp == {"邻近环境": 30, "城市背景": 6, "省级背景": 3}, f"{bl} {blp}")
    ts4 = read("results/SI/TableS4_scale_comparison_display.csv", dtype=str, keep_default_na=False)
    ok("Table S4 15 outcomes + 2 summary rows", len(ts4) == 17 and int(ts4["row_type"].eq("outcome").sum()) == 15)
    # verify every Table S4 display string from source
    def fmt_q(q):
        return f"{q:.3f}" if q >= 0.01 else f"{q:.4f}"
    def signed(x, digits=1, minus="−"):
        r = round(x, digits)
        return (minus if r < 0 else "") + (f"{abs(r):.{digits}f}") if r < 0 else ("+" if r > 0 else "") + f"{abs(r):.{digits}f}"
    mapcol = {"邻近环境": "neighborhood", "城市背景": "city", "省级背景": "province"}
    s4ok = True
    for _, row in ts4[ts4["row_type"].eq("outcome")].iterrows():
        for layer, c in mapcol.items():
            r = sc[sc["outcome"].eq(row["outcome"]) & sc["layer"].eq(layer)].iloc[0]
            pct = float(r["prediction_R2_vs_control"]) * 100
            q = float(r["q_layer_global"])
            exp = f"{signed(pct, 1)}% ({fmt_q(q)})"
            if exp != row[f"{c}_display"]:
                s4ok = False
    ok("Table S4 displays equal scale_comparison recomputation", s4ok)
    summ = ts4[ts4["row_type"].eq("summary")].set_index("outcome_display")
    ok("Table S4 summary rows", summ.loc["Ranked first out of 63", "neighborhood_display"] == "38" and summ.loc["Ranked first out of 63", "city_display"] == "18" and summ.loc["Ranked first out of 63", "province_display"] == "7" and summ.loc["First and above baseline", "neighborhood_display"] == "30" and summ.loc["First and above baseline", "city_display"] == "6" and summ.loc["First and above baseline", "province_display"] == "3")
    ts5 = read("results/SI/TableS5_joint_model_candidates_summary.csv")
    got5 = ts5[["outcomes_count", "predictors_count", "blocks", "provinces", "pairs_tested"]].astype(int).values.tolist()
    ok("Table S5 values 4/15/168/30/18 etc", got5 == [[4, 15, 168, 30, 18], [8, 8, 187, 30, 8], [12, 21, 165, 30, 49]], str(got5))
    ts3 = read("results/SI/TableS3_geography_indicator_groups.csv")
    ok("Table S3 13 indicator groups and 33 scale predictors", len(ts3) == 13 and int(pd.to_numeric(ts3["predictors"]).sum()) == 33)

    si = read("results/geography/single_indicator_all.csv", dtype={"outcome": str, "term": str}, keep_default_na=False)
    own = si[si["panel"].eq("own_available")]
    ok("single-indicator 2453 tests and 197 q<.05", len(own) == 2453 and int((pd.to_numeric(own["q_global"]) < 0.05).sum()) == 197)
    pr = read("results/geography/sensitivity_priority.csv", dtype=str, keep_default_na=False)
    scn = read("results/geography/sensitivity_classification.csv", dtype=str, keep_default_na=False)
    ok("sensitivity priority 84 and classification split", len(pr) == 84 and scn["evidence_level"].value_counts().to_dict() == {"优先解释": 84, "条件性关联": 113})
    jcs = read("results/geography/joint/joint_candidates_main.csv", dtype=str, keep_default_na=False)
    jpri = read("results/geography/joint/joint_candidates_priority.csv", dtype=str, keep_default_na=False)
    jtot = read("results/geography/joint/joint_candidates_total.csv", dtype=str, keep_default_na=False)
    jnon = read("results/geography/joint/joint_candidates_noncore.csv", dtype=str, keep_default_na=False)
    ok("joint candidates 75 = 18/8/49, priority 28, total 89, noncore 14", len(jcs) == 75 and jcs["model_id"].value_counts().to_dict() == {"scenes": 18, "gini8": 8, "behavior12": 49} and len(jpri) == 28 and jpri["model_id"].value_counts().to_dict() == {"scenes": 8, "gini8": 2, "behavior12": 18} and len(jtot) == 89 and len(jnon) == 14)
    overlap = len(jcs.merge(pr[["outcome", "term"]], on=["outcome", "term"]))
    ok("joint main overlaps 28 sensitivity-priority pairs", overlap == 28, str(overlap))
    jall = read("results/geography/joint/joint_candidate_univariate_vs_joint.csv", dtype=str, keep_default_na=False)
    qj = pd.to_numeric(jall["q_joint_global"], errors="coerce")
    sig = jall[qj < 0.05]
    stc = read("results/geography/joint/joint_candidate_status_counts.csv", dtype=str, keep_default_na=False)
    st_counts = {}
    for _, r in stc.iterrows():
        for c in ["保留", "不保留—衰减", "不保留—反转", "不可估计"]:
            st_counts[c] = st_counts.get(c, 0) + int(float(r[c]))
    ok("joint 7 significant = 6 retained + 1 reversal; status 6/50/19/0", len(sig) == 7 and sig["status"].value_counts().to_dict() == {"保留": 6, "不保留—反转": 1} and st_counts == {"保留": 6, "不保留—衰减": 50, "不保留—反转": 19, "不可估计": 0}, f"{st_counts}")
    sr = read("results/geography/joint/joint_retained.csv", dtype=str, keep_default_na=False)
    ok("retained model composition scenes3 gini3 behavior0", sr["model_id"].value_counts().to_dict() == {"scenes": 3, "gini8": 3}, str(sr["model_id"].value_counts().to_dict()))
    ts6 = read("results/SI/TableS6_joint_retained_and_reversed.csv", dtype=str, keep_default_na=False)
    ok("Table S6 7 rows and displays", len(ts6) == 7 and ts6["estimate_ci_display"].tolist() == ["+2.10 [+0.94, +3.25]", "+1.75 [+0.71, +2.80]", "+3.00 [+1.56, +4.44]", "0.016 [+0.010, +0.023]", "0.014 [+0.007, +0.022]", "0.016 [+0.007, +0.025]", "+4.85 [+2.06, +7.63]"] and ts6["q_display"].tolist() == ["0.0122", "0.0257", "0.0058", "0.0007", "0.0122", "0.0161", "0.0213"] and ts6["status_display_en"].value_counts().to_dict() == {"retained": 6, "reversed_after_conditioning": 1})
    ex = read("results/geography/joint/exploratory_geographic_dimension_tests_84.csv", dtype=str, keep_default_na=False)
    exr = ex[ex["block_id"].eq("city_context") & ex["outcome"].eq("focal_behavior_1")].iloc[0]
    ok("exploratory 84 tests, 3 q<.05, focal city focus P=.0016 q=.045", len(ex) == 84 and int((pd.to_numeric(ex["q"]) < 0.05).sum()) == 3 and int((pd.to_numeric(ex["p"]) < 0.05).sum()) == 16 and abs(float(exr["wald"]) - 22.915142799630882) < 1e-6 and abs(float(exr["p"]) - 0.0015931373864642175) < 1e-9 and abs(float(exr["q"]) - 0.044607846820998096) < 1e-9, f"{len(ex)}")

    # Fig. 4 data
    f4b = read("figure_data/Fig4/Fig4b_candidates.csv", dtype=str, keep_default_na=False)
    f4c = read("figure_data/Fig4/Fig4c_net_effects.csv", dtype=str, keep_default_na=False)
    f4d = read("figure_data/Fig4/Fig4d_behavior_components.csv", dtype=str, keep_default_na=False)
    f4e = read("figure_data/Fig4/Fig4e_sample_audit.csv", dtype=str, keep_default_na=False)
    ok("Fig4 tables 75 candidates / 80 nets / 320 components / 80 audit", len(f4b) == 75 and len(f4c) == 80 and f4c["term"].nunique() == 40 and len(f4d) == 320 and f4d["term"].nunique() == 40 and len(f4e) == 80)
    qb = pd.to_numeric(f4b["q_joint_global"], errors="coerce")
    ok("Fig4b candidate status displays", (qb < 0.05).sum() == 7 and f4b["display_status"].value_counts().to_dict() == {"Nonsignificant same direction": 50, "Nonsignificant reversal": 18, "Retained": 6, "Significant reversal": 1}, str(f4b["display_status"].value_counts().to_dict()))
    add_err = 0.0
    comp_sum = f4d.assign(e=pd.to_numeric(f4d["effect_pp"])).groupby(["term", "outcome"])["e"].sum()
    net = f4c.assign(e=pd.to_numeric(f4c["estimate_pp"])).set_index(["term", "outcome"])["e"]
    add_err = float((comp_sum.reindex(net.index) - net).abs().max())
    ok("Fig4c/d additivity < 1e-8", add_err < 1e-8, f"{add_err:.2e}")
    net_q = pd.to_numeric(f4c["q_global"], errors="coerce")
    ok("Fig4c 8 significant net effects", int((net_q < 0.05).sum()) == 8, str(int((net_q < 0.05).sum())))
    bpop = f4b[f4b["term"].eq("city_log_population")].set_index("outcome")
    ok("city population focal digital/performance +4.37 / -4.25 pp", rnd(float(bpop.loc["focal_behavior_1", "effect_original_pp"]), 2) == 4.37 and rnd(float(bpop.loc["focal_behavior_2", "effect_original_pp"]), 2) == -4.25)
    dpop = f4d[f4d["term"].eq("city_log_population") & f4d["outcome"].eq("focal_media_share")].set_index("component")["effect_pp"].astype(float)
    npop = float(net[("city_log_population", "focal_media_share")])
    ok("city population media decomposition +4.28 / -4.21 / net +0.07", rnd(dpop["Digital production"], 2) == 4.28 and rnd(dpop["Performance"], 2) == -4.21 and rnd(npop, 2) == 0.07, f"{dpop.to_dict()} net={npop}")

    # ---------- classification ----------
    cfg = json.loads((ROOT / "config/behavior_classifier.json").read_text(encoding="utf-8"))
    ev = json.loads((ROOT / "results/classification/model_evaluation_summary.json").read_text(encoding="utf-8"))
    sp = json.loads((ROOT / "results/classification/split_summary.json").read_text(encoding="utf-8"))
    prd = json.loads((ROOT / "results/classification/prediction_summary.json").read_text(encoding="utf-8"))
    grid = read("results/classification/threshold_grid_validation.csv")
    ok("classifier config labels 265/125/140", cfg["labels"]["labels_total_crosswalk"] == 265 and cfg["labels"]["labels_with_model_fitted"] == 125 and cfg["labels"]["labels_not_fitted_lt2_positive"] == 140)
    ok("classifier threshold 0.30 and grid 11", abs(cfg["threshold"]["chosen"] - 0.30) < 1e-12 and len(grid) == 11 and abs(float(grid["threshold"].iloc[4]) - 0.30) < 1e-12)
    ok("classifier split 216015 / 51182 / 44555", sp["split_records"] == {"train": 216015, "val": 51182, "test": 44555})
    ok("classifier test micro-F1 0.644 / 0.815 / 0.878", rnd(ev["test_metrics_pair_level"]["micro_f1"], 3) == 0.644 and rnd(ev["test_metrics_code_level"]["micro_f1"], 3) == 0.815 and rnd(ev["test_metrics_function_level"]["micro_f1"], 3) == 0.878)
    ok("classifier prediction summary 238679 / 182060 / 56619 / 237247", prd["all_original_tasks"] == 238679 and prd["predicted_status_counts_tasks"]["有行为"] == 182060 and prd["predicted_status_counts_tasks"]["信息不足待核验"] == 56619 and prd["predicted_action_rows_backfilled_tasks"] == 237247)
    ok("classifier feature spec text-only TF-IDF 1-4 min_df2 max60000", ev["features"]["analyzer"] == "char" and ev["features"]["ngram_range"] == [1, 4] and ev["features"]["min_df"] == 2 and ev["features"]["max_features"] == 60000 and ev["features"]["sublinear_tf"] is True and ev["feature_text_only"] is True)

    # ---------- hygiene ----------
    forbidden_ext = {".joblib", ".pkl", ".pt", ".pth", ".onnx", ".h5", ".bin", ".log", ".mp4", ".mov", ".png", ".jpg", ".jpeg", ".pdf", ".docx", ".pyc", ".pyo"}
    files = publishable_files()
    bad_files = []
    bad_content = []
    patterns = [b"/Users/", b"/Volumes/", b"/mnt/", b"dashscope", b"aliyuncs", b"api.openai", b"anthropic.com", b"api_key", b"sk-"]
    text_ext = {".py", ".md", ".txt", ".csv", ".json", ".cif", ".cff", ".jsonl", ""}
    for p in files:
        rel = p.relative_to(ROOT)
        if p.suffix.lower() in forbidden_ext:
            bad_files.append(str(rel))
        if p.stat().st_size > 80 * 1024 * 1024:
            bad_files.append(f"large:{rel}")
        if str(rel) == "code/99_validate_repository.py":
            continue
        if p.suffix.lower() in text_ext and p.stat().st_size < 20 * 1024 * 1024:
            data = p.read_bytes()
            for pat in patterns:
                if pat in data:
                    bad_content.append((str(rel), pat.decode()))
    ok("no forbidden artifacts/caches/large files", not bad_files, str(bad_files[:5]))
    ok("no local paths / credentials / endpoints in text files", not bad_content, str(bad_content[:5]))
    all_names = " ".join(str(p.relative_to(ROOT)) for p in files)
    ok("no internal provisional files or local reference names", not any(x in all_names for x in ["corrected_candidate", "本地参考", "local_model_v0", ".joblib"]))

    print(f"\nSUMMARY: {N - len(FAILS)}/{N} checks passed; failures={len(FAILS)}")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
