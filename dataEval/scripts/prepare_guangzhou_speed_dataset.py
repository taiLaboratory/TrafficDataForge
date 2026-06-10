from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path


DATASET_ID = "guangzhou-traffic-speed-2016-08-09-slice"
RAW_DIR = Path("runtime/datasets/guangzhou_traffic_speed/raw")
PROCESSED_DIR = Path("runtime/datasets/guangzhou_traffic_speed/processed")
RAW_AUG_PATH = RAW_DIR / "speeddata_Aug.csv"
RAW_SEP_PATH = RAW_DIR / "speeddata_Sep.csv"
SLICE_CSV_PATH = PROCESSED_DIR / f"{DATASET_ID}.csv"
MANIFEST_PATH = PROCESSED_DIR / f"{DATASET_ID}.manifest.json"
SUMMARY_PATH = PROCESSED_DIR / f"{DATASET_ID}.summary.json"

KEEP_DAY_IDS = {1, 32}
DAY_ID_BASES = {
    "aug": (datetime(2016, 8, 1), 1, 31),
    "sep": (datetime(2016, 9, 1), 32, 61),
}


def ensure_directories() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def day_id_to_date(day_id: int) -> datetime:
    if 1 <= day_id <= 31:
        return DAY_ID_BASES["aug"][0] + timedelta(days=day_id - 1)
    if 32 <= day_id <= 61:
        return DAY_ID_BASES["sep"][0] + timedelta(days=day_id - 32)
    raise ValueError(f"非法 day_id: {day_id}")


def speed_band(speed: float) -> str:
    if speed < 35:
        return "低速"
    if speed < 55:
        return "中速"
    return "高速"


def build_snapshot_time(day_id: int, time_id: int) -> str:
    day = day_id_to_date(day_id)
    slot_start = day + timedelta(minutes=(time_id - 1) * 10)
    return slot_start.strftime("%Y-%m-%d %H:%M:%S")


def build_snapshot_id(day_id: int, road_id: int, time_id: int) -> str:
    return f"gz-speed-{day_id:02d}-road-{road_id:03d}-time-{time_id:03d}"


def build_speed_desc(snapshot_time: str, road_id: int, speed: float, band: str) -> str:
    return f"{snapshot_time} 广州道路 {road_id} 号段，当前速度 {speed:.3f} km/h，属于{band}交通状态。"


def prepare_slice() -> dict[str, object]:
    rows_written = 0
    road_ids: set[str] = set()
    day_ids: set[str] = set()
    time_ids: set[str] = set()
    speed_values: list[float] = []
    label_counts: Counter[str] = Counter()
    preview_rows: list[dict[str, str]] = []
    source_files = []
    first_snapshot_time: str | None = None
    last_snapshot_time: str | None = None

    with SLICE_CSV_PATH.open("w", encoding="utf-8", newline="") as target:
        fieldnames = [
            "snapshot_id",
            "snapshot_time",
            "road_id",
            "day_id",
            "time_id",
            "speed",
            "speed_band",
            "speed_desc",
        ]
        writer = csv.DictWriter(target, fieldnames=fieldnames)
        writer.writeheader()

        for source_path in [RAW_AUG_PATH, RAW_SEP_PATH]:
            if not source_path.exists():
                continue
            source_files.append(source_path.name)
            with source_path.open("r", encoding="utf-8", newline="") as source:
                reader = csv.DictReader(source)
                for row in reader:
                    day_id = int(row["day_id"])
                    if day_id not in KEEP_DAY_IDS:
                        continue
                    time_id = int(row["time_id"])
                    road_id = int(row["road_id"])
                    speed = float(row["speed"])
                    band = speed_band(speed)
                    snapshot_time = build_snapshot_time(day_id, time_id)
                    processed_row = {
                        "snapshot_id": build_snapshot_id(day_id, road_id, time_id),
                        "snapshot_time": snapshot_time,
                        "road_id": str(road_id),
                        "day_id": str(day_id),
                        "time_id": str(time_id),
                        "speed": f"{speed:.3f}",
                        "speed_band": band,
                        "speed_desc": build_speed_desc(snapshot_time, road_id, speed, band),
                    }
                    writer.writerow(processed_row)
                    rows_written += 1
                    if first_snapshot_time is None:
                        first_snapshot_time = snapshot_time
                    last_snapshot_time = snapshot_time
                    road_ids.add(str(road_id))
                    day_ids.add(str(day_id))
                    time_ids.add(str(time_id))
                    speed_values.append(speed)
                    label_counts[band] += 1
                    if len(preview_rows) < 5:
                        preview_rows.append(processed_row)

    summary = {
        "dataset_id": DATASET_ID,
        "source_files": source_files,
        "sample_count": rows_written,
        "road_count": len(road_ids),
        "day_count": len(day_ids),
        "time_count": len(time_ids),
        "speed_min": min(speed_values) if speed_values else None,
        "speed_max": max(speed_values) if speed_values else None,
        "speed_average": sum(speed_values) / len(speed_values) if speed_values else None,
        "label_counts": dict(label_counts),
        "preview_rows": preview_rows,
        "start_time": first_snapshot_time,
        "end_time": last_snapshot_time,
    }

    SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def write_manifest(summary: dict[str, object]) -> None:
    manifest = {
        "dataset_id": DATASET_ID,
        "name": "广州城市交通速度数据集（2016-08/09 评估切片）",
        "dataset_type": "结构化交通速度时序数据集",
        "domain": "城市交通运行 / 交通流预测",
        "files": [
            {
                "path": SLICE_CSV_PATH.name,
                "format": "csv",
                "encoding": "utf-8",
            }
        ],
        "schema": {
            "fields": {
                "snapshot_id": {"type": "string", "required": True},
                "snapshot_time": {"type": "datetime", "required": True},
                "road_id": {"type": "integer", "required": True},
                "day_id": {"type": "integer", "required": True},
                "time_id": {"type": "integer", "required": True},
                "speed": {"type": "number", "required": True},
                "speed_band": {"type": "string", "required": True},
                "speed_desc": {"type": "text", "required": True},
            }
        },
        "labels": {
            "field": "speed_band",
            "classes": ["低速", "中速", "高速"],
        },
        "documentation": {
            "basic_info": {
                "sample_count": f"{summary['sample_count']} 条 10 分钟粒度记录（从官方两个月数据中抽取 8 月 1 日与 9 月 1 日切片）",
                "dataset_size": f"评估切片共 {summary['sample_count']} 条记录，来源于 2 份原始 CSV（8 月和 9 月）",
                "format": "CSV",
                "file_structure": "每行包含 snapshot_id、snapshot_time、road_id、day_id、time_id、speed、speed_band、speed_desc",
                "access_channel": "GitHub 官方仓库与 Zenodo 论文页面",
                "support_contact": "以原始论文与数据集仓库说明为准",
            },
            "content_features": {
                "modality": "结构化时序数据，带派生速度状态与文本描述",
                "distribution": f"覆盖 {summary['road_count']} 条道路、{summary['time_count']} 个时间窗口，速度范围 {summary['speed_min']:.3f}~{summary['speed_max']:.3f} km/h",
                "label_statistics": f"低速 {summary['label_counts'].get('低速', 0)} 条，中速 {summary['label_counts'].get('中速', 0)} 条，高速 {summary['label_counts'].get('高速', 0)} 条",
                "examples": "snapshot_time 与 speed_desc 可直接用于网页样例展示",
                "limitations": "原始数据本身不含事件标签，当前为评估友好的工作切片",
            },
            "construction_process": {
                "source": "广东广州城市交通速度公开数据集，来源论文与 GitHub 仓库",
                "collection_method": "基于匿名道路断面的 10 分钟速度观测数据",
                "processing_flow": "下载原始 CSV -> 选择 8 月 1 日与 9 月 1 日切片 -> 派生 snapshot_time、speed_band、speed_desc -> 生成评估切片",
                "annotation_rules": "speed_band 为基于速度阈值的评估辅助标签，不是原始人工标注",
                "version_control": "下载脚本、manifest 和评估报告纳入 dataEval 仓库管理",
            },
            "application_instruction": {
                "license": "公开下载，建议按原始论文引用并遵循数据集页面说明",
                "target_scenario": "交通流预测、速度分析、路况感知、时序建模",
                "evaluation_method": "采用 dataEval 的文档、数据质量与模型应用算子进行综合评估",
                "benchmark_result": "原始论文以交通速度重建与补全任务为主，未在本切片中直接复现统一 benchmark",
                "application_case": "城市路网速度预测、拥堵分析、时空模式挖掘",
            },
        },
        "expectations": {
            "minimum_samples": 50000,
            "timestamp_field": "snapshot_time",
            "minimum_time_span_days": 30,
            "max_age_days": 3650,
            "minimum_class_balance_ratio": 0.2,
            "annotation_key_fields": ["snapshot_id", "snapshot_time", "road_id", "speed_band"],
            "min_average_text_tokens": 6,
            "max_average_text_tokens": 36,
            "text_fields": ["speed_desc"],
            "domain_keywords": ["交通", "道路", "路段", "速度", "广州", "拥堵", "时序", "traffic", "speed", "segment"],
            "label_keywords": {
                "低速": ["低速", "slow", "congested", "缓行"],
                "中速": ["中速", "medium", "stable", "平稳"],
                "高速": ["高速", "fast", "free-flow", "畅通"],
            },
            "risk_terms": ["拥堵", "异常", "故障"],
            "sensitive_fields": [],
            "duplicate_recommendation_threshold": 0.02,
            "min_text_length": 12,
            "near_duplicate_threshold": 0.9,
            "information_entropy_target": 0.42,
            "information_entropy_issue_threshold": 0.1,
            "minimum_lexical_diversity": 0.28,
            "id_field": "snapshot_id",
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    ensure_directories()
    summary = prepare_slice()
    write_manifest(summary)
    print(f"已生成广州交通速度数据集切片：{SLICE_CSV_PATH}")
    print(f"manifest 已生成：{MANIFEST_PATH}")


if __name__ == "__main__":
    main()
