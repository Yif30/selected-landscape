"""Check study inputs and published estimates without refitting models."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import false_discovery_control
from common import ROOT, load, rank, n_features, gini

def read(path, **kwargs):
    return pd.read_csv(ROOT / path, **kwargs)

def check_data():
    s, e, b, blocks = load()
    v = read("data/videos.csv.gz", dtype=str, keep_default_na=False)
    assert len(blocks) == 204 and blocks.province.nunique() == 31
    assert len(v) == 45804 and v.in_retrieval_index.eq("True").sum() == 45582
    assert v.has_structured_scene.eq("True").sum() == 42344
    assert v.source_group.str.fullmatch(r"(V[0-9]{5})?").all()
    sizes = v.video_id.map(s.video_id.value_counts()).fillna(0)
    assert sizes.eq(v.classified_scene_count.astype(int)).all()
    groups = v.loc[sizes.gt(0), "source_group"]
    assert (len(groups), groups.eq("").sum(), groups[groups != ""].nunique()) == (42076, 220, 37894)
    ids = read("data/douyin_video_ids.csv.gz", dtype=str, keep_default_na=False)
    assert list(ids.columns) == ["video_id", "douyin_video_id"]
    assert ids.video_id.is_unique and ids.douyin_video_id.str.fullmatch(r"[0-9]{19}").all()
    matched = v.loc[sizes.gt(0) & v.source_group.ne(""), ["video_id", "source_group"]]
    assert len(ids) == len(matched) == 41856 and ids.douyin_video_id.nunique() == 37894
    links = matched.merge(ids, on="video_id", validate="1:1")
    assert len(links) == len(ids)
    assert len(links[["source_group", "douyin_video_id"]].drop_duplicates()) == 37894
    assert s.video_id.map(v.set_index("video_id").block_id).eq(s.block_id).all()
    assert len(s) == 459487 and round(s.duration_seconds.sum()/3600, 1) == 898.1
    shares = s.groupby("scene").duration_seconds.sum() / s.duration_seconds.sum()
    fig1 = read("figure_data/Fig1/Fig1a_overall_scene_duration_share.csv").set_index("scene_type")
    np.testing.assert_allclose(shares, fig1.loc[shares.index, "duration_share"])
    assert len(e) == 1064105 and e.element_id.nunique() == 42874
    durations = s.set_index("scene_id").duration_seconds
    ranked = rank(e.assign(duration_seconds=e.scene_id.map(durations)))
    assert n_features(ranked, .8) == 1623 and round(gini(ranked.duration), 3) == .922
    np.testing.assert_allclose(ranked.cum_exposure_share,
        read("figure_data/Fig2/Fig2a_overall_curve.csv.gz").cum_exposure_share)
    print("Sample, scene shares and environmental exposure verified.")
    assert len(b) == 597004 and b.source_class.value_counts().to_dict() == {
        "prior_coding":359757, "text_classifier_backfill":237247}
    mapping = read("dictionaries/behavior_subtype_function.csv")
    assert len(mapping) == 265
    assert len(b.merge(mapping, on=["behavior_code","behavior_subtype","function"],
                       validate="many_to_one")) == len(b)
    counts = b.drop_duplicates(["scene_id","role","function"]).role.value_counts()
    assert counts.to_dict() == {"focal":275767,"background":264411}
    ref = read("figure_data/Fig3/Fig3a_role_function_composition.csv")
    for role, frame in b.groupby("role"):
        media = frame.function.eq("media_oriented")
        weights = frame.scene_id.map(durations)
        expected = ref[ref.role.eq(role)].set_index("measure").media_oriented_share
        np.testing.assert_allclose([media.mean(),np.average(media, weights=weights)],
                                   expected.loc[["count","duration"]])
    print("Behavior sources, roles and weighted shares verified.")

    check_s1(b, durations)


def check_s1(records, durations):
    # S1A is an aggregate release. Coverage is shared across the six fields.
    folder = Path("results/SI")
    manual = read(folder / "TableS1A_manual_review.csv")
    assert manual.Field.tolist() == ["Scene type", "Scene description", "Focal behavior",
                                    "Background behavior", "Environmental elements", "Visible text"]
    assert manual[["Videos", "Scenes", "Reviews"]].eq([47, 512, 59]).all().all()
    np.testing.assert_allclose(manual["Mean rating (1–5)"], [4.63, 4.77, 4.78, 4.76, 4.78, 4.66])
    assert len(list((ROOT / folder).glob("TableS1*.csv"))) == 2

    table = read(folder / "TableS1B_behavior_sensitivity.csv", dtype=str)
    assert table.shape == (8, 3)
    for label, subset in [("Original coding only", records[records.source_class == "prior_coding"]),
                          ("All records", records)]:
        for j, (role, function) in enumerate([("focal", "media_oriented"),
                                             ("background", "everyday_practice")]):
            rows = subset[subset.role == role]
            weights = rows.scene_id.map(durations)
            assert table[label][j] == f"{len(rows):,}"
            share = 100 * weights[rows.function == function].sum() / weights.sum()
            assert table[label][j+2] == f"{share:.1f}"
    assert table["Original coding only"].tolist()[4:] == ["+10.2", "+6.4", "+5.1", "+4.4"]
    for i, (source, field, level, value) in enumerate([
        ("scene_adjusted_probability_deviation", "scene_form", "S2", "deviation_percentage_points"),
        ("environment_ame_10pp", "environment_category", "Display facilities", "change_percentage_points"),
    ]):
        panel = read(f"figure_data/Fig3/Fig3b_{source}.csv")
        series = panel[panel[field] == level].set_index("role")[value]
        for j, role in enumerate(["Focal", "Background"]):
            assert table["All records"][4 + 2*i + j] == f"{series[role]:+.1f}"
    print("Tables S1A (reported ratings) and S1B (coding sensitivity) verified.")


def check_s2():
    table = read("results/SI/TableS2_scene_form_validation.csv", dtype={"macro_f1_display": str})
    assert len(table) == 10 and not table.duplicated(["source_experiment", "source_q"]).any()
    assert table.macro_f1_display.tolist() == [f"{v:.3f}" for v in table.macro_f1]
    assert table.gain_retained_display.tolist() == [f"{v:.1f}%" for v in table.gain_retained_pct]
    assert table.gain_retained_display.tolist() == [
        "84.1%", "99.9%", "99.5%", "100.0%", "99.5%", "100.0%", "100.3%", "100.0%", "99.5%", "100.0%"]
    curve = read("figure_data/Fig1/Fig1d_equal_depth_element_present_sensitivity.csv")
    assert len(curve) == 16 and curve.repeats.eq(100).all()
    a = table[table.source_experiment == "A_original"]
    fig = curve.set_index("cumulative_exposure").loc[a.source_q]
    np.testing.assert_allclose(fig.macro_f1_mean, a.macro_f1, atol=1e-10)
    np.testing.assert_allclose(fig.macro_f1_sd, a.macro_f1_sd, atol=1e-10)
    np.testing.assert_allclose(100 * fig.chance_corrected_f1_recovery_mean, a.gain_retained_pct, atol=1e-9)
    sizes = read("figure_data/Fig1/Fig1d_cumulative_vocabulary_curve.csv").set_index("cumulative_exposure")
    np.testing.assert_array_equal(fig.n_features, sizes.loc[a.source_q, "n_features"])
    np.testing.assert_array_equal(fig.n_features, a.features_mean)
    print("Table S2 and the four shared Fig. 1d thresholds verified.")


def check_fig4(b):
    from scipy.stats import t

    assert all("% of screen time" in name for name in b.index[:4])
    ci = read("figure_data/Fig4/Fig4c_means_CI.csv")
    assert len(ci) == 16 and not ci.duplicated(["category", "quartile"]).any()
    for category, rows in ci.groupby("category"):
        label = f"S2: {category} (% of S2 exposure)"
        assert rows.quartile.tolist() == ["Q1", "Q2", "Q3", "Q4"]
        assert rows.n_blocks.tolist() == [49, 48, 48, 48]
        np.testing.assert_allclose(rows.mean_pct, b.loc[label, rows.quartile].astype(float), atol=1e-8)
    margin = t.ppf(.975, ci.n_provinces - 1) * ci.cluster_se_pp
    assert (margin > 0).all()
    np.testing.assert_allclose(ci.mean_pct - margin, ci.low_pct)
    np.testing.assert_allclose(ci.mean_pct + margin, ci.high_pct)
    net = read("figure_data/Fig4/Fig4e_net_effects.csv")
    city = net[(net.outcome == "focal_media_share") & net.term.str.startswith("city_")]
    assert len(city) == city.term.nunique() == 7 and city.n.eq(179).all()
    assert (city.low_pp < city.estimate_pp).all() and (city.high_pp > city.estimate_pp).all()
    print("Fig. 4c clustered intervals and seven Fig. 4e city indicators verified.")


def check_models():
    folder = Path("figure_data/Fig4")
    grid = read(folder/"scale_comparison.csv")
    gain = grid.pivot(index="outcome", columns="layer", values="prediction_R2_vs_control")
    layers = ["邻近环境","城市背景","省级背景"]
    assert gain.shape == (63,3) and gain.notna().all().all()
    best = gain.idxmax(axis=1)
    assert best.value_counts()[layers].tolist() == [38,18,7]
    assert best[gain.max(axis=1)>0].value_counts()[layers].tolist() == [30,6,3]
    np.testing.assert_allclose(false_discovery_control(grid.p_wild),grid.q_layer_global,atol=1e-10)
    tests = read("results/indicator_tests.csv")
    assert len(tests) == 2453 and tests.priority.sum() == 84 and tests.q_global.lt(.05).sum() == 197
    np.testing.assert_allclose(false_discovery_control(tests.p),tests.q_global,atol=1e-10)
    joint = read("figure_data/FigS2/FigS2_associations.csv")
    np.testing.assert_allclose(false_discovery_control(joint.p_joint_beta),joint.q_joint_global,atol=1e-10)
    sig = joint.q_joint_global.lt(.05)
    retained = sig & (np.sign(joint.ame_joint) == np.sign(joint.ame_uni))
    assert (len(joint), sig.sum(), retained.sum()) == (75,7,6)
    keys = ["outcome","term"]
    si = read("results/SI/TableS6_joint_retained_and_reversed.csv").set_index(keys)
    np.testing.assert_allclose(joint[sig].set_index(keys).loc[si.index,"q_joint_global"],si.q)
    components = read(folder/"Fig4e_components.csv")
    net = read(folder/"Fig4e_net_effects.csv").set_index(keys)
    assert len(net) == 80 and len(components) == 320
    np.testing.assert_allclose(components.groupby(keys).effect_pp.sum().reindex(net.index),
                               net.estimate_pp,atol=1e-9)
    print("Geographic predictions, adjusted tests and decomposition verified.")


def check_s7():
    folder = Path("results/SI")
    a = read(folder/"TableS7A_jaccard_by_POI_density.csv").set_index("scene")
    b = read(folder/"TableS7B_scene_and_exposure_pct.csv").set_index("measure")
    c = read(folder/"TableS7C_focal_media_contributions.csv").set_index("class_or_subtype")
    check_fig4(b)
    assert a.shape == (4, 4) and b.shape == (10, 5) and c.shape == (10, 2)
    assert round(100 * (a.loc["S3", "Q4"] / a.loc["S2", "Q4"] - 1)) == 39
    np.testing.assert_allclose(b.iloc[:4, 1:].sum(), 100, atol=1e-8)
    for start, end in [(0, 4), (4, 9)]:
        np.testing.assert_allclose(c.iloc[start + 1:end].sum(), c.iloc[start], atol=1e-8)
    net = read("figure_data/Fig4/Fig4e_net_effects.csv")
    ref = net[(net.term == "city_log_population") & (net.outcome == "focal_media_share")]
    np.testing.assert_allclose(c.iloc[-1].contribution_pp_per_sd, ref.estimate_pp.item(), atol=1e-8)
    print("Table S7 contrasts and component totals verified.")

if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run verification without Python optimization.")
    check_data()
    check_s2()
    check_models()
    check_s7()
