# dataEval

dataEval 是一个数据集质量评估平台，目标是围绕《高质量数据集 质量评测规范》的 3 大类、17 项指标，构建可执行的检测算子、评分引擎和网页端管理系统。

当前项目重点：

- 数据集评估引擎：读取数据集清单，执行数据画像和检测算子。
- 规范化评分体系：按照“3 大类 -> 17 项指标 -> 检测算子”的层级计算分数。
- 网页端平台：包含数据集管理、数据集质量自动化评估、评估结果展示、算子管理与展示。
- 交通领域扩展：后续面向浙江交通数据集补充场景化增强指标。

## 快速开始

安装本项目和接口依赖：

```bash
python3 -m pip install -e .
```

运行样例数据集评估：

```bash
python3 -m dataeval examples/sample_traffic_dataset/manifest.json -o reports/latest-report.json
```

或执行脚本：

```bash
./scripts/run_demo.sh
```

运行测试：

```bash
python3 -m unittest discover -s tests
```

启动后端 API 和示例数据库：

```bash
python3 scripts/init_demo_db.py
uvicorn dataeval.api.app:app --host 127.0.0.1 --port 8010
```

预览网页端平台。网页端会优先读取 `http://127.0.0.1:8010/api/platform`，后台未启动时会先回退读取 `reports/ft-aed-real-report.json`，再后备读取 `reports/latest-report.json`：

```bash
python3 -m http.server 8000
```

然后打开：

```text
http://localhost:8000/frontend/
```

## 当前 MVP

当前版本已经具备：

- 基于 manifest 的数据集登记方式；
- CSV 数据画像；
- 3 大类、17 项指标的报告层级；
- 30 个可执行检测算子，覆盖全部 17 个规范指标；
- 后续新增高阶算子时，继续挂载到对应大类和指标下；
- JSON 评估报告生成；
- SQLite 保存数据集、评估任务、历史报告和算子注册信息；
- FastAPI 提供平台数据、数据集、报告、任务和算子接口；
- 横屏工作台布局，优先读取后台 API 数据，本地报告作为兜底。
- 前端本地回退优先展示真实数据集 FT-AED 的评估报告，后备再读取 `reports/latest-report.json`。
- 算子默认阈值、关键词和字段识别规则集中配置在 `dataeval/spec/operator_defaults.json`，同时支持 `manifest.expectations` 按数据集覆盖。
- 网页端已支持直接填写 manifest 路径并发起自动化评估，完成后自动刷新任务和结果展示。

## 关键文档

- `数据集质量评估工作调研.md`：项目调研资料。
- `docs/roadmap.md`：项目路线图。
- `docs/current_status.md`：迁移/交接用的项目当前状态说明。
- `docs/architecture.md`：系统架构。
- `docs/metrics.md`：指标与算子映射。
- `docs/real_dataset_ft_aed.md`：真实开源交通数据集 FT-AED 的接入与评估说明。
- `AGENTS.md`：Codex 协作约定。
