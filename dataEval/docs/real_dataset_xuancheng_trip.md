# 宣城城市个体出行轨迹数据集评估说明

本文档记录 dataEval 新接入的第三份真实开源交通数据集，以及它在平台中的工作切片、评估方式和网页展示接入情况。

## 数据集来源

- 数据集名称：City-Scale Synthetic Individual-level Vehicle Trip Data
- 发布来源：Figshare 公开论文集
- 原始引用：
  - [Figshare Collection](https://doi.org/10.6084/m9.figshare.c.6148536.v1)

## 当前接入方式

原始数据集包含宣城地区一周的个体出行轨迹，覆盖 1,829,218 条出行记录。  
为适配当前 `dataEval` 的 CSV 画像与评估链路，项目中制作了一个评估切片：

- 切片文件：`runtime/datasets/xuancheng_trip/processed/xuancheng-trip-2019-week-slice.csv`
- 切片规模：50,000 条记录
- 切片来源：原始 CSV 前 50,000 条记录

## 切片字段

切片中包含以下字段：

| 字段 | 含义 |
| --- | --- |
| `trip_id` | 唯一出行 ID |
| `departure_datetime` | 出发时间 |
| `Traveller_ID` | 出行者 ID |
| `Traveller_type` | 出行者类型 |
| `Date` | 出行日期 |
| `Departure_time` | 出发时刻 |
| `Time_slot` | 时间槽类别 |
| `O_zone` | 出发交通区 |
| `D_zone` | 到达交通区 |
| `Path` | 出行路径 |
| `path_hops` | 路径路段数 |
| `Duration` | 出行时长（分钟） |
| `trip_desc` | 便于网页样例展示的文本描述 |

## 评估结论

当前切片已通过 dataEval 的 30 个算子评估，报告文件为：

- `reports/xuancheng-trip-report.json`

截至本次评估，结果摘要如下：

- 总评分：`92.26`
- 风险等级：`优秀`
- 高质量候选：`否`
- 样本数：`50,000`

三大类得分：

- 说明文档指标：`100.0`
- 数据质量指标：`96.1`
- 模型应用指标：`80.69`

## 网页展示

该数据集已经同步接入平台的“数据集管理”页面，并在数据集详情页展示：

- 基础信息；
- 接入与规模；
- 评估状态；
- 样例展示表格。

## 备注

该切片保留了原始出行轨迹和时间槽类别，同时新增 `trip_desc` 方便网页展示与文本类算子评估。后续如果需要，也可以继续扩展到按日期或按出行类型分层的更细切片。

