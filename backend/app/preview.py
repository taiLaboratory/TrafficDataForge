from __future__ import annotations

from app.catalog import get_format_catalog
from app.fixtures import FIXTURE_DATASETS
from app.models import PreviewOutputStructure, PreviewResult, PreviewStatusSummary
from app.planner import build_plan


class UnsupportedPreviewDatasetError(ValueError):
    pass


class UnsupportedPreviewTargetFormatError(ValueError):
    pass


class UnsupportedPreviewConversionError(ValueError):
    pass


def _get_dataset(dataset_id: str) -> dict[str, object]:
    for dataset in FIXTURE_DATASETS.values():
        if dataset["datasetId"] == dataset_id:
            return dataset

    raise UnsupportedPreviewDatasetError(
        f"Unsupported dataset fixture id: {dataset_id}"
    )


def _get_target_format(target_format: str) -> str:
    try:
        return next(item.id for item in get_format_catalog() if item.id == target_format)
    except StopIteration as exc:
        raise UnsupportedPreviewTargetFormatError(
            f"Unsupported target format: {target_format}"
        ) from exc


def _build_output_structure(target_format: str) -> PreviewOutputStructure:
    if target_format == "coco":
        return PreviewOutputStructure(
            files=["annotations/instances_preview.json"],
            directories=["annotations"],
        )

    return PreviewOutputStructure(
        files=[f"{target_format}_preview.json"],
        directories=[],
    )


def run_preview(
    dataset_id: str,
    source_format: str,
    target_format: str,
    confirmed_risks: list[str],
    parameters: dict[str, object],
) -> PreviewResult:
    plan = build_plan(
        dataset_id=dataset_id,
        source_format=source_format,
        target_format=target_format,
        user_parameters=parameters,
    )
    if plan.supportLevel == "unsupported":
        raise UnsupportedPreviewConversionError(
            f"Preview is unavailable for unsupported conversion: "
            f"{source_format} -> {target_format}"
        )

    dataset = _get_dataset(dataset_id)
    normalized_target_format = _get_target_format(target_format)
    output_structure = _build_output_structure(normalized_target_format)
    warnings = list(dataset["warnings"])
    sample_files = list(dataset["sampleFiles"])
    _ = confirmed_risks

    job_suffix = f"{source_format}-to-{normalized_target_format}"

    return PreviewResult(
        jobId=f"preview-{dataset_id}-{job_suffix}",
        mode="preview",
        datasetId=dataset_id,
        sourceFormat=source_format,
        targetFormat=normalized_target_format,
        outputPath=f"outputs/preview/{job_suffix}",
        outputStructure=output_structure,
        statusSummary=PreviewStatusSummary(
            status="completed",
            processedItems=min(len(sample_files), 2),
            warningCount=len(warnings),
        ),
        warnings=warnings,
        parameters=dict(parameters),
    )
