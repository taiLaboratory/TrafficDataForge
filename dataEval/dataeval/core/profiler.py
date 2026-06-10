from __future__ import annotations

import csv
import hashlib
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from dataeval.core.models import DatasetManifest


def profile_dataset(manifest: DatasetManifest, base_dir: Path) -> dict[str, Any]:
    rows: list[dict[str, str]] = []
    file_profiles: list[dict[str, Any]] = []

    for file_spec in manifest.files:
        rel_path = file_spec["path"]
        path = (base_dir / rel_path).resolve()
        fmt = file_spec.get("format", path.suffix.lstrip(".").lower())
        if fmt != "csv":
            file_profiles.append(
                {
                    "path": rel_path,
                    "format": fmt,
                    "readable": False,
                    "error": "Only CSV is supported in the MVP profiler.",
                }
            )
            continue

        try:
            with path.open("r", encoding=file_spec.get("encoding", "utf-8"), newline="") as f:
                reader = csv.DictReader(f)
                file_rows = [dict(row) for row in reader]
                rows.extend(file_rows)
                file_profiles.append(
                    {
                        "path": rel_path,
                        "format": fmt,
                        "readable": True,
                        "fields": reader.fieldnames or [],
                        "sample_count": len(file_rows),
                    }
                )
        except Exception as exc:  # pragma: no cover - defensive file diagnostics
            file_profiles.append(
                {
                    "path": rel_path,
                    "format": fmt,
                    "readable": False,
                    "error": str(exc),
                }
            )

    expected_fields = list(manifest.schema.get("fields", {}).keys())
    required_fields = [
        name for name, spec in manifest.schema.get("fields", {}).items() if spec.get("required", False)
    ]
    label_field = manifest.labels.get("field")
    timestamp_field = manifest.expectations.get("timestamp_field")

    missing_by_field: dict[str, int] = defaultdict(int)
    label_counts: Counter[str] = Counter()
    invalid_labels: list[dict[str, Any]] = []
    timestamp_values: list[str] = []
    duplicate_counter: Counter[str] = Counter()
    invalid_rows: list[dict[str, Any]] = []
    type_violations: list[dict[str, Any]] = []
    text_lengths: list[int] = []
    text_token_counts: list[int] = []
    text_tokens: Counter[str] = Counter()
    non_empty_by_field: dict[str, int] = defaultdict(int)
    unique_by_field: dict[str, set[str]] = defaultdict(set)

    for idx, row in enumerate(rows, start=1):
        row_fingerprint = hashlib.sha256(
            "|".join(str(row.get(field, "")) for field in sorted(row)).encode("utf-8")
        ).hexdigest()
        duplicate_counter[row_fingerprint] += 1

        for field in expected_fields:
            value = row.get(field, "")
            if value is None or str(value).strip() == "":
                missing_by_field[field] += 1
            else:
                normalized_value = str(value).strip()
                non_empty_by_field[field] += 1
                unique_by_field[field].add(normalized_value)

            expected_type = manifest.schema.get("fields", {}).get(field, {}).get("type")
            if expected_type and str(value).strip() and not _matches_type(str(value).strip(), expected_type):
                type_violations.append({"row": idx, "field": field, "value": value, "expected_type": expected_type})

            if expected_type in {"string", "text"} and str(value).strip():
                text_value = str(value).strip()
                text_lengths.append(len(text_value))
                tokens = _tokenize_text(text_value)
                text_token_counts.append(len(tokens))
                text_tokens.update(tokens)

        if label_field and row.get(label_field):
            label_value = str(row[label_field]).strip()
            label_counts[label_value] += 1
            expected_labels = set(manifest.labels.get("classes", []))
            if expected_labels and label_value not in expected_labels:
                invalid_labels.append({"row": idx, "field": label_field, "value": label_value})

        if timestamp_field and row.get(timestamp_field):
            timestamp_values.append(str(row[timestamp_field]).strip())

        if required_fields:
            missing_required = [
                field for field in required_fields if row.get(field) is None or str(row.get(field)).strip() == ""
            ]
            if missing_required:
                invalid_rows.append({"row": idx, "missing_required": missing_required})

    duplicate_rows = sum(count - 1 for count in duplicate_counter.values() if count > 1)
    parsed_timestamps = [_parse_date(value) for value in timestamp_values]
    parsed_timestamps = [value for value in parsed_timestamps if value is not None]

    return {
        "files": file_profiles,
        "sample_count": len(rows),
        "expected_fields": expected_fields,
        "required_fields": required_fields,
        "missing_by_field": dict(missing_by_field),
        "non_empty_by_field": dict(non_empty_by_field),
        "unique_by_field": {field: len(values) for field, values in unique_by_field.items()},
        "invalid_rows": invalid_rows[:50],
        "type_violations": type_violations[:50],
        "duplicate_rows": duplicate_rows,
        "duplicate_rate": duplicate_rows / len(rows) if rows else 0,
        "label_field": label_field,
        "label_counts": dict(label_counts),
        "invalid_labels": invalid_labels[:50],
        "timestamp_field": timestamp_field,
        "timestamp_count": len(timestamp_values),
        "timestamp_min": min(parsed_timestamps).isoformat() if parsed_timestamps else None,
        "timestamp_max": max(parsed_timestamps).isoformat() if parsed_timestamps else None,
        "rows_preview": rows[:20],
        "rows_for_analysis": rows[:1000],
        "average_text_length": sum(text_lengths) / len(text_lengths) if text_lengths else 0,
        "text_token_count": sum(text_token_counts),
        "unique_text_token_count": len(text_tokens),
        "average_text_token_count": sum(text_token_counts) / len(text_token_counts) if text_token_counts else 0,
    }



def summarize_profile(profile: dict[str, Any]) -> dict[str, Any]:
    missing_cell_count = sum(profile.get("missing_by_field", {}).values())
    return {
        "文件数": len(profile.get("files", [])),
        "可读文件数": sum(1 for item in profile.get("files", []) if item.get("readable")),
        "样本数": profile.get("sample_count", 0),
        "字段数": len(profile.get("expected_fields", [])),
        "必填字段数": len(profile.get("required_fields", [])),
        "缺失字段数": missing_cell_count,
        "重复样本数": profile.get("duplicate_rows", 0),
        "重复率": profile.get("duplicate_rate", 0),
        "标签类别数": len(profile.get("label_counts", {})),
        "非法标签数": len(profile.get("invalid_labels", [])),
        "类型违规数": len(profile.get("type_violations", [])),
        "时间起点": profile.get("timestamp_min"),
        "时间终点": profile.get("timestamp_max"),
        "平均文本长度": profile.get("average_text_length", 0),
        "平均文本Token数": profile.get("average_text_token_count", 0),
        "文本Token数": profile.get("text_token_count", 0),
        "唯一文本Token数": profile.get("unique_text_token_count", 0),
    }


def _parse_date(value: str) -> datetime | None:
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d", "%Y/%m/%d %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def _matches_type(value: str, expected_type: str) -> bool:
    normalized = expected_type.lower()
    if normalized in {"string", "text", "category"}:
        return True
    if normalized in {"date", "datetime", "timestamp"}:
        return _parse_date(value) is not None
    if normalized in {"integer", "int"}:
        return bool(re.fullmatch(r"[-+]?\d+", value))
    if normalized in {"number", "float", "double"}:
        try:
            float(value)
        except ValueError:
            return False
        return True
    if normalized in {"boolean", "bool"}:
        return value.lower() in {"true", "false", "1", "0", "是", "否"}
    return True


def _tokenize_text(value: str) -> list[str]:
    tokens = re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]", value.lower())
    return [token for token in tokens if token.strip()]
