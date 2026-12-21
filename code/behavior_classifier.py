"""Portable text-only multi-label behavior classifier utilities.

Model specification (see config/behavior_classifier.json):
  * NFKC normalization, collapse whitespace, strip.
  * Chinese character 1-4 gram TF-IDF, min_df=2, max_features=60000,
    sublinear_tf=True, lowercase=False, dtype=float32.
  * One-vs-rest LogisticRegression(solver="liblinear", C=2.0, max_iter=100,
    tol=1e-3, random_state=20261218), fitted only for label pairs with at
    least two positive training examples.
  * Multi-label prediction: every label with probability >= threshold
    (0.30 in the published configuration) is emitted; if none reaches the
    threshold the task is marked "信息不足待核验" with no forced action.
  * The function attribute is derived from the frozen
    (behavior_code, behavior_subtype) crosswalk in
    dictionaries/behavior_subtype_function.csv.

No network calls, no raw text is read from or written to the repository by
this module. The published final behavior table is already available in
data/behaviors.csv; the default reproduction path does not require a trained
model artifact, raw text, or any external model API.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

SEED = 20261218
MAX_FEATURES = 60000
THRESHOLDS = [0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60]
DEFAULT_THRESHOLD = 0.30
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CROSSWALK = ROOT / "dictionaries" / "behavior_subtype_function.csv"
STATUS_HAS_BEHAVIOR = "有行为"
STATUS_NO_BEHAVIOR = "明确无可编码行为"
STATUS_INSUFFICIENT = "信息不足待核验"


def normalize_text(text: object) -> str:
    """Training-time text normalization: NFKC + collapse whitespace + strip."""
    s = unicodedata.normalize("NFKC", str(text or ""))
    return re.sub(r"\s+", " ", s).strip()


def parse_label_set(value: object) -> set[str]:
    """Parse semicolon-separated '<code>|<subtype>' labels into a set."""
    return {x.strip() for x in str(value).split(";") if x.strip()}


def load_crosswalk(path: str | Path | None = None) -> pd.DataFrame:
    p = Path(path) if path else DEFAULT_CROSSWALK
    cross = pd.read_csv(p, dtype=str, keep_default_na=False)
    for col in ("behavior_code", "behavior_subtype", "function"):
        cross[col] = cross[col].str.strip()
    cross["pair"] = cross["behavior_code"] + "|" + cross["behavior_subtype"]
    if not cross["pair"].is_unique:
        raise ValueError("crosswalk pairs must be unique")
    return cross


def build_vectorizer() -> TfidfVectorizer:
    return TfidfVectorizer(
        analyzer="char",
        ngram_range=(1, 4),
        min_df=2,
        max_features=MAX_FEATURES,
        sublinear_tf=True,
        dtype=np.float32,
        lowercase=False,
    )


def fit_one(X, y: np.ndarray, seed: int = SEED):
    """Fit one binary label model; skip labels with fewer than 2 positives."""
    if int(np.asarray(y).sum()) < 2:
        return None
    Xc = X.copy()  # liblinear may modify its input in place
    model = LogisticRegression(
        solver="liblinear", C=2.0, max_iter=100, tol=1e-3, random_state=seed
    )
    model.fit(Xc, y)
    return model


def fit_classifier(
    texts,
    label_sets,
    all_pairs: list[str] | None = None,
    seed: int = SEED,
    crosswalk_path: str | Path | None = None,
    threshold: float = DEFAULT_THRESHOLD,
) -> dict:
    """Fit the text-only one-vs-rest classifier and return an artifact dict."""
    if all_pairs is None:
        cross = load_crosswalk(crosswalk_path)
        all_pairs = sorted(cross["pair"].tolist())
    cross = load_crosswalk(crosswalk_path)
    pair_to_code = dict(zip(cross["pair"], cross["behavior_code"]))
    pair_to_fn = dict(zip(cross["pair"], cross["function"]))
    unknown = set(all_pairs) - set(pair_to_code)
    if unknown:
        raise ValueError(f"labels not in crosswalk: {sorted(unknown)[:5]}")
    labels = [set(x) for x in label_sets]
    for labs in labels:
        bad = labs - set(all_pairs)
        if bad:
            raise ValueError(f"label not in universe: {sorted(bad)[:5]}")
    norm = [normalize_text(t) for t in texts]
    vectorizer = build_vectorizer()
    X = vectorizer.fit_transform(norm)
    index = {p: j for j, p in enumerate(all_pairs)}
    y = np.zeros((len(labels), len(all_pairs)), dtype=np.int8)
    for i, labs in enumerate(labels):
        for p in labs:
            y[i, index[p]] = 1
    models = [fit_one(X, y[:, j], seed=seed) for j in range(len(all_pairs))]
    return {
        "model_name": "local_char_tfidf_ovr_logistic_v0",
        "vectorizer": vectorizer,
        "models": models,
        "all_pairs": list(all_pairs),
        "threshold": float(threshold),
        "pair_to_code": pair_to_code,
        "pair_to_fn": pair_to_fn,
        "seed": int(seed),
        "feature_text_only": True,
        "text_preprocessing": "NFKC + collapse whitespace + strip",
        "fitted_label_count": int(sum(m is not None for m in models)),
    }


def predict_probs(models, X, chunk: int = 8000) -> np.ndarray:
    n = X.shape[0]
    out = np.zeros((n, len(models)), dtype=np.float32)
    for j, model in enumerate(models):
        if model is None:
            continue
        for s in range(0, n, chunk):
            e = min(n, s + chunk)
            out[s:e, j] = model.predict_proba(X[s:e])[:, 1]
    return out


def predict_records(artifact: dict, texts, threshold: float | None = None) -> list[dict]:
    """Predict multi-label behavior actions for texts using a fitted artifact."""
    th = float(artifact.get("threshold", DEFAULT_THRESHOLD) if threshold is None else threshold)
    norm = [normalize_text(t) for t in texts] if len(texts) else []
    vec = artifact["vectorizer"]
    models = artifact["models"]
    all_pairs = artifact["all_pairs"]
    pair_to_code = artifact["pair_to_code"]
    pair_to_fn = artifact["pair_to_fn"]
    X = vec.transform(norm) if norm else None
    P = predict_probs(models, X) if norm else np.zeros((0, len(models)), dtype=np.float32)
    records = []
    for i in range(len(norm)):
        acts = []
        for j in np.where(P[i] >= th)[0]:
            p = all_pairs[int(j)]
            code_s, subtype = p.split("|", 1)
            acts.append({
                "behavior_code": int(pair_to_code[p]),
                "behavior_subtype": subtype,
                "function": pair_to_fn[p],
                "probability": round(float(P[i, int(j)]), 6),
            })
        acts.sort(key=lambda a: (-a["probability"], a["behavior_code"], a["behavior_subtype"]))
        max_p = round(float(P[i].max()), 6) if P.shape[1] else 0.0
        records.append({
            "status": STATUS_HAS_BEHAVIOR if acts else STATUS_INSUFFICIENT,
            "n_actions": len(acts),
            "actions": acts,
            "max_probability": max_p,
        })
    return records


def actions_to_string(actions: list[dict]) -> str:
    """Compact CSV-safe encoding: 'code|subtype|function|probability;...'."""
    return ";".join(
        f"{a['behavior_code']}|{a['behavior_subtype']}|{a['function']}|{float(a['probability']):.4f}"
        for a in actions
    )


def metrics_sets(true_sets, pred_sets, universe, include_per_label: bool = False) -> dict:
    """Micro/macro precision, recall, F1 over a label universe (same definition as SI)."""
    import collections

    tp = collections.Counter()
    fp = collections.Counter()
    fn = collections.Counter()
    support = collections.Counter()
    exact = 0
    multi_n = 0
    multi_all = 0
    multi_any = 0
    pred_extra = 0
    for t, p in zip(true_sets, pred_sets):
        t, p = set(t), set(p)
        exact += int(t == p)
        for x in t:
            support[x] += 1
            if x in p:
                tp[x] += 1
            else:
                fn[x] += 1
        for x in p:
            if x not in t:
                fp[x] += 1
        if len(t) > 1:
            multi_n += 1
            if t <= p:
                multi_all += 1
            if t & p:
                multi_any += 1
        pred_extra += len(p - t)
    n = max(1, len(true_sets))

    def prf(tpv, fpv, fnv):
        pr = tpv / (tpv + fpv) if (tpv + fpv) else 0.0
        rc = tpv / (tpv + fnv) if (tpv + fnv) else 0.0
        f1 = 2 * pr * rc / (pr + rc) if (pr + rc) else 0.0
        return pr, rc, f1

    P, R, F = prf(sum(tp.values()), sum(fp.values()), sum(fn.values()))
    per = {}
    for u in universe:
        if support[u] > 0 or tp[u] + fp[u] > 0:
            per[u] = prf(tp[u], fp[u], fn[u])
    out = {
        "n": int(len(true_sets)),
        "exact_match": exact / n,
        "micro_precision": P,
        "micro_recall": R,
        "micro_f1": F,
        "macro_precision": float(np.mean([v[0] for v in per.values()])) if per else 0.0,
        "macro_recall": float(np.mean([v[1] for v in per.values()])) if per else 0.0,
        "macro_f1": float(np.mean([v[2] for v in per.values()])) if per else 0.0,
        "labels_with_support_or_pred": len(per),
        "multi_action_true_n": multi_n,
        "multi_action_all_true_recalled_rate": (multi_all / multi_n if multi_n else None),
        "multi_action_any_true_recalled_rate": (multi_any / multi_n if multi_n else None),
        "predicted_extra_actions_total": int(pred_extra),
    }
    if include_per_label:
        out["per_label_prf"] = {
            k: {"precision": v[0], "recall": v[1], "f1": v[2], "support": int(support.get(k, 0))}
            for k, v in per.items()
        }
    return out


def derive_sets(pred_sets, mapper: dict) -> list[set]:
    return [set(mapper[x] for x in p) for p in pred_sets]


def save_artifact(artifact: dict, path: str | Path) -> None:
    from joblib import dump

    dump(artifact, path, compress=3)


def load_artifact(path: str | Path) -> dict:
    from joblib import load

    return load(path)
