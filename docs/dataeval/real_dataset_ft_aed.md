# FT-AED 真实数据集评估说明

本文档记录本仓库第一次接入真实交通开源数据集进行自动化评估的过程。

## 选择结论

本次选择的数据集为 **FT-AED（Freeway Traffic Anomalous Event Detection Dataset）**。

选择原因：

- 真实交通结构化数据，和当前 MVP 的 CSV 评估链路最匹配；
- 开源可获取，许可证清晰，便于复现；
- 聚焦高速公路异常事件检测，符合项目第一阶段交通领域方向；
- 数据字段包含时间、位置、车道级速度/流量/占有率，以及事故/人工异常标签，适合开展质量评估。

## 数据来源

- 仓库：`https://github.com/acoursey3/freeway-anomaly-data`
- 论文：`FT-AED: Benchmark dataset for early freeway traffic anomalous event detection`
- 许可证：`BSD 3-Clause`

## 当前接入方式

由于原始 CSV 由 Git LFS 管理，仓库内新增脚本：

```bash
python3 scripts/prepare_ft_aed_dataset.py
```

该脚本会完成以下工作：

1. 通过 Git LFS batch 接口下载真实 CSV；
2. 将原始数据保存到 `runtime/datasets/ft_aed/raw/`；
3. 从 2023-10-16 这个真实工作日中切片生成单日评估子集；
4. 为切片补充更适合评估链路的语义字段：
   - `event_id`：由时间和 milemarker 组合出的稳定样本 ID；
   - `event_time`：UTC 时间字符串；
   - `event_type`：由 `crash_record` 和 `human_label` 映射出的主标签；
   - `event_desc`：由时间、位置和 4 车道交通流特征拼接出的文本描述；
5. 在 `runtime/datasets/ft_aed/processed/` 下生成：
   - 切片 CSV；
   - `manifest.json`；
   - 摘要统计 JSON。

## 为什么先评估单日切片

原始月度文件约 123 MB，共 940,800 行。当前 MVP profiler 采用一次性读入 CSV 的方式，直接评估整月全量数据会显著增加内存和时延风险。

因此当前版本先采用 **真实数据 + 真实单工作日切片** 的方式，既保证评估对象真实，又能稳定复现和演示。

后续如果要做整月或全年数据评估，建议优先升级 profiler 为流式统计。

## 本次切片概况

- 数据集 ID：`ft-aed-nashville-2023-10-16`
- 日期：`2023-10-16`
- 样本量：`47,040`
- 结构：保留原始 `milemarker` 与 4 个车道的速度、流量、占有率字段，并新增语义评估视图字段
- 语义字段：
  - `event_id`
  - `event_time`
  - `event_type`
  - `event_desc`
- 标签体系：
  - `event_type=normal`
  - `event_type=human_anomaly`
  - `event_type=crash`

## 运行真实评估

准备真实数据后，可直接运行：

```bash
python3 -m dataeval runtime/datasets/ft_aed/processed/ft-aed-nashville-2023-10-16.manifest.json -o reports/ft-aed-real-report.json
```

或启动后端 API 后，在网页端自动化评估页直接填写该 manifest 路径发起评估。
