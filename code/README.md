# 数据计算与绘图代码

本目录包含 Python 3.12.16 分析模块；计算输入为公开场景、环境、行为、街区及 `data/geography/` 结构化表。数据字段见 [data/README.md](../data/README.md)，模型及抽样输出字段见 [results/README.md](../results/README.md)，各图件输入字段见 [figure_data/README.md](../figure_data/README.md)。默认所有脚本从公开结构化表独立计算，不读取内部底表或本机路径，不调用 API、外部模型，也不需要网络。

| 文件 | 功能与输入 | 输出与形式 |
| --- | --- | --- |
| [00_rebuild_linked_data.py](00_rebuild_linked_data.py) | 从公开平表重建关联场景文件和规模汇总；校验 ID、外键和 265 项行为映射，按原始人物存在标志与行为角色取并集 | `data/scenes.jsonl.gz`、`data/dataset_summary.json` |
| [01_prepare_analysis.py](01_prepare_analysis.py) | 计算场景内七类环境的不同词项数量份额；行为表按场景、角色、功能去重并关联时长与街区 | `results/scene_environment_shares.csv`、`results/role_model_input.csv` |
| [02_descriptive.py](02_descriptive.py) | 计算场景和行为时长组成、元素暴露、集中度、类别重加权、省际 TVD、地理剖面及角色转移 | 图 1–3 的描述性输入；`results/` 中的排序、组成、集中度与转移分母；CSV 与 JSON |
| [03_role_models.py](03_role_models.py) | 从 `role_model_input.csv` 拟合角色分层 Logistic 模型，计算视频聚类系数、AME、标准化概率及场景对比 | Fig3b 的两个直接绘图 CSV；`results/` 的模型系数、概率、总体检验与成对对比 CSV |
| [04_scene_element_models.py](04_scene_element_models.py) | 从二元场景与元素矩阵计算均衡元素表示、等深度 Jaccard，以及街区外场景分类 | Fig1c–e 的 CSV；抽样设计、重复指标、街区划分、候选元素等 `results/` 文件 |
| [05_plot_figures.py](05_plot_figures.py) | 读取 `figure_data/` 中的 Fig1–3 直接数值输入（Fig2a 总体曲线与总体 Gini 另读取已有 `results/` 排名与集中度结果；Fig1b 省际网络使用现有省级节点坐标），生成定量复现图面板；非投稿版页级排版 | 16 组图件（PNG、PDF、SVG） |
| [06_build_geography_outcomes.py](06_build_geography_outcomes.py) | 从公开核心表重建 69 项街区结局、视频量控制与来源唯一敏感性表，并与发布 Y 表核对（可用时） | 输出目录下 `data/geography/Y_204.csv`、`Y_source_unique_204.csv`、`results/geography/outcome_builder_checks.json` |
| [07_geography_scale_comparison.py](07_geography_scale_comparison.py) | 三尺度平行向量（邻近 22／城市背景 5／省级背景 6）共同样本、wild bootstrap 全局检验和嵌套留省 Ridge 预测；`--source-unique` 使用来源唯一 Y | `results/geography/scale_*.csv/json(.gz)`；63 × 3 = 189 行尺度网格；`--source-unique` 写入 `source_unique/` |
| [08_geography_single_indicator.py](08_geography_single_indicator.py) | 每个指标与每个独立结局分别建模（含控制），保留全部模型、省聚类 CR1 推断、BH 与留省预测 | `results/geography/single_indicator_*.csv(.gz)/json`；2,453 项主检验与 197 项全局 q < 0.05 |
| [09_geography_sensitivity.py](09_geography_sensitivity.py) | 对 197 项主支持关联执行 1 km、来源唯一、省固定效应/等权、家族联合、跨尺度小控制、留省符号及 9,999 次 wild bootstrap 等敏感性检查 | `results/geography/sensitivity_*.csv/json`；84 项满足优先规则 |
| [10_geography_joint_prepare.py](10_geography_joint_prepare.py) | 准备三个联合模型系统（场景 4 结局、Gini 8 结局、行为 12 结局）的结局约束、候选对与共同样本 | `results/geography/joint/joint_model_specs.json`、候选/样本/约束清单 |
| [11_geography_joint_fit.py](11_geography_joint_fit.py) | 拟合三个联合分数响应系统并比较 75 项候选的单指标与联合系数/AME | `results/geography/joint/joint_*.csv/json`；75 项候选、7 项显著、1 项反转、6 项保留 |
| [12_geography_exploratory_dimensions.py](12_geography_exploratory_dimensions.py) | 对 12 个角色行为结局的七类地理维度块联合 Wald 检验，84 项作为一个独立 BH 检验族 | `results/geography/joint/exploratory_geographic_dimension_tests_84.csv` 与 manifest |
| [13_build_fig4_data.py](13_build_fig4_data.py) | 从公开结果和最终行为/场景表生成 Fig. 4 绘图输入：189 行尺度网格、75 项候选、80 条净效应、320 条分项及 80 行样本审计 | `figure_data/Fig4/` 7 个文件 |
| [14_plot_fig4.py](14_plot_fig4.py) | 从 `figure_data/Fig4/` 读取最终表绘制 Fig. 4 | `figures/Fig4.png`、`Fig4.pdf`、`Fig4.svg`（PNG 600 dpi）；支持 `--data-dir`、`--output` |
| [15_manual_review_summary.py](15_manual_review_summary.py) | 从受限人工复核导出表计算 SI Table S1 匿名汇总；原始复核底表不公开，必须显式传入受限路径 | `results/SI/TableS1_manual_review_summary.csv`、`TableS1_manual_review_notes.json` |
| [16_scene_form_sensitivity.py](16_scene_form_sensitivity.py) | S2 场景形式分类敏感性：A 全样本排序、B 仅训练集排序、C 留省、D 留省并清除共享来源视频；默认 100 次街区重复/10 次省级重复 | `results/S2_scene_form_validation/summary.csv`、`regions.csv` 及 fold/指标文件；支持 `--block-repeats`、`--province-repeats`、`--output` |
| [17_duplicate_video_sensitivity.py](17_duplicate_video_sensitivity.py) | 重复视频加权与排除未匹配视频的摘要敏感性；核对 222 个无来源编号视频与 220 个未匹配分类记录的关系 | `results/SI/duplicate_video_sensitivity.csv`、`duplicate_video_sensitivity_notes.json` |
| [18_prepare_figs1_nanning.py](18_prepare_figs1_nanning.py) | 校验/生成 Fig. S1 七条公开示例场景来源表；去掉内部出版许可列，核对场景形式、时间、元素、角色行为与灯笼长廊累计 6.9 秒 | `figure_data/FigS1/FigS1_Nanning_sources_public.csv`、`FigS1_validation.json` |
| [19_build_si_tables.py](19_build_si_tables.py) | 从公开结果生成 SI Tables S2–S6 展示表与清单（S1 由 15 生成） | `results/SI/TableS2–S6*.csv`、`SI_tables_manifest.json` |
| [behavior_classifier.py](behavior_classifier.py) | 本地文本行为分类器的可移植库：NFKC/空白规范化、标签解析、字符 TF-IDF、逐标签逻辑回归、多标签预测、指标和 artifact 读写 | 被训练/预测脚本导入；可写 `config/behavior_classifier.json` 所述模型 |
| [train_behavior_classifier.py](train_behavior_classifier.py) | 从用户提供的本地 CSV 重训同一文本分类器规格；拒绝把模型写入仓库，不联网、不调用 API | 本地 joblib 模型与可选摘要（仓外路径）；默认不自动运行官方训练 |
| [predict_behavior_classifier.py](predict_behavior_classifier.py) | 用本地训练好的 artifact 对动作文本 CSV 做多标签预测；无标签过阈值时返回 `信息不足待核验` | 含 `status`、`n_actions`、`actions`、`max_probability` 的 CSV |
| [run_all.py](run_all.py) | 统一入口：默认核心 01–05；`--full`、`--smoke`、`--figures-only`、`--verify`、`--stages`、`--out-dir`、`--output`、`--list-stages` | 按模式生成数值、图件和校验结果 |
| [99_validate_repository.py](99_validate_repository.py) | 从公开文件实算并核对样本量、图表验收点、SI 表、分类器配置、`scenes.jsonl.gz` 逐场景一致性及拟发布文件卫生（禁止缓存/密钥/本机路径/大文件；Git 仓库按已跟踪与未忽略新文件识别，无 `.git` 时忽略运行时缓存、默认绘图输出和虚拟环境） | 83 项检查；全部通过时退出 0 |
| [common.py](common.py) | 定义分类及配置，加载数据，计算累计暴露、Gini、组成、TVD 与稀疏二元矩阵 | 供 01–05 调用的共享 Python 函数 |
| [geo_common.py](geo_common.py) | 地理与 Fig. 4 模块共享的输入/输出、控制矩阵、OLS+省聚类 CR1 与结果目录规则 | 供 06–19 调用的共享 Python 函数 |
| [fractional.py](fractional.py) | 三个联合分数响应系统的拟合与诊断库 | 供 10–12 调用 |
| [README.md](README.md) | 模块关系、参数、计算定义及执行方式 | Markdown 文本 |

## 执行方式

工作目录为公开包根目录。以下命令使用 Bash 相对路径；Windows PowerShell 可将输出目录换为自定义路径。建议在独立输出目录运行，避免覆盖已发布结果：

```bash
python -m pip install -r requirements.txt
python code/run_all.py --verify
python code/run_all.py --out-dir ../landscape_repro_core
python code/run_all.py --full --out-dir ../landscape_repro_full
python code/run_all.py --smoke --out-dir ../landscape_smoke
python code/run_all.py --figures-only --out-dir ../landscape_figures
python code/run_all.py --stages 06,07,08,09,10,11,12,13,14,16,17,18,19 --out-dir ../landscape_geo
```

`run_all.py` 各模式：

| 命令参数 | 功能 |
| --- | --- |
| 默认 | 运行 01_prepare_analysis → 02_descriptive → 03_role_models → 04_scene_element_models → 05_plot_figures；输出到仓库根（或 `--out-dir` / `LANDSCAPE_OUTPUT_DIR`） |
| `--full` | 从公开结构化表完整复算：01–04、06–13、05、14、16（全量 100/10）、17、18、19 |
| `--smoke` | 约两分钟轻量全流程检查：05、13、14、16（1 次街区重复/1 次省级重复，写入独立 smoke 目录）、17、18、19；必须使用独立 `--out-dir` |
| `--figures-only` | 只运行 05 与 14，从已发布 `figure_data/` 绘制 Fig. 1–4 |
| `--verify` | 运行 99 校验器（按拟发布文件扫描，Git 目录识别已跟踪和未忽略新文件，兼容下载 ZIP 后无 `.git` 的目录；保留敏感文件检查） |
| `--stages LIST` | 按规范顺序运行逗号分隔的阶段号；16 使用全量默认；15 必须使用其自身受限参数单独运行 |
| `--out-dir PATH` | 独立输出根目录；输入优先从该目录读取、否则回退仓库根；绘图默认写入 `<out-dir>/figures` |
| `--output PATH` | 覆盖绘图输出目录，可与默认/`--full`/`--figures-only` 组合使用 |
| `--list-stages` | 列出阶段号与脚本名 |

单独模块参数：

```bash
python code/15_manual_review_summary.py --scene-review PATH --video-review PATH
python code/16_scene_form_sensitivity.py --block-repeats 1 --province-repeats 1 --output results/S2_scene_form_validation_smoke
python code/18_prepare_figs1_nanning.py                 # 校验 figure_data/FigS1 公开表
python code/18_prepare_figs1_nanning.py --source PATH    # 从受限工作副本重建公开投影
python code/train_behavior_classifier.py --input LOCAL.csv --output-model /path/outside/repo/model.joblib
python code/predict_behavior_classifier.py --model /path/outside/repo/model.joblib --input LOCAL.csv --output /path/outside/repo/pred.csv
```

分类器训练脚本只接受用户显式提供的本地文本 CSV，不下载官方训练数据、不联网、不写仓库；默认复现不需要运行它。所有数值和绘图脚本读取公开结构化表，运行时不需要模型服务凭据。CSV 输出使用带 BOM 的 UTF-8 编码，JSON 使用 UTF-8。

## 计算定义

环境份额为场景内某类不同元素数除以该场景不同元素总数，无元素场景的份额取零。回归观测为唯一 `(scene_id, role, function)` 组合。同一场景与角色可能对应两类功能记录。

角色模型分别拟合 focal 和 background，因变量 `is_media` 表示媒介导向功能，协方差按研究视频编号聚类。每个环境模型仅包含一类环境份额，并调整 S2–S4 场景哑变量与 `ln(1 + duration_seconds)`。环境 AME 为局部平均边际导数乘 0.10。场景模型以 S1 为参照，标准化概率平均于该角色全部观测的对数时长分布；场景偏差的参照为四类标准化概率的等权均值。各角色六个场景对比分别执行 Holm 校正。

场景分类使用元素存在的二元稀疏矩阵。合格街区四类场景数量保持一致，每类街区配额上限为 50；训练与测试按街区划分。暴露排序来自整个公开语料。分类器为 SGD Logistic，L2 penalty，`alpha=1e-5`，`max_iter=300`，`tol=1e-4`，`average=True`。分类种子为 `classifier_seed + repeat`，repeat 从 1 开始。`chance_corrected_f1_recovery` 为 `(当前 macro_f1 − 0.25) / (同次完整词表 macro_f1 − 0.25)`。

均衡元素表示使用 `representation_seed + repeat`，repeat 从 0 开始。出现比例比较四类等量抽样；log2 比值比较当前类与其余三类合并，出现次数加 0.5 平滑。Jaccard 抽样使用一个由 `rarefaction_seed` 初始化的生成器，重复区间为经验第 2.5–97.5 百分位数。

行为时长组成按角色与行为条目的场景时长加权；计数型功能组成按角色与行为原始记录计算。行为转移连接同一视频内相邻角色观测中的状态集合；每个集合对贡献总权重 1，汇总六类后按起点行归一化。

### 地理、Fig. 4 与 SI 计算

- **结局构造（06）**：从最终公开场景、环境、行为和视频表构造街区级场景形式、环境构成/集中度/内部 H80/Gini/FDI、角色行为与功能份额、自延续概率、角色差等 69 个定义；按 `controls` 字段生成视频量控制；缺失保留。`Y_source_unique_204.csv` 对跨街区重复来源视频去重后重算，用于敏感性。
- **三尺度比较（07）**：对每个独立结局分别拟合 `controls + 邻近环境`、`controls + 城市背景`、`controls + 省级背景` 三个平行向量（不把三层指标合并为一个主模型）。同一结局三层使用共同完整样本，要求 n ≥ 100 且省数 ≥ 20；共同核心样本与可用性由 `scale_protocol.json` 和缺失模式决定。组整体推断使用 9,999 次省 wild bootstrap（HC2 零残差、partial R² 统计量），在 189 个不同 Y × 3 层检验内 BH 校正得到 `q_layer_global`。留省预测使用 Ridge（λ = 0, 0.1, 1, 10, 100, 1,000；视频量控制与截距不惩罚），内层 5 折按省分组，标准化等所有预处理仅在训练折估计；外层留一省并比较同一留出省上的视频量控制基线。`province_equal` 等误差按先省内平均再省间等权的口径输出；预测增益与系数显著性分开报告。
- **单指标（08）**：每个预测指标分别与结局建模，控制字段由结局定义指定；数值指标标准化，分类形态以 `linear_path` 为参照并输出 `shape_street_network`/`shape_node_cluster` 两对比（2 df 联合检验）。推理为省聚类 CR1、t(G−1) 区间；主检验族为 `panel=own_available` 的所有独立结局 × 指标对，共 2,453 项，全局 BH 得 `q_global`，并保留 `q_BY`、`q_within_X`、`q_within_Y` 及留省预测增益。`single_indicator_unrun.csv` 记录不满足样本/秩/支持门槛而未运行的检验及原因。
- **敏感性（09）**：对 197 项主支持关联逐项执行 1 km 半径（适用时）、来源唯一 Y、省固定效应（邻近/城市层）、省等权、同家族联合模型、跨尺度小控制、留省符号一致性与 9,999 次 studentized wild bootstrap 检查。`sensitivity_priority.csv` 的 84 项同时满足来源唯一、家族联合、跨尺度小控制、半径（适用时）、留省符号 ≥ 0.9、留省预测增益 > 0、wild p < 0.05、跨尺度 VIF ≤ 10 且有效省杠杆 ≥ 10；`sensitivity_unrun.csv` 列出未运行项及原因。该 84 项是敏感性优先级，不是新的独立发现，也与后面的 84 项探索性联合检验分开。
- **联合模型（10–11）**：预先按结局域构造三个联合分数响应系统（场景 4 结局、Gini 8 结局、行为 12 结局）；候选对从全局主支持关联与预设预测变量/结局筛出并区分 core/priority；对 75 项候选比较单指标与联合模型系数、AME、区间及全局 BH q。75 项中 7 项联合系数 `q_joint_global < 0.05`，1 项符号反转，保留同向且显著的 6 项（场景 3、Gini 3、行为 0）；S6 同时给出反转行。联合模型拟合容差 1e-9、seed 20261124，系数 q 值、AME 及 AME 区间分列。
- **探索性维度（12）**：对 12 个角色行为结局的七类地理维度块做联合 Wald 检验，共 84 项，另作一个独立 BH 检验族并写入 `exploratory_geographic_dimension_tests_84.csv`；不得与单指标敏感性 84 项混为同一检验族。焦点数字生产联合检验 P = 0.0016，q = 0.045。
- **Fig. 4（13–14）**：从公开 `scale_comparison.csv`、`single_indicator_all.csv`、`morphology_contrasts.csv`、`joint_candidate_univariate_vs_joint.csv` 和最终 `behaviors.csv`/`scenes.csv` 构造 189 行尺度网格（63 独立结局 × 3 层）、75 项候选展示状态、80 条净效应（40 个预测指标/形态对比 × 2 个角色功能结局）、320 条相加分解分项（focal 为 Digital production/Performance/Other 3 项，background 为 Consumption/Social interaction/Rest/Movement/Other 5 项）及 80 行样本审计。净效应与分项使用同一样本、同一控制、同一分母，逐项核对加总误差 < 1e-8。
- **S2 与重复视频（16–17）**：16 从公开场景、环境、视频表计算 A–D 四类检验，默认 100 次街区重复/10 次省级重复，另支持 1/1 轻量检查。17 定义 `duplicate_weighted`（按街区内同 `source_video_id` 记录数除以时长权重）、`exclude_unmatched`（去除无来源编号视频场景）与 `base` 三种口径，核对 222 个缺少来源编号视频中 220 个有分类场景、2 个无场景行，因此排除 220 或 222 得到相同摘要。
- **SI 表（15、18、19）**：15 只汇总受限人工复核导出，按有效复核人过滤及边界/场景字段计算；18 只投影/校验 Fig. S1 公开七行表并核对灯笼长廊累计 6.9 秒；19 从公开结果生成 Table S2–S6 的 SI 展示格式（S4 15 个展示结局 + 2 行汇总；S6 固定顺序 6 保留 + 1 反转；份额类乘 100 为百分点、Gini 不乘 100；负号使用 U+2212；q 显示位数按 SI 规则处理）。

## 共享函数及参数

| 函数 | 参数与含义 | 返回内容 |
| --- | --- | --- |
| `common.read(path, **kw)` | path 为包内 CSV 路径，kw 为 pandas 读取选项 | DataFrame |
| `common.save(df, path, index=False)` | df 为结果表，path 为包内目标路径，index 控制索引输出 | 写入 UTF-8 BOM CSV |
| `common.load()` | 读取核心公开表并检查结构约束 | 场景、环境、行为、街区四个 DataFrame |
| `common.enrich(d, s, blocks)` | d 为环境或行为记录，s 为场景表，blocks 为街区表 | 关联视频、场景形式、时间及省份的表 |
| `common.rank(e)` | e 为含场景持续时间的元素关联表 | 累计暴露排序、单项份额及累计份额 |
| `common.n_features(r, q)` | r 为暴露排序，q 为累计暴露阈值 | 达到阈值的最小词项数 |
| `common.gini(x)` | x 为非负暴露量向量 | Gini 系数 |
| `common.composition(d, group, key, columns)` | 按 group 分组，key 为组成类别，columns 指定列顺序 | 时长归一化组成矩阵 |
| `common.pairs(p, domain)` | p 为省份组成矩阵，domain 标识比较域 | 无序省份对 TVD 与相似度表 |
| `common.edges(p, nearest=2, farthest=1)` | p 为完整省际比较表；nearest、farthest 分别为每省保留的最近与最远邻居数 | 合并并去重的展示连线；Fig1b 为 2/2，Fig2c 为 2/1，Fig3d 为 1/1 |
| `common.matrix(s, e, r)` | s 为场景表，e 为元素关联，r 为暴露排序 | 行为场景、列为环境元素的二元 CSR 稀疏矩阵 |
| `geo_common.geo_source_path(name)` | 优先读输出目录下生成的 `data/geography/name`，否则读仓库 `data/geography/` | 输入路径 |
| `geo_common.read(name, **kw)` / `read_json(name)` | 读取地理输入表/JSON，ID 按字符串 | DataFrame / 对象 |
| `geo_common.read_result(name)` | 优先读输出目录 `results/geography/name`，否则回退仓库发布结果 | DataFrame |
| `geo_common.result_dir(*parts)` / `save` / `save_json` | 在输出目录创建地理结果子目录并按 UTF-8 BOM/JSON 写出 | 路径 |
| `geo_common.controls(rr)` / `control_matrix(q, rr)` | 从结局定义的 `controls` 解析视频量控制列并构造截距 + log1p 控制矩阵 | 列表 / 数组 |
| `geo_common.fit(q, terms, rr, weights=None, fe=False)` | 标准化 terms 后的 OLS，省聚类 CR1 协方差、t(G−1) 区间、R²/adjusted R² 与省固定效应 | 拟合字典 |

ROOT 为脚本所在包的根目录；`common.CONFIG` 来自 `config/analysis.json`。SCENES、CATEGORIES、BEHAVIORS 的类别顺序与公开分类字典一致。`run_all.py` 通过 `--out-dir` 或 `LANDSCAPE_OUTPUT_DIR` 设置输出根目录，并在各子进程中继承。

## 图件形式

PNG 为栅格图（Fig1–3 为 300 dpi，Fig4 为 600 dpi）；PDF 为矢量文档；SVG 为可编辑矢量图。文件名由图号与定量内容组成，例如 `Fig1d_classifier.png`、`Fig3b_adjusted_associations.pdf`、`Fig4.png` / `Fig4.pdf` / `Fig4.svg`。图面板根据公开数值表生成，视频示例画面和行政边界图形另需对应图形素材。跨平台字体嵌入可能造成 PDF 字节差异，但图件数值内容一致。

Jaccard 抽样使用全部已分类场景，包括没有公开环境元素的场景。合格街区四类场景数均至少为最大深度 20；场景抽样无放回，环境集合并集为空时该街区对相似度取 0。分母为全部合格街区的无序对数。实际街区设计见 `results/rarefaction_block_design.csv`。

省际行为 TVD 由六类行为的省级时长组成计算；四种角色与功能组合另存为组成表。省级 focal 媒介导向节点值为省内街区时长份额的等权均值。分类曲线使用 `accuracy_mean`、`macro_f1_mean` 作为线条，使用 `q025–q975` 作为区间。
