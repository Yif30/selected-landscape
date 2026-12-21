"""Predict multi-label behaviors from action texts with a local trained artifact.

Output columns: input_id (optional), status, n_actions, actions, max_probability.
actions encodes each emitted label as 'code|subtype|function|probability'
separated by semicolons. No label reaching the threshold gives
status='信息不足待核验' and an empty actions field.

Example:
  python code/predict_behavior_classifier.py \
      --model /path/to/local_artifacts/behavior_classifier.joblib \
      --input /path/to/local_texts.csv --text-column text \
      --output /path/to/local_outputs/predictions.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from behavior_classifier import (  # noqa: E402
    actions_to_string,
    load_artifact,
    predict_records,
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="local joblib artifact created by train_behavior_classifier.py")
    ap.add_argument("--input", required=True, help="CSV with a text column")
    ap.add_argument("--output", required=True, help="CSV path for predictions")
    ap.add_argument("--text-column", default="text")
    ap.add_argument("--id-column", default=None, help="optional input identifier column copied to output_id")
    ap.add_argument("--threshold", type=float, default=None, help="override artifact threshold (default: artifact threshold)")
    args = ap.parse_args()

    artifact = load_artifact(args.model)
    df = pd.read_csv(args.input, dtype=str, keep_default_na=False)
    if args.text_column not in df.columns:
        raise SystemExit(f"Missing input column: {args.text_column}")
    recs = predict_records(artifact, df[args.text_column].tolist(), threshold=args.threshold)
    rows = []
    for i, r in enumerate(recs):
        row = {}
        if args.id_column:
            if args.id_column not in df.columns:
                raise SystemExit(f"Missing ID column: {args.id_column}")
            row["input_id"] = df.iloc[i][args.id_column]
        row.update({
            "status": r["status"],
            "n_actions": r["n_actions"],
            "actions": actions_to_string(r["actions"]),
            "max_probability": r["max_probability"],
        })
        rows.append(row)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out, index=False, encoding="utf-8-sig")
    print(f"predicted {len(rows)} rows; has_behavior={sum(r['status'] == '有行为' for r in recs)}; insufficient={sum(r['status'] == '信息不足待核验' for r in recs)}")


if __name__ == "__main__":
    main()
