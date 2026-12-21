"""Rebuild the linked scene JSONL and dataset summary from the public flat tables.

The flat CSVs remain the canonical tables.  This script checks identifiers,
foreign keys and the 265-row behaviour crosswalk, takes the union of the
original role-presence flags with roles that have a behaviour record, and
writes data/scenes.jsonl.gz and data/dataset_summary.json.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SCENES = ["S1", "S2", "S3", "S4"]
CATEGORIES = [
    "Architecture",
    "Landscape decoration",
    "Commercial signage",
    "Street infrastructure",
    "Consumption interfaces",
    "Natural features",
    "Display facilities",
]


def flag(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series
    return series.astype(str).str.strip().str.lower().isin(["1", "true", "yes"])


def main() -> None:
    blocks = pd.read_csv(DATA / "blocks.csv", dtype=str)
    videos = pd.read_csv(DATA / "videos.csv", dtype=str)
    scenes = pd.read_csv(
        DATA / "scenes.csv",
        dtype={"scene_id": str, "video_id": str, "block_id": str, "scene": str},
    )
    env = pd.read_csv(
        DATA / "environment.csv",
        dtype={"scene_id": str, "element_id": str, "element": str, "category": str},
    )
    beh = pd.read_csv(
        DATA / "behaviors.csv",
        dtype={
            "behavior_id": str,
            "scene_id": str,
            "role": str,
            "behavior_code": str,
            "behavior_subtype": str,
            "function": str,
        },
    )
    xwalk = pd.read_csv(DATA.parent / "dictionaries/behavior_subtype_function.csv", dtype=str)

    assert scenes.scene_id.is_unique
    assert blocks.block_id.is_unique
    assert videos.video_id.is_unique
    assert beh.behavior_id.is_unique
    assert beh.scene_id.isin(scenes.scene_id).all()
    assert env.scene_id.isin(scenes.scene_id).all()
    assert not env.duplicated(["scene_id", "element_id"]).any()
    assert scenes.video_id.isin(videos.video_id).all()
    assert scenes.block_id.isin(blocks.block_id).all()
    assert scenes.scene.isin(SCENES).all()
    assert env.category.isin(CATEGORIES).all()
    assert set(beh.role) <= {"focal", "background"}
    assert set(beh.behavior_code) <= {str(i) for i in range(1, 7)}
    assert set(beh.function) <= {"media_oriented", "everyday_practice"}

    xw = xwalk.set_index(["behavior_code", "behavior_subtype"])["function"]
    keys = list(zip(beh.behavior_code, beh.behavior_subtype))
    assert keys and all(k in xw.index for k in keys)
    assert (beh.function.to_numpy() == xw.loc[keys].to_numpy()).all()
    assert len(xwalk) == 265

    # Original presence flags are retained; behaviours are unioned in.
    for role, col in [("focal", "has_focal"), ("background", "has_background")]:
        have = set(beh.loc[beh.role.eq(role), "scene_id"])
        updated = flag(scenes[col]) | scenes.scene_id.isin(have)
        changed = int((updated.to_numpy() != flag(scenes[col]).to_numpy()).sum())
        print(f"{col}: existing={int(flag(scenes[col]).sum())}, behaviour-scenes={len(have)}, union-added={changed}")
        scenes[col] = updated.astype(int)
    assert (beh.scene_id.drop_duplicates().isin(scenes.scene_id)).all()

    # Build JSON lines in the original schema and order.
    env_groups = {k: v for k, v in env.groupby("scene_id", sort=False)}
    beh_groups = {k: v for k, v in beh.groupby("scene_id", sort=False)}
    out = DATA / "scenes.jsonl.gz"
    with gzip.open(out, "wt", encoding="utf-8", newline="\n") as f:
        for row in scenes.itertuples(index=False):
            e = env_groups.get(row.scene_id)
            environment = [] if e is None else [
                {"element_id": str(x.element_id), "element": str(x.element), "category": str(x.category)}
                for x in e.itertuples(index=False)
            ]
            b = beh_groups.get(row.scene_id)
            behavior = [] if b is None else [
                {
                    "role": str(x.role),
                    "behavior_code": int(x.behavior_code),
                    "behavior_subtype": str(x.behavior_subtype),
                    "function": str(x.function),
                }
                for x in b.itertuples(index=False)
            ]
            rec = {
                "scene_id": str(row.scene_id),
                "video_id": str(row.video_id),
                "block_id": str(row.block_id),
                "start_seconds": float(row.start_seconds),
                "duration_seconds": float(row.duration_seconds),
                "scene": str(row.scene),
                "environment": environment,
                "behavior": behavior,
                "has_focal": bool(row.has_focal),
                "has_background": bool(row.has_background),
            }
            f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")

    # Recompute the summary from the public tables.
    def is_true(s: pd.Series) -> pd.Series:
        return s.astype(str).str.strip().str.lower().isin(["true", "1", "yes"])

    summary = {
        "street_blocks": int(blocks.block_id.nunique()),
        "provinces": int(blocks.province.nunique()),
        "retrieval_records": int(is_true(videos.in_retrieval_index).sum()),
        "unique_source_video_ids": int(videos.source_video_id.dropna().nunique()),
        "structured_research_videos": int(is_true(videos.has_structured_scene).sum()),
        "classified_research_videos": int((pd.to_numeric(videos.classified_scene_count, errors="coerce").fillna(0) > 0).sum()),
        "scenes": int(len(scenes)),
        "scene_duration_seconds": float(scenes.duration_seconds.sum()),
        "scene_element_rows": int(len(env)),
        "environment_elements": int(env.element_id.nunique()),
        "behavior_records": int(len(beh)),
        "archived_research_translations": int(is_true(videos.has_archived_translation).sum()),
        "video_inventory_records": int(len(videos)),
    }
    (DATA / "dataset_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
