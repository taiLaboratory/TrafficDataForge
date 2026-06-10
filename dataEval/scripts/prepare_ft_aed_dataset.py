from __future__ import annotations

import csv
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen


DATASET_ID = "ft-aed-nashville-2023-10-16"
RAW_DIR = Path("runtime/datasets/ft_aed/raw")
PROCESSED_DIR = Path("runtime/datasets/ft_aed/processed")
RAW_CSV_PATH = RAW_DIR / "nashville_freeway_anomaly.csv"
SLICE_CSV_PATH = PROCESSED_DIR / f"{DATASET_ID}.csv"
MANIFEST_PATH = PROCESSED_DIR / f"{DATASET_ID}.manifest.json"
SUMMARY_PATH = PROCESSED_DIR / f"{DATASET_ID}.summary.json"
TARGET_DAY = "2023-10-16"
LFS_BATCH_URL = "https://github.com/acoursey3/freeway-anomaly-data.git/info/lfs/objects/batch"
RAW_FILE_OID = "9bde51bd3e57ebffec6145b16f6b3ea724394a748f1d8483c9485e8a6ab42490"
RAW_FILE_SIZE = 123234268
SEMANTIC_FIELDS = ["event_id", "event_time", "event_type", "event_desc"]


def ensure_directories() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def ensure_raw_csv() -> None:
    if RAW_CSV_PATH.exists() and RAW_CSV_PATH.stat().st_size == RAW_FILE_SIZE:
        return

    payload = json.dumps(
        {
            "operation": "download",
            "transfers": ["basic"],
            "objects": [{"oid": RAW_FILE_OID, "size": RAW_FILE_SIZE}],
        }
    ).encode("utf-8")
    request = Request(
        LFS_BATCH_URL,
        data=payload,
        headers={
            "Accept": "application/vnd.git-lfs+json",
            "Content-Type": "application/vnd.git-lfs+json",
        },
    )
    with urlopen(request, timeout=30) as response:
        href = json.loads(response.read().decode("utf-8"))["objects"][0]["actions"]["download"]["href"]

    with urlopen(href, timeout=60) as response, RAW_CSV_PATH.open("wb") as output:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            output.write(chunk)


def prepare_slice() -> dict[str, object]:
    label_counts: defaultdict[str, int] = defaultdict(int)
    rows = 0
    time_values: list[int] = []
    milemarkers: set[str] = set()

    with RAW_CSV_PATH.open("r", encoding="utf-8", newline="") as source, SLICE_CSV_PATH.open(
        "w", encoding="utf-8", newline=""
    ) as target:
        reader = csv.DictReader(source)
        raw_fieldnames = reader.fieldnames or []
        fieldnames = SEMANTIC_FIELDS + raw_fieldnames
        writer = csv.DictWriter(target, fieldnames=fieldnames)
        writer.writeheader()

        for row in reader:
            unix_time = int(float(row["unix_time"]))
            current_day = datetime.fromtimestamp(unix_time, tz=timezone.utc).strftime("%Y-%m-%d")
            if current_day != TARGET_DAY:
                continue
            semantic_row = build_semantic_row(row, unix_time)
            writer.writerow({**semantic_row, **row})
            rows += 1
            label = semantic_row["event_type"]
            label_counts[label] += 1
            time_values.append(unix_time)
            milemarkers.add(row["milemarker"])

    start_time = datetime.fromtimestamp(min(time_values), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S") if time_values else ""
    end_time = datetime.fromtimestamp(max(time_values), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S") if time_values else ""

    summary = {
        "dataset_id": DATASET_ID,
        "target_day": TARGET_DAY,
        "sample_count": rows,
        "milemarker_count": len(milemarkers),
        "label_counts": dict(label_counts),
        "start_time": start_time,
        "end_time": end_time,
    }
    SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def build_semantic_row(row: dict[str, str], unix_time: int | None = None) -> dict[str, str]:
    normalized_time = unix_time if unix_time is not None else int(float(row["unix_time"]))
    event_time = format_event_time(normalized_time)
    event_type = build_event_type(row)
    event_id = build_event_id(event_time, row["milemarker"])
    event_desc = build_event_desc(row, event_time, event_type)
    return {
        "event_id": event_id,
        "event_time": event_time,
        "event_type": event_type,
        "event_desc": event_desc,
    }


def build_event_type(row: dict[str, str]) -> str:
    if row.get("crash_record") == "1":
        return "crash"
    if row.get("human_label") == "1":
        return "human_anomaly"
    return "normal"


def build_event_id(event_time: str, milemarker: str) -> str:
    compact_time = event_time.replace("-", "").replace(":", "").replace(" ", "T")
    milemarker_token = milemarker.replace(".", "p")
    return f"ft-aed-{compact_time}-mm-{milemarker_token}"


def build_event_desc(row: dict[str, str], event_time: str, event_type: str) -> str:
    speed_values = [float(row[f"lane{lane}_speed"]) for lane in range(1, 5)]
    volume_values = [float(row[f"lane{lane}_volume"]) for lane in range(1, 5)]
    occupancy_values = [float(row[f"lane{lane}_occ"]) for lane in range(1, 5)]
    lane_speeds = [format_metric(str(value), digits=1) for value in speed_values]
    lane_volumes = [format_metric(str(value), digits=0) for value in volume_values]
    lane_occupancies = [format_metric(str(value), digits=0) for value in occupancy_values]
    avg_speed = sum(speed_values) / len(speed_values)
    avg_volume = sum(volume_values) / len(volume_values)
    avg_occupancy = sum(occupancy_values) / len(occupancy_values)
    speed_state = classify_speed_state(avg_speed)
    volume_state = classify_volume_state(avg_volume)
    occupancy_state = classify_occupancy_state(avg_occupancy)

    if event_type == "crash":
        status_text = "crash event with official crash_record label."
    elif event_type == "human_anomaly":
        status_text = "human-labeled traffic anomaly without official crash record."
    else:
        status_text = "normal traffic flow snapshot without crash or anomaly label."

    return (
        f"{status_text} Observed at milemarker {row['milemarker']} on {event_time} UTC. "
        f"Traffic state is {speed_state} speed, {volume_state} volume, and {occupancy_state} occupancy. "
        f"Lane speeds mph: [{', '.join(lane_speeds)}]; "
        f"lane volumes per 30s: [{', '.join(lane_volumes)}]; "
        f"lane occupancies: [{', '.join(lane_occupancies)}]."
    )


def format_event_time(unix_time: int) -> str:
    return datetime.fromtimestamp(unix_time, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def format_metric(value: str, digits: int) -> str:
    number = float(value)
    if digits == 0:
        return str(int(round(number)))
    return f"{number:.{digits}f}"


def classify_speed_state(avg_speed: float) -> str:
    if avg_speed < 45:
        return "congested"
    if avg_speed < 60:
        return "stable"
    return "free-flow"


def classify_volume_state(avg_volume: float) -> str:
    if avg_volume < 2:
        return "light"
    if avg_volume < 4:
        return "moderate"
    return "heavy"


def classify_occupancy_state(avg_occupancy: float) -> str:
    if avg_occupancy < 3:
        return "low"
    if avg_occupancy < 6:
        return "medium"
    return "high"


def write_manifest(summary: dict[str, object]) -> None:
    manifest = {
        "dataset_id": DATASET_ID,
        "name": "FT-AED 纳什维尔高速异常事件检测数据集（2023-10-16 工作日切片）",
        "dataset_type": "结构化高速交通异常检测数据集",
        "domain": "高速公路运营 / 异常事件检测",
        "files": [
            {
                "path": SLICE_CSV_PATH.name,
                "format": "csv",
                "encoding": "utf-8",
            }
        ],
        "schema": {
            "fields": {
                "event_id": {"type": "string", "required": True},
                "event_time": {"type": "datetime", "required": True},
                "event_type": {"type": "string", "required": True},
                "event_desc": {"type": "text", "required": True},
                "day": {"type": "integer", "required": True},
                "unix_time": {"type": "integer", "required": True},
                "milemarker": {"type": "number", "required": True},
                "lane1_speed": {"type": "number", "required": True},
                "lane1_volume": {"type": "number", "required": True},
                "lane1_occ": {"type": "number", "required": True},
                "lane2_speed": {"type": "number", "required": True},
                "lane2_volume": {"type": "number", "required": True},
                "lane2_occ": {"type": "number", "required": True},
                "lane3_speed": {"type": "number", "required": True},
                "lane3_volume": {"type": "number", "required": True},
                "lane3_occ": {"type": "number", "required": True},
                "lane4_speed": {"type": "number", "required": True},
                "lane4_volume": {"type": "number", "required": True},
                "lane4_occ": {"type": "number", "required": True},
                "human_label": {"type": "integer", "required": True},
                "crash_record": {"type": "integer", "required": True},
            }
        },
        "labels": {
            "field": "event_type",
            "classes": ["normal", "human_anomaly", "crash"],
        },
        "expectations": {
            "minimum_samples": 40000,
            "timestamp_field": "event_time",
            "minimum_time_span_days": 1,
            "max_age_days": 1200,
            "minimum_class_balance_ratio": 0.001,
            "annotation_key_fields": ["event_id", "event_time", "event_type", "milemarker", "crash_record", "human_label"],
            "min_average_text_tokens": 1,
            "max_average_text_tokens": 24,
            "text_fields": ["event_desc"],
            "domain_keywords": [
                "freeway",
                "highway",
                "interstate",
                "milemarker",
                "lane",
                "speed",
                "volume",
                "occupancy",
                "traffic",
                "anomaly",
                "crash",
            ],
            "label_keywords": {
                "normal": ["normal traffic", "no crash", "no anomaly"],
                "human_anomaly": ["human-labeled", "anomaly", "traffic anomaly"],
                "crash": ["crash", "crash_record", "official crash"],
            },
        },
        "documentation": {
            "basic_info": {
                "sample_count": f"{summary['sample_count']} 条 30 秒粒度记录（单工作日切片）",
                "dataset_size": "约 1 个工作日、47,040 条结构化记录",
                "format": "CSV",
                "file_structure": "单文件，包含 event_id/event_time/event_type/event_desc 语义视图，并保留原始 4 车道速度/流量/占有率字段",
                "access_channel": "原始数据来源于 GitHub 开源仓库，经脚本切片生成本地评估文件",
                "support_contact": "Vanderbilt University FT-AED 仓库维护者 / dataEval 项目维护者",
            },
            "content_features": {
                "modality": "结构化交通流与异常标签数据",
                "distribution": f"覆盖 {summary['milemarker_count']} 个 milemarker，event_type 标签分布为 {summary['label_counts']}",
                "label_statistics": "event_type 由 crash_record 与 human_label 映射生成，其中 crash 为官方事故记录，human_anomaly 为人工异常补充标签",
                "examples": "每行包含 event_id、event_time、event_type、event_desc，以及 milemarker 与 4 个车道的速度/流量/占有率指标",
                "limitations": "当前评估版本采用单工作日切片，未纳入作者提供的全年补充月份数据",
            },
            "construction_process": {
                "source": "Vanderbilt University 发布的 FT-AED 开源数据集",
                "collection_method": "基于 I-24 高速雷达检测系统采集，按 30 秒聚合",
                "processing_flow": "下载原始月度 CSV 后，按单工作日 UTC 日期切片，并补充 event_id、event_time、event_type、event_desc 语义评估字段",
                "annotation_rules": "保留原始 crash_record 与 human_label 字段，并映射生成 event_type 作为评估主标签",
                "version_control": "下载脚本和 manifest 均纳入 dataEval 仓库管理",
            },
            "application_instruction": {
                "license": "BSD 3-Clause",
                "target_scenario": "高速公路异常事件检测、事故预警、交通运营分析",
                "evaluation_method": "dataEval MVP 自动化检测算子 + 结构化数据代理评估",
                "benchmark_result": "本次由 dataEval 生成基础质量评估报告",
                "application_case": "真实开源交通数据集接入验证与评估引擎演示",
            },
        },
    }

    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    ensure_directories()
    ensure_raw_csv()
    summary = prepare_slice()
    write_manifest(summary)
    print(f"原始数据已准备：{RAW_CSV_PATH}")
    print(f"切片数据已生成：{SLICE_CSV_PATH}")
    print(f"manifest 已生成：{MANIFEST_PATH}")


if __name__ == "__main__":
    main()
