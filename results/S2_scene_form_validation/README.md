# S2 场景形式分类验证全量归档

本目录包含 SI Table S2 的来源全量结果：`summary.csv`（16 行 = 4 个实验 × 4 个累计暴露阈值）与 `regions.csv`（248 行 = 实验 × 分折/省级留出 × 阈值）。本文件由 `code/16_scene_form_sensitivity.py` 生成并核对；默认参数为 100 次街区重复（A/B）与 10 次省级重复（C/D），与第四轮全量归档一致。轻量或小型重抽样只用于流程检查，写入独立 smoke 输出目录，不覆盖本目录。

| 文件 | 内容 | 形式 |
| --- | --- | --- |
| [summary.csv](summary.csv) | 每个实验与阈值的目标 macro-F1、SD、准确率、超机会 F1 保留比例、特征数均值/最小/最大、零权重/零样本份额 | CSV（16 行） |
| [regions.csv](regions.csv) | 每个实验、分折（fold）与阈值的 macro-F1、SD、准确率、保留比例、测试样本数与特征数均值；省级折间等权汇总用于产生 summary | CSV（248 行） |
| [README.md](README.md) | 字段与实验定义 | Markdown 文本 |

## 实验定义

| experiment | 设计 |
| --- | --- |
| `A_original` | 街区留出划分；特征按全样本语料暴露排序 |
| `B_train_only` | 街区留出划分；特征排序与词表仅使用训练街区 |
| `C_province` | 留一省交叉验证；特征排序仅使用训练省 |
| `D_province_purged` | 同 C，并在训练集中额外清除与留出省共享来源视频的所有街区 |

阈值 `q` 为目标累计元素暴露份额：A/B/C/D 均报告 0.5、0.8、0.95、1.0；`q=1.0` 使用完整词表。`recovery_mean = (f1_mean − 0.25) / (f1_full − 0.25)`，其中 `f1_full` 为同实验、同折的完整词表 macro-F1；跨折先分别计算再汇总。

## 字段

`summary.csv`：

| 字段 | 含义 |
| --- | --- |
| `experiment` | 实验代码 A_original / B_train_only / C_province / D_province_purged |
| `q` | 目标累计暴露阈值（比例 0–1） |
| `f1_mean`, `f1_sd` | 重复/折间 macro-F1 的均值与标准差 |
| `accuracy_mean` | 准确率均值 |
| `recovery_mean` | 超机会 macro-F1 保留比例均值 `(macro_f1 − 0.25)/(同实验完整词表 macro_f1 − 0.25)` |
| `features_mean`, `features_min`, `features_max` | 达到该阈值所需词项数的均值、最小、最大（训练集排序实验为每次重复/折的均值极值） |
| `zero_share_mean` | 该累计暴露词表下零值/缺失相关的平均份额（诊断列） |

`regions.csv`：`experiment, fold, q, f1_mean, f1_sd, accuracy_mean, recovery_mean, n_test, features_mean`。`fold` 为街区重复编号或留出省编号；省级实验的 `summary.csv` 先按 fold 计算再在省间等权平均，不按测试样本数加权。

## 核心结果

- S2 主分析时长份额 67.1%；按街区内重复视频加权 67.2%；排除 220/222 未匹配视频 67.1%（连同 top80 1,623 等见 `results/SI/duplicate_video_sensitivity.csv`）。
- Table S2 展示（`results/SI/TableS2_scene_form_validation.csv` 由本目录 `summary.csv` 构建）：A 全样本排序 80% 暴露保留增益 99.8%；C 留省 100.3%；D 留省并清除共享来源视频 99.6%。
- 本目录的 `summary.csv` 与 `regions.csv` 是已核实的第四轮全量归档输出；`code/16_scene_form_sensitivity.py` 默认按全量 100/10 重算，`--smoke` 或 `--block-repeats 1 --province-repeats 1` 仅用于快速结构验证，不能把 smoke 数值当作发表值。
