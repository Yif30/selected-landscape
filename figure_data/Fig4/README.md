# 图 4 直接绘图数据

本目录由 `code/13_build_fig4_data.py` 从公开地理结果与最终行为/场景表生成，包含图 4a/b 的输入以及 SI Table S4 的尺度网格。全部数值均可由 `data/` 与 `results/geography/` 公开文件复算，无内部候选底表依赖。CSV 使用带 BOM 的 UTF-8 编码。

| 文件 | 用途与内容 | 行数 |
| --- | --- | --- |
| [Fig4a_scale_grid.csv](Fig4a_scale_grid.csv) | 63 个独立结局 × 3 个地理层的完整尺度比较网格；供 Figure 4 支持、SI Table S4 展示与最优层统计 | 189 |
| [Fig4_outcome_coverage.csv](Fig4_outcome_coverage.csv) | 69 个结局定义（含 6 个统计重复别名）的覆盖与尺度状态 | 69 |
| [Fig4b_candidates.csv](Fig4b_candidates.csv) | 75 项预筛联合候选的展示表（单指标与联合模型、AME、q、VIF、状态） | 75 |
| [Fig4c_net_effects.csv](Fig4c_net_effects.csv) | 40 个预测指标/形态对比 × 2 个角色功能结局的净效应与区间 | 80 |
| [Fig4d_behavior_components.csv](Fig4d_behavior_components.csv) | 80 条净效应的加性行为分项：焦点媒介导向结局含 Digital production、Performance、Other 三项（40×3=120 行），背景日常实践结局含 Consumption、Social interaction、Rest、Movement、Other 五项（40×5=200 行），合计 320 行 | 320 |
| [Fig4e_sample_audit.csv](Fig4e_sample_audit.csv) | 80 条净效应的样本、加总误差、聚合复算误差与样本 ID 哈希 | 80 |
| [Fig4_manifest.json](Fig4_manifest.json) | 面板行数、最优层/基线计数、75 项候选状态分布、80/320 行加总审计与输入清单 | 单个 JSON |

`code/14_plot_fig4.py` 最终图的 a 面板读取 `Fig4b_candidates.csv`，b 面板读取 `Fig4c_net_effects.csv` 与 `Fig4d_behavior_components.csv`（`Fig4a_scale_grid.csv` 与 `Fig4_outcome_coverage.csv` 用于尺度比较和 S4；`Fig4e_sample_audit.csv` 用于审计）。文件名前缀沿用第四轮构建表编号。

## 字段定义

### Fig4a_scale_grid.csv

每行是一个独立结局与一个地理层（63 × 3 = 189）的三尺度模型结果。字段与 `results/geography/scale_comparison.csv` 相同，并附展示标签：

| 字段 | 含义 |
| --- | --- |
| `outcome`, `label`, `domain` | 结局名、中文标签、结局域 |
| `layer` | 邻近环境、城市背景或省级背景 |
| `n`, `provinces` | 该结局三层共同样本的街区数、省数 |
| `predictors`, `effective_parameters` | 该层预测变量数与有效参数数 |
| `baseline_R2`, `R2`, `adjusted_R2`, `delta_adjusted_R2` | 控制模型 R²、加入该层 R²、调整 R² 及相对控制模型的调整 R² 增量 |
| `partial_R2`, `partial_multiple_R` | 该层预测变量的偏 R² 与 partial multiple R |
| `p_wild`, `wild_draws`, `q_layer_global` | 省 wild bootstrap p（9,999 次）、有效抽样数、189 个层内检验的全局 BH q |
| `prediction_R2_vs_control` | 留省 Ridge 预测 MSE 相对控制基线的改进比例（×100 为 %） |
| `province_RMSE_improvement`, `block_RMSE_improvement` | 省内等权再省间等权 / 按块加权的 RMSE 改进 |
| `province_equal_RMSE`, `block_equal_RMSE` | 留省预测 RMSE 值 |
| `display_label` | 展示用标签 |

`Fig4_outcome_coverage.csv` 字段：`outcome, label, domain, distinct_Y, scale_status`；`distinct_Y` 为 false 的 6 行为统计重复别名，不进入 63 独立结局主网格。

### Fig4b_candidates.csv

每行是一个预筛候选对（75 行：场景 18、Gini 8、行为 49）。除与 `joint_candidate_univariate_vs_joint.csv` 相同的单指标/联合系数与 AME 字段外，增加展示和候选标记：

| 字段组 | 字段 |
| --- | --- |
| 身份与分层 | `model_id`, `model_label`, `outcome`, `outcome_label`, `term`, `term_label`, `layer`, `family`, `priority` |
| 原始单指标 | `q_global_original`, `effect_original_pp`, `standardized_beta_original`, `beta_uni`, `se_uni`, `p_uni`, `ame_uni`, `ame_uni_pp`, `ame_se_uni`, `ame_low_uni_pp`, `ame_high_uni_pp`, `p_ame_uni`, `beta_uni_unit`, `ame_unit` |
| 联合模型 | `beta_joint`, `se_joint`, `p_joint_beta`, `beta_low_joint`, `beta_high_joint`, `ame_joint`, `ame_joint_pp`, `ame_se_joint`, `ame_low_joint_pp`, `ame_high_joint_pp`, `p_ame_joint` |
| 多重校正与状态 | `q_joint_within_model`, `q_joint_global`, `q_ame_joint_global`, `attenuation_pct`, `sign_consistency`, `status`, `status_note`, `vif`, `n_candidate_pairs_total`, `n_candidate_pairs_model`, `display_status` |
| 样本 | `n`, `provinces` |

`display_status` 四类计数：`Retained` 6（联合 q < 0.05 且方向一致）、`Significant reversal` 1、`Nonsignificant reversal` 18、`Nonsignificant same direction` 50。`q_joint_global < 0.05` 共 7 项；S6 保留 6 项 + 1 项反转。图 4a 仅绘制 `priority`/候选内的结果，`q_joint_global < 0.05` 实心点与颜色表达方向。

### Fig4c_net_effects.csv

每行是一个预测指标/形态对比与一个角色功能结局（40 × 2 = 80）的净效应：`term, factor, outcome, kind, layer, n, provinces, estimate_pp, low_pp, high_pp, q_global, q_scope, unit`。`estimate_pp`、`low_pp`、`high_pp` 为百分点/1 SD（形态对比为相对线性路径的百分点差），`q_global` 为全局 BH q，`q_scope` 为该结局族内 q；`kind` 为 numeric 或 morphology_contrast；`unit` 为估计单位说明。净效应样本与分解分项使用同一分母、控制变量和街区样本。

### Fig4d_behavior_components.csv

每行是净效应的一个行为分项（320 行：40 个 focal 净效应 × 3 分项 + 40 个 background 净效应 × 5 分项）：`term, factor, outcome, kind, layer, n, provinces, component, effect_pp`。`component` 取值：focal 结局为 `Digital production`、`Performance`、`Other`（各 40 行），background 结局为 `Consumption`、`Social interaction`、`Rest`、`Movement`、`Other`（各 40 行）；`effect_pp` 为分项贡献。同一 `term` 与 `outcome` 下各分项加总等于 `Fig4c` 的 `estimate_pp`，加总误差 < 1e-8；例如城市人口对焦点媒介导向份额的净效应约 +0.07 pp，数字生产分项 +4.28 pp、表演分项 −4.21 pp。`Other` 为未单列行为项合并的绘图分项，用于在同一分母下闭合加总；其数值不固定为 0，以 CSV 中 `effect_pp` 为准。

### Fig4e_sample_audit.csv

每行对应一条净效应（80 行）：`term, factor, outcome, kind, layer, n, provinces, aggregate_reproduction_error, additivity_error, sample_ids_sha256`。`aggregate_reproduction_error` 为从最终公开行为/场景表重算的聚合误差，`additivity_error` 为分项加总与净效应之差，`sample_ids_sha256` 为使用街区样本 ID 列表的 SHA-256；全部加总误差 < 1e-8，manifest 记录最大加总误差约 9.77e-15、最大聚合复算误差约 9.80e-17。

## 核心核对结果

- 尺度网格 189 行（63 独立结局 × 3 层）；预测最优层 邻近 38 / 城市 18 / 省级 7；优于基线 30 / 6 / 3。
- 75 项候选：7 项联合 q < 0.05，1 项显著反转，6 项保留（场景 3、Gini 3、行为 0）。
- 80 条净效应中 8 条 `q_global < 0.05`；320 条分项与净效应可加；城市人口与焦点数字生产/表演完整类别为 +4.37 / −4.25 pp，媒介导向分项为 +4.28 / −4.21 pp，净效应约 +0.07 pp。
- 探索性 84 项联合维度检验（单独 BH 校正）见 `results/geography/joint/exploratory_geographic_dimension_tests_84.csv`；焦点数字生产 P = 0.0016，q = 0.045，位于 `code/12` 结果，不由本目录 Fig4 表替代。
