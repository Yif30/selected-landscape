# 分析配置

本目录保存统计计算的随机种子、重复次数、抽样配额、词表阈值、并行参数以及本地文本行为分类器的冻结配置。`analysis.json` 由 `code/common.py` 读取；`behavior_classifier.json` 由 `code/train_behavior_classifier.py`、`code/predict_behavior_classifier.py` 与 `code/behavior_classifier.py` 作为文档化配置引用，不包含模型权重或 API 信息。改变配置后重新运行相应计算模块即可形成对应的数值结果。

| 文件 | 用途 | 内容形式 |
| --- | --- | --- |
| [analysis.json](analysis.json) | 分类、元素表示及等深度相似度计算的参数 | 单个 UTF-8 JSON 对象 |
| [behavior_classifier.json](behavior_classifier.json) | 本地字符 TF-IDF 文本分类器的预处理、特征、逻辑回归、标签、阈值、训练拆分、评估与补编汇总 | 单个 UTF-8 JSON 对象 |
| [README.md](README.md) | 参数含义及随机抽样规则 | Markdown 文本 |

## analysis.json 字段

| 字段 | 类型与当前值 | 含义 |
| --- | --- | --- |
| `classifier_repeats` | 整数，100 | 场景分类的重复抽样与训练次数 |
| `classifier_seed` | 整数，20260916 | 分类抽样及分类器随机种子基数，第 r 次使用基数 + r，r 为 1–100 |
| `classifier_cap_per_form` | 整数，50 | 每个合格街区每类场景的抽样数量上限，同时用于均衡元素表示 |
| `train_block_share` | 数值，0.8 | 训练街区份额，训练街区数为 floor(份额 × 合格街区数)，其余街区进入测试集 |
| `thresholds` | 数值数组，0–1 | 嵌套环境词表的目标累计暴露份额，每个阈值对应达到该份额的最小词表 |
| `representation_repeats` | 整数，100 | 四类场景均衡抽样的元素出现比例与优势稳定性重复次数 |
| `representation_seed` | 整数，20290916 | 元素表示抽样种子基数，第 r 次使用基数 + r，r 从 0 开始 |
| `rarefaction_repeats` | 整数，50 | 街区元素集合等深度 Jaccard 相似度的重复次数 |
| `rarefaction_seed` | 整数，20260903 | Jaccard 抽样随机数生成器的初始种子，同一生成器依次产生全部抽样 |
| `rarefaction_depths` | 整数数组，[2, 5, 10, 15, 20] | 每个街区每类场景抽取的场景数量，使用同一组满足最大深度的合格街区 |
| `jobs` | 整数，4 | 同一次分类重复中，各词表阈值模型的并行线程数 |

thresholds 当前为 [0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.975, 0.99, 1.0]。阈值 1.0 使用完整环境词表。抽样限于含至少一个公开环境元素的场景，四类场景数量在每个街区内保持一致。

实际合格街区数、训练测试数量及重复设计见 [results/resampling_design.json](../results/resampling_design.json)，字段定义见 [results/README.md](../results/README.md)。

## behavior_classifier.json 字段

该 JSON 记录最终行为表补编所用本地文本分类器的冻结规格、训练验证测试拆分、评估参照与补编汇总；不包含原始文本、逐条划分、模型文件或任何服务地址/密钥。

| 字段路径 | 当前取值/含义 |
| --- | --- |
| `model_name` | `local_char_tfidf_ovr_logistic_v0` |
| `role_in_analysis` | 仅用于对缺少可用既有标签的候选角色描述补编行为标签；非视觉模型，不用于 500 条 Qwen4-Max 对照 |
| `text_preprocessing` | NFKC 规范化、空白折叠为单个 ASCII 空格并去首尾空白；训练与预测均通过 `normalize_text` 处理 |
| `features` | 字符级 `TfidfVectorizer`，1–4 gram，`min_df=2`，`max_features=60000`，`sublinear_tf=true`，`lowercase=false`，`dtype=float32`；仅使用动作文本 |
| `classifier` | 逐标签 One-vs-rest `LogisticRegression`，`solver=liblinear`，`C=2.0`，`max_iter=100`，`tol=0.001`，`random_state=20261218` |
| `labels` | 交叉表 265 个 `(behavior_code, behavior_subtype)` 标签；训练正例不少于 2 的 125 个标签拟合模型，其余 140 个不拟合 |
| `threshold` | 验证集选择的阈值 0.30；网格为 0.10–0.60（步长 0.05，共 11 点）；预测保留概率 ≥ 阈值的所有标签；无标签达到阈值时状态为 `信息不足待核验` 且强制不产生动作 |
| `training_and_split` | 清洗既有编码并剔除同角色同文本矛盾组与 blind-400 泄漏后，按来源视频/文本连通分量分组拆分，记录级 216,015 / 51,182 / 44,555，来源组 26,541 / 3,988 / 5,614，视频 29,103 / 4,561 / 6,132；三组间来源组、视频和精确文本重叠均为 0 |
| `evaluation_for_reference` | 在既有编码保留行上的一致性评估（非人工真值），标签对/一级行为/功能三级 micro-F1 及分角色指标；详细汇总在 `results/classification/` |
| `backfill_summary` | 238,679 条候选描述任务中 182,060 条产生 237,247 条多标签记录，56,619 条无标签达到阈值 |
| `final_behavior_table_provenance` | 361,666 初始行为行减 669 重复、573 证据冲突、667 角色不明得 359,757 条既有编码，加 237,247 条补编得 597,004 条最终记录；来源逐条记录在 `data/behavior_sources.csv.gz` |
| `artifacts` | 不发布训练模型文件；默认复现从最终公开结构化表开始 |
| `language_model_stages` | Qwen3-VL-Plus 初始视频识别、Qwen3-Max 归并分类；Qwen4-Max 的 500 条对照仅作比较、未替换标签；仓库不含 API 地址、密钥或调用脚本 |

特征与分类器说明、聚合评估和阈值网格见 [results/classification/README.md](../results/classification/README.md)；训练/预测代码接口见 [code/README.md](../code/README.md)。
