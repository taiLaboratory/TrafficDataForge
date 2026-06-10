from __future__ import annotations

import json
import sqlite3
import sys
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_DB = ROOT / "dataEval" / "runtime" / "dataeval.db"
WRONG_DB = ROOT.parent / "runtime" / "dataeval.db"


def fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=8) as response:
        return json.load(response)


def count_db(path: Path) -> dict[str, int | str]:
    if not path.exists():
        return {"exists": 0}
    conn = sqlite3.connect(path)
    try:
        counts: dict[str, int | str] = {"exists": 1}
        for table in ("datasets", "operators", "evaluation_reports", "evaluation_tasks"):
            try:
                counts[table] = int(conn.execute(f"select count(*) from {table}").fetchone()[0])
            except Exception as exc:
                counts[table] = f"ERROR: {exc}"
        return counts
    finally:
        conn.close()


def assert_platform(name: str, url: str, require_data: bool = True) -> None:
    payload = fetch_json(url)
    datasets = len(payload.get("datasets") or [])
    operators = len(payload.get("operators") or [])
    reports = len(payload.get("reports") or [])
    supported = len(payload.get("supported_dataset_types") or [])
    print(f"{name}: datasets={datasets}, operators={operators}, reports={reports}, supported_types={supported}")
    if require_data and (datasets <= 0 or operators <= 0):
        raise AssertionError(f"{name} 返回空数据，通常是 dataEval API 启动目录或数据库路径错误")


def main() -> int:
    print(f"expected_db={EXPECTED_DB}")
    print(f"expected_db_counts={count_db(EXPECTED_DB)}")
    if WRONG_DB.exists():
        print(f"warning_wrong_db_exists={WRONG_DB}")
        print(f"wrong_db_counts={count_db(WRONG_DB)}")

    assert_platform("dataEval API", "http://127.0.0.1:8010/api/platform")
    assert_platform("TrafficDataForge proxy", "http://127.0.0.1:5173/dataeval-api/platform")

    wrapper = ROOT / "frontend" / "src" / "qualityPages.tsx"
    native_app = ROOT / "frontend" / "public" / "dataeval-native" / "app.js"
    wrapper_text = wrapper.read_text(encoding="utf-8")
    native_text = native_app.read_text(encoding="utf-8")
    required_markers = [
        ("wrapper shadowRoot query patch", "shadowRoot.querySelector"),
        ("wrapper render assertion", "dataEval 渲染失败"),
        ("native auto api base", "dataeval-api"),
    ]
    for label, marker in required_markers:
        target = wrapper_text if label.startswith("wrapper") else native_text
        if marker not in target:
            raise AssertionError(f"缺少健康保护标记：{label}")
        print(f"{label}: ok")

    print("QUALITY_EVAL_HEALTH_OK")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"QUALITY_EVAL_HEALTH_FAIL: {exc}", file=sys.stderr)
        raise
