# 广州城市交通速度数据集评估说明

本文档记录 dataEval 新接入的第二份真实开源交通数据集，以及它在平台中的工作切片、评估方式和网页展示接入情况。

## 数据集来源

- 数据集名称：Urban Traffic Speed Dataset of Guangzhou, China
- 发布来源：中山大学相关研究成果
- 原始说明：GitHub 仓库与 Zenodo 页面
- 原始链接：
  - [GitHub 仓库](https://github.com/sysuits/urban-traffic-speed-dataset-Guangzhou)
  - [Zenodo DOI](http://doi.org/10.5281/zenodo.1205229)

## 当前接入方式

原始数据集包含 2016 年 8 月到 9 月、214 条匿名道路断面、10 分钟粒度的速度观测数据。  
为适配当前 `dataEval` 的 CSV 画像与评估链路，项目中制作了一个评估切片：

- 切片文件：`runtime/datasets/guangzhou_traffic_speed/processed/guangzhou-traffic-speed-2016-08-09-slice.csv`
- 切片范围：2016-08-01 与 2016-09-01 的观测片段
- 切片规模：60,768 条记录

## 切片字段

切片中包含以下字段：

| 字段 | 含义 |
| --- | --- |
| `snapshot_id` | 唯一快照 ID |
| `snapshot_time` | 快照时间 |
| `road_id` | 道路断面编号 |
| `day_id` | 原始日编号 |
| `time_id` | 原始时间窗编号 |
| `speed` | 速度值（km/h） |
| `speed_band` | 派生速度状态：低速 / 中速 / 高速 |
| `speed_desc` | 便于网页样例展示的文本描述 |

## 评估结论

当前切片已通过 dataEval 的 30 个算子评估，报告文件为：

- `reports/guangzhou-traffic-speed-report.json`

截至本次评估，结果摘要如下：

- 总评分：`90.91`
- 风险等级：`优秀`
- 高质量候选：`否`
- 样本数：`60,768`

三大类得分：

- 说明文档指标：`100.0`
- 数据质量指标：`96.83`
- 模型应用指标：`75.91`

## 网页展示

该数据集已经同步接入平台的“数据集管理”页面，并在数据集详情页展示：

- 基础信息；
- 接入与规模；
- 评估状态；
- 样例展示表格。

## 备注

该切片中的 `speed_band`、`speed_desc` 为评估友好型派生字段，目的是让当前平台的文档、一致性、时效性和样例展示能力可以在真实公开数据集上完整跑通。后续如果需要，也可以继续扩展到更接近原始表结构的版本。

