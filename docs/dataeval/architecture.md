# 系统架构

## 设计原则

dataEval 的核心结构必须与评测规范保持一致：

```text
3 大类
  17 项指标
    检测算子
      原始值
      算子得分
      证据
      问题样本
      改进建议
```

这样网页端平台、JSON 报告和代码组织都能从规范出发，而不是只展示一串平铺的技术指标。

## 当前代码分层

```text
dataeval/
  spec/
    quality_spec.py                 # 3 大类和 17 项指标元数据
    operator_defaults.json          # 算子默认阈值、关键词和字段识别规则
    operator_config.py              # 默认配置读取入口
  core/
    manifest.py                     # 数据集清单读取
    profiler.py                     # 数据画像
    evaluator.py                    # 评估编排和层级报告生成
    scoring.py                      # 分数归一化和风险等级
    models.py                       # 数据模型
  operators/
    documentation/                  # 说明文档指标算子
    data_quality/                   # 数据质量指标算子
    model_application/              # 模型应用指标算子
    registry.py                     # 默认算子注册表
  storage/
    database.py                     # SQLite 连接和表结构初始化
    repository.py                   # 数据集、任务、报告、算子的持久化访问
  services/
    evaluation_service.py           # 评估执行、入库和平台聚合服务
  api/
    app.py                          # FastAPI 接口
  reporting/                        # 后续放 Markdown/PDF 报告生成逻辑
```

## 核心模块

### 数据集清单

通过 manifest 描述数据集基本信息、文件路径、Schema、标签体系、时效要求和说明文档字段。当前样例位于：

```text
examples/sample_traffic_dataset/manifest.json
```

### 数据画像

数据画像层负责计算各类算子共用的基础统计，包括：

- 文件可读性；
- 样本数量；
- 字段列表；
- 必填字段缺失率；
- 重复率；
- 标签分布；
- 时间范围；
- 样本预览。

### 算子运行层

每个算子必须挂载到一个具体指标，并输出：

- 算子 ID；
- 算子名称；
- 所属大类；
- 所属指标；
- 原始值；
- 0-100 分；
- 风险等级；
- 证据；
- 问题样本；
- 置信度；
- 改进建议。

当前算子默认规则采用“双层配置”：

- 仓库级共享默认值位于 `dataeval/spec/operator_defaults.json`；
- 数据集级差异通过 `manifest.expectations` 覆盖共享默认值。

### 评分引擎

评分引擎负责聚合：

- 算子得分；
- 指标得分；
- 三大类得分；
- 总评分；
- 是否满足“高质量数据集候选”规则。

当前规则：三大类得分均达到 90 分及以上，才标记为高质量候选。后续该规则会配置化。

### 报告服务

当前输出 JSON 报告：

```text
reports/latest-report.json
```

后续可扩展 Markdown、PDF 和接口化报告。

### 后台服务

当前已经引入 FastAPI 和 SQLite，形成“数据接入 -> 自动评估 -> 报告入库 -> 平台接口”的基础链路。

主要接口：

- `GET /api/platform`：返回网页端平台所需的数据集、报告、任务、算子和最近报告；
- `GET /api/datasets`：返回已登记数据集；
- `GET /api/reports`：返回历史评估结果列表；
- `GET /api/reports/latest`：返回最近一次完整评估报告；
- `GET /api/tasks`：返回评估任务记录；
- `GET /api/operators`：返回当前代码中已注册的检测算子；
- `POST /api/evaluations`：传入 manifest 路径并执行一次评估。

默认数据库位于：

```text
runtime/dataeval.db
```

该文件属于本地运行产物，不提交到 GitHub。换电脑后执行 `python3 scripts/init_demo_db.py` 即可重建本地数据库；若 FT-AED 真实数据切片存在，脚本会一并写入真实数据集和评估结果。

### 网页端平台

当前为静态 HTML/CSS/JavaScript，采用横屏系统布局。网页端优先读取 `http://127.0.0.1:8010/api/platform`，后台未启动时会先回退读取 `reports/ft-aed-real-report.json`，再后备读取 `reports/latest-report.json`，包含：

- 左侧模块导航；
- 数据集管理；
- 自动化评估任务状态；
- 网页端直接发起评估、等待完成并自动刷新任务与结果；
- 评估结果展示；
- 按“3 大类 -> 17 项指标 -> 检测算子”展开的指标明细；
- 算子管理与覆盖情况；
- 问题诊断和改进建议。

## 真实数据集接入实践

当前已经接入第一份真实交通开源数据集 FT-AED，并通过下载脚本、单日切片和 manifest 生成方式纳入仓库工作流。详见：

- `scripts/prepare_ft_aed_dataset.py`
- `docs/real_dataset_ft_aed.md`

## 后续技术演进

当前 MVP 已经具备本地 API 和 SQLite 持久化。后续可逐步引入：

- PostgreSQL：替换本地 SQLite，支撑多人、多环境和生产部署；
- Pandas/NumPy：处理更大规模结构化数据；
- Great Expectations：增强结构化数据规则检查；
- Sentence-Transformers/向量库：实现语义多样性和一致性；
- LLM-as-Judge：实现说明文档、安全、真实性和标注质量辅助评估；
- React/Next.js：升级为可交互的平台系统。
