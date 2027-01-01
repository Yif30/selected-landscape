# Selected landscapes in short-video representations of urban places

Review materials for 204 street blocks in China.

- [Figures 1–4](figure_data/) · [Tables S1–S7 and Fig. S1](results/SI/) · [Fig. S2](figure_data/FigS2/) · [Geographic tests](results/)
- [Study data](data/) · [Coding dictionaries](dictionaries/) · [Chinese prompt templates](prompts/)

## Reproduce the results

Use Python 3.12 from the repository root. The scripts read compressed CSVs directly.

```sh
python -m pip install -r requirements.txt
python code/run_all.py --verify
python code/run_all.py --figures-only
```

Run `python code/run_all.py --full` to refit the models and repeat sampling. Outputs go to `output/`. The figure scripts omit video frames and map boundaries.

## Figure and table sources

- [Fig. 4](figure_data/Fig4/) shows prediction across scales (a), scene shares (b), features of curated local scenes (c), similarity across provinces (d) and focal activities for seven city indicators (e). Panels b–d use [Table S7](results/SI/). Stage 18 rebuilds Table S7 and the province-clustered 95% intervals in panel c.
- [Fig. S2](figure_data/FigS2/) shows the 75 multivariable comparisons. Stage 14 draws both figures.
- [Table S1A](results/SI/TableS1A_manual_review.csv) reports five-point ratings of initial outputs for 47 videos covering 512 scenes. The 59 reviews were averaged within videos, then across videos. Only aggregate means are released. The final categories were not independently validated.
- [Table S1B](results/SI/TableS1B_behavior_sensitivity.csv) compares original coding with all records. Run `python code/run_all.py --stages 01,15` to reproduce it.
- [Table S2](results/SI/TableS2_scene_form_validation.csv) reports classification on held-out blocks and provinces. The full-sample block rankings match the [Fig. 1d source data](figure_data/Fig1/Fig1d_equal_depth_element_present_sensitivity.csv).

Stage 12 and [its results](results/exploratory_tests.csv) are archived exploratory analyses excluded from the manuscript and the default full run.

## Study identifiers

Read IDs as strings. Join scenes to videos by `video_id`, and activities and elements to scenes by `scene_id`. Use `element_id` for dictionary lookups. Times are in seconds.

Each search record has a study ID. Equal `source_group` values identify repeated videos across searches. Blank values indicate unmatched records. [Douyin video IDs](data/douyin_video_ids.csv.gz) link 41,856 classified records to 37,894 distinct videos via `video_id`. The other 220 classified records have no match. Import both columns as text to preserve leading zeros and all 19 digits of each platform ID.
