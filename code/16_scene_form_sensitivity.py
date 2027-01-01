"""Scene-form classifier sensitivity analyses reported in SI Table S2.

Experiments
  A_original          block-held-out split, features ranked on the full corpus
  B_train_only        block-held-out split, features ranked within training blocks only
  C_province          leave-one-province-out, features ranked within training blocks
  D_province_purged   as C, additionally purging every source video seen in the held-out province

Defaults reproduce the full run (100 block repeats, 10 province repeats).
Use --block-repeats 1 --province-repeats 1 for a lightweight check.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy.sparse import coo_matrix
import sklearn
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("LANDSCAPE_OUTPUT_DIR", str(ROOT))).resolve()
Q = [0.5, 0.8, 0.95, 1.0]
SEED = 20260916
FORMS = ["S1", "S2", "S3", "S4"]


def read(name: str, **kw) -> pd.DataFrame:
    for base in ([OUT, ROOT] if OUT != ROOT else [ROOT]):
        p = base / name
        if p.exists():
            return pd.read_csv(p, encoding="utf-8-sig", **kw)
    raise FileNotFoundError(name)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--block-repeats", type=int, default=100)
    ap.add_argument("--province-repeats", type=int, default=10)
    ap.add_argument("--output", default="results/S2_scene_form_validation")
    args = ap.parse_args()
    out = (OUT / args.output).resolve() if not Path(args.output).is_absolute() else Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    idtypes = {k: str for k in ["scene_id", "video_id", "block_id", "element_id", "source_group"]}
    s = read("data/scenes.csv.gz", dtype=idtypes)
    e = read("data/environment.csv.gz", dtype=idtypes)
    blocks = read("data/blocks.csv", dtype=idtypes)
    videos = read("data/videos.csv.gz", dtype=idtypes)
    assert s.scene_id.is_unique and blocks.block_id.is_unique and videos.video_id.is_unique
    assert e.scene_id.isin(s.scene_id).all()
    assert not e.duplicated(["scene_id", "element_id"]).any()

    ids = np.sort(e.element_id.unique())
    si = pd.Series(np.arange(len(s)), index=s.scene_id)
    ei = pd.Series(np.arange(len(ids)), index=ids)
    rr = e.scene_id.map(si).to_numpy()
    cc = e.element_id.map(ei).to_numpy()
    X = coo_matrix((np.ones(len(e), dtype=np.float32), (rr, cc)), shape=(len(s), len(ids))).tocsr()
    duration = s.duration_seconds.to_numpy(float)
    bc = s.block_id.to_numpy()
    pc = s.block_id.map(blocks.set_index("block_id").province).to_numpy()
    source_series = s.video_id.map(videos.set_index("video_id").source_group)
    known_source = source_series.notna().to_numpy()
    src = source_series.fillna("unresolved:" + s.video_id).to_numpy()
    assert pd.notna(pc).all()
    y = pd.Categorical(s.scene, categories=FORMS).codes
    present = X.getnnz(axis=1) > 0

    pools, design = {}, []
    for b, idx in s.groupby("block_id", sort=True).indices.items():
        idx = np.asarray(idx)
        idx = idx[present[idx]]
        ns = []
        for k in range(4):
            pools[b, k] = idx[y[idx] == k]
            ns.append(len(pools[b, k]))
        design.append(dict(block_id=b, province=pc[idx[0]], quota=min(50, min(ns)), **dict(zip(FORMS, ns))))
    design = pd.DataFrame(design)
    eligible = design.loc[design.quota.gt(0), "block_id"].tolist()
    quotas = design.set_index("block_id").quota.to_dict()
    bprov = blocks.set_index("block_id").province.to_dict()
    provinces = sorted({bprov[b] for b in eligible})
    design.to_csv(out / "block_design.csv", index=False)

    global_exposure = (
        pd.Series(duration[rr]).groupby(cc).sum().reindex(range(len(ids)), fill_value=0).to_numpy()
    )

    def ranking(exposure, available=None):
        if available is None:
            available = np.arange(len(ids))
        order = available[np.lexsort((ids[available], -exposure[available]))]
        cumulative = np.cumsum(exposure[order]) / exposure[order].sum()
        return order, {
            q: len(order) if q == 1 else min(len(order), int(np.searchsorted(cumulative, q)) + 1)
            for q in Q
        }

    global_order, global_counts = ranking(global_exposure)
    assert global_counts == {0.5: 199, 0.8: 1623, 0.95: 8923, 1.0: 42874}, global_counts

    # When the published 100-repeat block design is present, check the split recreation.
    archived_splits = None
    try:
        archived_splits = read("results/classifier_block_splits.csv", dtype={"block_id": str})
    except FileNotFoundError:
        pass

    metrics, audit, split_rows, confusion, rank_records = [], [], [], [], []
    completed = set()
    if (out / "metrics.csv").exists():
        metrics = pd.read_csv(out / "metrics.csv").to_dict("records")
        audit = pd.read_csv(out / "fold_audit.csv").to_dict("records")
        split_rows = pd.read_csv(out / "splits.csv", dtype={"block_id": str}).to_dict("records")
        confusion = pd.read_csv(out / "confusion.csv").to_dict("records")
        rank_records = pd.read_csv(out / "feature_sets.csv").to_dict("records")
        completed = {(r["experiment"], int(r["repeat"]), r["fold"]) for r in metrics}

    def save():
        for name, data in [
            ("metrics", metrics),
            ("fold_audit", audit),
            ("splits", split_rows),
            ("confusion", confusion),
            ("feature_sets", rank_records),
        ]:
            tmp = out / (name + ".tmp.csv")
            pd.DataFrame(data).to_csv(tmp, index=False)
            tmp.replace(out / (name + ".csv"))

    def run(exp, repeat, fold, train_blocks, test_blocks, sampled, strict=False):
        if (exp, repeat, fold) in completed:
            return
        train_mask = pd.Series(bc, copy=False).isin(train_blocks).to_numpy()
        test = sampled[np.isin(bc[sampled], list(test_blocks))]
        removed_sources = set()
        if strict:
            test_sources = set(src[pc == fold])
            removed_sources = set(src[train_mask]) & test_sources
            train_mask &= ~pd.Series(src, copy=False).isin(removed_sources).to_numpy() & known_source
            rng = np.random.default_rng(SEED + repeat)
            tr = []
            for b in sorted(train_blocks):
                pp = [pools[b, k][train_mask[pools[b, k]]] for k in range(4)]
                n = min(50, *map(len, pp))
                for pool in pp:
                    tr.append(rng.choice(pool, size=n, replace=False))
            train = np.concatenate(tr)
            te = []
            for b in sorted(test_blocks):
                pp = [pools[b, k][known_source[pools[b, k]]] for k in range(4)]
                n = min(50, *map(len, pp))
                for pool in pp:
                    te.append(rng.choice(pool, size=n, replace=False))
            test = np.concatenate(te)
        else:
            train = sampled[train_mask[sampled]]
        assert len(train) and len(test)
        assert not set(bc[train]) & set(bc[test])
        assert len(set(np.bincount(y[train], minlength=4))) == 1
        assert len(set(np.bincount(y[test], minlength=4))) == 1
        if exp.startswith(("C", "D")):
            assert not set(pc[train]) & set(pc[test])
        if strict:
            assert not set(src[train]) & set(src[pc == fold])
        if exp == "A_original":
            order, counts = global_order, global_counts
        else:
            take = train_mask[rr]
            exposure = (
                pd.Series(duration[rr[take]])
                .groupby(cc[take])
                .sum()
                .reindex(range(len(ids)), fill_value=0)
                .to_numpy()
            )
            order, counts = ranking(exposure, np.unique(cc[take]))
            assert set(bc[train_mask]) <= train_blocks
            assert not set(bc[train_mask]) & test_blocks
        Xtrain = X[train][:, order]
        Xtest = X[test][:, order]

        def fit(q):
            n = counts[q]
            clf = SGDClassifier(
                loss="log_loss", penalty="l2", alpha=1e-5, max_iter=300,
                tol=1e-4, average=True, random_state=SEED + repeat,
            )
            clf.fit(Xtrain[:, :n], y[train])
            pred = clf.predict(Xtest[:, :n])
            row = dict(
                experiment=exp, repeat=repeat, fold=fold, q=q, n_features=n,
                n_train=len(train), n_test=len(test),
                accuracy=accuracy_score(y[test], pred),
                macro_f1=f1_score(y[test], pred, labels=range(4), average="macro", zero_division=0),
                n_iter=int(clf.n_iter_),
                test_zero_feature_share=float(np.mean(Xtest[:, :n].getnnz(axis=1) == 0)),
            )
            cm = confusion_matrix(y[test], pred, labels=range(4))
            return row, [
                dict(experiment=exp, repeat=repeat, fold=fold, q=q, true=FORMS[i], pred=FORMS[j], count=int(cm[i, j]))
                for i in range(4) for j in range(4)
            ]

        with ThreadPoolExecutor(max_workers=4) as executor:
            result = list(executor.map(fit, Q))
        full = result[-1][0]["macro_f1"]
        for row, cm in result:
            row["recovery"] = (row["macro_f1"] - 0.25) / (full - 0.25) if full > 0.25 else np.nan
            metrics.append(row)
            confusion.extend(cm)
        overlap = set(src[train]) & set(src[test])
        audit.append(dict(
            experiment=exp, repeat=repeat, fold=fold,
            n_train_blocks=len(set(bc[train])), n_test_blocks=len(set(bc[test])),
            n_train_provinces=len(set(pc[train])), n_test_provinces=len(set(pc[test])),
            ranking_scenes=len(s) if exp == "A_original" else int(train_mask.sum()),
            sampled_shared_source_videos=len(overlap), purged_source_videos=len(removed_sources),
            purged_training_scenes=int(np.sum(pd.Series(bc, copy=False).isin(train_blocks).to_numpy() & ~train_mask)),
            train_test_block_overlap=0,
            train_test_province_overlap=len(set(pc[train]) & set(pc[test])),
        ))
        for b in sorted(train_blocks | test_blocks):
            split_rows.append(dict(
                experiment=exp, repeat=repeat, fold=fold, block_id=b,
                province=bprov[b], partition="train" if b in train_blocks else "test",
            ))
        import hashlib

        for q, n in counts.items():
            rank_records.append(dict(
                experiment=exp, repeat=repeat, fold=fold, q=q, n_features=n,
                ordered_element_ids_sha256=hashlib.sha256("\n".join(ids[order[:n]]).encode()).hexdigest(),
            ))
        if len(audit) % 50 == 0:
            save()
        print(f"{exp} repeat={repeat} fold={fold} F1_80={result[1][0]['macro_f1']:.4f} "
              f"F1_full={full:.4f} elapsed={time.time()-t0:.1f}s", flush=True)

    warnings.simplefilter("always", ConvergenceWarning)
    with threadpool_limits(limits=1):
        for repeat in range(1, args.block_repeats + 1):
            rng = np.random.default_rng(SEED + repeat)
            perm = rng.permutation(np.asarray(eligible))
            train_blocks = set(perm[: int(np.floor(0.8 * len(eligible)))])
            test_blocks = set(eligible) - train_blocks
            if archived_splits is not None and repeat <= archived_splits["repeat"].max():
                expected = archived_splits[(archived_splits["repeat"] == repeat) & (archived_splits["set"] == "train")].block_id
                if len(expected):
                    assert train_blocks == set(expected), "Original split reproduction failed"
            sampled = np.concatenate([
                rng.choice(pools[b, k], size=quotas[b], replace=False)
                for b in eligible for k in range(4)
            ])
            run("A_original", repeat, "block_split", train_blocks, test_blocks, sampled)
            run("B_train_only", repeat, "block_split", train_blocks, test_blocks, sampled)
        for repeat in range(1, args.province_repeats + 1):
            rng = np.random.default_rng(SEED + repeat)
            sampled = np.concatenate([
                rng.choice(pools[b, k], size=quotas[b], replace=False)
                for b in eligible for k in range(4)
            ])
            for province in provinces:
                test_blocks = {b for b in eligible if bprov[b] == province}
                train_blocks = set(eligible) - test_blocks
                run("C_province", repeat, province, train_blocks, test_blocks, sampled)
                run("D_province_purged", repeat, province, train_blocks, test_blocks, sampled, strict=True)

    save()
    m = pd.DataFrame(metrics)
    if len(m):
        summary = (
            m.groupby(["experiment", "q"])
            .agg(
                f1_mean=("macro_f1", "mean"), f1_sd=("macro_f1", "std"),
                accuracy_mean=("accuracy", "mean"), recovery_mean=("recovery", "mean"),
                features_mean=("n_features", "mean"), features_min=("n_features", "min"),
                features_max=("n_features", "max"), zero_share_mean=("test_zero_feature_share", "mean"),
            )
            .reset_index()
        )
        summary.to_csv(out / "summary.csv", index=False)
        prov = m[m["experiment"].isin(["C_province", "D_province_purged"])]
        if len(prov):
            regions = (
                prov.groupby(["experiment", "fold", "q"])
                .agg(
                    f1_mean=("macro_f1", "mean"), f1_sd=("macro_f1", "std"),
                    accuracy_mean=("accuracy", "mean"), recovery_mean=("recovery", "mean"),
                    n_test=("n_test", "mean"), features_mean=("n_features", "mean"),
                )
                .reset_index()
            )
            regions.to_csv(out / "regions.csv", index=False)
    manifest = dict(
        arguments=vars(args), thresholds=Q, seed=SEED,
        versions=dict(python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__,
                      scipy=scipy.__version__, sklearn=sklearn.__version__),
        runtime_seconds=time.time() - t0,
        ranking_rule="All duration-weighted scene-element records in training blocks; A_original uses the full corpus.",
        status="complete" if (args.block_repeats == 100 and args.province_repeats == 10) else "subset",
    )
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("SCENE-FORM VALIDATION COMPLETE", flush=True)


if __name__ == "__main__":
    main()
