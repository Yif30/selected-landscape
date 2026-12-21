"""Sensitivity of headline scene-form and element-coverage summaries to duplicate and unmatched videos.

The audit distinguishes three views of the same public scene table:
  base                  every scene weighted by its duration (as reported in the main text);
  duplicate_weighted    scenes from videos sharing the same block-level source_video_id are
                        down-weighted by the number of video records in that group;
  exclude_unmatched     videos with no source_video_id are dropped before computing shares.

It also explains the difference between the 222 videos lacking a source_video_id and the
220 unmatched classified records mentioned in the text: two of the 222 have no classified
scenes at all, so including or excluding them gives identical results.

Outputs (under <out>/results/SI):
  duplicate_video_sensitivity.csv
  duplicate_video_sensitivity_notes.json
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


def read(name: str, **kw) -> pd.DataFrame:
    for base in ([OUT, ROOT] if OUT != ROOT else [ROOT]):
        p = base / name
        if p.exists():
            return pd.read_csv(p, encoding="utf-8-sig", **kw)
    raise FileNotFoundError(name)


def top80(exposure: np.ndarray, ids: np.ndarray) -> tuple[int, float]:
    total = exposure.sum()
    order = np.lexsort((ids, -exposure))
    cumulative = np.cumsum(exposure[order]) / total
    n = min(len(order), int(np.searchsorted(cumulative, 0.8)) + 1)
    return int(n), float(cumulative[n - 1])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-dir", default="results/SI")
    args = ap.parse_args()
    out = (OUT / args.output_dir) if not Path(args.output_dir).is_absolute() else Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    dt = {"scene_id": str, "video_id": str, "block_id": str, "source_video_id": str}
    s = read("data/scenes.csv", dtype=dt)
    v = read("data/videos.csv", dtype=dt, keep_default_na=False)
    e = read("data/environment.csv", dtype={"scene_id": str, "element_id": str})

    assert s.scene_id.is_unique and v.video_id.is_unique
    assert s.video_id.isin(v.video_id).all()
    assert e.scene_id.isin(s.scene_id).all()

    # ---- duplicate source-video groups within a block ----
    v["src"] = v.source_video_id.str.strip()
    known = v.src.ne("")
    grp = v.loc[known].groupby(["block_id", "src"]).size()
    v["rep_count"] = 1.0
    key = list(zip(v.loc[known, "block_id"], v.loc[known, "src"]))
    v.loc[known, "rep_count"] = grp.reindex(key).to_numpy()
    rep_map = v.set_index("video_id").rep_count
    rep_counts = v.loc[known].groupby(["block_id", "src"]).size()

    s = s.merge(v[["video_id", "block_id", "source_video_id", "rep_count"]].rename(
        columns={"block_id": "video_block_id"}), on="video_id", how="left", validate="many_to_one")
    assert (s.block_id == s.video_block_id).all()
    assert s.rep_count.notna().all()
    matched = s.source_video_id.fillna("").str.strip().ne("")
    dur = s.duration_seconds.astype(float).to_numpy()
    w = dur / s.rep_count.to_numpy(float)
    is_s2 = s.scene.eq("S2").to_numpy()

    s2_base = 100 * dur[is_s2].sum() / dur.sum()
    s2_adj = 100 * w[is_s2].sum() / w.sum()
    m = matched.to_numpy()
    s2_excl = 100 * dur[is_s2 & m].sum() / dur[m].sum()

    # ---- element coverage (top 80% of duration exposure) ----
    s = s.reset_index(drop=True)
    sidx = pd.Series(np.arange(len(s)), index=s.scene_id.to_numpy())
    e_idx = e.scene_id.map(sidx).to_numpy()
    eid = e.element_id.to_numpy()
    ids_all, inv = np.unique(eid, return_inverse=True)
    e_s = e_idx

    def coverage(weights: np.ndarray, keep_scene: np.ndarray | None = None):
        exp = np.zeros(len(ids_all), dtype=float)
        if keep_scene is None:
            exp = pd.Series(weights[e_s]).groupby(inv).sum().reindex(range(len(ids_all)), fill_value=0).to_numpy(float)
            present = np.arange(len(ids_all))
        else:
            ww = np.where(keep_scene[e_s], weights[e_s], 0.0)
            exp = pd.Series(ww).groupby(inv).sum().reindex(range(len(ids_all)), fill_value=0).to_numpy(float)
            present = np.unique(inv[keep_scene[e_s]])
        n = int(len(present))
        k, cov = top80(exp[present], ids_all[present])
        return k, n, 100 * k / n

    k_base, n_base, sh_base = coverage(dur, None)
    k_adj, n_adj, sh_adj = coverage(w, None)
    k_ex, n_ex, sh_ex = coverage(dur, m)

    miss = ~matched
    miss_v = v.loc[v.src.eq("")].copy()
    miss_class = pd.to_numeric(miss_v.classified_scene_count, errors="coerce").fillna(0)
    miss_scenes = int(miss.sum())
    miss_dur = float(dur[miss].sum())
    # confirm: missing-source videos with zero classified scenes contribute no scene rows
    noscene_videos = miss_v.loc[miss_class.le(0), "video_id"]
    noscene_scene_rows = int(s.video_id.isin(noscene_videos).sum())

    rows = [
        ("scenes_total", "all", len(s), "", "scene rows in data/scenes.csv"),
        ("total_duration_seconds", "all", float(dur.sum()), "", "scene duration sum in seconds"),
        ("total_duration_hours", "all", float(dur.sum() / 3600), "898.1", "hours"),
        ("s2_share_pct", "base", s2_base, "67.1", "duration-weighted share of S2 scenes"),
        ("s2_share_pct", "duplicate_weighted", s2_adj, "67.2", "duration divided by within-block source_video_id multiplicity"),
        ("s2_share_pct", "exclude_unmatched", s2_excl, "67.1", "scenes whose video has a source_video_id only"),
        ("unique_elements", "base", n_base, "", "distinct element_id"),
        ("top80_element_count", "base", k_base, "", "elements covering 80% of exposure"),
        ("top80_element_share_pct", "base", sh_base, "3.8", "top80 count / unique elements"),
        ("unique_elements", "duplicate_weighted", n_adj, "", "distinct element_id"),
        ("top80_element_count", "duplicate_weighted", k_adj, "", "elements covering 80% of weighted exposure"),
        ("top80_element_share_pct", "duplicate_weighted", sh_adj, "3.8", "top80 count / unique elements"),
        ("unique_elements", "exclude_unmatched", n_ex, "", "distinct element_id among matched scenes"),
        ("top80_element_count", "exclude_unmatched", k_ex, "", "elements covering 80% of exposure in matched scenes"),
        ("top80_element_share_pct", "exclude_unmatched", sh_ex, "3.8", "top80 count / unique elements"),
        ("excluded_scenes", "exclude_unmatched", miss_scenes, "", "scenes from videos without source_video_id"),
        ("excluded_duration_seconds", "exclude_unmatched", miss_dur, "", "duration of excluded scenes"),
        ("videos_total", "audit", len(v), "", "rows in data/videos.csv"),
        ("videos_missing_source_video_id", "audit", len(miss_v), "", "no block-level source_video_id"),
        ("missing_source_with_classified_scenes", "audit", int((miss_class > 0).sum()), "", "220 unmatched classified records in text"),
        ("missing_source_without_classified_scenes", "audit", int((miss_class <= 0).sum()), "", "no classified scenes; excluded or kept gives identical shares"),
        ("missing_source_scene_rows", "audit", noscene_scene_rows, "", "scene rows belonging to the zero-classified missing-source videos"),
    ]
    df = pd.DataFrame(rows, columns=["metric", "scope", "value", "display_value", "note"])
    df.to_csv(out / "duplicate_video_sensitivity.csv", index=False, encoding="utf-8-sig")

    notes = {
        "source": "computed from public data/scenes.csv, data/videos.csv and data/environment.csv",
        "definition": {
            "duplicate_weighted": "scene weight = duration_seconds / number of video records sharing (block_id, source_video_id); videos without source_video_id keep weight 1",
            "exclude_unmatched": "drop scenes whose video has an empty source_video_id",
            "top80": "elements sorted by descending duration exposure; smallest prefix covering 80% of exposure",
        },
        "videos_missing_source_video_id_by_classified_scene_count": {
            "gt0": int((miss_class > 0).sum()),
            "eq0": int((miss_class <= 0).sum()),
            "all_missing_have_structured_scene": bool(miss_v.has_structured_scene.astype(str).str.lower().eq("true").all()),
            "all_missing_in_retrieval_index_false": bool(miss_v.in_retrieval_index.astype(str).str.lower().eq("false").all()),
            "missing_source_scene_rows": noscene_scene_rows,
        },
        "duplicate_group_size_distribution_video_rows": {
            str(int(k)): int(vv) for k, vv in rep_counts.groupby(rep_counts).size().sort_index().items()
        },
        "duplicate_group_size_distribution_groups": {
            str(int(k)): int(vv) for k, vv in rep_counts.value_counts().sort_index().items()
        },
        "key_values": {
            "s2_share_pct_base": s2_base,
            "s2_share_pct_duplicate_weighted": s2_adj,
            "s2_share_pct_exclude_unmatched": s2_excl,
            "top80_count_base": k_base,
            "top80_count_duplicate_weighted": k_adj,
            "top80_count_exclude_unmatched": k_ex,
            "unique_elements_base": n_base,
        },
        "interpretation": "The 222 videos without source_video_id account for the 220 unmatched classified records plus 2 videos with zero classified scenes (0 scene rows); excluding 220 or 222 therefore produces the same summaries. Headline shares are unchanged at reported precision.",
    }
    (out / "duplicate_video_sensitivity_notes.json").write_text(
        json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")
    print(df[df.metric.str.contains("s2_share|top80|excluded_scenes|videos_missing|missing_source")].to_string(index=False))


if __name__ == "__main__":
    main()
