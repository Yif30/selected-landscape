# Selected landscapes in short-video representations of urban places

Review materials for 204 street blocks in China.

- [Figures 1–4](figure_data/) · [Supplementary tables and Fig. S1](results/SI/) · [Geographic tests](results/)
- [Study data](data/) · [Coding dictionaries](dictionaries/) · [Chinese prompt templates](prompts/)

## Reproduce the results

Use Python 3.12 from the repository root. The scripts read compressed CSVs directly.

```sh
python -m pip install -r requirements.txt
python code/run_all.py --verify
python code/run_all.py --figures-only
```

Run `python code/run_all.py --stages 18` to reproduce Table S7 alone. Run `python code/run_all.py --full` to refit models and repeat sampling. Outputs go to `output/`. Table S1 contains aggregate reviewer ratings. Plots omit video frames and map boundaries.

## Study identifiers

Read IDs as strings. Join scenes to videos by `video_id`, and activities and elements to scenes by `scene_id`. Use `element_id` for dictionary lookups. Times are in seconds.

Each search record has a study ID. Equal `source_group` values identify repeated videos across searches. Blank values indicate unmatched records. [Douyin video IDs](data/douyin_video_ids.csv.gz) link 41,856 classified records to 37,894 distinct videos via `video_id`. The other 220 classified records have no match. Import both columns as text to preserve leading zeros and all 19 digits of each platform ID.
