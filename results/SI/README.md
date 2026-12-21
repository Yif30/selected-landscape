# SI 支持表与敏感性汇总

本目录提供 SI Tables S1–S6 的公开支持表、生成清单和重复视频敏感性汇总。所有展示表从公开结果派生；Table S1 仅提供匿名汇总，个体复核记录、原始导出表及受限路径不公开。

| 文件 | 对应 SI/用途 | 生成脚本/来源 | 形式 |
| --- | --- | --- | --- |
| [TableS1_manual_review_summary.csv](TableS1_manual_review_summary.csv) | SI Table S1：人工复核各字段的判定正确率、一致率与 Cohen's κ | `code/15_manual_review_summary.py`（受限复核导出，仅汇总输出） | CSV（7 行） |
| [TableS1_manual_review_notes.json](TableS1_manual_review_notes.json) | S1 覆盖量：400 视频、40 街区、4,595 场景位置、9,190 次有效评分；环境元素 precision/recall/F1 与边界偏移说明 | `code/15_manual_review_summary.py` | JSON |
| [TableS2_scene_form_validation.csv](TableS2_scene_form_validation.csv) | SI Table S2：A 全样本排序、B 仅训练集排序、C 留省、D 留省并清除共享来源视频，在 50/80/95/100% 暴露阈值（B–D 为 80/100%）下的 macro-F1 与保留增益 | `code/16_scene_form_sensitivity.py` / `results/S2_scene_form_validation/summary.csv` | CSV（10 行） |
| [TableS3_geography_indicator_groups.csv](TableS3_geography_indicator_groups.csv) | SI Table S3：13 个指标分组及来源定义、街区数、预测指标数、组成字段 | `data/geography/geography_indicator_groups.csv` | CSV（13 行） |
| [TableS4_scale_comparison_display.csv](TableS4_scale_comparison_display.csv) | SI Table S4：15 个展示结局的邻近/城市/省级留省预测 R²% 与层内全局 q，外加两行汇总（最优层计数 38/18/7，首个优于基线计数 30/6/3） | `code/19_build_si_tables.py` 从 `results/geography/scale_comparison.csv` 派生 | CSV（17 行） |
| [TableS5_joint_model_candidates_summary.csv](TableS5_joint_model_candidates_summary.csv) | SI Table S5：三个联合模型系统的结局数、预测变量数、街区数、省数、候选对数、优先对数、城市数 | `code/19_build_si_tables.py` 从 `results/geography/joint/joint_model_specs.json` 派生 | CSV（3 行） |
| [TableS6_joint_retained_and_reversed.csv](TableS6_joint_retained_and_reversed.csv) | SI Table S6：6 项保留 + 1 项显著反转的联合模型 AME、区间、q 与状态 | `code/19_build_si_tables.py` 从 `results/geography/joint/joint_candidate_univariate_vs_joint.csv` 派生 | CSV（7 行） |
| [duplicate_video_sensitivity.csv](duplicate_video_sensitivity.csv) | 重复视频与未匹配视频敏感性：base / duplicate_weighted / exclude_unmatched 三口径的 S2 份额、top80 元素数与份额、排除场景/时长及审计数 | `code/17_duplicate_video_sensitivity.py` | CSV（22 行） |
| [duplicate_video_sensitivity_notes.json](duplicate_video_sensitivity_notes.json) | 上述三口径定义、缺失来源视频分组审计与解释 | `code/17_duplicate_video_sensitivity.py` | JSON |
| [SI_tables_manifest.json](SI_tables_manifest.json) | Tables S2–S6 行数、来源、显示统计与说明；注明 S1 独立由受限导出生成 | `code/19_build_si_tables.py` | JSON |

## 关键口径与数值

- **Table S1**：七行字段为 `field, judged_correct_pct, agreement_pct, cohen_kappa, n_ratings, n_positions`。覆盖 400 个视频、40 街区、4,595 个场景位置与 9,190 次有效场景评分（每视频 2 名有效复核人，800 次视频评分；含 53 个视频/630 次第三次复核）。环境元素 precision 73.34%、recall 70.54%、F1 70.57%；被标记边界不正确 1,108 次，平均绝对边界偏移 1.12 秒。复核评价的是初始场景描述与边界，不是最终分类准确率；原始个体导出含复核人/标题/路径，不公开、严禁倒推构造；公开包不包含逐条复核底表，因此公开仓库仅能核对到匿名汇总层，未据汇总重建个体记录。
- **Table S2**：10 行展示。全样本排序（A）在 80% 暴露时 macro-F1 0.480、保留超机会增益 99.8%；50% 0.444（84.1%）、95% 0.479（99.5%）、100% 0.481（100%）；仅训练集排序（B）80% 0.479（99.4%）；留省（C）80% 0.481（100.3%）、100% 0.481（100%）；留省清除共享来源视频（D）80% 0.480（99.6%）、100% 0.482（100%）。显示格式：macro-F1 三位小数、保留增益百分比一位小数。
- **Table S4 与尺度比较输入**：`results/geography/scale_comparison.csv` 的 63 独立结局 × 3 层完整网格；S4 选择 15 个代表结局展示，`neighborhood_pct/city_pct/province_pct` 为留省预测 R² 相对控制基线改进的百分比（正/负），q 为层内全局 wild bootstrap BH q。汇总行显示 63 结局中最优预测层计数和首个高于基线计数。
- **Table S5 与 Table S6**：联合系统以 `joint_candidate_univariate_vs_joint.csv` 为来源；S6 `estimate/ci_low/ci_high` 为每 1 SD 预测变量的 AME，份额类结局乘 100 后为百分点，Gini 类不乘 100（原始 Gini 单位）。`q` 为 `q_joint_global`；`status_display_en` 标记 `retained` 或 `reversed_after_conditioning`。S6 保留全部 7 行（6 保留 + 1 反转），不删反转行。
- **重复视频敏感性**：base S2 时长份额 67.1302%（显示 67.1%），duplicate-weighted 67.1915%（67.2%），exclude-unmatched 67.0660%（67.1%）；top80 元素数依次 1,623 / 1,616 / 1,624（唯一元素 42,874 / 42,874 / 42,781，前 80% 占词表 3.8%）；排除 2,506 个场景、16,578.1 秒。222 个无 `source_video_id` 的视频中 220 个有分类场景、2 个无场景行，故排除 220 或 222 摘要相同。

## CI 字段与显示格式

Table S4/S6 的展示字符串使用 SI 定稿规则：非负效应前加 `+`，负号使用 U+2212（`−`），区间以 `[low, high]` 展示；Table S4 q 保留三位小数（< 0.01 保留四位），Table S6 q 保留四位小数；数值列另保留原始精度供复算。Table S2 的 `macro_f1_display` 与 `gain_retained_display` 为展示字符串，原始数值列保留在相邻列。
