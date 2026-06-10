# dataEval 数据质量评估模块

dataEval 是一个面向交通领域数据集的数据质量评估模块。它通过数据集清单 `manifest.json` 登记数据集，通过程序扫描生成数据画像 `profile`，再执行一组可解释的检测算子，最终输出质量评分、证据、问题样本和治理建议。

当前模块可作为独立评估工具运行，也可以嵌入交通数据综合平台，支撑数据集管理、自动化评估、评估结果展示和算子管理。

## 核心能力

- 基于 Manifest 的数据集登记。
- CSV 结构化交通数据扫描画像。
- 3 大类、17 项质量评估指标。
- 30 个已接入检测算子。
- 交通领域扩展指标体系。
- JSON 评估报告。
- SQLite 本地运行数据库。
- FastAPI 后端接口。
- 静态前端看板。

## 当前支持范围

| 数据类型 | 状态 | 说明 |
| --- | --- | --- |
| Manifest JSON | 已支持 | 数据集登记和评估入口 |
| CSV 结构化交通数据 | 已支持 | 当前自动扫描画像和算子评估主路径 |
| JSON / GeoJSON | 规划中 | 可登记清单，自动扫描 reader 待扩展 |
| 图片 / 视频 / 标注数据 | 待扩展 | 需要视觉数据画像和专用质量算子 |

## 快速开始

安装：

```bash
python3 -m pip install -e .
```

运行示例评估：

```bash
python3 -m dataeval examples/sample_traffic_dataset/manifest.json -o reports/latest-report.json
```

初始化演示数据库：

```bash
python3 scripts/init_demo_db.py
```

启动 API：

```bash
uvicorn dataeval.api.app:app --host 127.0.0.1 --port 8010
```

启动静态前端：

```bash
python3 -m http.server 8000
```

浏览器打开：

```text
http://localhost:8000/frontend/
```

运行测试：

```bash
python3 -m unittest discover -s tests
```

## 评估链路

```text
manifest.json
  -> DatasetManifest
  -> profile_dataset()
  -> 数据扫描画像 profile
  -> 检测算子
  -> OperatorResult
  -> EvaluationReport
  -> API / 前端 / JSON 报告
```

## 目录结构

```text
dataeval/
  api/                         # FastAPI 接口
  core/                        # manifest、profile、评估编排和评分模型
  operators/                   # 检测算子
  services/                    # 评估服务和平台聚合数据
  spec/                        # 指标规范、交通扩展规范和算子默认配置
  storage/                     # SQLite 表结构和仓储访问
docs/                          # 文档
examples/                      # 示例数据和 manifest
frontend/                      # 独立静态前端
reports/                       # 示例评估报告
scripts/                       # 初始化、数据准备和运行脚本
tests/                         # 单元测试
```

## 文档入口

- [开源说明](docs/open_source_overview.md)
- [快速开始](docs/quickstart.md)
- [Manifest 与数据扫描画像](docs/manifest_profile.md)
- [算子开发指南](docs/operator_development.md)
- [系统架构](docs/architecture.md)
- [指标与算子映射](docs/metrics.md)
- [算子目录与详细说明](docs/operator_catalog.md)

## API 概览

| 接口 | 说明 |
| --- | --- |
| `GET /api/platform` | 前端平台聚合数据 |
| `GET /api/datasets` | 数据集列表 |
| `GET /api/reports` | 评估结果列表 |
| `GET /api/operators` | 算子列表 |
| `POST /api/evaluations` | 发起自动化评估 |
| `GET /api/datasets/{dataset_id}/manifest` | 数据集清单详情 |
| `GET /api/datasets/{dataset_id}/scan-profile` | 数据扫描画像 |


