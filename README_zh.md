# 场景研究数据与代码

对应研究题目：Selected landscapes in short-video representations of urban places。

公开数据包括视频清单、街区信息、场景表、环境元素表、人物行为表、行为来源表，以及同时包含 scene、environment、behavior 的压缩场景文件；地理分析输入位于 `data/geography/`。图 1–4 的直接绘图数据及图 S1 公开来源表位于 `figure_data/`；计算代码位于 `code/`；提示词位于 `prompts/`。

| 数据 | 文件 | 数据单位 |
| --- | --- | --- |
| 视频清单 | `data/videos.csv` | 街区检索或归档中的研究视频记录 |
| 街区信息 | `data/blocks.csv` | 采样街区 |
| 场景数据 | `data/scenes.csv` | 视频内场景 |
| 环境数据 | `data/environment.csv` | 场景与环境元素的唯一关联 |
| 行为数据 | `data/behaviors.csv` | 角色与行为记录 |
| 行为来源 | `data/behavior_sources.csv.gz` | 每条行为记录的来源类别与细节 |
| 完整场景记录 | `data/scenes.jsonl.gz` | 按场景关联的环境与行为 |
| 地理输入 | `data/geography/` | 街区指标、结局、控制变量、尺度规则与重复定义 |
| 分类与字段定义 | `dictionaries/` | 分类定义、元素类别、行为功能及字段说明 |
| 绘图数据 | `figure_data/Fig1–Fig4/`、`figure_data/FigS1/` | 图件直接数值输入及图 S1 公开来源表 |

研究视频编号由街区编号和街区内视频序号组成，同一平台视频可能出现在不同街区的检索结果中。统计分析保留这些检索记录的独立研究编号。平台视频编号、研究视频编号、街区编号均按文本读取，避免长整数截断和前导零丢失。

场景分类采用 S1–S4；环境分类采用文中的七类物理环境定义；行为采用六类行为及两类功能。行为功能由一级行为与二级行为的组合确定，完整映射保存在 `behavior_subtype_function.csv`。环境词项通过最终元素字典确定类别，人物词项、移动个人物件及缺少物理环境归属的词项不属于环境词汇范围。

核心样本包含 204 个街区和 31 个省级地区：检索记录 45,582，合并记录 45,804，有结构描述 42,344，有分类场景 42,076；其中 41,856 条匹配 37,894 个不同平台视频，220 条未匹配。场景 459,487 个，累计 3,233,179.2 秒（898.1 小时），场景—元素唯一关联 1,064,105 条，独立环境元素 42,874 种，覆盖 80% 暴露的前 1,623 种元素占词表的 3.8%。最终行为表 597,004 条，其中既有编码 359,757 条、本地文本分类器补编 237,247 条；238,679 条待补描述中 182,060 条产生行为记录、56,619 条无超过阈值的标签。`data/behavior_sources.csv.gz` 逐条记录来源类别与细节。

行为表来源与本地文本分类器的配置、评估拆分和汇总见 `results/classification/`：字符 TF-IDF（1–4 gram，`min_df=2`，最多 60,000 特征，`sublinear_tf`）与逐标签逻辑回归，阈值 0.30，265 个标签中 125 个拟合；训练/验证/测试行为行 216,015 / 51,182 / 44,555，测试集标签对/一级行为/功能 micro-F1 为 0.644 / 0.815 / 0.878（对既有编码的一致度，不是人工真值准确率）。原始动作文本、逐条划分和模型文件不公开；默认复现从最终结构化表开始，不调用外部模型或接口。

地理分析包含 39 项建模指标（33 项尺度预测指标：邻近 22、城市背景 5、省级背景 6；另 6 项单指标或类别变量）、4 项未建模的证据门槛字段、69 项结局定义（63 项独立结局及 6 项有依据的别名）、204 街区 X 表、500 m/1,000 m 两口径的 408 行 X 表、Y 表及按来源视频去重的敏感性 Y 表。缺失值保留为缺失，不作为零填补。三尺度平行模型、留省预测、单指标检验（2,453 项主检验中 197 项全局 BH q < 0.05，84 项满足敏感性优先规则）、75 项联合候选（18/8/49；7 项显著、1 项反转、保留 6 项）和另列的 84 项探索性联合检验（焦点数字生产 P = 0.0016，q = 0.045）均由公开表计算。

SI 表 S1–S6 的支持表及脚本索引见 `results/SI/README.md`；S1 仅公开匿名汇总，不公开个体评分底表。S2 全量归档结果位于 `results/S2_scene_form_validation/`，脚本默认全量（100 次街区重复/10 次省级重复），另可运行轻量检查。Fig. S1 仅公开七条示例场景的公开来源表，不包含视频帧或截图。原视频画面、外部底图和行政边界文件不属于数值绘图输入，无法由本包单独重绘。`code/05_plot_figures.py` 与 `code/14_plot_fig4.py` 生成的是从公开数值输入得到的定量复现图面板（Fig. 2a 的总体曲线与总体 Gini 另读取已有 `results/` 排名与集中度结果），不是投稿版页级排版；投稿版另含外部底图或边界、示例视频画面或截图以及未随包再分发的最终多面板排版与标注。

完整运行命令为 `python code/run_all.py --out-dir ../landscape_repro_core`（默认核心 01–05）；仅用已发布绘图数据绘图为 `python code/run_all.py --figures-only --out-dir ../landscape_figures`；完整数值复算为 `python code/run_all.py --full --out-dir ../landscape_repro_full`；约两分钟的轻量全流程检查为 `python code/run_all.py --smoke --out-dir ../landscape_smoke`；一致性校验为 `python code/run_all.py --verify`。各模式说明、参数和耗时说明见英文 README 与 [code/README.md](code/README.md)。运行环境及安装命令见英文 README；`requirements.txt` 给出经测试的 Python 3.12.16 依赖版本。

数据、字典、提示词和数值结果采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)；计算代码采用 [MIT](https://opensource.org/license/mit)。来源视频保留相应权利。第三方地理数据仅以街区级派生指标形式提供，原始第三方数据不随本包再分发，具体来源与许可提示见 [LICENSE_DATA.md](LICENSE_DATA.md)。P1–P5 为与最终投稿版分类一致的修订提示词，字段与示例使用同一分类体系；P5 内含完整二级行为功能映射。P6 为去标识化中文行为文本编码模板，仅用于 500 条 Qwen4-Max 对照，未替换最终表标签；初始视频识别使用 Qwen3-VL-Plus，归并分类使用 Qwen3-Max；仓库不包含 API 地址、密钥、模型权重或调用脚本。

## 目录与文件说明

各目录均包含 README，说明文件用途、内容形式、关联关系及全部数据字段。

| 目录 | 功能与内容形式 |
| --- | --- |
| [data/](data/README.md) | 视频、街区、场景、环境和行为 CSV；行为来源表；关联场景的 gzip JSON Lines；数据规模 JSON |
| [data/geography/](data/geography/README.md) | 39 项指标元数据、69 项结局定义与别名、尺度规则、204 街区 X/Y 表、408 行双尺度 X 表、来源唯一敏感性 Y 表 |
| [dictionaries/](dictionaries/README.md) | 分类、元素、行为功能、字段及转移状态的 CSV 字典 |
| [figure_data/](figure_data/README.md) | 图面板与文件的映射，以及通用单位说明 |
| [figure_data/Fig1/](figure_data/Fig1/README.md) | 图 1a–e 的 10 个直接绘图 CSV 及所有字段定义 |
| [figure_data/Fig2/](figure_data/Fig2/README.md) | 图 2a–f 的 9 个直接绘图 CSV 及所有字段定义 |
| [figure_data/Fig3/](figure_data/Fig3/README.md) | 图 3a–d 的 9 个直接绘图 CSV 及所有字段定义 |
| [figure_data/Fig4/](figure_data/Fig4/README.md) | 图 4a–e 的 189 行尺度网格、75 项候选、80 条净效应、320 条分项及样本审计 |
| [figure_data/FigS1/](figure_data/FigS1/README.md) | 图 S1 的七条公开示例场景来源表及校验 JSON |
| [results/](results/README.md) | 模型输入、回归估计、组成与排序、重复抽样指标、地理结果、分类评估与 SI 支持表；CSV 与 JSON |
| [results/geography/](results/geography/README.md) | 三尺度比较、单指标主检验与敏感性、联合模型及探索性维度检验 |
| [results/geography/joint/](results/geography/joint/README.md) | 三个联合模型系统的完整系数、AME、检验与样本约束 |
| [results/SI/](results/SI/README.md) | SI Tables S1–S6 展示表、重复视频敏感性表及清单 |
| [results/S2_scene_form_validation/](results/S2_scene_form_validation/README.md) | S2 场景形式分类验证的全量汇总与分省结果 |
| [results/classification/](results/classification/README.md) | 文本分类器训练拆分、预测补编、评估汇总及阈值网格 |
| [prompts/](prompts/README.md) | 六份提示词模板及输入输出字段；TXT 与 Markdown |
| [code/](code/README.md) | 数据重建、01–19 计算与绘图脚本、分类器模块、工作流入口及校验器 |
| [config/](config/README.md) | `analysis.json` 与 `behavior_classifier.json` 的全部配置字段、当前取值及抽样规则 |

比例默认范围为 0–1；时长为秒；经纬度为度；投影坐标为米；模型字段中的 percent 表示百分比，percentage_points 表示百分点。重复抽样百分位区间与视频聚类模型区间分别定义。场景、环境和行为的具体字段见各目录 README。

| 根目录文件 | 作用与内容形式 |
| --- | --- |
| [README.md](README.md) | 英文总说明、统计定义和运行命令；Markdown |
| [README_zh.md](README_zh.md) | 中文总说明与目录导航；Markdown |
| [requirements.txt](requirements.txt) | Python 依赖与固定版本，每行采用 package==version |
| [CITATION.cff](CITATION.cff) | 数据包引用信息；CFF/YAML 格式，包含格式版本、说明、题目、资源类型、数据版本、九位作者及许可证 |
| [LICENSE_DATA.md](LICENSE_DATA.md) | 数据、字典、提示词和数值结果的许可范围、署名信息及第三方地理数据说明；Markdown |
| [LICENSE_CODE.txt](LICENSE_CODE.txt) | 计算代码的 MIT 许可文本 |
| [.gitignore](.gitignore) | Python 缓存、模型文件及生成图件的 Git 忽略规则；逐行文本 |

CITATION.cff 的 cff-version 表示引用文件格式版本，version 表示数据包版本，type 表示资源类型；authors 中 family-names 为姓、given-names 为名，license 为许可标识。作者顺序为 Yifan Zhao、Guangliang Xi、Cheng Chen、Xinyue Ye、Min Zhang、Jingyi Hou、Jie Guo、Chuyi Guo、Feng Zhen。

抽样定义：元素表示和场景分类仅使用包含公开环境元素的场景；Jaccard 稀释抽样使用全部 S1–S4 场景，每街区每类场景至少 20 条，当前设计包含 187 个街区和 17,391 个无序街区对，重复 50 次。两组环境标签并集为空时 Jaccard 取 0。

行为记录计数与时长组成采用角色与行为条目；角色回归使用去重的场景、角色、功能组合。省际行为 TVD 使用六类行为的时长组成；省级 focal 节点值为省内街区媒介导向时长份额的等权均值。
