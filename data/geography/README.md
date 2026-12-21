# 街区级地理分析输入

本目录提供第 4 部分地理尺度、Fig. 4 与 SI Tables S3–S6 的公开输入。分析单位为 204 个采样街区；`X_204.csv` / `X_408.csv` 为街区及周边指标，`Y_204.csv` / `Y_source_unique_204.csv` 为街区级行为、场景与环境结局。所有编号按文本读取；缺失值保留为空白（读取为 NaN），不以均值或零填补。

| 文件 | 内容 | 维度 |
| --- | --- | --- |
| [X_204.csv](X_204.csv) | 204 个街区、500 m 邻近缓冲区口径的指标、形态对比、背景变量与来源质量标记 | 204 行 × 70 列 |
| [X_408.csv](X_408.csv) | 每个街区在 500 m 与 1,000 m 两个缓冲区口径下的指标（`radius_m` 区分；1,000 m 用于夜光等口径核对） | 408 行 × 70 列 |
| [Y_204.csv](Y_204.csv) | 主分析街区级结局（69 个定义，含 6 个别名）及对应的视频量控制与测量支持列 | 204 行 × 121 列 |
| [Y_source_unique_204.csv](Y_source_unique_204.csv) | 按来源视频去重口径重算的同一组结局、控制与支持列，用于敏感性分析 | 204 行 × 121 列 |
| [geography_indicators.csv](geography_indicators.csv) | 指标元数据：编号、英文/中文标签、层级、家族、单位、来源、年份、变换、缓冲口径、可用街区数、是否核心尺度预测及建模角色 | 43 行（39 项建模指标 + 4 项证据门槛） |
| [geography_outcomes.csv](geography_outcomes.csv) | 69 项结局定义：标签、域、类型、控制变量、显示乘数、是否分数界、测量计数字段、规范结局、别名原因 | 69 行（63 项独立 + 6 别名） |
| [geography_indicator_groups.csv](geography_indicator_groups.csv) | SI Table S3 的 13 个指标分组、来源定义、覆盖街区、预测指标数及组成字段 | 13 行 |
| [scale_protocol.json](scale_protocol.json) | 预分析尺度规则：三尺度平行模型、共同样本、推断、预测、稳定性与高亮规则 | JSON 对象 |
| [statistical_duplicate_resolution.json](statistical_duplicate_resolution.json) | 6 项统计重复结局的判定规则（204 行值差 < 1e-14 且视频控制相同）与别名映射 | JSON 对象 |
| [README.md](README.md) | 字段、来源、缺失与建模口径说明 | Markdown 文本 |

## 指标组成与建模选择

元数据共 43 行：39 项是实际进入单指标或尺度模型分析的指标，其中 33 项为尺度模型核心预测变量（邻近环境 22、城市背景 5、省级背景 6），另外 6 项仅用于单指标或类别对比（居民人口密度、空间形态分类、城市 GDP 总量、城市第一产业占比、省级 GDP 总量、省级第一产业占比）。其余 4 行为“运营与布置证据”门槛字段，仅记录证据状态、未进入回归，也不作为零填补。

所有缺失值均保留为缺失。指标可用街区数及缺失情况已在 `available` 中给出；`X_204.csv` / `X_408.csv` 中的 `low_count`、`low_catering_count`、`low_road_records`、`low_building_count`、`road_alignment_suspect`、`repaired_fraction`、`overlap_fraction`、`shape_metrics_eligible`、`no_local_records`、`zero_road_records`、`zero_elevation_area_share`、`center_unresolved` 为来源覆盖与质量审计标记，不可解释为结局。

| 指标 term | 中文标签 | 层级 | 家族 | 单位 | 来源（元数据原文） | 年份 | 变换 | 缓冲口径 | 可用街区 | 核心尺度预测 | 建模角色 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `log_density` | POI密度（log1p） | 邻近环境 | 设施功能 | 个／平方公里后取log1p | National POI, December 2025 | 2025 | ln(1+x) | 500 m | 204 | 是 | scale-model predictor |
| `diversity` | POI功能多样性 | 邻近环境 | 设施功能 | 标准化Shannon熵 | National POI, December 2025 | 2025 | none | 500 m | 204 | 是 | scale-model predictor |
| `commercial_share` | 商业消费POI占比 | 邻近环境 | 设施功能 | 0—1 | National POI, December 2025 | 2025 | none | 500 m | 204 | 是 | scale-model predictor |
| `tourism_share` | 旅游服务POI占比 | 邻近环境 | 设施功能 | 0—1 | National POI, December 2025 | 2025 | none | 500 m | 204 | 是 | scale-model predictor |
| `impervious_share` | 不透水面占比 | 邻近环境 | 地表景观 | 0—1 | China Land Cover Dataset (CLCD), 2025 | 2025 | none | 500 m | 198 | 是 | scale-model predictor |
| `water_share` | 水域占比 | 邻近环境 | 地表景观 | 0—1 | China Land Cover Dataset (CLCD), 2025 | 2025 | none | 500 m | 198 | 是 | scale-model predictor |
| `vegetation_water_share` | 植被与水域占比 | 邻近环境 | 地表景观 | 0—1 | China Land Cover Dataset (CLCD), 2025 | 2025 | none | 500 m | 198 | 是 | scale-model predictor |
| `log_junction_density` | 路口密度（log1p） | 邻近环境 | 路网 | 个／平方公里后取log1p | OpenStreetMap, 1 January 2025 | 2025-01-01 | ln(1+x) | 500 m | 203 | 是 | scale-model predictor |
| `pedestrian_length_share` | 步行道路长度占比 | 邻近环境 | 路网 | 0—1 | OpenStreetMap, 1 January 2025 | 2025-01-01 | none | 500 m | 203 | 是 | scale-model predictor |
| `log_population_density` | 模型估计居民人口密度（log1p） | 邻近环境 | 居住人口 | 人／平方公里后取log1p | Audited WorldPop, 2025 | 2025 | ln(1+x) | 500 m | 108 | 否 | single-indicator only |
| `log_nightlight` | 1000米夜光（log1p） | 邻近环境 | 夜间背景 | 辐亮度后取log1p | NASA Black Marble VNP46A4, 2025 | 2025 | ln(1+x) | 1000 m | 204 | 是 | scale-model predictor |
| `building_coverage` | 建筑占地覆盖率 | 邻近环境 | 建筑 | 0—1 | 2022 building footprints (catalogue-documented) | 2022 | none | 500 m | 194 | 是 | scale-model predictor |
| `log_median_building_area` | 建筑占地面积中位数（log1p） | 邻近环境 | 建筑 | 平方米后取log1p | 2022 building footprints (catalogue-documented) | 2022 | ln(1+x) | 500 m | 193 | 是 | scale-model predictor |
| `median_compactness` | 建筑单体平面紧凑度 | 邻近环境 | 建筑 | 4πA／P² | 2022 building footprints (catalogue-documented) | 2022 | none | 500 m | 193 | 是 | scale-model predictor |
| `orientation_coherence4` | 建筑正交轴向一致性 | 邻近环境 | 建筑 | 0—1 | 2022 building footprints (catalogue-documented) | 2022 | none | 500 m | 193 | 是 | scale-model predictor |
| `log_area_heterogeneity` | 建筑占地大小差异 | 邻近环境 | 建筑 | log1p面积的标准差 | 2022 building footprints (catalogue-documented) | 2022 | SD of ln(1+area) | 500 m | 193 | 是 | scale-model predictor |
| `log_building_density` | 建筑轮廓数量密度（log1p） | 邻近环境 | 建筑 | 个／平方公里后取log1p | 2022 building footprints (catalogue-documented) | 2022 | ln(1+x) | 500 m | 194 | 是 | scale-model predictor |
| `median_elongation` | 建筑长宽比中位数 | 邻近环境 | 建筑 | 长／宽 | 2022 building footprints (catalogue-documented) | 2022 | none | 500 m | 193 | 是 | scale-model predictor |
| `log_nearest_centroid_distance` | 最近建筑中心距离中位数（log1p） | 邻近环境 | 建筑 | 米后取log1p | 2022 building footprints (catalogue-documented) | 2022 | ln(1+x) | 500 m | 193 | 是 | scale-model predictor |
| `elevation_relief_m` | 高程表面起伏P95−P5 | 邻近环境 | 地形 | 米 | Audited Copernicus GLO-30 DSM, 2021 | 2021 | none | 500 m | 204 | 是 | scale-model predictor |
| `mean_slope_deg` | 高程表面平均坡度 | 邻近环境 | 地形 | 度 | Audited Copernicus GLO-30 DSM, 2021 | 2021 | none | 500 m | 204 | 是 | scale-model predictor |
| `mean_elevation_m` | 平均高程 | 邻近环境 | 地形 | 米 | Audited Copernicus GLO-30 DSM, 2021 | 2021 | none | 500 m | 204 | 是 | scale-model predictor |
| `brand_share` | 指定名录品牌餐饮POI占比 | 邻近环境 | 品牌供给 | 0—1 | 2025 brand list and POI | 2025 | none | 500 m | 202 | 是 | scale-model predictor |
| `morphology` | 街区空间形态 | 邻近环境 | 空间形态 | 分类：线性／街巷网络／节点组团 | Existing 204-block street-layout coding | existing coding | categorical (reference: linear_path; contrasts for street_network and node_cluster) | 500 m | 204 | 否 | single-indicator only |
| `city_log_gdp_total` | 城市地区GDP总量（对数） | 城市背景 | 经济人口 | 亿元后取ln | 2024 context data (China City Statistical Yearbook 2025) | 2024 | ln(x) | not a buffer variable | 179 | 否 | single-indicator only |
| `city_log_gdp_pc` | 城市人均GDP（对数） | 城市背景 | 经济人口 | 元／人后取ln | 2024 context data (China City Statistical Yearbook 2025) | 2024 | ln(x) | not a buffer variable | 179 | 是 | scale-model predictor |
| `city_log_population` | 城市人口规模（对数） | 城市背景 | 经济人口 | 万人后取ln | 2024 context data (China City Statistical Yearbook 2025) | 2024 | ln(x) | not a buffer variable | 179 | 是 | scale-model predictor |
| `city_primary_share` | 城市第一产业增加值占比 | 城市背景 | 产业结构 | 0—1 | 2024 context data (China City Statistical Yearbook 2025) | 2024 | none | not a buffer variable | 179 | 否 | single-indicator only |
| `city_secondary_share` | 城市第二产业增加值占比 | 城市背景 | 产业结构 | 0—1 | 2024 context data (China City Statistical Yearbook 2025) | 2024 | none | not a buffer variable | 179 | 是 | scale-model predictor |
| `city_tertiary_share` | 城市第三产业增加值占比 | 城市背景 | 产业结构 | 0—1 | 2024 context data (China City Statistical Yearbook 2025) | 2024 | none | not a buffer variable | 179 | 是 | scale-model predictor |
| `city_urban_share` | 城市城镇化率 | 城市背景 | 城镇化 | 0—1 | 2024 context data (China City Statistical Yearbook 2025) | 2024 | none | not a buffer variable | 179 | 是 | scale-model predictor |
| `prov_log_gdp_total` | 省级地区GDP总量（对数） | 省级背景 | 经济人口 | 亿元后取ln | 2025 context data (China Statistical Yearbook 2026) | 2025 | ln(x) | not a buffer variable | 204 | 否 | single-indicator only |
| `prov_log_gdp_pc` | 省级人均GDP（对数） | 省级背景 | 经济人口 | 元／人后取ln | 2025 context data (China Statistical Yearbook 2026) | 2025 | ln(x) | not a buffer variable | 204 | 是 | scale-model predictor |
| `prov_log_population` | 省级人口规模（对数） | 省级背景 | 经济人口 | 万人后取ln | 2025 context data (China Statistical Yearbook 2026) | 2025 | ln(x) | not a buffer variable | 204 | 是 | scale-model predictor |
| `prov_primary_share` | 省级第一产业增加值占比 | 省级背景 | 产业结构 | 0—1 | 2025 context data (China Statistical Yearbook 2026) | 2025 | none | not a buffer variable | 204 | 否 | single-indicator only |
| `prov_secondary_share` | 省级第二产业增加值占比 | 省级背景 | 产业结构 | 0—1 | 2025 context data (China Statistical Yearbook 2026) | 2025 | none | not a buffer variable | 204 | 是 | scale-model predictor |
| `prov_tertiary_share` | 省级第三产业增加值占比 | 省级背景 | 产业结构 | 0—1 | 2025 context data (China Statistical Yearbook 2026) | 2025 | none | not a buffer variable | 204 | 是 | scale-model predictor |
| `prov_urban_share` | 省级城镇化率 | 省级背景 | 城镇化 | 0—1 | 2025 context data (China Statistical Yearbook 2026) | 2025 | none | not a buffer variable | 204 | 是 | scale-model predictor |
| `prov_log_income_pc` | 省级居民人均收入（对数） | 省级背景 | 经济人口 | 元／人后取ln | 2025 context data (China Statistical Yearbook 2026) | 2025 | ln(x) | not a buffer variable | 204 | 是 | scale-model predictor |
| `central_commercial_operation` | 统一商业运营 | 邻近环境 | 运营与布置证据 | 有／明确无／未知 | Verified news facts | verified facts (undated) | none | 500 m | 3 | 否 | evidence gate; not modelled |
| `themed_development` | 主题化开发或整体改造 | 邻近环境 | 运营与布置证据 | 有／明确无／未知 | Verified news facts | verified facts (undated) | none | 500 m | 61 | 否 | evidence gate; not modelled |
| `recurring_performance` | 常态化演艺 | 邻近环境 | 运营与布置证据 | 有／明确无／未知 | Verified news facts | verified facts (undated) | none | 500 m | 17 | 否 | evidence gate; not modelled |
| `dedicated_display_photo_facilities` | 专设展示或拍摄设施 | 邻近环境 | 运营与布置证据 | 有／明确无／未知 | Verified news facts | verified facts (undated) | none | 500 m | 27 | 否 | evidence gate; not modelled |

指标来源、年份、缓冲口径与再分发范围说明见 [LICENSE_DATA.md](../../LICENSE_DATA.md)。第三方原始数据（POI、影像、矢量、年鉴全文等）不随本包提供；本包只提供上表所列的街区级派生指标。

## X_204.csv 与 X_408.csv

除 `block_id` 外，字段结构相同。`position` 为 `center`；`radius_m` 为 500（`X_204.csv` 及 `X_408.csv` 的 500 m 行）或 1000（`X_408.csv` 的 1,000 m 行）。主要字段组：

- 街区与定位：`block_id`、`position`、`radius_m`、`block_name`、`province`、`city`、`city_id`、`longitude_wgs84`、`latitude_wgs84`、`center_dx_m`、`center_dy_m`。
- 年份与口径元数据：`land_year`、`population_year`、`osm_date`、`nightlight_radius_m`、`city_year`、`prov_year`。
- 分类与对比：`morphology`（`linear_path`、`street_network`、`node_cluster` 单独进入对比分析，`linear_path` 为参照；`shape_street_network`、`shape_node_cluster` 为对应 0/1 对比哑变量；`composite` 与 `unknown` 保留原始类别标签，不并入参照或零，也不进入三类对比模型）。
- 指标列：上表 39 项建模指标对应的数值/分类列；`core=True` 的 33 项进入三尺度平行模型，其余仅在单指标模型中分析。
- 来源质量标记：`low_count`、`low_catering_count`、`low_road_records`、`low_building_count`、`road_alignment_suspect`、`repaired_fraction`、`overlap_fraction`、`shape_metrics_eligible`、`no_local_records`、`zero_road_records`、`zero_elevation_area_share`、`center_unresolved`。

`X_408.csv` 含 204 街区 × 2 个半径口径（500 m 与 1,000 m）；`X_204.csv` 为 500 m 口径主输入。模型从不把 500 m 与 1,000 m 当作独立街区样本，也不对缺失指标做零或均值填补。

## Y_204.csv 与 Y_source_unique_204.csv

每行一个街区（204 行）。字段包括：

- `block_id`：四位街区编号。
- 结局列：对应 `geography_outcomes.csv` 的 69 个 `outcome` 名称，其中 63 个为独立结局，6 个别名（`focal_daily_4`、`focal_daily_5`、`focal_daily_6`、`background_daily_3`、`background_daily_4`、`background_daily_5`）与规范结局逐值相同，只保留一个进入主检验族，别名行不重复计为独立发现；`distinct_Y` 标记规范结局。
- 视频量控制列：`videos_scene`、`videos_environment`、`videos_envcat_1`–`videos_envcat_7`、`videos_focal`、`videos_background`、`videos_focal_origin_1`–`6`、`videos_background_origin_1`–`6` 等，具体以 `geography_outcomes.csv` 的 `controls` 字段指向为准。
- 测量支持列：`support_environment_gini`、`support_environment_h80`、`support_env_gini_1`–`7`、`support_env_h80_1`–`7`、`support_focal_persistence_1`–`6`、`support_background_persistence_1`–`6` 等，为该结局有效观测分母/支持计数。

`Y_source_unique_204.csv` 以来源视频去重口径重新计算同一组街区结局；用于 `07_geography_scale_comparison.py --source-unique` 等敏感性模型。两个表均保留缺失值，任何缺失均表示该街区该结局不可估计或数据不足，不是零。

### 结局元数据字段

`geography_outcomes.csv` 的每行单位是结局定义：

| 字段 | 含义 |
| --- | --- |
| `outcome` | 结局名称，连接 Y 表列名 |
| `label`、`label_en` | 中文、英文显示标签 |
| `domain`、`domain_en` | 结局域（场景形式、环境构成、环境集中度、分类内部集中度、环境功能重加权、人物功能、人物行为构成、日常实践分项、行为序列、角色差异） |
| `kind` | share、gini、h80、fdi、difference 或 transition |
| `controls` | 该结局进入模型时的视频量控制列（JSON 数组字符串） |
| `display_multiplier` | 展示乘数：份额类为 100（百分点），Gini 类为 1 |
| `bounded` | 是否分数界（0–1）结局 |
| `measurement_count` | 对应该结局的有效测量支持列名（若有） |
| `canonical_outcome` | 规范结局名；别名指向被保留的规范结局 |
| `distinct_Y` | 是否进入独立结局检验族（63 项为真，6 个统计重复别名为假） |
| `alias_reason` | 别名判定依据（204 街区值差 < 1e-14 且视频控制完全相同） |

`scale_protocol.json` 规定三尺度平行模型、共同样本、留省预测、wild bootstrap 全局检验、单指标检验族和敏感性优先规则；`statistical_duplicate_resolution.json` 记录 6 项别名映射。两者均为只读规则文件，脚本在运行时读取，不在代码中硬编码结果。
