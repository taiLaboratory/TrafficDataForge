from __future__ import annotations

from typing import Any

from dataeval.core.models import DatasetManifest
from dataeval.spec.operator_config import get_operator_config


def get_manifest_expectation(
    manifest: DatasetManifest,
    key: str,
    *config_path: str,
    default: Any = None,
) -> Any:
    if key in manifest.expectations:
        return manifest.expectations[key]
    if config_path:
        configured = get_operator_config(*config_path, default=default)
        return default if configured is None else configured
    return default


def get_text_fields(manifest: DatasetManifest, profile: dict[str, Any], label_field: str | None = None) -> list[str]:
    if "text_fields" in manifest.expectations:
        return manifest.expectations["text_fields"]
    return infer_text_fields(profile.get("expected_fields", []), label_field=label_field)


def infer_text_fields(fields: list[str], label_field: str | None = None) -> list[str]:
    english_tokens = get_operator_config(
        "field_detection",
        "text_field_tokens_en",
        default=["description", "text", "content", "title"],
    )
    chinese_tokens = get_operator_config(
        "field_detection",
        "text_field_tokens_zh",
        default=["描述", "内容", "文本", "标题"],
    )
    candidates = []
    for field in fields:
        if field == label_field:
            continue
        lowered = field.lower()
        if any(token in lowered for token in english_tokens) or any(token in field for token in chinese_tokens):
            candidates.append(field)
    return candidates


def get_domain_keywords(manifest: DatasetManifest) -> list[str]:
    if "domain_keywords" in manifest.expectations:
        return manifest.expectations["domain_keywords"]
    default_mapping = get_operator_config("data_quality", "type_consistency", "domain_keywords", default={})
    if manifest.domain in default_mapping:
        return default_mapping[manifest.domain]
    for name, keywords in default_mapping.items():
        if name in manifest.domain or manifest.domain in name:
            return keywords
    return [part for part in manifest.domain.replace("/", " ").replace("-", " ").split() if part]
