from __future__ import annotations

import csv
import json
import sys
import pickle
import zipfile
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dataeval.services.evaluation_service import evaluate_and_store
from dataeval.storage.database import connect, initialize


DATAEVAL_ROOT = Path(__file__).resolve().parents[1]
RUNTIME_DATASETS = DATAEVAL_ROOT / "runtime" / "datasets"

PEMS_ZIP_URL = "https://ndownloader.figshare.com/files/63005485"
INTERHUB_INDEX_URL = "https://ndownloader.figshare.com/files/60367442"


def download_file(url: str, target: Path, min_size: int = 1) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.stat().st_size >= min_size:
        return

    request = Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://figshare.com/"})
    tmp_target = target.with_suffix(target.suffix + ".part")
    with urlopen(request, timeout=90) as response, tmp_target.open("wb") as output:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            output.write(chunk)
    tmp_target.replace(target)


def classify_speed(speed: float) -> str:
    if speed < 30:
        return "低速"
    if speed < 55:
        return "中速"
    return "高速"


def safe_float(value: Any, fallback: float = 0.0) -> float:
    try:
        number = float(value)
        if np.isnan(number) or np.isinf(number):
            return fallback
        return number
    except Exception:
        return fallback


def prepare_pems_dataset(dataset_code: str, dataset_name: str, start_date: datetime, sensor_limit: int = 80) -> Path:
    dataset_key = dataset_code.lower()
    dataset_id = f"pems-{dataset_key}-traffic-flow-slice"
    root = RUNTIME_DATASETS / dataset_id
    raw_dir = root / "raw"
    processed_dir = root / "processed"
    raw_zip = raw_dir / "stf-ggru-pemsd4-pemsd8-data.zip"
    extract_dir = raw_dir / "extracted"
    processed_dir.mkdir(parents=True, exist_ok=True)

    download_file(PEMS_ZIP_URL, raw_zip, min_size=40_000_000)
    if not extract_dir.exists():
        extract_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(raw_zip) as archive:
            archive.extractall(extract_dir)

    candidates = [path for path in extract_dir.rglob("*.npz") if dataset_code.lower() in str(path).lower()]
    if not candidates:
        candidates = [path for path in extract_dir.rglob("*.npz") if dataset_key[-2:] in path.name.lower()]
    if not candidates:
        raise FileNotFoundError(f"未找到 {dataset_code} 对应的 npz 文件")

    npz_path = sorted(candidates, key=lambda item: len(str(item)))[0]
    npz = np.load(npz_path)
    data_key = "data" if "data" in npz.files else npz.files[0]
    values = npz[data_key]
    if values.ndim != 3:
        raise ValueError(f"{npz_path} 数据维度不是预期的 3 维张量：{values.shape}")

    time_limit = min(values.shape[0], 288 * 4)
    sensor_count = min(values.shape[1], sensor_limit)
    feature_count = values.shape[2]
    csv_path = processed_dir / f"{dataset_id}.csv"
    manifest_path = processed_dir / f"{dataset_id}.manifest.json"
    summary_path = processed_dir / f"{dataset_id}.summary.json"

    label_counts: Counter[str] = Counter()
    speed_values: list[float] = []
    rows = 0

    with csv_path.open("w", encoding="utf-8", newline="") as f:
        fieldnames = [
            "snapshot_id",
            "snapshot_time",
            "sensor_id",
            "time_step",
            "flow",
            "occupancy",
            "speed",
            "traffic_state",
            "traffic_desc",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for t in range(time_limit):
            snapshot_time = start_date + timedelta(minutes=5 * t)
            for sensor_idx in range(sensor_count):
                flow = safe_float(values[t, sensor_idx, 0])
                occupancy = safe_float(values[t, sensor_idx, 1]) if feature_count > 1 else 0.0
                speed = safe_float(values[t, sensor_idx, 2]) if feature_count > 2 else flow
                state = classify_speed(speed)
                row = {
                    "snapshot_id": f"{dataset_key}-{t:05d}-{sensor_idx:03d}",
                    "snapshot_time": snapshot_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "sensor_id": f"{dataset_code}-S{sensor_idx:03d}",
                    "time_step": str(t),
                    "flow": f"{flow:.4f}",
                    "occupancy": f"{occupancy:.4f}",
                    "speed": f"{speed:.4f}",
                    "traffic_state": state,
                    "traffic_desc": (
                        f"{snapshot_time:%Y-%m-%d %H:%M} {dataset_code} 检测器 {sensor_idx:03d} "
                        f"观测到交通流量 {flow:.2f}、占有率 {occupancy:.2f}、速度 {speed:.2f}，"
                        f"判定为{state}交通状态。"
                    ),
                }
                writer.writerow(row)
                rows += 1
                label_counts[state] += 1
                speed_values.append(speed)

    summary = {
        "dataset_id": dataset_id,
        "source": "STF-GGRU Reproducibility Dataset for Traffic Flow Prediction (PeMSD4 & PeMSD8)",
        "source_file": str(npz_path.relative_to(raw_dir)),
        "sample_count": rows,
        "sensor_count": sensor_count,
        "time_steps": time_limit,
        "speed_min": min(speed_values) if speed_values else None,
        "speed_max": max(speed_values) if speed_values else None,
        "speed_average": sum(speed_values) / len(speed_values) if speed_values else None,
        "label_counts": dict(label_counts),
        "start_time": start_date.strftime("%Y-%m-%d %H:%M:%S"),
        "end_time": (start_date + timedelta(minutes=5 * (time_limit - 1))).strftime("%Y-%m-%d %H:%M:%S"),
    }
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = build_pems_manifest(dataset_id, dataset_code, dataset_name, csv_path.name, summary)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest_path


def build_pems_manifest(
    dataset_id: str, dataset_code: str, dataset_name: str, csv_name: str, summary: dict[str, Any]
) -> dict[str, Any]:
    return {
        "dataset_id": dataset_id,
        "name": f"{dataset_name} 交通流预测数据集（评估切片）",
        "dataset_type": "结构化高速交通流时序数据集",
        "domain": "高速公路交通流预测 / 交通状态感知",
        "files": [{"path": csv_name, "format": "csv", "encoding": "utf-8"}],
        "schema": {
            "fields": {
                "snapshot_id": {"type": "string", "required": True},
                "snapshot_time": {"type": "datetime", "required": True},
                "sensor_id": {"type": "string", "required": True},
                "time_step": {"type": "integer", "required": True},
                "flow": {"type": "number", "required": True},
                "occupancy": {"type": "number", "required": True},
                "speed": {"type": "number", "required": True},
                "traffic_state": {"type": "string", "required": True},
                "traffic_desc": {"type": "text", "required": True},
            }
        },
        "labels": {"field": "traffic_state", "classes": ["低速", "中速", "高速"]},
        "expectations": {
            "minimum_samples": 50000,
            "timestamp_field": "snapshot_time",
            "minimum_time_span_days": 3,
            "max_age_days": 5000,
            "minimum_class_balance_ratio": 0.01,
            "annotation_key_fields": ["snapshot_id", "snapshot_time", "sensor_id", "traffic_state"],
            "min_average_text_tokens": 8,
            "max_average_text_tokens": 80,
            "text_fields": ["traffic_desc"],
            "domain_keywords": [
                "交通",
                "高速",
                "检测器",
                "流量",
                "占有率",
                "速度",
                "PeMS",
                "traffic",
                "flow",
                "sensor",
            ],
            "label_keywords": {
                "低速": ["低速", "拥堵", "slow"],
                "中速": ["中速", "稳定", "stable"],
                "高速": ["高速", "畅通", "free-flow"],
            },
            "risk_terms": ["拥堵", "异常", "事故"],
            "sensitive_fields": [],
            "duplicate_recommendation_threshold": 0.02,
            "min_text_length": 20,
            "near_duplicate_threshold": 0.9,
            "information_entropy_target": 0.38,
            "information_entropy_issue_threshold": 0.1,
            "minimum_lexical_diversity": 0.22,
            "id_field": "snapshot_id",
        },
        "documentation": {
            "basic_info": {
                "sample_count": f"{summary['sample_count']} 条 5 分钟粒度交通流记录",
                "dataset_size": f"评估切片覆盖 {summary['sensor_count']} 个检测器、{summary['time_steps']} 个时间步",
                "format": "CSV",
                "file_structure": "单文件长表结构，包含 snapshot_id、snapshot_time、sensor_id、flow、occupancy、speed、traffic_state、traffic_desc",
                "access_channel": "Figshare 公开数据集直链，经本地脚本抽样转为 CSV 评估切片",
                "support_contact": "以 Figshare 数据集页面和原论文说明为准",
            },
            "content_features": {
                "modality": "结构化交通流时序数据",
                "distribution": f"速度范围 {summary['speed_min']:.2f}~{summary['speed_max']:.2f}，交通状态分布 {summary['label_counts']}",
                "label_statistics": "traffic_state 为基于 speed 阈值生成的评估辅助标签",
                "examples": "每行是一台检测器在一个 5 分钟时间窗的交通状态观测",
                "limitations": "当前接入为演示评估切片，未导入完整两个月全量张量",
            },
            "construction_process": {
                "source": "STF-GGRU Reproducibility Dataset for Traffic Flow Prediction (PeMSD4 & PeMSD8)",
                "collection_method": "基于 California PeMS 线圈检测器的高速公路流量、占有率、速度采样",
                "processing_flow": "下载 Figshare zip -> 解压 npz 张量 -> 按时间步和检测器展开成长表 CSV -> 派生 traffic_state 与 traffic_desc",
                "annotation_rules": "原始数据为连续数值，本评估切片使用速度阈值形成低速/中速/高速标签",
                "version_control": "准备脚本、manifest 和评估报告纳入 TrafficDataForge/dataEval 管理",
            },
            "application_instruction": {
                "license": "CC BY 4.0",
                "target_scenario": "高速交通流预测、拥堵预警、路网状态感知",
                "evaluation_method": "dataEval 自动化算子评估：说明文档、数据质量、模型应用三类指标",
                "benchmark_result": "原始数据用于 STF-GGRU 交通流预测复现实验，本平台当前用于质量评估演示",
                "application_case": "交通运行状态监测、短时速度/流量预测、异常拥堵识别",
            },
        },
    }


def prepare_interhub_dataset(row_limit: int = 50000) -> Path:
    dataset_id = "interhub-interaction-index-slice"
    root = RUNTIME_DATASETS / dataset_id
    raw_dir = root / "raw"
    processed_dir = root / "processed"
    raw_csv = raw_dir / "interactive_segments_index.csv"
    processed_csv = processed_dir / f"{dataset_id}.csv"
    manifest_path = processed_dir / f"{dataset_id}.manifest.json"
    summary_path = processed_dir / f"{dataset_id}.summary.json"
    processed_dir.mkdir(parents=True, exist_ok=True)

    download_file(INTERHUB_INDEX_URL, raw_csv, min_size=1_000_000)

    label_counts: Counter[str] = Counter()
    source_counts: Counter[str] = Counter()
    relation_counts: Counter[str] = Counter()
    rows = 0
    original_fields: list[str] = []

    with raw_csv.open("r", encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        original_fields = reader.fieldnames or []
        output_fields = ["interaction_id", "interaction_type", "interaction_desc"] + original_fields
        with processed_csv.open("w", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(target, fieldnames=output_fields)
            writer.writeheader()
            for idx, row in enumerate(reader, start=1):
                if idx > row_limit:
                    break
                label = choose_interhub_label(row)
                source_name = first_non_empty(row, ["source", "dataset", "data_source", "scenario_source"], "unknown")
                relation = first_non_empty(row, ["path_relation", "relation", "interaction_relation"], "unknown")
                desc = build_interhub_desc(row, idx, label, source_name, relation)
                output = {"interaction_id": f"interhub-{idx:06d}", "interaction_type": label, "interaction_desc": desc}
                output.update({field: row.get(field, "") for field in original_fields})
                writer.writerow(output)
                rows += 1
                label_counts[label] += 1
                source_counts[source_name] += 1
                relation_counts[relation] += 1

    schema_fields = {
        "interaction_id": {"type": "string", "required": True},
        "interaction_type": {"type": "string", "required": True},
        "interaction_desc": {"type": "text", "required": True},
    }
    for field in original_fields:
        schema_fields[field] = {"type": "string", "required": False}

    summary = {
        "dataset_id": dataset_id,
        "sample_count": rows,
        "original_field_count": len(original_fields),
        "label_counts": dict(label_counts),
        "source_counts": dict(source_counts.most_common(8)),
        "relation_counts": dict(relation_counts.most_common(8)),
    }
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "dataset_id": dataset_id,
        "name": "InterHub 自然驾驶密集交互场景索引数据集（评估切片）",
        "dataset_type": "结构化自动驾驶交互场景索引数据集",
        "domain": "自动驾驶 / 车辆交互行为分析",
        "files": [{"path": processed_csv.name, "format": "csv", "encoding": "utf-8"}],
        "schema": {"fields": schema_fields},
        "labels": {"field": "interaction_type", "classes": sorted(label_counts.keys())},
        "expectations": {
            "minimum_samples": 10000,
            "minimum_class_balance_ratio": 0.01,
            "annotation_key_fields": ["interaction_id", "interaction_type"],
            "min_average_text_tokens": 8,
            "max_average_text_tokens": 100,
            "text_fields": ["interaction_desc"],
            "domain_keywords": [
                "interaction",
                "trajectory",
                "vehicle",
                "driving",
                "turn",
                "priority",
                "path",
                "自动驾驶",
                "交互",
                "车辆",
                "轨迹",
            ],
            "label_keywords": {label: [label] for label in sorted(label_counts.keys())},
            "risk_terms": ["conflict", "risk", "collision", "冲突", "风险"],
            "sensitive_fields": [],
            "duplicate_recommendation_threshold": 0.02,
            "min_text_length": 18,
            "near_duplicate_threshold": 0.9,
            "information_entropy_target": 0.35,
            "information_entropy_issue_threshold": 0.08,
            "minimum_lexical_diversity": 0.2,
            "id_field": "interaction_id",
        },
        "documentation": {
            "basic_info": {
                "sample_count": f"{rows} 条交互场景索引记录",
                "dataset_size": "本次仅接入 interactive_segments_index.csv 轻量索引，不下载 17GB 轨迹缓存压缩包",
                "format": "CSV",
                "file_structure": "在原始交互索引字段基础上补充 interaction_id、interaction_type、interaction_desc 三个评估字段",
                "access_channel": "Figshare 公开数据集直链",
                "support_contact": "以 Figshare 数据集页面和 Scientific Data 论文说明为准",
            },
            "content_features": {
                "modality": "结构化车辆交互场景索引",
                "distribution": f"交互类型分布 {summary['label_counts']}，来源分布 {summary['source_counts']}",
                "label_statistics": "interaction_type 优先使用 priority_label、turn_label、path_relation 等原始语义字段派生",
                "examples": "每条记录描述一个自动驾驶自然驾驶场景中的车辆交互片段",
                "limitations": "当前版本仅评估索引文件质量，不扫描大型缓存轨迹文件",
            },
            "construction_process": {
                "source": "InterHub: A Naturalistic Trajectory Dataset with Dense Interaction for Autonomous Driving",
                "collection_method": "基于 INTERACTION、nuPlan、Waymo、Lyft 等真实自然驾驶数据整理的交互场景索引",
                "processing_flow": "下载 Figshare 交互索引 CSV -> 抽取前 50,000 条 -> 补充评估字段 -> 生成 manifest",
                "annotation_rules": "保留原始索引字段，interaction_type 为规则化派生标签",
                "version_control": "准备脚本、manifest 和评估报告纳入 TrafficDataForge/dataEval 管理",
            },
            "application_instruction": {
                "license": "以 Figshare 条目和原论文说明为准",
                "target_scenario": "自动驾驶交互行为分析、轨迹预测、驾驶意图识别、密集交互场景检索",
                "evaluation_method": "dataEval 自动化算子评估：说明文档、数据质量、模型应用三类指标",
                "benchmark_result": "原始数据用于交互场景建模，本平台当前用于索引数据质量评估",
                "application_case": "交叉口/并行/合流等复杂交互片段筛选与模型训练数据治理",
            },
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest_path


def json_safe(value: Any, max_text: int = 500) -> str:
    def convert(item: Any) -> Any:
        if isinstance(item, dict):
            return {str(key): convert(val) for key, val in list(item.items())[:20]}
        if isinstance(item, (list, tuple)):
            return [convert(val) for val in item[:20]]
        if hasattr(item, "tolist"):
            return convert(item.tolist())
        if isinstance(item, (str, int, float, bool)) or item is None:
            return item
        return repr(item)

    text = json.dumps(convert(value), ensure_ascii=False)
    return text[:max_text]


def infer_a3d_label(video_id: str, payload: Any) -> str:
    text = f"{video_id} {json_safe(payload, 200)}".lower()
    if any(token in text for token in ["accident", "crash", "positive", "anomaly", "1"]):
        return "accident"
    if any(token in text for token in ["normal", "negative", "non-accident", "0"]):
        return "normal"
    return "unknown"


def prepare_a3d_dataset() -> Path:
    dataset_id = "a3d-dashcam-accident-labels"
    root = RUNTIME_DATASETS / dataset_id
    raw_dir = root / "raw"
    processed_dir = root / "processed"
    raw_pkl = raw_dir / "A3D_labels.pkl"
    raw_urls = raw_dir / "A3D_urls.txt"
    processed_csv = processed_dir / f"{dataset_id}.csv"
    manifest_path = processed_dir / f"{dataset_id}.manifest.json"
    summary_path = processed_dir / f"{dataset_id}.summary.json"
    processed_dir.mkdir(parents=True, exist_ok=True)

    download_file(
        "https://raw.githubusercontent.com/MoonBlvd/tad-IROS2019/master/datasets/A3D_labels.pkl",
        raw_pkl,
        min_size=500_000,
    )
    download_file(
        "https://raw.githubusercontent.com/MoonBlvd/tad-IROS2019/master/datasets/A3D_urls.txt",
        raw_urls,
        min_size=1_000,
    )

    with raw_pkl.open("rb") as f:
        data = pickle.load(f)

    url_map: dict[str, str] = {}
    with raw_urls.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 2:
                url_map[parts[0]] = parts[-1]

    label_counts: Counter[str] = Counter()
    rows = 0

    with processed_csv.open("w", encoding="utf-8", newline="") as target:
        fieldnames = ["video_id", "event_type", "source_url", "label_payload", "event_desc"]
        writer = csv.DictWriter(target, fieldnames=fieldnames)
        writer.writeheader()

        if isinstance(data, dict):
            iterator = data.items()
        else:
            iterator = enumerate(data)

        for key, payload in iterator:
            video_id = str(key)
            label = infer_a3d_label(video_id, payload)
            source_url = url_map.get(video_id, "")
            payload_text = json_safe(payload)
            writer.writerow(
                {
                    "video_id": video_id,
                    "event_type": label,
                    "source_url": source_url,
                    "label_payload": payload_text,
                    "event_desc": (
                        f"A3D 行车记录仪视频 {video_id} 的事故预测标注记录，"
                        f"事件类型为 {label}，原始标签摘要为 {payload_text[:120]}。"
                    ),
                }
            )
            rows += 1
            label_counts[label] += 1

    summary = {"dataset_id": dataset_id, "sample_count": rows, "label_counts": dict(label_counts)}
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "dataset_id": dataset_id,
        "name": "A3D 行车记录仪交通事故视频标签数据集",
        "dataset_type": "结构化交通事故视频标签数据集",
        "domain": "交通安全 / 事故预测 / 行车记录仪视频理解",
        "files": [{"path": processed_csv.name, "format": "csv", "encoding": "utf-8"}],
        "schema": {
            "fields": {
                "video_id": {"type": "string", "required": True},
                "event_type": {"type": "string", "required": True},
                "source_url": {"type": "string", "required": False},
                "label_payload": {"type": "text", "required": True},
                "event_desc": {"type": "text", "required": True},
            }
        },
        "labels": {"field": "event_type", "classes": sorted(label_counts.keys())},
        "expectations": {
            "minimum_samples": 500,
            "minimum_class_balance_ratio": 0.01,
            "annotation_key_fields": ["video_id", "event_type"],
            "min_average_text_tokens": 6,
            "max_average_text_tokens": 120,
            "text_fields": ["event_desc", "label_payload"],
            "domain_keywords": ["traffic", "accident", "dashcam", "video", "crash", "事故", "行车记录仪", "交通"],
            "label_keywords": {label: [label] for label in sorted(label_counts.keys())},
            "risk_terms": ["accident", "crash", "collision", "事故", "碰撞"],
            "sensitive_fields": [],
            "duplicate_recommendation_threshold": 0.02,
            "min_text_length": 15,
            "near_duplicate_threshold": 0.9,
            "information_entropy_target": 0.32,
            "information_entropy_issue_threshold": 0.08,
            "minimum_lexical_diversity": 0.2,
            "id_field": "video_id",
        },
        "documentation": {
            "basic_info": {
                "sample_count": f"{rows} 条视频标签记录",
                "dataset_size": "接入 GitHub 仓库中 A3D_labels.pkl 与 A3D_urls.txt，转为 CSV 标签清单",
                "format": "CSV",
                "file_structure": "每行包含 video_id、event_type、source_url、label_payload、event_desc",
                "access_channel": "GitHub 公开仓库 MoonBlvd/tad-IROS2019",
                "support_contact": "以 A3D / TAD-IROS2019 仓库说明为准",
            },
            "content_features": {
                "modality": "行车记录仪视频标签与事故预测标注",
                "distribution": f"事件类型分布 {dict(label_counts)}",
                "label_statistics": "event_type 由原始标签摘要规则化映射得到",
                "examples": "每条记录对应一个视频的事故/正常标签摘要",
                "limitations": "当前仅接入标签文件，不下载原始视频帧",
            },
            "construction_process": {
                "source": "A3D / TAD-IROS2019 GitHub 数据集标签文件",
                "collection_method": "真实道路第一人称行车记录仪视频及事故时序标注",
                "processing_flow": "下载 pkl 标签与 url 列表 -> 解析标签摘要 -> 派生 event_type 与 event_desc -> 生成 CSV 和 manifest",
                "annotation_rules": "保留原始标签摘要，event_type 为规则化演示标签",
                "version_control": "准备脚本、manifest 和评估报告纳入 TrafficDataForge/dataEval 管理",
            },
            "application_instruction": {
                "license": "以原始 GitHub 仓库和论文说明为准",
                "target_scenario": "交通事故预测、行车风险识别、视频时序事件检测",
                "evaluation_method": "dataEval 自动化算子评估",
                "benchmark_result": "原始数据用于事故预测研究，本平台当前用于标签质量评估演示",
                "application_case": "事故视频样本治理、风险标签检查、训练集标签清单管理",
            },
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest_path


def prepare_drift_dataset() -> Path:
    dataset_id = "drift-uav-traffic-label-sample"
    root = RUNTIME_DATASETS / dataset_id
    raw_dir = root / "raw"
    processed_dir = root / "processed"
    processed_csv = processed_dir / f"{dataset_id}.csv"
    manifest_path = processed_dir / f"{dataset_id}.manifest.json"
    summary_path = processed_dir / f"{dataset_id}.summary.json"
    processed_dir.mkdir(parents=True, exist_ok=True)

    label_urls = {
        "train_A_frame_0000": "https://raw.githubusercontent.com/AIxMobility/The-DRIFT/main/model/train/labels/A_frame_0000.txt",
        "valid_A_frame_0001": "https://raw.githubusercontent.com/AIxMobility/The-DRIFT/main/model/valid/labels/A_frame_0001.txt",
        "test_A_frame_0027": "https://raw.githubusercontent.com/AIxMobility/The-DRIFT/main/model/test/labels/A_frame_0027.txt",
    }
    class_names = {"0": "vehicle", "1": "vehicle", "2": "vehicle", "3": "vehicle"}
    label_counts: Counter[str] = Counter()
    rows = 0

    raw_files: dict[str, Path] = {}
    for name, url in label_urls.items():
        target = raw_dir / f"{name}.txt"
        download_file(url, target, min_size=1_000)
        raw_files[name] = target

    with processed_csv.open("w", encoding="utf-8", newline="") as target:
        fieldnames = [
            "annotation_id",
            "frame_id",
            "split",
            "class_id",
            "object_type",
            "x_center",
            "y_center",
            "width",
            "height",
            "annotation_desc",
        ]
        writer = csv.DictWriter(target, fieldnames=fieldnames)
        writer.writeheader()
        for frame_id, path in raw_files.items():
            split = frame_id.split("_", 1)[0]
            with path.open("r", encoding="utf-8", errors="ignore") as f:
                for idx, line in enumerate(f, start=1):
                    parts = line.strip().split()
                    if len(parts) < 5:
                        continue
                    class_id, x_center, y_center, width, height = parts[:5]
                    object_type = class_names.get(class_id, f"class_{class_id}")
                    annotation_id = f"{frame_id}-{idx:04d}"
                    writer.writerow(
                        {
                            "annotation_id": annotation_id,
                            "frame_id": frame_id,
                            "split": split,
                            "class_id": class_id,
                            "object_type": object_type,
                            "x_center": x_center,
                            "y_center": y_center,
                            "width": width,
                            "height": height,
                            "annotation_desc": (
                                f"DRIFT 无人机交通场景 {frame_id} 的目标标注 {idx}，"
                                f"类别为 {object_type}，归一化框中心 ({x_center}, {y_center})，"
                                f"宽高为 ({width}, {height})。"
                            ),
                        }
                    )
                    rows += 1
                    label_counts[object_type] += 1

    summary = {"dataset_id": dataset_id, "sample_count": rows, "label_counts": dict(label_counts)}
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "dataset_id": dataset_id,
        "name": "DRIFT 无人机交通场景目标标注样例数据集",
        "dataset_type": "结构化无人机交通视觉标注数据集",
        "domain": "城市交通感知 / 无人机轨迹与目标检测",
        "files": [{"path": processed_csv.name, "format": "csv", "encoding": "utf-8"}],
        "schema": {
            "fields": {
                "annotation_id": {"type": "string", "required": True},
                "frame_id": {"type": "string", "required": True},
                "split": {"type": "string", "required": True},
                "class_id": {"type": "string", "required": True},
                "object_type": {"type": "string", "required": True},
                "x_center": {"type": "number", "required": True},
                "y_center": {"type": "number", "required": True},
                "width": {"type": "number", "required": True},
                "height": {"type": "number", "required": True},
                "annotation_desc": {"type": "text", "required": True},
            }
        },
        "labels": {"field": "object_type", "classes": sorted(label_counts.keys())},
        "expectations": {
            "minimum_samples": 100,
            "minimum_class_balance_ratio": 0.01,
            "annotation_key_fields": ["annotation_id", "frame_id", "object_type"],
            "min_average_text_tokens": 8,
            "max_average_text_tokens": 90,
            "text_fields": ["annotation_desc"],
            "domain_keywords": ["DRIFT", "drone", "UAV", "traffic", "vehicle", "annotation", "无人机", "交通", "车辆", "标注"],
            "label_keywords": {label: [label, "vehicle", "车辆"] for label in sorted(label_counts.keys())},
            "risk_terms": ["conflict", "risk", "collision", "冲突", "风险"],
            "sensitive_fields": [],
            "duplicate_recommendation_threshold": 0.02,
            "min_text_length": 15,
            "near_duplicate_threshold": 0.9,
            "information_entropy_target": 0.28,
            "information_entropy_issue_threshold": 0.06,
            "minimum_lexical_diversity": 0.18,
            "id_field": "annotation_id",
        },
        "documentation": {
            "basic_info": {
                "sample_count": f"{rows} 条 YOLO 标注记录",
                "dataset_size": "接入 DRIFT GitHub 仓库中的 train/valid/test 样例标注文件",
                "format": "CSV",
                "file_structure": "每行包含 annotation_id、frame_id、split、class_id、object_type、bbox 坐标与 annotation_desc",
                "access_channel": "GitHub 公开仓库 AIxMobility/The-DRIFT",
                "support_contact": "以 DRIFT 仓库说明为准",
            },
            "content_features": {
                "modality": "无人机交通视觉目标检测标注",
                "distribution": f"目标类别分布 {dict(label_counts)}",
                "label_statistics": "object_type 由 YOLO 类别编号规则化映射",
                "examples": "每条记录对应一帧无人机图像中的一个交通参与目标框",
                "limitations": "当前仅接入 GitHub 样例标注文件，不下载完整无人机视频数据",
            },
            "construction_process": {
                "source": "AIxMobility/The-DRIFT GitHub 仓库样例标注",
                "collection_method": "无人机同步采集城市道路交通场景并生成目标标注",
                "processing_flow": "下载 YOLO txt 标注 -> 转成长表 CSV -> 生成 manifest",
                "annotation_rules": "保留归一化 bbox 坐标，object_type 为类别编号映射",
                "version_control": "准备脚本、manifest 和评估报告纳入 TrafficDataForge/dataEval 管理",
            },
            "application_instruction": {
                "license": "以原始 GitHub 仓库说明为准",
                "target_scenario": "无人机交通感知、车辆检测、轨迹提取、交通流分析",
                "evaluation_method": "dataEval 自动化算子评估",
                "benchmark_result": "原始 DRIFT 数据用于连续路网无人机交通研究，本平台当前评估样例标注质量",
                "application_case": "航拍交通目标标注治理、检测数据格式检查、样例数据演示",
            },
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest_path


def first_non_empty(row: dict[str, str], fields: list[str], fallback: str) -> str:
    for field in fields:
        value = row.get(field)
        if value and str(value).strip():
            return str(value).strip()
    return fallback


def choose_interhub_label(row: dict[str, str]) -> str:
    for field in ("priority_label", "turn_label", "path_relation", "relation", "interaction_type"):
        value = row.get(field)
        if value and str(value).strip():
            return str(value).strip()
    return "unknown"


def build_interhub_desc(row: dict[str, str], idx: int, label: str, source_name: str, relation: str) -> str:
    key_agents = first_non_empty(row, ["key_agents", "agents", "agent_ids"], "unknown agents")
    turn = first_non_empty(row, ["turn_label", "turn_type"], "unknown turn")
    priority = first_non_empty(row, ["priority_label", "priority"], "unknown priority")
    return (
        f"InterHub 交互场景 {idx} 来自 {source_name} 数据源，关键参与体为 {key_agents}，"
        f"路径关系为 {relation}，转向语义为 {turn}，优先级语义为 {priority}，"
        f"综合交互类型标记为 {label}。"
    )


def evaluate_manifests(manifest_paths: list[Path]) -> None:
    conn = connect()
    try:
        initialize(conn)
        for manifest_path in manifest_paths:
            report = evaluate_and_store(conn, manifest_path)
            print(f"已评估：{report['dataset']['名称']} / {report['summary']['总评分']} 分")
    finally:
        conn.close()


def main() -> None:
    manifest_paths = [
        prepare_interhub_dataset(),
        prepare_a3d_dataset(),
        prepare_drift_dataset(),
    ]
    evaluate_manifests(manifest_paths)
    print("新增开源交通数据集准备与评估完成。")


if __name__ == "__main__":
    main()
