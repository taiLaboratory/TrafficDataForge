from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path


DATASET_ID = "xuancheng-trip-2019-week-slice"
RAW_DIR = Path("runtime/datasets/xuancheng_trip/raw")
PROCESSED_DIR = Path("runtime/datasets/xuancheng_trip/processed")
RAW_CSV_PATH = RAW_DIR / "synthetic_trip_full_or_slice.csv"
SLICE_CSV_PATH = PROCESSED_DIR / f"{DATASET_ID}.csv"
MANIFEST_PATH = PROCESSED_DIR / f"{DATASET_ID}.manifest.json"
SUMMARY_PATH = PROCESSED_DIR / f"{DATASET_ID}.summary.json"


def ensure_directories() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def build_trip_id(traveller_id: str, date: str, departure_time: str, o_zone: str, d_zone: str) -> str:
    return f"xuancheng-{traveller_id}-{date.replace('-', '')}-{departure_time.replace(':', '')}-{o_zone}-{d_zone}"


def build_departure_datetime(date: str, departure_time: str) -> str:
    return datetime.strptime(f"{date} {departure_time}", "%Y-%m-%d %H:%M").strftime("%Y-%m-%d %H:%M:%S")


def build_trip_desc(row: dict[str, str], departure_datetime: str) -> str:
    return (
        f"{departure_datetime} 宣城个体出行记录，出行者类型为 {row['Traveller_type']}，"
        f"从交通区 {row['O_zone']} 出发，前往交通区 {row['D_zone']}，"
        f"路径包含 {row['Path']}，预计耗时 {row['Duration']} 分钟，属于 {row['Time_slot']} 时段。"
    )


def prepare_slice() -> dict[str, object]:
    label_counts: Counter[str] = Counter()
    traveller_types: Counter[str] = Counter()
    road_hop_values: list[int] = []
    duration_values: list[float] = []
    departure_dates: list[str] = []
    preview_rows: list[dict[str, str]] = []
    row_count = 0

    with RAW_CSV_PATH.open("r", encoding="utf-8", newline="") as source, SLICE_CSV_PATH.open(
        "w", encoding="utf-8", newline=""
    ) as target:
        reader = csv.DictReader(source)
        fieldnames = [
            "trip_id",
            "departure_datetime",
            "Traveller_ID",
            "Traveller_type",
            "Date",
            "Departure_time",
            "Time_slot",
            "O_zone",
            "D_zone",
            "Path",
            "path_hops",
            "Duration",
            "trip_desc",
        ]
        writer = csv.DictWriter(target, fieldnames=fieldnames)
        writer.writeheader()

        for row in reader:
            departure_datetime = build_departure_datetime(row["Date"], row["Departure_time"])
            trip_id = build_trip_id(row["Traveller_ID"], row["Date"], row["Departure_time"], row["O_zone"], row["D_zone"])
            path_hops = len([segment for segment in row["Path"].split("-") if segment.strip()])
            trip_desc = build_trip_desc(row, departure_datetime)
            processed = {
                "trip_id": trip_id,
                "departure_datetime": departure_datetime,
                "Traveller_ID": row["Traveller_ID"],
                "Traveller_type": row["Traveller_type"],
                "Date": row["Date"],
                "Departure_time": row["Departure_time"],
                "Time_slot": row["Time_slot"],
                "O_zone": row["O_zone"],
                "D_zone": row["D_zone"],
                "Path": row["Path"],
                "path_hops": str(path_hops),
                "Duration": row["Duration"],
                "trip_desc": trip_desc,
            }
            writer.writerow(processed)
            row_count += 1
            label_counts[row["Time_slot"]] += 1
            traveller_types[row["Traveller_type"]] += 1
            road_hop_values.append(path_hops)
            duration_values.append(float(row["Duration"]))
            departure_dates.append(row["Date"])
            if len(preview_rows) < 5:
                preview_rows.append(processed)

    summary = {
        "dataset_id": DATASET_ID,
        "sample_count": row_count,
        "label_counts": dict(label_counts),
        "traveller_type_counts": dict(traveller_types),
        "path_hop_min": min(road_hop_values) if road_hop_values else None,
        "path_hop_max": max(road_hop_values) if road_hop_values else None,
        "duration_min": min(duration_values) if duration_values else None,
        "duration_max": max(duration_values) if duration_values else None,
        "duration_average": sum(duration_values) / len(duration_values) if duration_values else None,
        "date_min": min(departure_dates) if departure_dates else None,
        "date_max": max(departure_dates) if departure_dates else None,
        "preview_rows": preview_rows,
    }
    SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def write_manifest(summary: dict[str, object]) -> None:
    label_classes = sorted(summary["label_counts"].keys())
    manifest = {
        "dataset_id": DATASET_ID,
        "name": "宣城城市个体出行轨迹数据集（2019 周切片）",
        "dataset_type": "结构化交通出行轨迹数据集",
        "domain": "城市交通运行 / 出行行为分析",
        "files": [
            {
                "path": SLICE_CSV_PATH.name,
                "format": "csv",
                "encoding": "utf-8",
            }
        ],
        "schema": {
            "fields": {
                "trip_id": {"type": "string", "required": True},
                "departure_datetime": {"type": "datetime", "required": True},
                "Traveller_ID": {"type": "string", "required": True},
                "Traveller_type": {"type": "string", "required": True},
                "Date": {"type": "date", "required": True},
                "Departure_time": {"type": "string", "required": True},
                "Time_slot": {"type": "string", "required": True},
                "O_zone": {"type": "string", "required": True},
                "D_zone": {"type": "string", "required": True},
                "Path": {"type": "text", "required": True},
                "path_hops": {"type": "integer", "required": True},
                "Duration": {"type": "number", "required": True},
                "trip_desc": {"type": "text", "required": True},
            }
        },
        "labels": {
            "field": "Time_slot",
            "classes": label_classes,
        },
        "documentation": {
            "basic_info": {
                "sample_count": f"{summary['sample_count']} 条个体出行记录工作切片",
                "dataset_size": "由 1,829,218 条原始出行记录中截取前 50,000 条组成的评估切片",
                "format": "CSV",
                "file_structure": "每行包含 trip_id、departure_datetime、Traveller_ID、Traveller_type、Date、Departure_time、Time_slot、O_zone、D_zone、Path、path_hops、Duration、trip_desc",
                "access_channel": "Figshare 公开数据集页面",
                "support_contact": "以 Figshare 条目和论文说明为准",
            },
            "content_features": {
                "modality": "结构化出行轨迹数据，带路径文本描述",
                "distribution": f"覆盖 {len(label_classes)} 个时间槽类别，出行时长范围 {summary['duration_min']:.2f}~{summary['duration_max']:.2f} 分钟",
                "label_statistics": "时间槽类别分布较均衡，可用于多类评估",
                "examples": "trip_desc 字段可直接用于网页样例展示",
                "limitations": "本切片仅为前 50,000 条记录，不代表全集的全量分布",
            },
            "construction_process": {
                "source": "Figshare 公开论文集 City-Scale Synthetic Individual-level Vehicle Trip Data",
                "collection_method": "基于自动车辆识别（AVI）数据合成的个体车辆出行记录",
                "processing_flow": "下载原始 CSV -> 截取前 50,000 条记录 -> 派生 trip_id、departure_datetime、path_hops、trip_desc -> 生成评估切片",
                "annotation_rules": "Time_slot 来自原始数据字段，不是额外人工标注",
                "version_control": "下载脚本、manifest 和评估报告纳入 dataEval 仓库管理",
            },
            "application_instruction": {
                "license": "公开论文集资源，建议按 Figshare 论文引用",
                "target_scenario": "出行行为分析、出行需求建模、路径流量估计、交通模拟",
                "evaluation_method": "采用 dataEval 的文档、数据质量与模型应用算子进行综合评估",
                "benchmark_result": "公开论文以个体出行合成与交通仿真应用为主，本切片未单独复现其原始实验",
                "application_case": "交通模拟、出行链建模、OD 分析、路径预测",
            },
        },
        "expectations": {
            "minimum_samples": 40000,
            "timestamp_field": "departure_datetime",
            "minimum_time_span_days": 7,
            "max_age_days": 3650,
            "minimum_class_balance_ratio": 0.2,
            "annotation_key_fields": ["trip_id", "departure_datetime", "Traveller_ID", "O_zone", "D_zone", "Path"],
            "min_average_text_tokens": 12,
            "max_average_text_tokens": 120,
            "text_fields": ["Path", "trip_desc"],
            "domain_keywords": ["交通", "出行", "路径", "路网", "道路", "trip", "route", "zone", "traveller", "vehicle", "Xuancheng", "宣城"],
            "label_keywords": {
                "Night": ["Night", "夜间"],
                "Morning_flat": ["Morning_flat", "早平峰"],
                "Morning_peak": ["Morning_peak", "早高峰"],
                "Noon_flat": ["Noon_flat", "午平峰"],
                "Noon_peak": ["Noon_peak", "午高峰"],
                "Evening_flat": ["Evening_flat", "晚平峰"],
                "Evening_peak": ["Evening_peak", "晚高峰"],
            },
            "risk_terms": ["拥堵", "异常", "事故"],
            "sensitive_fields": [],
            "duplicate_recommendation_threshold": 0.02,
            "min_text_length": 20,
            "near_duplicate_threshold": 0.9,
            "information_entropy_target": 0.4,
            "information_entropy_issue_threshold": 0.1,
            "minimum_lexical_diversity": 0.25,
            "id_field": "trip_id",
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    ensure_directories()
    summary = prepare_slice()
    write_manifest(summary)
    print(f"已生成宣城出行轨迹切片：{SLICE_CSV_PATH}")
    print(f"manifest 已生成：{MANIFEST_PATH}")


if __name__ == "__main__":
    main()
