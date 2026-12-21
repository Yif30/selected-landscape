"""Shared input/output helpers for the geography and Fig. 4 analysis scripts."""
from __future__ import annotations

import gzip
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("LANDSCAPE_OUTPUT_DIR", str(ROOT))).resolve()
GEO_DATA = ROOT / "data/geography"
LAYERS = ["邻近环境", "城市背景", "省级背景"]
SEED = 20261120


def geo_source_path(name: str) -> Path:
    name = str(name)
    # Generated Y tables in an independent output directory take precedence.
    generated = OUT / "data/geography" / name
    if OUT != ROOT and generated.exists():
        return generated
    return GEO_DATA / name


def read(name: str, **kw) -> pd.DataFrame:
    kw.setdefault("encoding", "utf-8-sig")
    return pd.read_csv(
        geo_source_path(name),
        dtype={"block_id": str, "video_id": str, "source_video_id": str, "scene_id": str},
        **kw,
    )


def read_json(name: str):
    return json.loads(geo_source_path(name).read_text(encoding="utf-8"))


def read_result(name: str, **kw) -> pd.DataFrame:
    """Read an intermediate geography result from this run, else the released results."""
    kw.setdefault("encoding", "utf-8-sig")
    for base in ([OUT, ROOT] if OUT != ROOT else [ROOT]):
        p = base / "results/geography" / name
        if p.exists():
            return pd.read_csv(p, dtype={"block_id": str, "video_id": str, "source_video_id": str, "scene_id": str}, **kw)
    raise FileNotFoundError(name)


def result_dir(*parts: str) -> Path:
    p = OUT / "results/geography"
    for part in parts:
        p = p / part
    p.mkdir(parents=True, exist_ok=True)
    return p


def save(d: pd.DataFrame, name: str, subdir: str | None = None) -> Path:
    p = result_dir(subdir) if subdir else result_dir()
    target = p / name
    target.parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(target, index=False, encoding="utf-8-sig", compression="infer" if str(target).endswith(".gz") else None)
    return target


def save_json(payload, name: str, subdir: str | None = None) -> Path:
    p = result_dir(subdir) if subdir else result_dir()
    target = p / name
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)
    if str(target).endswith(".gz"):
        with gzip.open(target, "wt", encoding="utf-8") as f:
            f.write(text + "\n")
    else:
        target.write_text(text + "\n", encoding="utf-8")
    return target


def controls(rr):
    return json.loads(rr.controls)


def control_matrix(q, rr):
    return np.column_stack([np.ones(len(q))] + [np.log1p(q[k].to_numpy()) for k in controls(rr)])


def fit(q, terms, rr, weights=None, fe=False):
    from scipy.stats import t
    c = control_matrix(q, rr)
    means = q[terms].mean().to_numpy()
    sds = q[terms].std(ddof=0).to_numpy()
    z = (q[terms].to_numpy() - means) / sds
    x = np.column_stack([c, z])
    names = ["const"] + ["log_" + k for k in controls(rr)] + terms
    if fe:
        dummy = pd.get_dummies(q.province, drop_first=True, dtype=float)
        x = np.column_stack([x, dummy])
        names += ["FE_" + str(k) for k in dummy.columns]
    n, p = x.shape
    g = q.province.nunique()
    if n < 100 or g < 20:
        raise ValueError("requires100blocks20provinces")
    if not np.isfinite(x).all() or np.linalg.matrix_rank(x) < p:
        raise ValueError("nonfinite_or_rank_deficient")
    y = q[rr.outcome].to_numpy()
    sw = np.ones(n) if weights is None else np.sqrt(np.asarray(weights))
    xx = x * sw[:, None]
    yy = y * sw
    inv = np.linalg.inv(xx.T @ xx)
    beta = np.linalg.lstsq(xx, yy, rcond=None)[0]
    error = yy - xx @ beta
    scores = np.array([xx[q.province.eq(k)].T @ error[q.province.eq(k)] for k in sorted(q.province.unique())])
    cov = g / (g - 1) * (n - 1) / (n - p) * inv @ scores.T @ scores @ inv
    se = np.sqrt(np.maximum(np.diag(cov), 0))
    pred = x @ beta
    cut = t.ppf(0.975, g - 1)
    r2 = 1 - np.sum((sw * (y - pred)) ** 2) / np.sum(sw ** 2 * (y - np.average(y, weights=sw ** 2)) ** 2)
    return dict(x=x, names=names, beta=beta, cov=cov, se=se, pred=pred, n=n, g=g, k=p, cut=cut,
                R2=r2, adjusted_R2=1 - (1 - r2) * (n - 1) / (n - p), means=means, SDs=sds)
