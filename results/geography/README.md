# 地理尺度、单指标与敏感性结果

本目录保存 `code/06`–`code/12` 从公开 `data/geography/` 输入计算的街区级地理分析结果。所有模型以街区的 204 行样本为基础，缺失值不填补；标准误为省聚类 CR1（t(G−1) 区间）或留省预测；三个尺度（邻近环境、城市背景、省级背景）平行拟合，不把三层预测变量合并为一个主模型。随机种子 `SEED = 20261120`。

| 文件 | 用途与内容 | 形式 |
| --- | --- | --- |
| [scale_comparison.csv](scale_comparison.csv) | 完整三尺度网格：63 个独立结局 × 3 层 = 189 行，含共同样本 n/省数、预测变量数、有效参数、R²/调整 R²、partial R²、wild bootstrap p 与层内全局 BH q、留省预测 R² 相对控制基线的提升 | CSV |
| [scale_best_layer_by_outcome.csv](scale_best_layer_by_outcome.csv) | 每个独立结局的预测最优层、最优预测增益、描述性拟合最优层、领先清晰度与两两不确定性 | CSV |
| [scale_common_samples.csv](scale_common_samples.csv) | 每个结局三层共同样本的街区清单（outcome, block_id） | CSV |
| [scale_provincial_predictions.csv](scale_provincial_predictions.csv) | 留一省预测的逐街区观测、预测、基线预测与平方误差 | CSV |
| [scale_training_audit.json.gz](scale_training_audit.json.gz) | 留省预测的每折训练/测试街区、标准化均值/SD、内层省份分折与 λ 选择审计 | gzip JSON |
| [scale_unrun.csv](scale_unrun.csv) | 未运行尺度网格的结局与原因（若有） | CSV |
| [scale_manifest.json](scale_manifest.json) | 尺度模型数量（outcomes、models、prediction_fits、global_layer_tests）、主样本计数及无跨层全 X 主模型标记 | JSON |
| [single_indicator_all.csv](single_indicator_all.csv) | 每个指标 × 结局 × 面板的完整单指标模型：效应、省聚类 CR1 区间、标准化 β、偏相关/偏 R²、R²、p、BH q（global、BY、within_X、within_Y）与留省预测增益 | CSV |
| [single_indicator_global_supported.csv](single_indicator_global_supported.csv) | 197 项主检验 `q_global < 0.05` 的主支持关联（主检验族为 63 独立结局 × 可用指标 `panel=own_available`） | CSV |
| [single_indicator_unrun.csv](single_indicator_unrun.csv) | 因样本量、省数、秩或支持不足未运行的单指标模型及原因 | CSV |
| [single_indicator_provincial_predictions.csv.gz](single_indicator_provincial_predictions.csv.gz) | 单指标留省预测的逐省训练/测试样本数、MSE、基线 MSE 及训练折标准化信息来源 | gzip CSV |
| [single_indicator_manifest.json](single_indicator_manifest.json) | 模型数、主检验/共同样本检验数、独立结局数、主 BH 支持数及跳过项数 | JSON |
| [sensitivity_classification.csv](sensitivity_classification.csv) | 197 项主支持关联的敏感性分类与证据级别；含来源唯一、家族联合、跨尺度小控制、半径、留省符号、VIF 及 9,999 次 studentized wild bootstrap 字段 | CSV |
| [sensitivity_priority.csv](sensitivity_priority.csv) | 84 项满足全部优先规则的敏感性优先级关联（`evidence_level = 优先解释`） | CSV |
| [sensitivity_all_estimates.csv](sensitivity_all_estimates.csv) | 全部敏感性规格的估计、区间、p、VIF 与 terms | CSV |
| [sensitivity_province_wild.csv](sensitivity_province_wild.csv) | 每项主支持关联的 studentized wild bootstrap p、有效省杠杆与最大杠杆省 | CSV |
| [sensitivity_unrun.csv](sensitivity_unrun.csv) | 未运行的敏感性规格及原因 | CSV |
| [sensitivity_manifest.json](sensitivity_manifest.json) | 主支持数、优先数、敏感性模型数、wild 检验数及“次级检查不是新独立发现”标记 | JSON |
| [morphology_contrasts.csv](morphology_contrasts.csv) | 空间形态分类变量对每个结局的两对比（street_network、node_cluster 相对 linear_path）长表，含效应、区间与 p，供 Fig. 4 净效应（`Fig4c_net_effects.csv`）构建使用 | CSV |
| [outcome_builder_checks.json](outcome_builder_checks.json) | 从公开核心表重建 69 项结局并与发布 Y 表核对的结果 | JSON |
| [joint/](joint/README.md) | 三个联合模型系统（场景 4、Gini 8、行为 12 结局）、75 项候选、保留/反转结果、完整系数/AME/诊断与 84 项探索性地理维度检验 | 目录 |

## 三尺度比较

`scale_comparison.csv` 每行是一个规范结局与一个地理层。`baseline_R2` 为控制变量（视频量对数）模型 R²；`R2`、`adjusted_R2` 为加入该层核心预测变量的拟合；`delta_adjusted_R2` 相对控制模型的变化；`partial_R2` / `partial_multiple_R` 为该层预测变量的偏解释力；`p_wild = (count + 1)/10000` 来自 9,999 次省 wild bootstrap（HC2 零残差，partial R² 统计量），`q_layer_global` 为 189 个 Y × 层检验的 BH 校正 q。预测列 `prediction_R2_vs_control` 为留一省 Ridge 预测 MSE 相对同一留出省控制基线的改进比例（大于 0 表示优于基线），`province_RMSE_improvement` / `block_RMSE_improvement` 对应先省内等权再省间平均或按检验块数加权的 RMSE 改进；`province_equal_RMSE` / `block_equal_RMSE` 为对应预测 RMSE 值。Ridge λ 网格为 0、0.1、1、10、100、1,000，控制变量与截距不惩罚；内层 5 折按省分组，标准化仅在训练折估计，外层留一省。主表 63 个独立结局（6 个统计重复别名不重复拟合）。

每结局最优预测层汇总为 63 行：`best_prediction_layer` 取值 `邻近环境` / `城市背景` / `省级背景`（预测最优计数 38 / 18 / 7），`validated_gain` 是否留省预测优于控制基线（30 / 6 / 3），`descriptive_fit_best`、`clear_prediction_lead`、`pairwise_uncertainty` 分别记录描述性最优层、领先清晰度和两两不确定性。

## 单指标主检验

`sensitivity_classification.csv` 与 `single_indicator_all.csv` 的主要字段：

| 字段 | 含义 |
| --- | --- |
| `outcome`, `Y_label`, `domain` | 结局名、标签、域 |
| `term`, `X_label`, `layer`, `family` | 指标名、标签、层、家族 |
| `panel`, `X_kind` | `own_available` 主面板或共同样本面板；`numeric` 或 `categorical` |
| `n`, `provinces`, `cities` | 拟合样本街区数、省数、城市数 |
| `effect`, `effect_se`, `low`, `high` | 数值指标为每 SD 的原始单位效应、省聚类 CR1 SE 与 t(G−1) 95% 区间；分类变量为对比效应 |
| `standardized_beta`, `standardized_low`, `standardized_high` | 标准化 β 及区间（以结局 SD 表示） |
| `Y_SD`, `partial_r`, `partial_R2`, `R2`, `adjusted_R2`, `p`, `df` | 结局 SD、偏相关/偏 R²、R²、调整 R²、p 与自由度 |
| `X_mean`, `X_SD` | 标准化所用指标均值/SD（分类变量为 NaN） |
| `q_global`, `q_BY`, `q_within_X`, `q_within_Y` | 全主检验族的全局 BH、BY、指标内 BH、结局内 BH |
| `prediction_R2_vs_control`, `province_RMSE_improvement`, `block_RMSE_improvement` | 单指标留省预测相对控制基线改进 |
| `evidence_level`, `source_unique_pass`, `within_family_pass`, `crossscale_pass`, `radius_check_required`, `radius_pass`, `leave_province_sign_agreement`, `crossscale_VIF`, `p_wild_studentized`, `wild_valid_draws`, `partial_leverage_effective_provinces`, `max_partial_leverage`, `max_leverage_province` | 敏感性分类、各检查通过标记及 wild bootstrap/杠杆诊断 |

`morphology_contrasts.csv` 每行单位是结局与形态对比（`street_network` 或 `node_cluster` 相对 `linear_path`）：字段 `outcome, Y_label, domain, term=morphology, X_label, layer, family, panel, X_kind, contrast, n, provinces, effect, low, high, p`。`252 = 63 独立结局 × 2 对比 × 2 面板/规格` 的完整长表在 CSV 中保留。

## 敏感性与优先规则

`sensitivity_classification.csv` 仅含 197 项主 BH 支持关联。每项检查在 `sensitivity_all_estimates.csv` 的 `specification` 字段区分：`radius_1000`（1 km 邻近指标口径）、`source_unique`（来源视频去重 Y）、`province_fe`、`province_equal`、家族联合模型、`small_crossscale_controls`、`leaveout_*` 等；`terms` 记录该规格使用的变量。优先规则要求：来源唯一通过、家族联合通过、跨尺度小控制通过、需要半径检查时 1 km 通过、留省符号一致率 ≥ 0.9、留省预测增益 > 0、9,999 次 studentized wild bootstrap p < 0.05、跨尺度 VIF ≤ 10 且有效省杠杆 ≥ 10。满足者为 84 项；其余标为条件性关联。该 84 项与联合模型候选、以及 `joint/exploratory_geographic_dimension_tests_84.csv` 的 84 项探索性检验是三套不同定义，不可互换。

`single_indicator_provincial_predictions.csv.gz` 每行是一个结局 × 指标 × 留出省：`outcome, Y_label, domain, term, X_label, layer, family, panel, X_kind, held_out, test_n, training_n, MSE, baseline_MSE, X_training_means, X_training_SDs, training_ids_sha256`。训练折均值/SD 以 JSON 字符串保存，`training_ids_sha256` 为训练街区编号排序拼接的 SHA-256。
