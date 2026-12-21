# 图 S1 公开示例来源表（南宁）

本目录提供图 S1 南宁示例场景的公开来源表与自动核对结果。原视频画面、截图和内部出版许可字段均不公开；本表只保留可公开的视频标识符/链接、场景时间、场景形式、抽样帧时间、编码环境元素和角色—行为汇总。对应的结构化元素与行为也可在 `data/environment.csv`、`data/behaviors.csv` 中核对。

| 文件 | 内容 | 形式 |
| --- | --- | --- |
| [FigS1_Nanning_sources_public.csv](FigS1_Nanning_sources_public.csv) | 7 条公开示例场景（Panel A 3 条、Panel B 4 条），含公开 Douyin URL、场景 ID、形式、起止/时长、帧时间、编码元素与角色行为 | CSV（7 行） |
| [FigS1_validation.json](FigS1_validation.json) | 与 `data/scenes.csv`、`data/environment.csv`、`data/behaviors.csv` 的场景形式/时间/时长、元素、角色行为一致性核对，场景数量、URL 单一性及灯笼长廊累计 6.9 秒 | JSON |
| [README.md](README.md) | 字段、来源与核对说明 | Markdown 文本 |

## 字段

| 字段 | 形式、单位与含义 |
| --- | --- |
| `Panel` | 枚举字符串；A 或 B，对应图 S1 示例分面 |
| `Douyin video` | 字符串；公开抖音视频标识或公开链接文本；本表统一为公开 Douyin URL（见下） |
| `Scene ID` | 字符串；`<video_id>-<start_seconds>`，与 `data/scenes.csv` 的 `scene_id` 一致 |
| `Form` | 枚举字符串；S1–S4 场景形式 |
| `Start (s)`, `End (s)` | 数值，秒；场景开始与结束秒数，End = Start + Duration |
| `Duration (s)` | 数值，秒；场景持续时间，与 `data/scenes.csv.duration_seconds` 一致 |
| `Frame times (s)` | 字符串；示例抽取帧时间点（秒）列表；不包含图像 |
| `Coded elements` | 字符串；该场景编码的环境元素汇总；与 `data/environment.csv` 对应行一致 |
| `Roles and actions` | 字符串；该场景 focal/background 角色及行为汇总；与 `data/behaviors.csv` 对应行一致 |

表内公开 URL 为 `https://www.douyin.com/video/7480494917479828793`（对应研究场景 ID 前缀 `01340079`）。内部 `Publication permission` 列已移除；无视频帧、截图、原始描述或个人信息。

## 校验摘要

`code/18_prepare_figs1_nanning.py` 默认读取本公开表并校验；亦可使用 `--source` 从受限工作副本投影生成公开表。校验结果（`FigS1_validation.json`）：7 个场景（Panel A 3、B 4；S1=1、S2=4、S3=1、S4=1），场景 ID 唯一；Form/Start/End/Duration 与 `data/scenes.csv` 一致；`Scene ID` 前缀与 `data/scenes.csv` 的 `video_id` 一致；全表仅一个公开 Douyin URL；Coded elements 与 `data/environment.csv` 一致；Roles and actions 与 `data/behaviors.csv` 一致；内部许可列已移除。灯笼长廊相关场景 2 条，累计时长 6.9 秒。
