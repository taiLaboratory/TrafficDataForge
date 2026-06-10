from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dataeval.services.evaluation_service import evaluate_and_store
from dataeval.storage.database import connect, initialize


def main() -> None:
    manifest_paths = [
        Path("examples/sample_traffic_dataset/manifest.json"),
        Path("runtime/datasets/ft_aed/processed/ft-aed-nashville-2023-10-16.manifest.json"),
        Path("runtime/datasets/guangzhou_traffic_speed/processed/guangzhou-traffic-speed-2016-08-09-slice.manifest.json"),
        Path("runtime/datasets/xuancheng_trip/processed/xuancheng-trip-2019-week-slice.manifest.json"),
    ]
    conn = connect()
    try:
        initialize(conn)
        reports = []
        for manifest_path in manifest_paths:
            if manifest_path.exists():
                reports.append(evaluate_and_store(conn, manifest_path))
    finally:
        conn.close()
    if not reports:
        raise FileNotFoundError("未找到可初始化的数据集 manifest。")
    report = reports[-1]
    print(f"示例数据库已初始化，最近报告：{report['dataset']['名称']} / {report['summary']['总评分']} 分")


if __name__ == "__main__":
    main()
