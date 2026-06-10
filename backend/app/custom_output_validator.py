from __future__ import annotations

import json
from pathlib import Path
from typing import Any


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def validate_output(output_dir: Path, target_format: str) -> dict[str, Any]:
    return validate_datumaro(output_dir)


def validate_datumaro(output_dir: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    annotations_dir = output_dir / "annotations"
    annotation_files = sorted(annotations_dir.glob("*.json")) if annotations_dir.exists() else []
    if not annotation_files:
        return report(False, "Datumaro Format", ["Missing annotations/*.json"], warnings, {})

    total_items = 0
    labels_count = 0
    for annotation_file in annotation_files:
        try:
            data = json.loads(annotation_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{annotation_file.name}: invalid JSON: {exc}")
            continue
        if not isinstance(data.get("dm_format_version"), str):
            errors.append(f"{annotation_file.name}: missing dm_format_version")
        if not isinstance(data.get("categories"), dict):
            errors.append(f"{annotation_file.name}: missing or invalid categories")
        else:
            label_category = data.get("categories", {}).get("label")
            if isinstance(label_category, dict) and isinstance(label_category.get("labels"), list):
                labels_count += len(label_category["labels"])
        items = data.get("items")
        if not isinstance(items, list):
            errors.append(f"{annotation_file.name}: missing or invalid items")
            continue
        total_items += len(items)
        for index, item in enumerate(items):
            if not isinstance(item, dict):
                errors.append(f"{annotation_file.name}: items[{index}] is not an object")
                continue
            if not isinstance(item.get("id"), str) or not item.get("id"):
                errors.append(f"{annotation_file.name}: items[{index}] missing id")
            annotations = item.get("annotations", [])
            if annotations is not None and not isinstance(annotations, list):
                errors.append(f"{annotation_file.name}: items[{index}].annotations must be a list")
    summary = {"annotation_files": len(annotation_files), "items": total_items, "labels": labels_count}
    return report(not errors, "Datumaro Format", errors, warnings, summary)

def is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def report(passed: bool, format_name: str, errors: list[str], warnings: list[str], summary: dict[str, Any]) -> dict[str, Any]:
    return {"passed": passed, "format": format_name, "errors": errors, "warnings": warnings, "summary": summary}
