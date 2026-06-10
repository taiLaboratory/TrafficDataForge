# 项目当前状态（2026-05-12）

本文档用于项目迁移和交接，帮助新的 Codex 或开发者快速理解 `dataEval` 当前已经完成的内容、如何运行，以及接下来优先推进什么。

## 一句话概况

`dataEval` 当前已经形成可运行的 MVP：支持基于 manifest 的数据集接入、CSV 数据画像、3 大类 17 项指标下的 30 个检测算子、JSON 报告输出、SQLite 本地持久化、FastAPI 后端接口，以及静态前端工作台。

## 当前已完成能力

### 评估引擎

- 已实现 `3 大类 -> 17 项指标 -> 30 个检测算子` 的报告层级与评分聚合。
- 已支持通过 manifest 读取结构化数据集并执行评估。
- 已支持输出标准 JSON 报告，供 CLI、API 和前端共用。
- 当前 profiler 以 CSV 全量读取为主，适合样例集和中等规模切片，不适合直接跑超大月度全量文件。

### 后端平台

- 已提供 `FastAPI + SQLite` 本地平台能力。
- 已支持：
  - 数据集登记；
  - 评估任务记录；
  - 历史报告保存；
  - 算子注册信息同步；
  - `POST /api/evaluations` 发起自动化评估。

### 前端平台

- 当前前端位于 `frontend/`，为静态 HTML/CSS/JavaScript 工作台。
- 已包含页面：
  - 总览；
  - 数据集管理；
  - 自动化评估；
  - 评估结果；
  - 算子管理。
- 已支持在“自动化评估”页：
  - 选择已登记数据集；
  - 或手动填写 manifest 路径；
  - 调用后端 API 发起评估；
  - 自动刷新任务和结果。
- 当前视觉已统一为蓝色科技风，并针对评估页、结果页的卡片间距和信息分组做过一轮整理。

## 真实数据集接入现状

### 已接入数据集

- 当前已接入第一份真实交通开源数据集：`FT-AED`
- 评估对象：
  - 数据集 ID：`ft-aed-nashville-2023-10-16`
  - 名称：`FT-AED 纳什维尔高速异常事件检测数据集（2023-10-16 工作日切片）`
- 当前已新增第二份真实交通开源数据集：`广州城市交通速度数据集`
  - 数据集 ID：`guangzhou-traffic-speed-2016-08-09-slice`
  - 名称：`广州城市交通速度数据集（2016-08/09 评估切片）`
- 当前又新增第三份真实交通开源数据集：`宣城城市个体出行轨迹数据集`
  - 数据集 ID：`xuancheng-trip-2019-week-slice`
  - 名称：`宣城城市个体出行轨迹数据集（2019 周切片）`

### 为什么采用切片

- 原始月度 CSV 约 `123 MB`，约 `940,800` 行。
- 为避免现阶段 profiler 一次性读入带来的内存和时延风险，当前采用真实数据的单工作日切片进行演示和评估。

### 已入库与已提交内容

- 已提交真实评估报告：
  - `reports/ft-aed-real-report.json`
  - `reports/guangzhou-traffic-speed-report.json`
  - `reports/xuancheng-trip-report.json`
- 已提交真实数据准备脚本：
  - `scripts/prepare_ft_aed_dataset.py`
  - `scripts/prepare_guangzhou_speed_dataset.py`
  - `scripts/prepare_xuancheng_trip_dataset.py`
- 已提交说明文档：
  - `docs/real_dataset_ft_aed.md`
  - `docs/real_dataset_guangzhou_speed.md`
  - `docs/real_dataset_xuancheng_trip.md`

### 未提交到 GitHub 的内容

- `runtime/datasets/` 下的原始 CSV、切片 CSV、manifest 和 summary 仍为本地产物，不纳入版本库。
- 原因：
  - 原始文件较大；
  - 运行期数据不适合作为仓库常驻内容；
  - 可以通过脚本再生成。

## 当前真实评估结果

报告文件：

- `reports/xuancheng-trip-report.json`

截至 `2026-05-12T11:25:54.184532+00:00` 的结果摘要：

- 总评分：`92.26`
- 风险等级：`优秀`
- 高质量候选：`否`
- 样本数：`50,000`

三大类得分：

- 说明文档指标：`100.0`
- 数据质量指标：`96.1`
- 模型应用指标：`80.69`

## 当前默认运行行为

### 前端读取逻辑

- 前端优先请求：`http://127.0.0.1:8010/api/platform`
- 若后端未启动：
  - 先回退读取 `reports/ft-aed-real-report.json`
  - 若不存在，再后备读取 `reports/latest-report.json`

这意味着：

- 即使后端未启动，前端也能默认展示 FT-AED 真实评估报告；
- 若后端启动且数据库已初始化，则页面会展示数据库中的最新评估结果与任务记录。

### 数据库初始化逻辑

执行：

```bash
python3 scripts/init_demo_db.py
```

当前行为：

- 始终写入样例数据集 `traffic-events-demo`；
- 如果本地存在 FT-AED 切片 manifest，则一并写入 FT-AED 数据集和真实评估结果；
- 如果本地存在广州城市速度切片 manifest，则一并写入广州数据集和真实评估结果；
- 如果本地存在宣城出行轨迹切片 manifest，则一并写入宣城数据集和真实评估结果。

## 换电脑后的最短恢复路径

1. 安装依赖：

```bash
python3 -m pip install -e .
```

2. 若需要恢复真实数据切片：

```bash
python3 scripts/prepare_ft_aed_dataset.py
python3 scripts/prepare_guangzhou_speed_dataset.py
python3 scripts/prepare_xuancheng_trip_dataset.py
```

3. 初始化本地数据库：

```bash
python3 scripts/init_demo_db.py
```

4. 启动后端：

```bash
uvicorn dataeval.api.app:app --host 127.0.0.1 --port 8010
```

5. 启动前端静态服务：

```bash
python3 -m http.server 8000
```

6. 打开：

```text
http://localhost:8000/frontend/
```

## 已知限制

- profiler 仍偏向一次性读入 CSV，不适合直接评估超大月度全量文件。
- FT-AED 当前已补充 `event_id`、`event_time`、`event_type`、`event_desc` 等语义字段，更适合一致性、时效性和文本类指标评估；但整月全量评估能力仍受 profiler 读入方式限制。
- 当前真实评估结果更适合用作 MVP 演示与链路验证，不应被误解为该真实数据集的最终客观质量结论。
- 目前尚未完成报告导出、趋势对比、批量任务调度、人工复核流等产品化能力。

## 接下来优先级建议

1. 优化 profiler 的大文件处理能力。
   将 CSV 统计改为流式或分块处理，为整月真实数据评估做准备。

2. 完善前端结果表达。
   为真实评估结果增加更强的摘要说明，避免用户把“代理评分”误读为“最终数据质量结论”。

3. 推进产品化能力。
   增加报告导出、历史趋势、任务筛选和数据集版本管理。

## 接手时优先阅读

- `README.md`
- `docs/architecture.md`
- `docs/metrics.md`
- `docs/roadmap.md`
- `docs/real_dataset_ft_aed.md`
- `frontend/app.js`
- `scripts/prepare_ft_aed_dataset.py`
