# 数据质量评估模块开源说明

dataEval 是交通领域数据集综合平台中的数据质量评估模块。它围绕“数据集清单登记、数据扫描画像、指标算子检测、质量评分、结果展示”形成一条可执行链路，用于帮助数据治理人员和算法开发人员快速判断一个数据集是否具备进一步治理、训练和应用的基础质量。

## 模块定位

dataEval 当前服务于三个目标：

1. 对数据集进行结构化登记，明确数据文件、Schema、标签、期望配置和说明文档。
2. 基于真实数据自动生成扫描画像，包括可读性、样本量、字段缺失、重复、标签分布、时间范围和类型违规等信息。
3. 按“评估维度 -> 评估指标 -> 检测算子”的层级输出质量评分、证据、问题样本和改进建议。

当前模块面向交通领域场景设计，适合结构化交通表格数据的质量评估，例如交通速度、流量、事件、轨迹切片、OD 统计等 CSV 数据集。视觉、视频、GeoJSON 等数据类型可以先登记清单，自动扫描画像和专用算子仍需继续扩展。

## 当前能力

- 基于 `manifest.json` 的数据集登记。
- CSV 数据扫描画像。
- 3 大类、17 项规范指标的评分框架。
- 30 个已接入检测算子。
- 交通领域扩展指标体系入口。
- JSON 评估报告输出。
- SQLite 本地运行数据库。
- FastAPI 平台接口。
- 静态前端看板，包含数据集管理、自动化评估、评估结果和算子管理。

## 评估链路

```text
manifest.json
  -> load_manifest()
  -> DatasetManifest
  -> profile_dataset()
  -> profile 数据扫描画像
  -> operator registry
  -> operator.run(manifest, profile)
  -> OperatorResult
  -> EvaluationReport
  -> API / 前端展示 / JSON 报告
```

其中：

- `manifest` 是数据集声明信息，来自数据接入或人工登记。
- `profile` 是程序扫描真实数据后得到的统计画像。
- `OperatorResult` 是每个算子的检测结果。
- `EvaluationReport` 是聚合后的完整质量评估报告。

## 代码结构

```text
dataEval/
  dataeval/
    api/                         # FastAPI 接口
    core/                        # manifest、profile、评估编排、评分模型
    operators/                   # 说明文档、数据质量、模型应用三类算子
    services/                    # 评估执行、入库和平台数据聚合
    spec/                        # 质量规范、交通扩展规范、算子默认配置
    storage/                     # SQLite 表结构和仓储访问
  docs/                          # 项目文档
  examples/                      # 示例 manifest 和样例数据
  frontend/                      # dataEval 独立静态前端
  reports/                       # 示例评估报告
  scripts/                       # 初始化、数据准备和运行脚本
  tests/                         # 单元测试
```

## 主要入口

| 入口 | 说明 |
| --- | --- |
| `dataeval/core/manifest.py` | 读取并校验数据集清单 |
| `dataeval/core/profiler.py` | 生成数据扫描画像 |
| `dataeval/core/evaluator.py` | 编排 profile 和算子运行 |
| `dataeval/operators/registry.py` | 注册当前可用算子 |
| `dataeval/spec/quality_spec.py` | 3 大类、17 项指标定义 |
| `dataeval/spec/traffic_domain_spec.py` | 交通领域扩展指标定义 |
| `dataeval/services/evaluation_service.py` | 后端评估服务和平台聚合数据 |
| `dataeval/api/app.py` | HTTP API |
| `frontend/index.html` | 独立前端入口 |

## 当前支持的数据集类型

| 类型 | 状态 | 说明 |
| --- | --- | --- |
| Manifest JSON | 已支持 | 数据集登记和评估入口 |
| CSV 结构化交通数据 | 已支持 | 当前自动扫描画像和算子评估的主路径 |
| JSON / GeoJSON | 规划中 | 可先登记清单，扫描 reader 和专用算子待扩展 |
| 图片 / 视频 / 标注数据 | 待扩展 | 需要视觉数据画像、标注质量和场景覆盖算子 |

## 运行产物与开源注意事项

以下内容属于本地运行产物或大文件数据，不建议提交到 GitHub：

- `runtime/*.db`
- `*.log`
- 大型真实数据集文件
- 临时下载目录
- Python / Node 缓存目录

建议提交：

- 源代码；
- 文档；
- 小型示例数据；
- 示例 manifest；
- 示例报告；
- 可复现的数据下载脚本。

