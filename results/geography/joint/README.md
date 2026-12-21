# 联合模型系统与探索性地理维度检验

本目录由 `code/10_geography_joint_prepare.py`、`code/11_geography_joint_fit.py` 与 `code/12_geography_exploratory_dimensions.py` 生成。三个联合系统分别针对场景份额（4 个结局：`scene_S1`–`scene_S4`）、环境集中度 Gini（8 个结局）和 12 个角色行为份额（focal/background × 6 类行为），在各自系统内共同估计多个分数响应方程；系统内参数标准化、样本约束、VIF 与残差/组成一致性均保留。随机种子 20261124。

## 候选与保留

- 单指标全局支持关联（197 项）经 `10_geography_joint_prepare.py` 按预先规定的模型内预测变量与结局映射筛选出 75 项候选：场景 18、Gini 8、行为 49（core 候选与 priority 子集另有标记；75 项与 84 项单指标敏感性优先集重叠 28 项）。
- 75 项候选分别报告单指标与联合模型的系数、AME、区间与 q 值。联合模型系数全局 BH 校正后 7 项 `q_joint_global < 0.05`：其中 6 项符号与单指标一致并保留（场景 3、Gini 3、行为 0），1 项为显著反转；S6 同时列出 6 项保留与 1 项反转。
- `joint_candidate_status_counts.csv` 汇总：保留 6、衰减（不保留—衰减）50、反转（不保留—反转）19、不可估计 0。行为 12 结局无保留项，49 项行为候选均为单指标显著但在联合模型中衰减或反转。
- 另列的 84 项探索性联合检验针对 12 个行为结局 × 7 个地理维度块（全部块内项联合为零），在 84 项内单独 BH 校正，与前述 84 项单指标敏感性优先关联完全不同。焦点数字生产的城市维度块联合检验 P = 0.0016，q = 0.045。

## 文件内容

| 文件 | 用途与内容 | 形式 |
| --- | --- | --- |
| [joint_model_specs.json](joint_model_specs.json) | 三个联合系统的模型定义、结局集合、预测变量、控制与随机种子 | JSON |
| [joint_candidates_total.csv](joint_candidates_total.csv) | 全部候选对（含 core 与非 core；89 行）清单 | CSV |
| [joint_candidates_main.csv](joint_candidates_main.csv) | 75 项主候选对清单 | CSV |
| [joint_candidates_priority.csv](joint_candidates_priority.csv) | 与 84 项敏感性优先集重叠的 28 项候选标记 | CSV |
| [joint_candidates_noncore.csv](joint_candidates_noncore.csv) | 14 项非 core 候选标记 | CSV |
| [joint_candidate_univariate_vs_joint.csv](joint_candidate_univariate_vs_joint.csv) | 75 项候选的单指标与联合模型完整对比（含系数、AME、区间、q、衰减比例、符号一致、VIF、状态；`Fig4b_candidates.csv`（最终图 4a 输入）与 Table S6 来源） | CSV |
| [joint_retained.csv](joint_retained.csv) | 6 项联合显著、同向且保留的候选 | CSV |
| [joint_candidate_status_counts.csv](joint_candidate_status_counts.csv) | 按模型汇总保留/衰减/反转/不可估计数 | CSV |
| [joint_model_tests.csv](joint_model_tests.csv) | 三个联合模型的整体 Wald 检验、方程数与候选汇总 | CSV |
| [joint_equation_tests.csv](joint_equation_tests.csv) | 每个结局方程的联合 Wald 检验与模型内 BH q | CSV |
| [joint_term_tests.csv](joint_term_tests.csv) | 每个预测变量在各系统内的联合 Wald 检验、q_variable_within_model 与全局 q | CSV |
| [joint_coefficients.csv](joint_coefficients.csv) | 全部参数（含控制）的联合模型 β、SE、区间、p、系数 q | CSV |
| [joint_coefficients_ame.csv](joint_coefficients_ame.csv) | 全部参数的系数与平均边际效应（AME）及区间、q | CSV |
| [joint_ame.csv](joint_ame.csv) | 预测变量项（376 行）的 AME、标准化单位 AME 及区间、q | CSV |
| [joint_standardized_parameters.csv](joint_standardized_parameters.csv) | 各系统内预测变量标准化均值、SD 与样本数 | CSV |
| [joint_sample_scenes.csv](joint_sample_scenes.csv) / [joint_sample_gini8.csv](joint_sample_gini8.csv) / [joint_sample_behavior12.csv](joint_sample_behavior12.csv) | 各联合系统共同样本街区清单 | CSV |
| [joint_collinearity_vif.csv](joint_collinearity_vif.csv) | 各模型内预测变量 VIF | CSV |
| [joint_outcome_constraints.csv](joint_outcome_constraints.csv) | 结局分数界及行求和约束检查 | CSV |
| [joint_composition_consistency.csv](joint_composition_consistency.csv) | 角色内结局组成的总和与偏差检查 | CSV |
| [joint_fit_diagnostics.csv](joint_fit_diagnostics.csv) | 每方程样本数、偏差、null 偏差、伪 R²、RMSE、收敛与条件数 | CSV |
| [joint_model_manifest.json](joint_model_manifest.json) | 模型清单、种子、候选/保留数、标准化、收敛与环境信息 | JSON |
| [joint_candidate_manifest.json](joint_candidate_manifest.json) | 全球支持对、优先对、core/noncore 及模型计数 | JSON |
| [exploratory_geographic_dimension_tests_84.csv](exploratory_geographic_dimension_tests_84.csv) | 84 项探索性地理维度块联合检验：Wald、df、F、p、q、q_bh_84 及模型/结局/维度 | CSV |
| [exploratory_geographic_dimension_manifest.json](exploratory_geographic_dimension_manifest.json) | 84 项检验汇总、BH 族、显著数与焦点检验（P = 0.0016，q = 0.045） | JSON |

## 关键字段定义

`joint_candidate_univariate_vs_joint.csv`：

- `model_id`, `model_label`：`scenes`、`gini8` 或 `behavior12`。
- `outcome`, `outcome_label`, `term`, `term_label`, `layer`, `family`：候选对的结局、指标及分层。
- `q_global_original`, `effect_original_pp`, `standardized_beta_original`：该对在单指标主检验中的全局 q、原始单位效应（份额类乘 100 为百分点）与标准化 β。
- `beta_uni`, `se_uni`, `p_uni`, `ame_uni`, `ame_uni_pp`, `ame_se_uni`, `ame_low_uni_pp`, `ame_high_uni_pp`, `p_ame_uni`：单指标系数与 AME（及百分点区间）。
- `beta_joint`, `se_joint`, `p_joint_beta`, `beta_low_joint`, `beta_high_joint`, `ame_joint`, `ame_joint_pp`, `ame_se_joint`, `ame_low_joint_pp`, `ame_high_joint_pp`, `p_ame_joint`：联合模型系数与 AME 及区间。
- `beta_uni_unit`, `ame_unit`, `n`, `provinces`：单指标系数单位、AME 单位、样本街区数与省数。
- `q_joint_within_model`, `q_joint_global`, `q_ame_joint_global`：系数/AME 在模型内及全局 BH q（S6 与显著判定使用 `q_joint_global < 0.05`）。
- `attenuation_pct`, `sign_consistency`, `status`, `status_note`, `vif`, `n_candidate_pairs_total`, `n_candidate_pairs_model`：由单指标到联合模型的衰减百分比、符号是否一致、状态、说明、VIF 及候选对总数。

`exploratory_geographic_dimension_tests_84.csv`：每行一个模型结局与地理维度块联合检验。字段 `model_id, block_id, block_label, layer, outcome, outcome_label, n_terms, terms, term_labels, n, provinces, wald, df_num, rank, f, p, q, q_bh_84, family, adjustment, fixture_note`。`terms` 为块内指标以竖线分隔的字符串；`q_bh_84` 为 84 项单一 BH 检验族 q 值；`fixture_note` 仅记录运行说明。
