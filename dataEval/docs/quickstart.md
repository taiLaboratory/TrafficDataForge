# 快速开始

本文档说明如何在本地启动 dataEval 数据质量评估模块，并完成一次示例数据集评估。

## 1. 环境要求

建议环境：

- Python 3.11+
- pip
- 可选：Node.js，用于上层平台前端构建

dataEval 后端和评估引擎主要使用 Python 标准库、FastAPI 和 SQLite。当前 CSV 扫描画像不依赖 Pandas。

## 2. 安装

在 `dataEval` 目录下执行：

```bash
python3 -m pip install -e .
```

## 3. 运行一次命令行评估

使用示例数据集：

```bash
python3 -m dataeval examples/sample_traffic_dataset/manifest.json -o reports/latest-report.json
```

成功后会生成 JSON 评估报告：

```text
reports/latest-report.json
```

也可以直接执行演示脚本：

```bash
./scripts/run_demo.sh
```

## 4. 初始化本地数据库

```bash
python3 scripts/init_demo_db.py
```

该脚本会初始化 SQLite 数据库，并写入示例数据集、算子注册信息和演示评估结果。

默认数据库位置：

```text
runtime/dataeval.db
```

该文件是运行产物，不建议提交到 GitHub。

## 5. 启动后端 API

```bash
uvicorn dataeval.api.app:app --host 127.0.0.1 --port 8010
```

常用接口：

| 接口 | 说明 |
| --- | --- |
| `GET /api/platform` | 前端平台聚合数据 |
| `GET /api/datasets` | 数据集列表 |
| `GET /api/reports` | 评估结果列表 |
| `GET /api/operators` | 算子列表 |
| `POST /api/evaluations` | 发起自动化评估 |
| `GET /api/datasets/{dataset_id}/manifest` | 数据集清单详情 |
| `GET /api/datasets/{dataset_id}/scan-profile` | 数据扫描画像 |

## 6. 打开独立前端

在 `dataEval` 目录下启动静态服务：

```bash
python3 -m http.server 8000
```

浏览器打开：

```text
http://localhost:8000/frontend/
```

前端会优先读取：

```text
http://127.0.0.1:8010/api/platform
```

如果后端未启动，会回退读取 `reports/` 下的示例报告。

## 7. 运行测试

```bash
python3 -m unittest discover -s tests
```

## 8. 最小使用流程

```text
准备 CSV 数据
  -> 编写 manifest.json
  -> python3 -m dataeval path/to/manifest.json -o reports/latest-report.json
  -> 查看 JSON 报告
  -> 启动 API 和前端
  -> 在网页查看数据集、评分、算子和问题诊断
```

## 9. 常见问题

### 为什么评估需要 Manifest？

Manifest 是数据集清单。它告诉系统数据文件在哪里、字段应该是什么、哪些字段必填、标签字段是什么、期望样本规模是多少，以及说明文档是否完整。

### 当前是否只能自动扫描 CSV？

当前自动扫描画像主路径支持 CSV。其他类型可以先通过 Manifest 登记，但自动画像和专用算子需要继续扩展 reader 与算子逻辑。

### profile 是大模型生成的吗？

不是。当前 `profile` 是程序根据真实数据自动扫描出来的统计画像，生成逻辑在 `dataeval/core/profiler.py`。

