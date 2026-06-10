# 开源提交检查清单

本文档用于在提交 dataEval 到 GitHub 前做最后确认。

## 应提交内容

- `dataeval/` 源代码；
- `frontend/` 独立静态前端；
- `docs/` 文档；
- `examples/` 小型示例数据和 Manifest；
- `reports/` 示例评估报告；
- `scripts/` 可复现的数据准备和初始化脚本；
- `tests/` 单元测试；
- `README.md`、`pyproject.toml`、`.gitignore`。

## 不应提交内容

- `runtime/*.db`；
- `runtime/datasets/` 中的真实大文件；
- `*.log`；
- `*.pid`；
- `__pycache__/`；
- `.pytest_cache/`；
- `.venv/` 或 `venv/`；
- `.env`；
- 下载缓存、临时文件和本地调试产物。

## 当前开源范围说明

当前 dataEval 已支持：

- Manifest JSON 登记；
- CSV 结构化交通数据扫描画像；
- 3 大类、17 项质量指标；
- 30 个检测算子；
- FastAPI 接口；
- SQLite 本地运行数据库；
- 静态前端看板。

当前 dataEval 暂未完整支持：

- 非 CSV 数据的自动扫描画像；
- 视频、图片和复杂标注数据的专用质量算子；
- 生产级多用户权限；
- 大规模分布式评估任务调度。

## 提交前建议命令

```bash
python3 -m unittest discover -s tests
python3 -m dataeval examples/sample_traffic_dataset/manifest.json -o reports/latest-report.json
git status --short
```

## GitHub 提交建议

首次开源提交建议使用清晰的提交信息：

```bash
git add dataEval
git commit -m "chore: prepare dataEval for open source release"
git push
```
