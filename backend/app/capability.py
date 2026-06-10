from __future__ import annotations

from app.catalog import get_format_catalog
from app.fixtures import FIXTURE_DATASETS
from app.ingestion import get_dataset
from app.models import (
    Confirmation,
    FixtureDataset,
    FormatCatalogEntry,
    IngestionDatasetRecord,
    PlanEvaluation,
    RiskItem,
)
from app.runtime import get_datumaro_runtime_formats


class UnsupportedPlanDatasetError(ValueError):
    pass


class UnsupportedTargetFormatError(ValueError):
    pass


def _get_dataset_by_id(dataset_id: str) -> FixtureDataset:
    for dataset in FIXTURE_DATASETS.values():
        if dataset["datasetId"] == dataset_id:
            return dataset

    raise UnsupportedPlanDatasetError(f"Unsupported dataset fixture id: {dataset_id}")


def get_target_format_entry(target_format: str) -> FormatCatalogEntry:
    try:
        return next(item for item in get_format_catalog() if item.id == target_format)
    except StopIteration as exc:
        raise UnsupportedTargetFormatError(
            f"Unsupported target format: {target_format}"
        ) from exc


def evaluate_conversion(
    dataset_id: str, source_format: str, target_format: str
) -> PlanEvaluation:
    target = get_target_format_entry(target_format)

    try:
        dataset = _get_dataset_by_id(dataset_id)
    except UnsupportedPlanDatasetError:
        return evaluate_registered_dataset_conversion(dataset_id, source_format, target)

    if target_format == "mot":
        return PlanEvaluation(
            supportLevel="unsupported",
            feasibilityLabel="Unsupported",
            feasibilityReason="Target format requires tracking sequences.",
        )

    annotation_summary = dataset["annotationSummary"]
    dataset_source_format = dataset["primaryFormat"]
    annotation_types = annotation_summary["annotationTypes"]

    if (
        source_format == "yolo"
        and dataset_source_format == "yolo"
        and annotation_types == ["bbox"]
        and "bbox" in target.annotationTypes
    ):
        return PlanEvaluation(
            supportLevel="supported",
            feasibilityLabel="Supported",
            feasibilityReason="Source annotations are compatible with the target format.",
        )

    return PlanEvaluation(
        supportLevel="warning",
        feasibilityLabel="Warning",
        feasibilityReason="Conversion is possible but may lose annotations.",
        riskItems=[
            RiskItem(
                code="annotation-loss",
                message="Some annotations may be dropped.",
            )
        ],
        confirmations=[
            Confirmation(
                code="annotation-loss",
                label="I accept annotation loss.",
            )
        ],
    )


def evaluate_registered_dataset_conversion(
    dataset_id: str,
    source_format: str,
    target: FormatCatalogEntry,
) -> PlanEvaluation:
    try:
        dataset = get_dataset(dataset_id)
    except KeyError as exc:
        raise UnsupportedPlanDatasetError(f"Unsupported dataset fixture id: {dataset_id}") from exc

    source_token = normalize_format_token(source_format)
    detected_token = normalize_format_token(dataset.detectedFormat or "")
    if source_token in {"csv_manifest", "csv", "image_zip"} or detected_token in {"csv_manifest", "csv", "image_zip"}:
        return PlanEvaluation(
            supportLevel="unsupported",
            feasibilityLabel="Unsupported",
            feasibilityReason=(
                "当前数据集是结构化表格/清单数据，不是 Datumaro 可导入的视觉标注数据集；"
                "请使用自定义转换流程或先提供可映射到检测框/分割标注的字段。"
            ),
        )

    if not target.supportsExport or not target.datumaroExportName:
        return PlanEvaluation(
            supportLevel="unsupported",
            feasibilityLabel="Unsupported",
            feasibilityReason=f"Target format is not writable by Datumaro: {target.id}",
        )

    runtime_source_format = normalize_runtime_input_format(source_format)
    runtime_formats = get_datumaro_runtime_formats()
    if runtime_formats["all"]:
        source_supported = runtime_source_format in runtime_formats["input"]
        target_supported = target.datumaroExportName in runtime_formats["output"]
        if not source_supported:
            return PlanEvaluation(
                supportLevel="unsupported",
                feasibilityLabel="Unsupported",
                feasibilityReason=f"Datumaro runtime does not support input format: {source_format}",
            )
        if not target_supported:
            return PlanEvaluation(
                supportLevel="unsupported",
                feasibilityLabel="Unsupported",
                feasibilityReason=f"Datumaro runtime does not support output format: {target.datumaroExportName}",
            )

    risk_items = [
        RiskItem(
            code="semantic-loss",
            title="转换可能不是语义无损",
            message="格式可写不代表语义无损，转换前请确认标注类型和类别映射。",
            evidence="Datumaro importers and exporters map annotations to each target format's native fields.",
        )
    ]
    confirmations = [
        Confirmation(
            code="semantic-loss",
            label="我确认已理解目标格式可能造成的信息损失。",
        )
    ]

    if dataset.annotationCount == 0:
        risk_items.append(
            RiskItem(
                code="no-annotations",
                message="当前数据集未识别到标注文件，转换结果可能只包含媒体文件。",
            )
        )
        confirmations.append(
            Confirmation(
                code="no-annotations",
                label="我确认当前数据集可能没有可转换标注。",
            )
        )

    source_normalized = source_format.lower()
    if source_normalized.startswith("yolo") and "bbox" in target.annotationTypes:
        support_level = "supported"
        feasibility_label = "Supported"
        feasibility_reason = "Datumaro 可读取源格式并写出目标格式；请确认风险项后执行。"
    else:
        support_level = "warning"
        feasibility_label = "Warning"
        feasibility_reason = "Datumaro 可尝试转换，但不同格式间可能存在标注语义差异。"

    source_risks = build_datumaro_source_risks(dataset, source_format, target)
    all_risks = merge_risks(risk_items, source_risks)
    all_confirmations = merge_confirmations(confirmations, confirmations_for_risks(source_risks))
    support_level = strongest_support_level(support_level, all_risks)
    if support_level == "unsupported":
        feasibility_label = "Unsupported"
        feasibility_reason = "Datumaro 源码显示目标格式无法表达当前源数据的关键标注类型。"
    elif support_level == "not_recommended":
        feasibility_label = "Not recommended"
        feasibility_reason = "Datumaro 可尝试转换，但源码行为显示关键语义会缺失或退化。"

    return PlanEvaluation(
        supportLevel=support_level,
        feasibilityLabel=feasibility_label,
        feasibilityReason=feasibility_reason,
        riskItems=all_risks,
        confirmations=all_confirmations,
    )


def build_datumaro_source_risks(
    dataset: IngestionDatasetRecord,
    source_format: str,
    target: FormatCatalogEntry,
) -> list[RiskItem]:
    source_types = infer_registered_annotation_types(dataset, source_format)
    risks: list[RiskItem] = []
    target_id = target.id

    if target_id in {"yolo", "yolo_ultralytics"}:
        if not source_types or "bbox" not in source_types:
            risks.append(
                datumaro_risk(
                    code=f"bbox-required-for-{target_id}",
                    title="YOLO 需要检测框",
                    severity="not_recommended",
                    message="目标 YOLO exporter 只写入 Bbox；当前源数据未识别到 bbox，输出标注可能为空。",
                    evidence="YOLO exporter only serializes Bbox annotations and skips non-Bbox annotations.",
                )
            )
        dropped = sorted(source_types & {"mask", "polygon", "points", "caption"})
        if dropped:
            risks.append(
                datumaro_risk(
                    code=f"non-bbox-dropped-for-{target_id}",
                    title="非检测框标注会被跳过",
                    severity="warning",
                    message=f"源数据包含 {', '.join(dropped)}，转 YOLO 时这些标注不会写入 label txt。",
                    evidence="YOLO exporter iterates item annotations and continues unless the annotation is Bbox.",
                )
            )

    segmentation_targets = {"cityscapes", "common_semantic_segmentation"}
    if target_id in segmentation_targets and "mask" not in source_types:
        risks.append(
            datumaro_risk(
                code="bbox-to-mask-missing",
                title="缺少分割 mask",
                severity="not_recommended",
                message="目标格式需要像素级 mask；当前源数据未识别到 mask，Datumaro 不会凭空生成分割区域。",
                evidence=(
                    "Cityscapes exporter only serializes mask annotations; "
                    "Common Semantic Segmentation stores masks under masks/."
                ),
            )
        )

    if target_id == "mot":
        if "bbox" not in source_types:
            risks.append(
                datumaro_risk(
                    code="bbox-required-for-mot",
                    title="MOT 需要检测框",
                    severity="unsupported",
                    message="MOT exporter 只写入 bbox 行；当前源数据未识别到 bbox。",
                    evidence="MOT exporter skips annotations whose type is not AnnotationType.bbox.",
                    requires_confirmation=False,
                )
            )
        risks.append(
            datumaro_risk(
                code="tracking-id-missing",
                title="缺少跟踪轨迹语义",
                severity="not_recommended",
                message="普通检测数据通常没有连续帧和 track_id，转 MOT 后轨迹信息会退化或被重新映射。",
                evidence="MOT exporter writes frame_id and reads track_id from bbox attributes, defaulting missing track_id to -1.",
            )
        )

    if target_id == "mots":
        if "mask" not in source_types:
            risks.append(
                datumaro_risk(
                    code="mask-required-for-mots",
                    title="MOTS 需要实例 mask",
                    severity="unsupported",
                    message="MOTS exporter 只保存 mask；当前源数据未识别到 mask，无法生成有效 MOTS 标注。",
                    evidence="MOTS exporter collects AnnotationType.mask and returns when no masks are present.",
                    requires_confirmation=False,
                )
            )
        risks.append(
            datumaro_risk(
                code="mots-track-id-required",
                title="MOTS 需要 track_id",
                severity="not_recommended",
                message="MOTS 需要每个实例 mask 携带 track_id；缺失时轨迹语义不完整或可能失败。",
                evidence="MOTS exporter reads each mask attribute track_id when composing instance masks.",
            )
        )

    if target_id == "dota" and "rotated_bbox" not in source_types:
        risks.append(
            datumaro_risk(
                code="rotated-bbox-required",
                title="DOTA 需要旋转框",
                severity="not_recommended",
                message="DOTA exporter 只写 RotatedBbox；普通 bbox 无法表达四点旋转框，可能被跳过。",
                evidence="DOTA exporter continues unless the annotation is RotatedBbox.",
            )
        )

    if target_id not in {"coco"} and "points" in source_types:
        risks.append(
            datumaro_risk(
                code="keypoints-dropped",
                title="关键点会丢失",
                severity="warning",
                message="源数据包含 points/keypoints，目标格式不是关键点格式，姿态点和 skeleton 可能丢失。",
                evidence="COCO keypoints exporter has dedicated AnnotationType.points handling; simple detection exporters do not.",
            )
        )

    if source_format.lower() in {"cvat", "datumaro", "datumaro_binary", "labelme"} and target_id in {
        "yolo",
        "dota",
        "kitti",
        "mot",
        "mots",
        "common_semantic_segmentation",
    }:
        risks.append(
            datumaro_risk(
                code="attributes-dropped",
                title="属性字段可能丢失",
                severity="warning",
                message="源格式可能包含 attributes、score、occluded、z_order 等字段，目标简单格式不一定能保存。",
                evidence="Datumaro annotations carry arbitrary attributes, while exporters only serialize target-native fields.",
            )
        )

    return risks


def infer_registered_annotation_types(dataset: IngestionDatasetRecord, source_format: str) -> set[str]:
    normalized = source_format.lower()
    detected = (dataset.detectedFormat or "").lower()
    tree_text = "\n".join(dataset.directoryTree + dataset.sampleFiles).lower()
    types: set[str] = set()

    if "yolo" in normalized or "yolo" in detected:
        types.add("bbox")
    if "bbox" in tree_text or "box" in tree_text:
        types.add("bbox")
    if "mask" in tree_text or "segmentation" in tree_text or "instances/" in tree_text:
        types.add("mask")
    if "polygon" in tree_text:
        types.add("polygon")
    if "keypoint" in tree_text or "points" in tree_text:
        types.add("points")
    if "dota" in normalized or "dota" in detected:
        types.add("rotated_bbox")

    if not types and dataset.annotationCount > 0:
        if normalized in {"cityscapes", "common_semantic_segmentation", "mots"}:
            types.add("mask")
        elif normalized == "dota":
            types.add("rotated_bbox")
        elif normalized in {"coco", "cvat", "datumaro", "labelme"}:
            types.update({"bbox", "mask", "polygon", "points"})

    return types


def datumaro_risk(
    *,
    code: str,
    title: str,
    severity: str,
    message: str,
    evidence: str,
    requires_confirmation: bool = True,
) -> RiskItem:
    return RiskItem(
        code=code,
        title=title,
        severity=severity,
        source="Datumaro exporter source",
        evidence=evidence,
        message=message,
        requiresConfirmation=requires_confirmation,
    )


def merge_risks(base: list[RiskItem], extra: list[RiskItem]) -> list[RiskItem]:
    risks: dict[str, RiskItem] = {item.code: item for item in base}
    for item in extra:
        risks[item.code] = item
    return list(risks.values())


def confirmations_for_risks(risks: list[RiskItem]) -> list[Confirmation]:
    return [
        Confirmation(code=risk.code, label=f"我已理解并接受：{risk.title or risk.message}")
        for risk in risks
        if risk.requiresConfirmation and risk.severity != "unsupported"
    ]


def merge_confirmations(base: list[Confirmation], extra: list[Confirmation]) -> list[Confirmation]:
    confirmations: dict[str, Confirmation] = {item.code: item for item in base}
    for item in extra:
        confirmations[item.code] = item
    return list(confirmations.values())


def strongest_support_level(current: str, risks: list[RiskItem]) -> str:
    if any(risk.severity == "unsupported" for risk in risks):
        return "unsupported"
    if any(risk.severity == "not_recommended" for risk in risks):
        return "not_recommended"
    return current


def normalize_runtime_input_format(source_format: str) -> str:
    normalized = normalize_format_token(source_format)
    if normalized in {"yolo_ultralytics", "yolo"}:
        return "yolo"
    if normalized == "pascal_voc":
        return "voc"
    if normalized == "labelme":
        return "label_me"
    return normalized


def normalize_format_token(source_format: str) -> str:
    token = "".join(char.lower() if char.isalnum() else "_" for char in source_format)
    while "__" in token:
        token = token.replace("__", "_")
    return token.strip("_")
