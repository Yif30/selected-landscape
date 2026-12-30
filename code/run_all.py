"""Reproduce the numerical analyses and figures in an output directory."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent
ROOT = CODE.parent

STAGES = {
    "01": "01_prepare_analysis.py",
    "02": "02_descriptive.py",
    "03": "03_role_models.py",
    "04": "04_scene_element_models.py",
    "05": "05_plot_figures.py",
    "06": "06_build_geography_outcomes.py",
    "07": "07_geography_scale_comparison.py",
    "08": "08_geography_single_indicator.py",
    "09": "09_geography_sensitivity.py",
    "10": "10_geography_joint_prepare.py",
    "11": "11_geography_joint_fit.py",
    "12": "12_geography_exploratory_dimensions.py",
    "13": "13_build_fig4_data.py",
    "14": "14_plot_fig4.py",
    "16": "16_scene_form_sensitivity.py",
    "17": "17_duplicate_video_sensitivity.py",
    "18": "18_table_s7.py",
    "19": "19_build_si_tables.py",
}
PIPE = ["01", "02", "03", "04", "05"]
FULL = ["01", "02", "03", "04", "06", "07", "08", "09", "10", "11", "12", "13", "05", "14", "16", "17", "18", "19"]
SMOKE = ["01", "02", "03", "06", "05", "14", "16s", "17"]
FIGURES = ["05", "14"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--figures-only", action="store_true", help="plot Figs. 1-4 from released figure_data")
    ap.add_argument("--smoke", action="store_true", help="check core models and run one sampling repeat")
    ap.add_argument("--full", action="store_true", help="full recomputation from structured data")
    ap.add_argument("--verify", action="store_true", help="validate repository consistency")
    ap.add_argument("--output", type=Path, default=None, help="figure output directory (legacy option)")
    ap.add_argument("--out-dir", type=Path, default=None, help="independent root directory for generated outputs")
    ap.add_argument("--stages", default=None, help="comma-separated stage numbers to run (e.g. 13,14,16)")
    ap.add_argument("--list-stages", action="store_true", help="print stage numbers and module names, then exit")
    args = ap.parse_args()

    if args.list_stages:
        for k in sorted(STAGES):
            print(k, STAGES[k])
        return
    modes = [x for x in [args.figures_only, args.smoke, args.full, args.verify] if x]
    if len(modes) > 1:
        ap.error("choose at most one of --figures-only, --smoke, --full, --verify")
    if args.stages and modes:
        ap.error("--stages cannot be combined with a mode flag")

    out_dir = args.out_dir.resolve() if args.out_dir else Path(os.environ.get("LANDSCAPE_OUTPUT_DIR", str(ROOT / "output"))).resolve()
    if out_dir == ROOT:
        ap.error("choose an output directory distinct from the repository root")
    env = dict(os.environ)
    env["LANDSCAPE_OUTPUT_DIR"] = str(out_dir)
    fig_out = args.output.resolve() if args.output else (out_dir / "figures")

    if args.figures_only:
        env["LANDSCAPE_OUTPUT_DIR"] = str(ROOT)

    if args.verify:
        cmd = [sys.executable, str(CODE / "99_validate_repository.py")]
        subprocess.run(cmd, cwd=ROOT, check=True, env=env)
        return

    if args.stages:
        stages = []
        for tok in args.stages.split(","):
            t = tok.strip().lstrip("0") or "0"
            key = t.zfill(2)
            if key not in STAGES:
                ap.error(f"unknown stage: {tok}")
            stages.append(key)
    elif args.figures_only:
        stages = FIGURES
    elif args.smoke:
        stages = SMOKE
    elif args.full:
        stages = FULL
    else:
        stages = PIPE

    for stage in stages:
        smoke_s2 = stage == "16s"
        key = "16" if smoke_s2 else stage
        script = STAGES[key]
        command = [sys.executable, str(CODE / script)]
        if key == "05":
            command += ["--output", str(fig_out)]
        elif key == "14":
            command += ["--output", str(fig_out)]
            data_dir = out_dir / "figure_data/Fig4"
            if args.figures_only or not (data_dir / "scale_comparison.csv").exists():
                data_dir = ROOT / "figure_data/Fig4"
            command += ["--data-dir", str(data_dir)]
        elif key == "16" and smoke_s2:
            command += ["--block-repeats", "1", "--province-repeats", "1", "--output", "results/S2_scene_form_validation_smoke"]
        elif key == "16":
            command += ["--output", "results/S2_scene_form_validation"]
        subprocess.run(command, cwd=ROOT, check=True, env=env)
    print(f"run_all complete: stages={','.join(stages)} output_root={out_dir}")


if __name__ == "__main__":
    main()
