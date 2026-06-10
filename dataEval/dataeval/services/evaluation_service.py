from __future__ import annotations

import csv
from dataclasses import asdict
from pathlib import Path
from typing import Any

from dataeval.core.evaluator import evaluate_manifest, report_to_dict
from dataeval.core.manifest import load_manifest
from dataeval.core.profiler import profile_dataset, summarize_profile
from dataeval.operators.registry import default_operators
from dataeval.spec.quality_spec import DIMENSIONS, get_indicator
from dataeval.spec.traffic_domain_spec import SUPPORTED_DATASET_TYPES, TRAFFIC_DOMAIN_SPEC
from dataeval.storage import repository


_PROFILE_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}


def evaluate_and_store(conn, manifest_path: str | Path, operator_ids: list[str] | None = None) -> dict[str, Any]:
    manifest, base_dir = load_manifest(manifest_path)
    repository.upsert_dataset(
        conn,
        dataset_id=manifest.dataset_id,
        name=manifest.name,
        dataset_type=manifest.dataset_type,
        domain=manifest.domain,
        manifest_path=str(Path(manifest_path)),
    )
    selected_count = len(operator_ids) if operator_ids else len(default_operators())
    task_id = repository.create_task(conn, manifest.dataset_id, message=f"计划执行 {selected_count} 个算子")
    try:
        report = evaluate_manifest(manifest, base_dir, operator_ids=operator_ids)
        report_dict = report_to_dict(report)
        report_id = repository.save_report(conn, dataset_id=manifest.dataset_id, report=report_dict)
        repository.finish_task(
            conn,
            task_id=task_id,
            status="已完成",
            report_id=report_id,
            message=f"已完成，实际运行 {report_dict['summary']['已运行算子数']} 个算子",
        )
        sync_operator_registry(conn)
        return report_dict
    except Exception as exc:
        repository.finish_task(conn, task_id=task_id, status="失败", message=str(exc))
        raise


def sync_operator_registry(conn) -> None:
    operators = []
    for operator in default_operators():
        indicator = get_indicator(operator.metric_id)
        dimension = DIMENSIONS[indicator.dimension_id]
        operators.append(
            {
                "id": operator.operator_id,
                "name": operator.operator_name,
                "dimension_id": dimension.id,
                "dimension_name": dimension.name,
                "indicator_id": indicator.id,
                "indicator_name": indicator.name,
                "status": "已接入",
                "source": "code",
            }
        )
    repository.replace_operators(conn, operators)


def platform_payload(conn) -> dict[str, Any]:
    latest = repository.latest_report(conn)
    datasets = [_augment_dataset_preview(item) for item in repository.list_datasets(conn)]
    reports = repository.list_reports(conn)
    tasks = repository.list_tasks(conn)
    operators = repository.list_operators(conn)
    return {
        "latest_report": latest,
        "datasets": datasets,
        "reports": reports,
        "tasks": tasks,
        "operators": operators,
        "supported_dataset_types": SUPPORTED_DATASET_TYPES,
        "traffic_domain_spec": TRAFFIC_DOMAIN_SPEC,
    }


def load_dataset_manifest_assets(conn, dataset_id: str) -> tuple[dict[str, Any], Any, Path]:
    dataset = repository.get_dataset(conn, dataset_id)
    if dataset is None:
        raise LookupError(f"数据集不存在：{dataset_id}")
    manifest_path = dataset.get("manifest_path")
    if not manifest_path:
        raise ValueError("数据集未配置 manifest_path")
    manifest, base_dir = load_manifest(manifest_path)
    return dataset, manifest, base_dir


def load_dataset_assets(conn, dataset_id: str) -> tuple[dict[str, Any], Any, Path, dict[str, Any]]:
    dataset, manifest, base_dir = load_dataset_manifest_assets(conn, dataset_id)
    profile = _profile_dataset_cached(dataset, manifest, base_dir)
    return dataset, manifest, base_dir, profile


def load_dataset_manifest_payload(conn, dataset_id: str) -> dict[str, Any]:
    dataset, manifest, base_dir = load_dataset_manifest_assets(conn, dataset_id)
    return {
        "dataset": dataset,
        "manifest_path": dataset["manifest_path"],
        "base_dir": str(base_dir),
        "manifest": asdict(manifest),
        "manifest_summary": _manifest_summary(manifest),
    }


def load_dataset_profile_payload(conn, dataset_id: str) -> dict[str, Any]:
    dataset, manifest, base_dir, profile = load_dataset_assets(conn, dataset_id)
    return {
        "dataset": dataset,
        "manifest_path": dataset["manifest_path"],
        "base_dir": str(base_dir),
        "profile": _public_profile(profile),
        "profile_summary": summarize_profile(profile),
        "manifest_summary": _manifest_summary(manifest),
    }


def _manifest_summary(manifest) -> dict[str, Any]:
    fields = manifest.schema.get("fields", {})
    return {
        "文件数": len(manifest.files),
        "字段数": len(fields),
        "必填字段数": sum(1 for item in fields.values() if item.get("required", False)),
        "文档章节数": len(manifest.documentation),
        "标签类别数": len(manifest.labels.get("classes", [])),
        "期望配置项数": len(manifest.expectations),
    }


def _profile_dataset_cached(dataset: dict[str, Any], manifest, base_dir: Path) -> dict[str, Any]:
    key = _profile_cache_key(dataset, manifest, base_dir)
    cached = _PROFILE_CACHE.get(key)
    if cached is not None:
        return cached
    profile = profile_dataset(manifest, base_dir)
    _PROFILE_CACHE.clear()
    _PROFILE_CACHE[key] = profile
    return profile


def _profile_cache_key(dataset: dict[str, Any], manifest, base_dir: Path) -> tuple[Any, ...]:
    file_signatures = []
    for file_spec in manifest.files:
        rel_path = file_spec.get("path")
        if not rel_path:
            continue
        path = (base_dir / rel_path).resolve()
        try:
            stat = path.stat()
            file_signatures.append((str(path), stat.st_mtime_ns, stat.st_size))
        except OSError:
            file_signatures.append((str(path), None, None))
    return (dataset.get("id"), dataset.get("manifest_path"), tuple(file_signatures))


def _public_profile(profile: dict[str, Any]) -> dict[str, Any]:
    public = dict(profile)
    public.pop("rows_for_analysis", None)
    if len(public.get("rows_preview", [])) > 20:
        public["rows_preview"] = public["rows_preview"][:20]
    if len(public.get("type_violations", [])) > 100:
        public["type_violations"] = public["type_violations"][:100]
    return public


def _augment_dataset_preview(dataset: dict[str, Any]) -> dict[str, Any]:
    manifest_path = dataset.get("manifest_path")
    if not manifest_path:
        return dataset

    try:
        manifest, base_dir = load_manifest(manifest_path)
    except Exception:
        return dataset

    preview_rows: list[dict[str, str]] = []
    preview_columns: list[str] = []
    preview_source = ""

    for file_spec in manifest.files:
        rel_path = file_spec.get("path")
        if not rel_path:
            continue
        path = (base_dir / rel_path).resolve()
        fmt = file_spec.get("format", path.suffix.lstrip(".").lower())
        if fmt != "csv" or not path.exists():
            continue
        try:
            with path.open("r", encoding=file_spec.get("encoding", "utf-8"), newline="") as f:
                reader = csv.DictReader(f)
                preview_columns = reader.fieldnames or []
                for row in reader:
                    preview_rows.append({key: "" if value is None else str(value) for key, value in row.items()})
                    if len(preview_rows) >= 5:
                        break
            preview_source = rel_path
            break
        except Exception:
            continue

    enriched = dict(dataset)
    enriched["sample_preview"] = preview_rows
    enriched["sample_preview_columns"] = preview_columns
    enriched["sample_preview_source"] = preview_source
    return enriched
