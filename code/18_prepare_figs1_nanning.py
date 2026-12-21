"""Prepare and validate the public source table behind Fig. S1 (Nanning example).

The public CSV lists, for the seven example scenes, the public Douyin video URL,
scene timing, scene form, sampled frame times, coded environmental elements and
coded roles/actions. It deliberately omits the internal publication-permission
column and contains no video frames, screenshots, raw text or personal data.

Usage:
  # validate the public table already stored in figure_data/FigS1
  python code/18_prepare_figs1_nanning.py

  # rebuild the public projection from a restricted working copy of the source table
  python code/18_prepare_figs1_nanning.py --source /path/to/FigS1_Nanning_sources.csv
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("LANDSCAPE_OUTPUT_DIR", str(ROOT))).resolve()
PUBLIC_COLUMNS = [
    "Panel", "Douyin video", "Scene ID", "Form", "Start (s)", "End (s)",
    "Duration (s)", "Frame times (s)", "Coded elements", "Roles and actions",
]
PRIVATE_COLUMNS = ["Publication permission"]


def read(name: str, **kw) -> pd.DataFrame:
    for base in ([OUT, ROOT] if OUT != ROOT else [ROOT]):
        p = base / name
        if p.exists():
            return pd.read_csv(p, encoding="utf-8-sig", **kw)
    raise FileNotFoundError(name)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=None, help="restricted working copy of FigS1_Nanning_sources.csv")
    ap.add_argument("--output-dir", default="figure_data/FigS1")
    args = ap.parse_args()
    out = (OUT / args.output_dir) if not Path(args.output_dir).is_absolute() else Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    public_path = out / "FigS1_Nanning_sources_public.csv"

    if args.source:
        src = pd.read_csv(args.source, dtype=str, keep_default_na=False)
        missing = [c for c in PUBLIC_COLUMNS if c not in src.columns]
        assert not missing, missing
        pub = src[PUBLIC_COLUMNS].copy()
        pub.to_csv(public_path, index=False, encoding="utf-8-sig")
    else:
        candidates = [public_path, ROOT / "figure_data/FigS1/FigS1_Nanning_sources_public.csv"]
        src_path = next((x for x in candidates if x.exists()), None)
        assert src_path is not None, "run with --source to create the public projection first"
        pub = pd.read_csv(src_path, dtype=str, keep_default_na=False)

    assert not any(c in pub.columns for c in PRIVATE_COLUMNS)
    assert list(pub.columns) == PUBLIC_COLUMNS
    assert len(pub) == 7 and pub["Scene ID"].is_unique

    scenes = read("data/scenes.csv", dtype=str)
    env = read("data/environment.csv", dtype={"scene_id": str, "element": str})
    beh = read("data/behaviors.csv", dtype=str, keep_default_na=False)

    sc = scenes.set_index("scene_id")
    checks = []
    for _, r in pub.iterrows():
        sid = r["Scene ID"]
        assert sid in sc.index, sid
        srow = sc.loc[sid]
        assert r["Form"] == srow["scene"]
        assert abs(float(r["Start (s)"]) - float(srow["start_seconds"])) < 1e-9
        assert abs(float(r["Duration (s)"]) - float(srow["duration_seconds"])) < 1e-9
        assert abs(float(r["End (s)"]) - (float(srow["start_seconds"]) + float(srow["duration_seconds"]))) < 1e-9
        assert sid.startswith(str(srow["video_id"]) + "-")
        assert str(r["Douyin video"]).startswith("https://www.douyin.com/video/")
        elems = {x.strip() for x in r["Coded elements"].split("/") if x.strip()}
        env_elems = set(env.loc[env.scene_id.eq(sid), "element"].dropna().str.strip())
        assert elems <= env_elems, (sid, sorted(elems - env_elems))
        assert elems == env_elems, (sid, sorted(elems ^ env_elems))
        pairs = set()
        for item in [x.strip() for x in r["Roles and actions"].split(" / ") if x.strip()]:
            role, subtype = item.split(" ", 1)
            pairs.add((role.strip().lower(), subtype.strip()))
        b = beh.loc[beh.scene_id.eq(sid)]
        bp = set(zip(b.role.str.lower(), b.behavior_subtype.str.strip()))
        assert pairs == bp, (sid, pairs ^ bp)
        checks.append(sid)

    lantern = pub.loc[pub["Coded elements"].str.contains("灯笼长廊"), ["Scene ID", "Duration (s)"]]
    lantern_seconds = float(lantern["Duration (s)"].astype(float).sum())
    validation = {
        "public_table": "FigS1_Nanning_sources_public.csv",
        "n_scenes": int(len(pub)),
        "panels": pub["Panel"].value_counts().sort_index().to_dict(),
        "forms": pub["Form"].value_counts().sort_index().to_dict(),
        "scene_ids": checks,
        "checks": {
            "scene_ids_unique": True,
            "matches_data_scenes_form_start_end_duration": True,
            "scene_id_prefix_matches_scene_video_id": True,
            "single_public_douyin_url": bool(pub["Douyin video"].nunique() == 1),
            "coded_elements_equal_data_environment": True,
            "roles_and_actions_equal_data_behaviors": True,
            "publication_permission_column_removed": True,
        },
        "lantern_corridor_scene_count": int(len(lantern)),
        "lantern_corridor_total_duration_seconds": lantern_seconds,
        "notes": "Seven public example scenes from Douyin video 7480494917479828793 (scene 01340079). Raw video frames and screenshots are not redistributed; coded elements and roles/actions are also available in data/environment.csv and data/behaviors.csv. The internal publication-permission field is not part of the public table.",
    }
    (out / "FigS1_validation.json").write_text(
        json.dumps(validation, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: validation[k] for k in ["n_scenes", "panels", "forms", "lantern_corridor_total_duration_seconds"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
