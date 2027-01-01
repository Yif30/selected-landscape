"""Table S7: geographic contrasts and decomposition of focal media orientation."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix

from common import CONFIG, OUT, ROOT, SCENES, environment, read, save

QUARTILES = ["Q1", "Q2", "Q3", "Q4"]


def similarity(s, e, geo):
    """Average over cross-province pairs within each POI quartile, then over draws."""
    depths = CONFIG["rarefaction_depths"]
    counts = pd.crosstab(s.block_id, s.scene).reindex(columns=SCENES, fill_value=0)
    blocks = counts.index[counts.min(axis=1) >= max(depths)]
    g = geo.loc[blocks]
    q = pd.qcut(g.log_density, 4, labels=False).to_numpy()
    assert len(g) == 187 and np.isfinite(q).all() and max(depths) == 20
    i, j = np.triu_indices(len(g), 1)
    provinces = g.province.to_numpy()
    masks = [(q[i] == k) & (q[j] == k) & (provinces[i] != provinces[j]) for k in range(4)]
    pools = s.groupby(["block_id", "scene"]).indices
    row = pd.Index(s.scene_id).get_indexer(e.scene_id)
    col = pd.factorize(e.element_id)[0]
    X = csr_matrix((np.ones(len(e), dtype=np.int32), (row, col)),
                   shape=(len(s), col.max() + 1))
    rng = np.random.default_rng(CONFIG["rarefaction_seed"])
    draws = CONFIG["rarefaction_repeats"]
    totals = np.zeros((4, 4))
    overall = np.zeros(4)
    for _ in range(draws):
        # Keep the Fig. 1e draw order at every depth, even though only 20 is reported.
        for depth in depths:
            for k, form in enumerate(SCENES):
                sampled = [rng.choice(pools[b, form], depth, replace=False) for b in blocks]
                if depth != 20:
                    continue
                indices = np.concatenate(sampled)
                group = np.repeat(np.arange(len(g)), depth)
                membership = csr_matrix((np.ones(len(indices), dtype=np.int32), (group, indices)),
                                        shape=(len(g), len(s)))
                present = membership @ X
                present.data.fill(1)
                sizes = present.getnnz(axis=1)
                overlap = (present @ present.T).toarray()[i, j]
                union = sizes[i] + sizes[j] - overlap
                jac = np.divide(overlap, union, out=np.zeros(len(i)), where=union > 0)
                totals[k] += [jac[mask].mean() for mask in masks]
                overall[k] += jac.mean()
    ref = read("figure_data/Fig1/Fig1e_equal_depth_jaccard.csv")
    expected = ref.loc[ref.depth == 20].set_index("scene_type").loc[SCENES, "mean"]
    np.testing.assert_allclose(overall / draws, expected, atol=1e-12, rtol=0)
    return pd.DataFrame(totals / draws, columns=QUARTILES, index=SCENES).rename_axis("scene")


def exposure(s, e, geo):
    """Duration shares within blocks, averaged equally within each quartile."""
    scenes = s.groupby(["block_id", "scene"]).duration_seconds.sum().unstack(fill_value=0)
    shares = scenes[SCENES].div(scenes.sum(axis=1), axis=0)
    s2 = s.loc[s.scene == "S2", ["scene_id", "block_id", "duration_seconds"]]
    items = e.merge(s2, on="scene_id", validate="m:1")
    categories = items.groupby(["block_id", "category"]).duration_seconds.sum().unstack(fill_value=0)
    for cat in ["Landscape decoration", "Architecture", "Display facilities", "Commercial signage"]:
        shares["S2: " + cat] = categories[cat] / categories.sum(axis=1)
    for label, term, cat in [("Neon lights", "霓虹灯", "Commercial signage"),
                             ("Stone-paved paths", "石板路", "Street infrastructure")]:
        part = items[(items.element == term) & (items.category == cat)]
        numerator = part.groupby("block_id").duration_seconds.sum().reindex(shares.index, fill_value=0)
        shares[f"S2: {label} within {cat.lower()}"] = numerator / categories[cat]

    def means(term, columns, sizes):
        q = pd.qcut(geo[term].dropna(), 4, labels=QUARTILES)
        assert q.value_counts(sort=False).tolist() == sizes
        frame = shares.loc[q.index, columns]
        assert np.isfinite(frame).all().all()
        result = frame.groupby(q, observed=True).mean().T * 100
        result.insert(0, "indicator", term)
        return result

    footprints = means("log_area_heterogeneity", shares.columns[:-1], [49, 48, 48, 48])
    pedestrian = means("pedestrian_length_share", shares.columns[-1:], [51, 51, 50, 51])
    # Pointwise intervals for the four S2 categories in Fig. 4c.
    from scipy.stats import t
    groups = pd.qcut(geo["log_area_heterogeneity"].dropna(), 4, labels=QUARTILES)
    intervals = []
    for col in shares.columns[4:8]:
        for quartile in QUARTILES:
            ids = groups.index[groups == quartile]
            values = 100 * shares.loc[ids, col]
            mu = values.mean()
            np.testing.assert_allclose(mu, footprints.loc[col, quartile])
            # Intercept-only CR1 variance within each quartile, clustered by province.
            residuals = (values - mu).groupby(geo.loc[ids, "province"]).sum()
            g, n = len(residuals), len(values)
            se = np.sqrt(g / (g - 1) * residuals.pow(2).sum()) / n
            margin = t.ppf(.975, g - 1) * se
            intervals.append([col.removeprefix("S2: "), quartile, n, g, mu, se,
                              mu - margin, mu + margin])
    ci = pd.DataFrame(intervals, columns=["category", "quartile", "n_blocks",
        "n_provinces", "mean_pct", "cluster_se_pp", "low_pct", "high_pct"])
    save(ci, "figure_data/Fig4/Fig4c_means_CI.csv")
    scene_names = ["Local scenes", "Curated local scenes", "Glocal scenes", "Global scenes"]
    labels = [f"{name} ({code}, % of screen time)" for name, code in zip(scene_names, SCENES)]
    labels.extend(f"{col} (% of S2 exposure)" for col in shares.columns[4:8])
    labels.extend(["S2: Neon lights (% of S2 commercial signage)",
                   "S2: Stone-paved paths (% of S2 street infrastructure)"])
    result = pd.concat([footprints, pedestrian])
    result.index = pd.Index(labels, name="measure")
    return result


def behavior(s, geo):
    """OLS contributions in pp per population SD, using the Fig. 4b sample and control."""
    data = read("data/behaviors.csv.gz", keep_default_na=False)
    focal = data[data.role == "focal"].merge(s, on="scene_id", validate="m:1")
    pop = geo.city_log_population.dropna()
    assert len(pop) == 179 and geo.loc[pop.index, "province"].nunique() == 31
    videos = focal[focal.duration_seconds > 0].groupby("block_id").video_id.nunique().loc[pop.index]
    design = np.column_stack([np.ones(len(pop)), np.log1p(videos), (pop - pop.mean()) / pop.std(ddof=0)])
    total = focal.groupby("block_id").duration_seconds.sum().loc[pop.index]
    media = focal[focal.function == "media_oriented"]
    parts = media.groupby(["block_id", "behavior_code", "behavior_subtype"]).duration_seconds.sum()
    parts = parts.unstack([1, 2], fill_value=0).reindex(pop.index, fill_value=0).div(total, axis=0) * 100
    groups = {
        1: ("Digital production", {"Video creation and livestreaming": ["视频创作/直播", "视频创作"],
                                  "Check-in and photography": ["打卡", "打卡/摄影", "摄影"]}),
        2: ("Performance", {"Bodily performance": ["身体展演"], "Watching performances": ["观看表演"],
                            "Artistic creation": ["艺术创作"]}),
    }
    outcomes = {}
    for code, (name, subtypes) in groups.items():
        block = parts[code]
        outcomes[name] = block.sum(axis=1)
        for subtype, labels in subtypes.items():
            outcomes[subtype] = block[labels].sum(axis=1)
        outcomes["Other " + name.lower() + " subtypes"] = block.drop(
            columns=[label for labels in subtypes.values() for label in labels]).sum(axis=1)
    outcomes["Net focal media orientation"] = parts.sum(axis=1)
    y = pd.DataFrame(outcomes)
    beta = np.linalg.lstsq(design, y, rcond=None)[0][-1]
    result = pd.DataFrame({"mean_focal_share_pct": y.mean(), "contribution_pp_per_sd": beta})
    ref = read("figure_data/Fig4/Fig4e_components.csv")
    ref = ref[(ref.term == "city_log_population") & (ref.outcome == "focal_media_share")]
    expected = ref.set_index("component").effect_pp
    np.testing.assert_allclose(beta[[0, 4, -1]], [expected["Digital production"],
                               expected["Performance"], expected.sum()], atol=1e-9, rtol=0)
    return result.rename_axis("class_or_subtype")


def main():
    out = (OUT if OUT != ROOT else ROOT / "output") / "results/SI"
    out.mkdir(parents=True, exist_ok=True)
    geo = read("data/geography/X_204.csv", dtype={"block_id": str}).set_index("block_id")
    s = read("data/scenes.csv.gz", dtype={"block_id": str, "video_id": str})
    e = environment()
    panels = {"A_jaccard_by_POI_density": similarity(s, e, geo),
              "B_scene_and_exposure_pct": exposure(s, e, geo),
              "C_focal_media_contributions": behavior(s, geo)}
    for label, frame in panels.items():
        frame.to_csv(out / f"TableS7{label}.csv", float_format="%.10f", encoding="utf-8-sig")
    print(f"Table S7 written to {out}")


if __name__ == "__main__":
    main()
