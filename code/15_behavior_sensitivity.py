"""Reproduce Table S1B from original and supplemented behavior records."""
from importlib import import_module

import pandas as pd

from common import read, save

models = import_module("03_role_models")
MEASURES = [
    "Focal behavior records", "Background behavior records",
    "Focal media orientation (%)", "Background everyday practice (%)",
    "S2, focal figures (pp)", "S2, background figures (pp)",
    "Display facilities, focal figures (pp)", "Display facilities, background figures (pp)",
]


def estimates(records, prepared, durations):
    roles = ["focal", "background"]
    values = [f"{(records.role == role).sum():,}" for role in roles]
    for role, function in zip(roles, ["media_oriented", "everyday_practice"]):
        rows = records.loc[records.role == role]
        weights = rows.scene_id.map(durations)
        assert weights.notna().all()
        values.append(f"{100 * weights[rows.function == function].sum() / weights.sum():.1f}")

    # Use the same scene-role-function unit and models as in Fig. 3b.
    keys = ["scene_id", "role", "function"]
    units = records[keys].drop_duplicates()
    data = prepared.merge(units, on=keys, validate="1:1")
    assert len(data) == len(units)
    data = data.rename(columns={"role": "analysis_role", "scene": "scene_type_clean"})
    data["analysis_role"] = data.analysis_role.replace({"focal": "main"})
    scene = models.scene_models(data)[1]
    features = models.environmental_models(data)[0]
    for rows, metric in [
        (scene[scene.scene_form == "S2"], "deviation_percentage_points"),
        (features[features.environment_category == "Display facilities"], "change_percentage_points"),
    ]:
        contrasts = rows.set_index("role_code")[metric]
        values.extend(f"{contrasts[role]:+.1f}" for role in models.ROLES)
    return values


def main():
    prepared = read("results/role_model_input.csv", dtype={"video_id": str, "scene_id": str})
    records = read("data/behaviors.csv.gz", dtype={"scene_id": str})
    durations = read("data/scenes.csv.gz", dtype={"scene_id": str}).set_index("scene_id").duration_seconds
    original = records[records.source_class == "prior_coding"]
    table = pd.DataFrame({
        "Measure": MEASURES,
        "Original coding only": estimates(original, prepared, durations),
        "All records": estimates(records, prepared, durations),
    })
    save(table, "results/SI/TableS1B_behavior_sensitivity.csv")


if __name__ == "__main__":
    main()
