# AGENTS.md

## 项目目标

dataEval 是一个数据集质量评估平台。项目目标是围绕《高质量数据集 质量评测规范》的 3 大类、17 项指标，构建数据集评估引擎、评分体系和网页端管理系统。

第一阶段面向浙江交通领域数据集，包括高速公路运营数据、智慧养护数据、视频/感知类数据和交通行业大模型/RAG 语料。


## 核心结构

代码和报告都应遵循：

```text
三大类指标
  17项评测指标
    一个或多个检测算子
      原始值、得分、证据、问题样本、建议
```

当前算子目录：

```text
dataeval/operators/
  documentation/      # 说明文档指标算子
  data_quality/       # 数据质量指标算子
  model_application/  # 模型应用指标算子
```

规范元数据位于：

```text
dataeval/spec/quality_spec.py
```

## 关键文档

- `docs/open_source_overview.md`：开源模块说明与能力边界。
- `docs/roadmap.md`：阶段路线图。
- `docs/architecture.md`：系统模块和数据流。
- `docs/metrics.md`：17 项指标与检测算子映射。

## 运行命令

安装依赖：

```bash
python3 -m pip install -e .
```

运行样例评估：

```bash
python3 -m dataeval examples/sample_traffic_dataset/manifest.json -o reports/latest-report.json
```

初始化本地平台数据库：

```bash
python3 scripts/init_demo_db.py
```

启动后端 API：

```bash
uvicorn dataeval.api.app:app --host 127.0.0.1 --port 8010
```

运行测试：

```bash
python3 -m unittest discover -s tests
```

预览网页端平台：

```bash
python3 -m http.server 8000
```

打开 `http://localhost:8000/frontend/`。
