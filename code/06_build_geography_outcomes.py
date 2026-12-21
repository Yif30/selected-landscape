"""Build the 69 block-level outcomes and controls from the public structured tables.

This is the portable outcome-builder used for the multiscale analyses.  It
rebuilds both the main Y table and the source-unique sensitivity table from
data/scenes.csv, data/environment.csv, data/behaviors.csv, data/videos.csv and
data/blocks.csv, checks them against the released Y tables when available,
and writes generated copies under the active output directory.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("LANDSCAPE_OUTPUT_DIR", str(ROOT))).resolve()
DATA = ROOT / "data"
CAT = ["Architecture", "Natural features", "Street infrastructure", "Landscape decoration",
       "Commercial signage", "Consumption interfaces", "Display facilities"]
CAT_CN = ["建筑", "自然要素", "街道基础设施", "景观装饰", "商业标识", "消费界面", "展示设施"]
BEH_CN = ["数字生产", "表演与展示", "消费", "社会交往", "停留休憩", "移动"]


def gini(x):
    x = np.sort(np.asarray(x, float))
    n = len(x)
    return float(np.dot(2 * np.arange(1, n + 1) - n - 1, x) / (n * x.sum())) if n and x.sum() > 0 else np.nan


def make_outcomes(s, e, b, blocks):
    out = pd.DataFrame(index=pd.Index(blocks.block_id, name="block_id"))
    registry = []

    def add(key, label, domain, values, controls, kind="share", support=None):
        out[key] = values.reindex(out.index)
        names = []
        for ck, series in controls:
            out[ck] = series.reindex(out.index).fillna(0)
            names.append(ck)
        if support is not None:
            out["support_" + key] = support.reindex(out.index)
        registry.append(dict(
            outcome=key, label=label, domain=domain, kind=kind,
            controls=json.dumps(names), display_multiplier=1 if kind == "gini" else 100,
            bounded=kind not in ["fdi", "difference"],
            measurement_count=("support_" + key) if support is not None else "",
        ))

    def counts(frame):
        return frame[frame.duration_seconds.gt(0)].groupby("block_id").video_id.nunique()

    st = s.groupby("block_id").duration_seconds.sum()
    sv = counts(s)
    for scene, cn in [("S1", "地方型"), ("S2", "策划地方型"), ("S3", "全球地方混合型"), ("S4", "全球通用型")]:
        add("scene_" + scene, scene + " " + cn + "场景份额", "场景形式",
            s[s.scene.eq(scene)].groupby("block_id").duration_seconds.sum().reindex(st.index, fill_value=0) / st,
            [("videos_scene", sv)])

    byitem = e.groupby(["block_id", "element_id"], sort=True).duration_seconds.sum()
    et = e.groupby("block_id").duration_seconds.sum()
    ev = counts(e)
    add("environment_gini", "环境总体曝光Gini", "环境集中度", byitem.groupby(level=0).agg(gini),
        [("videos_environment", ev)], "gini", byitem.groupby(level=0).size())
    head_fractions, fdi = {}, {}
    for bid, z in e.groupby("block_id", sort=True):
        rr = z.groupby("element_id", sort=True).duration_seconds.sum().sort_values(ascending=False, kind="stable")
        cum = rr.cumsum() / rr.sum()
        k = min(len(rr), int(np.searchsorted(cum.to_numpy(), 0.8)) + 1)
        head = set(rr.head(k).index)
        head_fractions[bid] = k / len(rr)
        full = z.groupby("category").duration_seconds.sum().reindex(CAT, fill_value=0)
        hh = z[z.element_id.isin(head)].groupby("category").duration_seconds.sum().reindex(CAT, fill_value=0)
        fdi[bid] = (hh / hh.sum() - full / full.sum()).to_dict()
    add("environment_h80", "环境总体80%曝光所需词项比例", "环境集中度", pd.Series(head_fractions),
        [("videos_environment", ev)], "h80", byitem.groupby(level=0).size())

    for i, (cat, cn) in enumerate(zip(CAT, CAT_CN), 1):
        z = e[e.category.eq(cat)]
        dur = z.groupby("block_id").duration_seconds.sum()
        vv = counts(z)
        source = z[z.duration_seconds.gt(0)].groupby("block_id").source_key.nunique()
        items = z.groupby(["block_id", "element_id"]).duration_seconds.sum()
        positive = items[items.gt(0)].groupby(level=0).size()
        total = items.groupby(level=0).size()
        gg = items.groupby(level=0).agg(gini)
        hh = {}
        for bid, vals in items.groupby(level=0):
            vals = vals.sort_values(ascending=False, kind="stable")
            hh[bid] = min(len(vals), int(np.searchsorted((vals.cumsum() / vals.sum()).to_numpy(), 0.8)) + 1) / len(vals) if vals.sum() > 0 else np.nan
        allowed = positive.ge(10) & source.reindex(positive.index).ge(10)
        gg = gg.where(allowed)
        hp = pd.Series(hh).where(allowed)
        add(f"env_share_{i}", cn + "曝光份额", "环境构成", dur.reindex(et.index, fill_value=0) / et,
            [("videos_environment", ev)])
        add(f"env_gini_{i}", cn + "内部曝光Gini", "分类内部集中度", gg,
            [(f"videos_envcat_{i}", vv)], "gini", total)
        add(f"env_h80_{i}", cn + "内部80%曝光所需词项比例", "分类内部集中度", hp,
            [(f"videos_envcat_{i}", vv)], "h80", total)
        add(f"env_fdi_{i}", cn + "在本街区头部曝光中的重加权", "环境功能重加权",
            pd.Series({bid: d.get(cat, 0) for bid, d in fdi.items()}), [("videos_environment", ev)], "fdi")

    role_media, role_video = {}, {}
    for role, cn in [("focal", "焦点人物"), ("background", "背景人物")]:
        z = b[b.role.eq(role)]
        den = z.groupby("block_id").duration_seconds.sum()
        vv = counts(z)
        role_video[role] = vv
        controls = [("videos_" + role, vv)]
        med = z[z.function.eq("media_oriented")].groupby("block_id").duration_seconds.sum().reindex(den.index, fill_value=0) / den
        role_media[role] = med
        if role == "focal":
            add("focal_media_share", "焦点人物媒介导向份额", "人物功能", med, controls)
        else:
            add("background_everyday_share", "背景人物日常实践份额", "人物功能", 1 - med, controls)
        for code, bc in enumerate(BEH_CN, 1):
            numer = z[z.behavior_code.eq(code)].groupby("block_id").duration_seconds.sum().reindex(den.index, fill_value=0)
            add(f"{role}_behavior_{code}", cn + "：" + bc + "份额", "人物行为构成", numer / den, controls)
        for code in [3, 4, 5, 6]:
            numer = z[z.behavior_code.eq(code) & z.function.eq("everyday_practice")].groupby("block_id").duration_seconds.sum().reindex(den.index, fill_value=0)
            add(f"{role}_daily_{code}", cn + "日常实践：" + BEH_CN[code - 1] + "份额", "日常实践分项", numer / den, controls)
        z = z.copy()
        z["state"] = z.behavior_code.astype(str)
        mask = z.behavior_code.isin([1, 2])
        z.loc[mask, "state"] = z.loc[mask, "state"] + "_" + z.loc[mask, "function"]
        groups = z.groupby(["block_id", "video_id", "source_key", "start_seconds", "scene_id"], sort=True).state.agg(lambda v: tuple(sorted(set(v)))).reset_index(name="states")
        mass, origin_sources = {}, {}
        for (bid, vid, source), seq in groups.groupby(["block_id", "video_id", "source_key"], sort=False):
            states = seq.sort_values(["start_seconds", "scene_id"]).states.tolist()
            mat = mass.setdefault(bid, np.zeros((6, 6)))
            for aa, bb in zip(states[:-1], states[1:]):
                for astate in aa:
                    origin = int(astate[0]) - 1
                    origin_sources.setdefault((bid, origin), set()).add(source)
                    for bstate in bb:
                        mat[origin, int(bstate[0]) - 1] += 1 / (len(aa) * len(bb))
        for code, bc in enumerate(BEH_CN, 1):
            vals, support, nsource = {}, {}, {}
            for bid, mat in mass.items():
                outgoing = mat[code - 1].sum()
                ns = len(origin_sources.get((bid, code - 1), set()))
                support[bid] = outgoing
                nsource[bid] = ns
                vals[bid] = mat[code - 1, code - 1] / outgoing if outgoing >= 20 and ns >= 10 else np.nan
            add(f"{role}_persistence_{code}", cn + "：" + bc + "自延续概率", "行为序列",
                pd.Series(vals), [(f"videos_{role}_origin_{code}", pd.Series(nsource))], "transition", pd.Series(support))
    add("role_media_gap", "焦点相对背景的媒介导向差值", "角色差异",
        role_media["focal"] - role_media["background"],
        [("videos_focal", role_video["focal"]), ("videos_background", role_video["background"])], "difference")
    return out.reset_index(), pd.DataFrame(registry)


def compare_to_selected(gen: pd.DataFrame, path: Path) -> dict:
    if not path.exists():
        return {"available": False}
    ref = pd.read_csv(path, dtype={"block_id": str})
    info = {"available": True, "shape_generated": list(gen.shape), "shape_selected": list(ref.shape),
            "columns_identical": list(gen.columns) == list(ref.columns)}
    if not info["columns_identical"]:
        return info
    bad = []
    maxdiff = 0.0
    for c in gen.columns:
        if c == "block_id":
            ok = gen[c].astype(str).equals(ref[c].astype(str))
        else:
            a = gen[c].astype(float).to_numpy(); b = ref[c].astype(float).to_numpy()
            ok = np.allclose(a, b, rtol=1e-12, atol=1e-12, equal_nan=True)
            if not ok:
                bad.append(c)
            elif np.isfinite(a).any():
                maxdiff = max(maxdiff, float(np.nanmax(np.abs(a - b))))
        if c != "block_id" and not ok and c not in bad:
            bad.append(c)
    info.update({"all_values_within_1e-12": len(bad) == 0, "mismatched_columns": bad, "max_abs_diff": maxdiff})
    return info


def main() -> None:
    s = pd.read_csv(DATA / "scenes.csv", dtype={"scene_id": str, "video_id": str, "block_id": str})
    v = pd.read_csv(DATA / "videos.csv", dtype={"video_id": str, "source_video_id": str, "block_id": str}, keep_default_na=False)
    v["source_key"] = np.where(v.source_video_id.str.strip().ne(""), "source:" + v.source_video_id, "research:" + v.video_id)
    s = s.merge(v[["video_id", "source_key"]], on="video_id", validate="many_to_one")
    blocks = pd.read_csv(DATA / "blocks.csv", dtype={"block_id": str})
    cols = ["scene_id", "block_id", "video_id", "source_key", "start_seconds", "duration_seconds"]
    e = pd.read_csv(DATA / "environment.csv", dtype={"scene_id": str, "element_id": str}).merge(s[cols], on="scene_id", validate="many_to_one")
    b = pd.read_csv(DATA / "behaviors.csv", dtype={"scene_id": str, "behavior_id": str}).merge(s[cols], on="scene_id", validate="many_to_one")
    out, registry = make_outcomes(s, e, b, blocks)
    shared = set(v.groupby("source_key").block_id.nunique().loc[lambda z: z > 1].index)
    alt, _ = make_outcomes(s[~s.source_key.isin(shared)], e[~e.source_key.isin(shared)], b[~b.source_key.isin(shared)], blocks)

    aliases_expected = json.loads((DATA / "geography/statistical_duplicate_resolution.json").read_text(encoding="utf-8"))["aliases"]
    aliases = {}
    canonical = []
    for rr in registry.itertuples():
        same = None
        for z in canonical:
            if z.controls == rr.controls and np.allclose(out[rr.outcome].astype(float), out[z.outcome].astype(float), atol=1e-14, rtol=1e-14, equal_nan=True):
                same = z.outcome
                break
        if same:
            aliases[rr.outcome] = same
        else:
            canonical.append(rr)

    out_dir = OUT / "data/geography"
    out_dir.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_dir / "Y_204.csv", index=False, encoding="utf-8-sig")
    alt.to_csv(out_dir / "Y_source_unique_204.csv", index=False, encoding="utf-8-sig")
    checks = {
        "blocks": int(len(out)),
        "outcome_registry_rows": int(len(registry)),
        "distinct_Y": int(len(canonical)),
        "aliases_generated": aliases,
        "aliases_match_selected": aliases == aliases_expected,
        "source_unique_shared_source_keys": int(len(shared)),
        "Y_main_vs_selected": compare_to_selected(out, DATA / "geography/Y_204.csv"),
        "Y_source_unique_vs_selected": compare_to_selected(alt, DATA / "geography/Y_source_unique_204.csv"),
    }
    check_dir = OUT / "results/geography"
    check_dir.mkdir(parents=True, exist_ok=True)
    (check_dir / "outcome_builder_checks.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(checks, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
