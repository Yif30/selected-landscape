"""Train the local text-only behavior classifier from a user-supplied CSV.

The official training pool contains private/de-identified action text and is
not redistributed. This script is provided so researchers with an authorised
local text export can refit the same model specification. It never downloads
data, calls an API, or writes into the repository by default.

Input CSV requirements:
  * a text column (default: text)
  * a labels column (default: labels) with semicolon-separated
    '<behavior_code>|<behavior_subtype>' pairs, e.g. "1|打卡/摄影;6|漫游"

Example:
  python code/train_behavior_classifier.py \
      --input /path/to/local_training.csv \
      --output-model /path/to/local_artifacts/behavior_classifier.joblib \
      --summary-out /path/to/local_artifacts/training_summary.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from behavior_classifier import (  # noqa: E402
    DEFAULT_CROSSWALK,
    DEFAULT_THRESHOLD,
    SEED,
    fit_classifier,
    parse_label_set,
    save_artifact,
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="CSV with text and semicolon-separated label pairs")
    ap.add_argument("--output-model", required=True, help="local path for the joblib artifact (outside repository)")
    ap.add_argument("--text-column", default="text")
    ap.add_argument("--label-column", default="labels")
    ap.add_argument("--crosswalk", default=str(DEFAULT_CROSSWALK))
    ap.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--summary-out", default=None)
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    out = Path(args.output_model).resolve()
    if out == ROOT or ROOT in out.parents:
        raise SystemExit("Refusing to write a model artifact inside the repository; choose a local path outside the repository.")
    if out.exists() and not args.overwrite:
        raise SystemExit(f"Output exists (use --overwrite to replace): {out}")
    out.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(args.input, dtype=str, keep_default_na=False)
    for col in (args.text_column, args.label_column):
        if col not in df.columns:
            raise SystemExit(f"Missing input column: {col}")
    texts = df[args.text_column].tolist()
    label_sets = [parse_label_set(x) for x in df[args.label_column]]
    artifact = fit_classifier(texts, label_sets, crosswalk_path=args.crosswalk, seed=args.seed, threshold=args.threshold)
    save_artifact(artifact, out)
    summary = {
        "n_training_rows": int(len(df)),
        "labels_total": int(len(artifact["all_pairs"])),
        "labels_fitted": int(artifact["fitted_label_count"]),
        "labels_not_fitted_lt2_positive": int(len(artifact["all_pairs"]) - artifact["fitted_label_count"]),
        "vectorizer_features": int(len(artifact["vectorizer"].vocabulary_)),
        "threshold": float(args.threshold),
        "seed": int(args.seed),
        "text_preprocessing": artifact["text_preprocessing"],
        "note": "Local refit only; the published repository does not include model weights or raw training text.",
    }
    if args.summary_out:
        sp = Path(args.summary_out)
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
