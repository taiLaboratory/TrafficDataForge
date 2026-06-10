from __future__ import annotations

import os
import json
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any, TypedDict

from app.capability import get_target_format_entry
from app.fixtures import FIXTURE_DATASETS
from app.ingestion import get_dataset, register_local_dataset
from app.models import ConvertResult, ConvertStatusSummary, PreviewOutputStructure
from app.planner import build_plan


class FixtureConvertOutputStructure(TypedDict):
    files: list[str]
    directories: list[str]


class FixtureConvertStatusSummary(TypedDict):
    status: str
    itemsConverted: int
    warningCount: int


class FixtureConvertExecution(TypedDict):
    outputPath: str
    outputStructure: FixtureConvertOutputStructure
    statusSummary: FixtureConvertStatusSummary


class UnsupportedConvertExecutionError(ValueError):
    pass


class MissingConvertRiskConfirmationError(ValueError):
    pass


class DatumaroRuntimeError(RuntimeError):
    pass


_FIXTURE_CONVERSIONS: dict[tuple[str, str, str], FixtureConvertExecution] = {
    ("fixtures-yolo-dataset", "yolo", "coco"): {
        "outputPath": "outputs/convert/yolo-to-coco",
        "outputStructure": {
            "files": ["annotations/instances_converted.json", "images/manifest.txt"],
            "directories": ["annotations", "images"],
        },
        "statusSummary": {
            "status": "completed",
            "itemsConverted": 12,
            "warningCount": 0,
        },
    }
}


def get_conversion_workspace() -> Path:
    return Path(os.getenv("CONVERSION_WORKSPACE", Path(__file__).resolve().parents[1] / "workspace" / "conversions"))


def load_datumaro() -> Any:
    try:
        import datumaro as dm
    except Exception as exc:
        raise DatumaroRuntimeError("Datumaro is not installed or cannot be imported.") from exc
    ensure_datumaro_image_context()
    return dm


def ensure_datumaro_image_context() -> None:
    try:
        from datumaro.util.image import IMAGE_BACKEND, ImageBackend

        try:
            IMAGE_BACKEND.get()
        except LookupError:
            IMAGE_BACKEND.set(ImageBackend.cv2)
    except Exception:
        return


def run_convert(
    dataset_id: str,
    source_format: str,
    target_format: str,
    confirmed_risks: list[str],
    parameters: dict[str, object],
) -> ConvertResult:
    normalized_target = get_target_format_entry(target_format).id
    fixture_key = (dataset_id, source_format, normalized_target)
    if fixture_key not in _FIXTURE_CONVERSIONS:
        plan = build_plan(
            dataset_id=dataset_id,
            source_format=source_format,
            target_format=target_format,
            user_parameters=parameters,
        )
        if plan.supportLevel == "unsupported":
            raise UnsupportedConvertExecutionError(
                f"Conversion is unavailable for unsupported conversion: "
                f"{source_format} -> {target_format}"
            )
        missing_confirmations = [
            confirmation.code
            for confirmation in plan.confirmations
            if confirmation.code not in confirmed_risks
        ]
        if missing_confirmations:
            raise MissingConvertRiskConfirmationError(
                "Conversion requires confirmations before execution: "
                + ", ".join(missing_confirmations)
            )
        return run_datumaro_convert(
            dataset_id=dataset_id,
            source_format=source_format,
            target_format=normalized_target,
            parameters=parameters,
        )

    plan = build_plan(
        dataset_id=dataset_id,
        source_format=source_format,
        target_format=target_format,
        user_parameters=parameters,
    )
    if plan.supportLevel == "unsupported":
        raise UnsupportedConvertExecutionError(
            f"Conversion is unavailable for unsupported conversion: "
            f"{source_format} -> {target_format}"
        )

    missing_confirmations = [
        confirmation.code
        for confirmation in plan.confirmations
        if confirmation.code not in confirmed_risks
    ]
    if missing_confirmations:
        raise MissingConvertRiskConfirmationError(
            "Conversion requires confirmations before execution: "
            + ", ".join(missing_confirmations)
        )

    fixture_result = _FIXTURE_CONVERSIONS[fixture_key]
    dataset = next(
        dataset for dataset in FIXTURE_DATASETS.values() if dataset["datasetId"] == dataset_id
    )
    warnings = list(dataset["warnings"])

    return ConvertResult(
        jobId=f"convert-{dataset_id}-{source_format}-to-{normalized_target}",
        mode="convert",
        datasetId=dataset_id,
        sourceFormat=source_format,
        targetFormat=normalized_target,
        outputPath=fixture_result["outputPath"],
        outputStructure=PreviewOutputStructure(**fixture_result["outputStructure"]),
        statusSummary=ConvertStatusSummary(**fixture_result["statusSummary"]),
        warnings=warnings,
        parameters=dict(parameters),
    )


def run_datumaro_convert(
    *,
    dataset_id: str,
    source_format: str,
    target_format: str,
    parameters: dict[str, object],
) -> ConvertResult:
    try:
        dataset = get_dataset(dataset_id)
    except KeyError as exc:
        raise UnsupportedConvertExecutionError(f"Unknown dataset for conversion: {dataset_id}") from exc

    source_path = Path(dataset.storedPath)
    if not source_path.exists():
        raise UnsupportedConvertExecutionError(f"Dataset path does not exist: {source_path}")
    if source_path.is_file():
        source_path = source_path.parent
    source_path = resolve_import_source_path(source_path, source_format)

    run_token = uuid.uuid4().hex[:8]
    output_root = resolve_output_root(parameters)
    output_root.mkdir(parents=True, exist_ok=True)
    version = safe_path_token(str(parameters.get("version") or "v001"))
    output_dir = output_root / f"{dataset_id}_{source_format}_to_{target_format}_{version}_{run_token}"
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    datumaro = load_datumaro()
    export_kwargs = build_export_kwargs(parameters)
    prepared_source: Path | None = None
    if normalize_runtime_input_format(source_format) == "yolo":
        prepared_source = prepare_yolo_import_workspace(source_path, output_root / f"{dataset_id}_prepared_{run_token}")
        source_path = prepared_source

    try:
        dm_dataset = datumaro.Dataset.import_from(str(source_path), normalize_runtime_input_format(source_format))
        dm_dataset.export(str(output_dir), format=target_format, **export_kwargs)
    except Exception as exc:
        shutil.rmtree(output_dir, ignore_errors=True)
        raise UnsupportedConvertExecutionError(f"Datumaro conversion failed: {exc}") from exc
    finally:
        if prepared_source is not None:
            shutil.rmtree(prepared_source, ignore_errors=True)

    files = sorted(
        str(path.relative_to(output_dir)).replace("\\", "/")
        for path in output_dir.rglob("*")
        if path.is_file()
    )
    directories = sorted(
        str(path.relative_to(output_dir)).replace("\\", "/")
        for path in output_dir.rglob("*")
        if path.is_dir()
    )
    if should_generate_report(parameters):
        report_path = write_convert_report(
            output_dir=output_dir,
            dataset_id=dataset_id,
            source_format=source_format,
            target_format=target_format,
            parameters=parameters,
            files=files,
            directories=directories,
            items_converted=safe_dataset_len(dm_dataset) or dataset.imageCount,
        )
        files = sorted([*files, str(report_path.relative_to(output_dir)).replace("\\", "/")])
    previews = build_output_previews(output_dir, files)
    output_dataset_name = str(parameters.get("outputDatasetName") or f"{dataset.name}_{target_format}_{version}")
    registered_dataset = None
    if parameters.get("registerDataset", True) is not False:
        registered_dataset, _ = register_local_dataset(str(output_dir), output_dataset_name)

    return ConvertResult(
        jobId=f"convert-{dataset_id}-{source_format}-to-{target_format}",
        mode="convert",
        datasetId=dataset_id,
        sourceFormat=source_format,
        targetFormat=target_format,
        outputPath=str(output_dir),
        outputStructure=PreviewOutputStructure(files=files, directories=directories, previews=previews),
        statusSummary=ConvertStatusSummary(
            status="completed",
            itemsConverted=safe_dataset_len(dm_dataset) or dataset.imageCount,
            warningCount=0,
        ),
        warnings=[],
        parameters=dict(parameters),
        registeredDataset=registered_dataset,
    )


def build_export_kwargs(parameters: dict[str, object]) -> dict[str, object]:
    kwargs: dict[str, object] = {}
    if parameters.get("saveMedia") is True or parameters.get("save_media") is True:
        kwargs["save_media"] = True
    if parameters.get("overwrite") is True:
        kwargs["overwrite"] = True
    return kwargs


def resolve_output_root(parameters: dict[str, object]) -> Path:
    output_dir = parameters.get("outputDir") or parameters.get("output_dir")
    if isinstance(output_dir, str) and output_dir.strip():
        return resolve_user_path(output_dir)
    return get_conversion_workspace()


def should_generate_report(parameters: dict[str, object]) -> bool:
    value = parameters.get("generateReport", parameters.get("generate_report", True))
    return value is not False


def safe_path_token(value: str) -> str:
    token = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in value.strip())
    return token or "v001"


def write_convert_report(
    *,
    output_dir: Path,
    dataset_id: str,
    source_format: str,
    target_format: str,
    parameters: dict[str, object],
    files: list[str],
    directories: list[str],
    items_converted: int,
) -> Path:
    report = {
        "datasetId": dataset_id,
        "sourceFormat": source_format,
        "targetFormat": target_format,
        "version": parameters.get("version") or "v001",
        "versionNote": parameters.get("versionNote") or parameters.get("version_note") or "",
        "itemsConverted": items_converted,
        "warningCount": 0,
        "outputPath": str(output_dir),
        "files": files,
        "directories": directories,
        "parameters": parameters,
    }
    report_path = output_dir / "convert_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report_path


def safe_dataset_len(dataset: object) -> int:
    try:
        return len(dataset)  # type: ignore[arg-type]
    except Exception:
        return 0


def build_output_previews(output_dir: Path, files: list[str]) -> dict[str, str]:
    previews: dict[str, str] = {}
    for relative in files:
        if len(previews) >= 6:
            break
        path = output_dir / relative
        if path.suffix.lower() not in {".json", ".txt", ".xml", ".yaml", ".yml", ".csv", ".log"}:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        previews[relative] = text[:12000]
    return previews


def resolve_user_path(path_value: str) -> Path:
    path = Path(path_value).expanduser()
    if path.is_absolute():
        return path
    project_root = Path(__file__).resolve().parents[2]
    backend_root = Path(__file__).resolve().parents[1]
    candidates = [project_root / path, backend_root / path]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return (project_root / path).resolve()


def resolve_conversion_file(output_path: str, relative_path: str) -> Path:
    root = resolve_user_path(output_path)
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(output_path)
    root_resolved = root.resolve()
    requested = (root_resolved / relative_path).resolve()
    if requested != root_resolved and root_resolved not in requested.parents:
        raise ValueError("File path escapes conversion output directory.")
    if not requested.is_file():
        raise FileNotFoundError(relative_path)
    return requested


def open_conversion_directory(output_path: str) -> Path:
    root = resolve_user_path(output_path)
    root.mkdir(parents=True, exist_ok=True)
    if not root.is_dir():
        raise FileNotFoundError(output_path)
    root = root.resolve()
    if os.name == "nt":
        subprocess.Popen(["explorer", str(root)])
    return root


def normalize_runtime_input_format(source_format: str) -> str:
    normalized = source_format.lower()
    if normalized == "yolo_ultralytics":
        return "yolo"
    if normalized == "pascal_voc":
        return "voc"
    if normalized == "labelme":
        return "label_me"
    return normalized


def resolve_import_source_path(source_path: Path, source_format: str) -> Path:
    runtime_format = normalize_runtime_input_format(source_format)
    if runtime_format == "yolo":
        yolo_root = find_yolo_root(source_path)
        if yolo_root is not None:
            return yolo_root
    return source_path


def find_yolo_root(root: Path) -> Path | None:
    candidates = [root, *[path for path in root.rglob("*") if path.is_dir()]]
    for candidate in candidates:
        if (candidate / "images").is_dir() and (candidate / "labels").is_dir():
            return candidate
        if (candidate / "data.yaml").is_file():
            return candidate
    return None


def prepare_yolo_import_workspace(source_path: Path, prepared: Path) -> Path:
    if prepared.exists():
        shutil.rmtree(prepared)
    prepared.mkdir(parents=True, exist_ok=True)
    images_dir = prepared / "images"
    labels_dir = prepared / "labels"
    images_dir.mkdir()
    labels_dir.mkdir()

    image_files = sorted([
        path for path in source_path.rglob("*")
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    ])
    label_files = sorted([
        path for path in source_path.rglob("*.txt")
        if path.name.lower() not in {"train.txt", "val.txt", "test.txt", "obj.names", "classes.txt"}
    ])

    for image in image_files:
        shutil.copy2(image, images_dir / image.name)
    for label in label_files:
        shutil.copy2(label, labels_dir / label.name)

    max_class_id = -1
    for label in label_files:
        for line in label.read_text(encoding="utf-8", errors="ignore").splitlines():
            parts = line.strip().split()
            if parts and parts[0].lstrip("-").isdigit():
                max_class_id = max(max_class_id, int(parts[0]))
    class_count = max(1, max_class_id + 1)

    names_source = source_path / "obj.names"
    if not names_source.exists():
        names_source = source_path / "classes.txt"
    if names_source.exists():
        shutil.copy2(names_source, prepared / "obj.names")
    else:
        (prepared / "obj.names").write_text(
            "\n".join(f"class_{index}" for index in range(class_count)) + "\n",
            encoding="utf-8",
        )

    prepared_images = sorted([
        path for path in images_dir.iterdir()
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    ])
    for image in prepared_images:
        label = labels_dir / f"{image.stem}.txt"
        if not label.exists():
            label.write_text("", encoding="utf-8")
        mirror = images_dir / f"{image.stem}.txt"
        if not mirror.exists():
            shutil.copy2(label, mirror)

    (prepared / "train.txt").write_text(
        "\n".join(f"images/{image.name}" for image in prepared_images) + "\n",
        encoding="utf-8",
    )
    (prepared / "obj.data").write_text(
        f"classes = {class_count}\ntrain = train.txt\nnames = obj.names\n",
        encoding="utf-8",
    )
    return prepared
