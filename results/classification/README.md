# 本地文本行为分类器评估与补编汇总

本目录包含最终行为表补编所用本地字符 TF-IDF 多标签分类器的冻结配置摘要、训练拆分、预测补编和验证网格。所有文件仅含聚合信息，不含原始动作文本、逐条记录划分、人物/地点信息或模型权重。模型规格与冻结参数见 [config/behavior_classifier.json](../../config/behavior_classifier.json)。

| 文件 | 内容 | 形式 |
| --- | --- | --- |
| [split_summary.json](split_summary.json) | 数据清洗、矛盾文本组剔除、blind-400 泄漏移除、216,015 / 51,182 / 44,555 拆分、来源组/视频/角色/场景形式计数与零重叠检查 | JSON |
| [prediction_summary.json](prediction_summary.json) | 238,679 条候选描述任务（inventory 238,628 + optional conflict 51）的补编状态、动作行数、唯一 cache key 与规范变更计数 | JSON |
| [model_evaluation_summary.json](model_evaluation_summary.json) | 在既有编码保留行上的验证/测试聚合评估（标签对、六类代码、两类功能及分角色；一致度而非人工准确率） | JSON |
| [threshold_grid_validation.csv](threshold_grid_validation.csv) | 验证集 0.10–0.60（步长 0.05，11 点）的 micro/macro F1、精确率/召回、exact match、平均预测动作数与综合分 | CSV |
| [README.md](README.md) | 文件、字段与模型规格说明 | Markdown 文本 |

## 模型规格与评估口径

- 预处理：NFKC 规范化；连续空白折叠为一个 ASCII 空格并去首尾空白。训练与预测均先规范化再向量化。
- 特征：仅动作文本；字符级 `TfidfVectorizer`，1–4 gram，`min_df=2`，最多 60,000 特征，`sublinear_tf=true`，`lowercase=false`，`dtype=float32`；不使用角色、场景、街区或行为代码特征。
- 分类器：逐标签 One-vs-rest `LogisticRegression(solver=liblinear, C=2.0, max_iter=100, tol=1e-3, random_state=20261218)`；训练集正例至少 2 个才拟合该标签，265 个交叉表标签中 125 个拟合、140 个未拟合。阈值 0.30，所有概率 ≥ 阈值的标签均输出；无标签过阈值时返回 `信息不足待核验` 且无强制动作。功能由冻结的 `(behavior_code, behavior_subtype)` 交叉表直接确定。
- 拆分：先排除同角色同文本矛盾组（3,621 组 / 20,762 行）及 blind-400 泄漏（按来源组/视频/场景/精确文本移除），可用 311,752 行；按来源视频（缺失时研究视频）组成连通分量分组，三组间来源组、视频和精确文本重叠均为 0。实际拆分 216,015 / 51,182 / 44,555 行，来源组 26,541 / 3,988 / 5,614，视频 29,103 / 4,561 / 6,132。
- 评估参照：既有编码保留行上的标签一致度（不是人工真值准确率）。验证集（51,182 行）标签对 micro-F1 0.6871、macro-F1 0.1073、exact match 0.5236；测试集（44,555 行）标签对 micro-F1 0.6436、六类代码 0.8155、两类功能 0.8777，exact match 分别为 0.4674 / 0.7182 / 0.8036。阈值网格中 0.30 的综合分最高（0.3972）。`model_evaluation_summary.json` 另含分角色 focal/background 的同一组指标；按标签的逐项 precision/recall/F1 不公开。
- 补编：238,679 条候选任务中 182,060 条产生 237,247 条多标签动作行（background 148,766 任务、focal 33,294 任务产生行为；56,619 条为信息不足待核验），另有唯一 cache key 维度 121,538 个有行为、36,511 个信息不足、159,264 条唯一动作行。最终 597,004 条行为 = 359,757 条既有编码（361,666 − 669 重复 − 573 证据冲突 − 667 角色不明）+ 237,247 条补编；逐条来源见 `data/behavior_sources.csv.gz`。

## 拆分字段

`split_summary.json` 顶层字段：`seed=20261218`；`contradiction` 记录清洗记录数、同角色/任意角色文本组数与矛盾组剔除行数；`blind_leak_removal` 记录移除的来源组/视频/场景/精确文本数；`available_records`、`available_unique_role_text`、`available_unique_text`；`split_records`、`split_source_groups`、`split_videos` 各含 train/val/test；`split_role` 为各拆分中 focal/background 行数；`split_scene_form` 为各拆分中 S1–S4 行数；`overlap_checks_zero` 为 9 个重叠检查（均为 0）；`crosswalk_pairs_total=265`、`label_pairs_with_training_examples=255`、`label_pairs_zero_examples`（10 个 0 例标签）、`label_pairs_lt5=174`、`label_pairs_ge20=43`、`multi_action_records=14,267`、`multi_action_share=0.04576`。`note` 明确原始文本和记录级训练数据不公开。

`prediction_summary.json` 字段：`text_preprocessing` 说明 NFKC + 空白折叠 + strip 在保存的 vectorizer 变换前应用；`predicted_unique_cache_keys`（158,049）及规范/任务行中文本变化数；`inventory_tasks_total`（238,628）、`conflict123_optional_tasks`（51）、`all_original_tasks`（238,679）；`predicted_status_counts_unique` 与 `predicted_status_counts_tasks` 分别为有行为/信息不足计数；`multi_action_cache_keys`（34,580）与 `multi_action_task_rows`（50,160）；`by_role_tasks` 为角色 × 状态计数；`threshold=0.3`；`note` 说明仅聚合、无原始文本。

`model_evaluation_summary.json` 字段：`model_name`、`feature_text_only`、`features`、`classifier`、`seed`、`labels_total_crosswalk`、`labels_with_model_fitted`、`labels_not_fitted_lt2_positive`、`chosen_threshold`、`validation_metrics_pair_level`、`test_metrics_pair_level`、`test_metrics_code_level`、`test_metrics_function_level`、`test_metrics_by_role`（focal/background 各含 pair/code/function 指标）、`notes`、`evaluation_reference`、`threshold_grid_file`、`label_metric_disclosure`。每个指标对象含 `n`、`exact_match`、`micro_precision`、`micro_recall`、`micro_f1`、`macro_precision`、`macro_recall`、`macro_f1`、`labels_with_support_or_pred`、`multi_action_true_n`、`multi_action_all_true_recalled_rate`、`multi_action_any_true_recalled_rate`、`predicted_extra_actions_total`。

## 代码与复现

`code/train_behavior_classifier.py` 与 `code/predict_behavior_classifier.py` 提供可移植的训练/预测接口，但官方训练文本和模型文件不随仓库发布；`code/behavior_classifier.py` 实现统一规范化、标签解析、TF-IDF/逻辑回归、阈值预测、指标与 artifact 读写。默认数值复现从最终公开表开始，不需要训练模型或调用外部模型。Qwen3-VL-Plus 用于初始视频识别，Qwen3-Max 用于归并分类；Qwen4-Max 的 500 条去标识化文本编码对照（P6）仅作一致性比较，未替换最终表标签，也不用于补编。
