"""Aggregate the restricted manual-review ratings into SI Table S1.

The raw review exports contain reviewer identifiers, video titles and local
paths and are NOT redistributed.  This script only writes anonymous aggregate
statistics.  Provide the restricted local inputs explicitly:

  python code/15_manual_review_summary.py \
      --scene-review /path/to/400_场景级审查评分.csv \
      --video-review /path/to/400_视频级审查评分.csv

Effective reviewers are defined by ``is_effective_reviewer`` in the video-level
review export (two per video; 800 video ratings, 9,190 scene ratings).
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from geo_common import OUT


FIELDS = {
    "Scene boundary": "boundary_correct",
    "Scene type": "type_correct",
    "Scene description": "scene_description_correct",
    "Focal action": "main_behavior_correct",
    "Background action": "bg_behavior_correct",
    "Environmental category": "element_category_correct",
    "Visible text": "text_correct",
}


def cohen_kappa(a, b) -> tuple[float, float, int]:
    a = np.asarray(pd.to_numeric(a, errors="coerce"), dtype=float)
    b = np.asarray(pd.to_numeric(b, errors="coerce"), dtype=float)
    mask = np.isfinite(a) & np.isfinite(b)
    a = a[mask].astype(int)
    b = b[mask].astype(int)
    po = float(np.mean(a == b))
    pe = float(a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean()))
    kappa = (po - pe) / (1 - pe) if (1 - pe) > 0 else float("nan")
    return po * 100.0, kappa, int(mask.sum())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scene-review", type=Path, required=True)
    parser.add_argument("--video-review", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=OUT / "results/SI")
    args = parser.parse_args()
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    scene = pd.read_csv(args.scene_review)
    video = pd.read_csv(args.video_review)
    video["video_id"] = video["video_id"].astype(str)
    scene["video_id"] = scene["video_id"].astype(str)
    video["_effective"] = video["is_effective_reviewer"].astype(str).str.lower().eq("true")
    if len(video) != 853 or int(video["_effective"].sum()) != 800:
        raise AssertionError("unexpected video-level review export shape")
    if (video[video["_effective"]].groupby("video_id").size() != 2).any():
        raise AssertionError("expected exactly two effective video-level reviewers per video")

    effective_pairs = {
        str(video_id): set(json.loads(pair))
        for video_id, pair in video.drop_duplicates("video_id").set_index("video_id")[
            "effective_reviewer_pair"
        ].items()
    }
    mask = scene.apply(
        lambda row: str(row["annotator_id"]) in effective_pairs.get(str(row["video_id"]), set()),
        axis=1,
    )
    eff = scene[mask].copy()
    if len(eff) != 9190:
        raise AssertionError(f"expected 9,190 effective scene ratings, got {len(eff)}")

    # Pair the two effective reviewers' scene rows by within-video order.
    left_parts, right_parts = [], []
    for video_id, group in eff.groupby("video_id", sort=False):
        annotators = sorted(group["annotator_id"].unique())
        if len(annotators) != 2:
            raise AssertionError(f"effective annotator count != 2 for a video")
        ga = group[group["annotator_id"].eq(annotators[0])].sort_index()
        gb = group[group["annotator_id"].eq(annotators[1])].sort_index()
        if len(ga) != len(gb):
            raise AssertionError("effective reviewer row counts differ within a video")
        if not (ga["scene_id"].astype(str).to_numpy() == gb["scene_id"].astype(str).to_numpy()).all():
            raise AssertionError("scene order differs across effective reviewers")
        left_parts.append(ga)
        right_parts.append(gb)
    left = pd.concat(left_parts)
    right = pd.concat(right_parts)
    if not (len(left) == len(right) == 4595):
        raise AssertionError("expected 4,595 paired scene positions")

    rows = []
    display = {}
    for field, col in FIELDS.items():
        vals = pd.to_numeric(pd.concat([left[col], right[col]]), errors="coerce")
        if vals.notna().sum() != 9190:
            raise AssertionError(f"missing binary ratings for {field}")
        correct = float(vals.mean() * 100.0)
        agreement, kappa, n_pos = cohen_kappa(left[col], right[col])
        rows.append(
            {
                "field": field,
                "judged_correct_pct": correct,
                "agreement_pct": agreement,
                "cohen_kappa": kappa,
                "n_ratings": int(vals.notna().sum()),
                "n_positions": int(n_pos),
            }
        )
        display[field] = {
            "judged_correct": f"{correct:.2f}%",
            "agreement": f"{agreement:.2f}%",
            "cohen_kappa": f"{kappa:.3f}",
        }
    summary = pd.DataFrame(rows)
    summary.to_csv(out / "TableS1_manual_review_summary.csv", index=False, encoding="utf-8-sig")

    env_metrics = {}
    for col, name in [
        ("element_precision", "element_precision"),
        ("element_recall", "element_recall"),
        ("element_f1", "element_f1"),
    ]:
        vals = pd.to_numeric(pd.concat([left[col], right[col]]), errors="coerce")
        env_metrics[name] = {
            "mean_pct": float(vals.mean() * 100.0),
            "n": int(vals.notna().sum()),
        }
    boundary_correct = pd.to_numeric(pd.concat([left["boundary_correct"], right["boundary_correct"]]), errors="coerce")
    boundary_shift = pd.to_numeric(pd.concat([left["boundary_shift_sec"], right["boundary_shift_sec"]]), errors="coerce")
    flagged = boundary_correct.eq(0)
    boundary_metrics = {
        "n_flagged_boundary_incorrect": int(flagged.sum()),
        "mean_absolute_shift_seconds": float(boundary_shift[flagged].abs().mean()),
        "n_shift_nonmissing": int(boundary_shift[flagged].notna().sum()),
    }

    notes = {
        "created": datetime.now(timezone.utc).isoformat(),
        "source": "restricted manual-review exports; individual rows are not redistributed",
        "coverage": {
            "videos": int(eff["video_id"].nunique()),
            "street_blocks": int(eff["street_code"].nunique()),
            "scene_positions": int(len(left)),
            "effective_scene_ratings": int(len(eff)),
            "effective_video_ratings": int(video["_effective"].sum()),
            "all_exported_scene_rows": int(len(scene)),
            "all_exported_video_rows": int(len(video)),
            "third_review_videos": int(
                video.loc[video["reviewer_stage"].eq("third_reviewer"), "video_id"].nunique()
            ),
            "third_review_scene_ratings": int(eff["reviewer_stage"].eq("third_reviewer").sum()),
        },
        "display_values": display,
        "environment_metrics": {
            k: {"mean_pct": v["mean_pct"], "display": f"{v['mean_pct']:.2f}%", "n": v["n"]}
            for k, v in env_metrics.items()
        },
        "boundary_shift": {
            **boundary_metrics,
            "display_mean_abs_seconds": f"{boundary_metrics['mean_absolute_shift_seconds']:.2f}",
        },
        "scope_note": (
            "Ratings assess the initial scene descriptions and boundaries. The accuracy of "
            "the final categories was not independently assessed. Raw reviewer-level records "
            "contain working identifiers, titles and local paths and are not distributed; "
            "this file is an anonymous aggregate only. The underlying individual review "
            "exports are not part of the public package, so public verification is limited "
            "to this aggregate level; no individual records were reconstructed."
        ),
    }
    (out / "TableS1_manual_review_notes.json").write_text(
        json.dumps(notes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("MANUAL REVIEW SUMMARY COMPLETE", {"positions": int(len(left)), "ratings": int(len(eff))})


if __name__ == "__main__":
    main()
