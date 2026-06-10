from __future__ import annotations

import argparse
import json
from pathlib import Path

from dataeval.core.evaluator import evaluate_manifest, report_to_dict
from dataeval.core.manifest import load_manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Run dataset quality evaluation.")
    parser.add_argument("manifest", help="Path to dataset manifest JSON.")
    parser.add_argument("-o", "--output", default="reports/latest-report.json", help="Output report JSON path.")
    args = parser.parse_args()

    manifest, base_dir = load_manifest(args.manifest)
    report = evaluate_manifest(manifest, base_dir)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(report_to_dict(report), f, ensure_ascii=False, indent=2)

    print(f"报告已写入：{output_path}")
    print(f"总评分：{report.summary['总评分']}（{report.summary['风险等级']}）")
