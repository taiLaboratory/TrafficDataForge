from __future__ import annotations

import json
import os
import shutil
import sqlite3
import tarfile
import time
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import HTTPException, UploadFile

from app.models import (
    IngestionDatasetRecord,
    IngestionJobRecord,
    IngestionSummary,
)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
ANNOTATION_EXTENSIONS = {".json", ".txt", ".xml"}
ARCHIVE_EXTENSIONS = (".zip", ".tar", ".tar.gz", ".tgz")
WORKSPACE = Path(os.getenv("INGESTION_WORKSPACE", Path(__file__).resolve().parents[1] / "workspace"))
UPLOADS = WORKSPACE / "uploads"
DATABASE = WORKSPACE / "registry.sqlite"

SUPPORTED_RECOGNIZABLE_FORMAT_COUNT = 27


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_ingestion_store() -> None:
    UPLOADS.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.execute(
            """
            create table if not exists datasets (
                id text primary key,
                name text not null,
                source_type text not null,
                source_path text not null,
                stored_path text not null,
                detected_format text,
                status text not null,
                image_count integer not null,
                annotation_count integer not null,
                category_count integer not null,
                sample_files_json text not null,
                directory_tree_json text not null,
                created_at text not null,
                updated_at text not null
            )
            """
        )
        db.execute(
            """
            create table if not exists ingestion_jobs (
                id text primary key,
                dataset_id text not null,
                dataset_name text not null,
                method text not null,
                status text not null,
                duration text not null,
                created_at text not null,
                action text not null
            )
            """
        )


def connect() -> sqlite3.Connection:
    WORKSPACE.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


def list_datasets() -> list[IngestionDatasetRecord]:
    init_ingestion_store()
    with connect() as db:
        rows = db.execute("select * from datasets order by created_at desc").fetchall()
    return [dataset_from_row(row) for row in rows]


def list_jobs() -> list[IngestionJobRecord]:
    init_ingestion_store()
    with connect() as db:
        rows = db.execute("select * from ingestion_jobs order by created_at desc limit 20").fetchall()
    return [job_from_row(row) for row in rows]


def ingestion_summary() -> IngestionSummary:
    datasets = list_datasets()
    today = datetime.now(timezone.utc).date()
    return IngestionSummary(
        uploadedDatasets=sum(1 for item in datasets if item.sourceType == "upload"),
        localDatasets=sum(1 for item in datasets if item.sourceType == "local"),
        recognizableFormats=SUPPORTED_RECOGNIZABLE_FORMAT_COUNT,
        todayAdded=sum(1 for item in datasets if datetime.fromisoformat(item.createdAt).date() == today),
    )


def upload_dataset(file: UploadFile) -> tuple[IngestionDatasetRecord, IngestionJobRecord]:
    init_ingestion_store()
    dataset_id = f"ds_{uuid.uuid4().hex[:10]}"
    target_dir = UPLOADS / dataset_id
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = Path(file.filename or "dataset.zip").name
    raw_path = target_dir / filename
    with raw_path.open("wb") as output:
        shutil.copyfileobj(file.file, output)
    if is_supported_archive(filename):
        try:
            extract_archive(raw_path, target_dir)
        except (zipfile.BadZipFile, tarfile.TarError) as exc:
            shutil.rmtree(target_dir, ignore_errors=True)
            raise HTTPException(status_code=400, detail="上传文件不是有效压缩包。") from exc
        except ValueError as exc:
            shutil.rmtree(target_dir, ignore_errors=True)
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    dataset = create_dataset_record(
        dataset_id=dataset_id,
        name=filename,
        source_type="upload",
        source_path=str(raw_path),
        stored_path=str(target_dir),
        status="已上传",
    )
    job = create_job(dataset, "压缩包上传", "已完成", "查看日志")
    return dataset, job


def register_local_dataset(path: str, name: str | None = None) -> tuple[IngestionDatasetRecord, IngestionJobRecord]:
    init_ingestion_store()
    resolved = Path(path).expanduser()
    dataset_id = f"ds_{uuid.uuid4().hex[:10]}"
    dataset = create_dataset_record(
        dataset_id=dataset_id,
        name=name or resolved.name or "local_dataset",
        source_type="local",
        source_path=str(resolved),
        stored_path=str(resolved),
        status="已登记",
    )
    job = create_job(dataset, "本地路径", "已完成", "查看详情")
    return dataset, job


def detect_registered_dataset(dataset_id: str) -> tuple[IngestionDatasetRecord, IngestionJobRecord]:
    dataset = get_dataset(dataset_id)
    profile = scan_dataset(Path(dataset.storedPath))
    updated = dataset.model_copy(update={
        "detectedFormat": profile["format"],
        "status": profile["status"],
        "imageCount": profile["image_count"],
        "annotationCount": profile["annotation_count"],
        "categoryCount": profile["category_count"],
        "sampleFiles": profile["sample_files"],
        "directoryTree": profile["directory_tree"],
        "updatedAt": now_iso(),
    })
    save_dataset(updated)
    job = create_job(updated, "自动识别", "已完成", "查看详情")
    return updated, job


def delete_dataset(dataset_id: str) -> bool:
    dataset = get_dataset(dataset_id)
    with connect() as db:
        db.execute("delete from ingestion_jobs where dataset_id = ?", (dataset_id,))
        db.execute("delete from datasets where id = ?", (dataset_id,))
    if dataset.sourceType == "upload":
        stored = Path(dataset.storedPath)
        uploads_root = UPLOADS.resolve()
        try:
            resolved = stored.resolve()
        except OSError:
            resolved = stored
        if resolved == uploads_root or uploads_root in resolved.parents:
            shutil.rmtree(resolved, ignore_errors=True)
    return True


def get_dataset(dataset_id: str) -> IngestionDatasetRecord:
    init_ingestion_store()
    with connect() as db:
        row = db.execute("select * from datasets where id = ?", (dataset_id,)).fetchone()
    if row is None:
        raise KeyError(dataset_id)
    return dataset_from_row(row)


def resolve_dataset_file(dataset_id: str, relative_path: str) -> Path:
    dataset = get_dataset(dataset_id)
    root = Path(dataset.storedPath)
    if root.is_file():
        root = root.parent
    root_resolved = root.resolve()
    requested = (root_resolved / relative_path).resolve()
    if requested != root_resolved and root_resolved not in requested.parents:
        raise ValueError("文件路径超出数据集目录。")
    if not requested.is_file():
        raise FileNotFoundError(relative_path)
    return requested


def create_dataset_record(
    *,
    dataset_id: str,
    name: str,
    source_type: str,
    source_path: str,
    stored_path: str,
    status: str,
) -> IngestionDatasetRecord:
    created_at = now_iso()
    profile = scan_dataset(Path(stored_path))
    dataset = IngestionDatasetRecord(
        id=dataset_id,
        name=name,
        sourceType=source_type,
        sourcePath=source_path,
        storedPath=stored_path,
        detectedFormat=profile["format"],
        status=profile["status"] if source_type == "upload" else (profile["status"] if profile["format"] else status),
        imageCount=profile["image_count"],
        annotationCount=profile["annotation_count"],
        categoryCount=profile["category_count"],
        sampleFiles=profile["sample_files"],
        directoryTree=profile["directory_tree"],
        createdAt=created_at,
        updatedAt=created_at,
    )
    save_dataset(dataset)
    return dataset


def safe_extract_zip(archive: zipfile.ZipFile, target_dir: Path) -> None:
    target_root = target_dir.resolve()
    for member in archive.infolist():
        destination = (target_root / member.filename).resolve()
        if target_root != destination and target_root not in destination.parents:
            raise ValueError("ZIP 内包含不安全路径，已拒绝上传。")
    archive.extractall(target_root)


def safe_extract_tar(archive: tarfile.TarFile, target_dir: Path) -> None:
    target_root = target_dir.resolve()
    for member in archive.getmembers():
        destination = (target_root / member.name).resolve()
        if target_root != destination and target_root not in destination.parents:
            raise ValueError("压缩包内包含不安全路径，已拒绝上传。")
        if member.issym() or member.islnk():
            raise ValueError("压缩包内包含链接文件，已拒绝上传。")
    archive.extractall(target_root)


def extract_archive(path: Path, target_dir: Path) -> None:
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            safe_extract_zip(archive, target_dir)
        return
    with tarfile.open(path) as archive:
        safe_extract_tar(archive, target_dir)


def is_supported_archive(filename: str) -> bool:
    normalized = filename.lower()
    return normalized.endswith(ARCHIVE_EXTENSIONS)


def save_dataset(dataset: IngestionDatasetRecord) -> None:
    with connect() as db:
        db.execute(
            """
            insert or replace into datasets (
                id, name, source_type, source_path, stored_path, detected_format, status,
                image_count, annotation_count, category_count, sample_files_json,
                directory_tree_json, created_at, updated_at
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                dataset.id,
                dataset.name,
                dataset.sourceType,
                dataset.sourcePath,
                dataset.storedPath,
                dataset.detectedFormat,
                dataset.status,
                dataset.imageCount,
                dataset.annotationCount,
                dataset.categoryCount,
                json.dumps(dataset.sampleFiles, ensure_ascii=False),
                json.dumps(dataset.directoryTree, ensure_ascii=False),
                dataset.createdAt,
                dataset.updatedAt,
            ),
        )


def create_job(dataset: IngestionDatasetRecord, method: str, status: str, action: str) -> IngestionJobRecord:
    start = time.perf_counter()
    created_at = now_iso()
    duration = f"00:00:{max(1, int((time.perf_counter() - start) * 1000)):02d}"
    job = IngestionJobRecord(
        id=f"JOB-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}",
        datasetId=dataset.id,
        datasetName=dataset.name,
        method=method,
        status=status,
        duration=duration,
        createdAt=created_at,
        action=action,
    )
    with connect() as db:
        db.execute(
            """
            insert into ingestion_jobs (id, dataset_id, dataset_name, method, status, duration, created_at, action)
            values (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (job.id, job.datasetId, job.datasetName, job.method, job.status, job.duration, job.createdAt, job.action),
        )
    return job


def scan_dataset(root: Path) -> dict[str, Any]:
    if not root.exists():
        return empty_profile("路径不存在")
    if root.is_file():
        root = root.parent
    files = [path for path in root.rglob("*") if path.is_file()]
    image_files = [path for path in files if path.suffix.lower() in IMAGE_EXTENSIONS]
    annotation_files = [path for path in files if path.suffix.lower() in ANNOTATION_EXTENSIONS]
    category_count = infer_category_count(annotation_files)
    detected_format = infer_format(root, files)
    return {
        "format": detected_format,
        "status": "识别成功" if detected_format else "识别失败",
        "image_count": len(image_files),
        "annotation_count": len(annotation_files),
        "category_count": category_count,
        "sample_files": [safe_relative(path, root) for path in image_files[:3] + annotation_files[:3]],
        "directory_tree": build_directory_tree_preview(root, files),
    }


def empty_profile(status: str) -> dict[str, Any]:
    return {
        "format": None,
        "status": status,
        "image_count": 0,
        "annotation_count": 0,
        "category_count": 0,
        "sample_files": [],
        "directory_tree": [],
    }


def build_directory_tree_preview(root: Path, files: list[Path]) -> list[str]:
    directories: set[str] = set()
    files_by_parent: dict[str, list[str]] = {}
    for path in sorted(files, key=lambda item: safe_relative(item, root)):
        relative = safe_relative(path, root)
        parts = relative.split("/")
        current_parts: list[str] = []
        for part in parts[:-1]:
            current_parts.append(part)
            directories.add("/".join(current_parts) + "/")
        parent = "/".join(parts[:-1])
        files_by_parent.setdefault(parent, []).append(relative)

    preview: list[str] = sorted(directories, key=lambda item: (item.count("/"), item))[:120]
    seen = set(preview)
    sampled_files: list[str] = []

    for parent in sorted(files_by_parent):
        for relative in files_by_parent[parent][:10]:
            if relative not in seen:
                sampled_files.append(relative)
                seen.add(relative)
            if len(sampled_files) >= 300:
                break
        if len(sampled_files) >= 300:
            break

    return preview + sampled_files


def infer_format(root: Path, files: list[Path]) -> str | None:
    names = {path.name.lower() for path in files}
    suffixes = {path.suffix.lower() for path in files}
    parts = {part.lower() for path in files for part in path.parts}
    if any(name.endswith(".json") and "instances" in name for name in names):
        return "COCO"
    if "data.yaml" in names or ("images" in parts and "labels" in parts and ".txt" in suffixes):
        return "YOLO (Ultralytics)"
    if "annotations" in parts and "jpegimages" in parts:
        return "Pascal VOC"
    if any(path.name.lower().endswith(".xml") for path in files):
        return "Pascal VOC"
    if is_csv_manifest_dataset(root, files):
        return "CSV Manifest"
    if any(path.name.lower().endswith(".json") for path in files):
        return "Datumaro"
    if root.suffix.lower() == ".zip":
        return "Image ZIP"
    return None



def is_csv_manifest_dataset(root: Path, files: list[Path]) -> bool:
    manifest = root / "manifest.json"
    if not manifest.is_file():
        return False
    try:
        payload = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    manifest_files = payload.get("files")
    if not isinstance(manifest_files, list):
        return False
    csv_paths = [
        item.get("path")
        for item in manifest_files
        if isinstance(item, dict)
        and (item.get("format") == "csv" or str(item.get("path", "")).lower().endswith(".csv"))
    ]
    available = {safe_relative(path, root) for path in files}
    return any(isinstance(path, str) and path in available for path in csv_paths)


def infer_category_count(annotation_files: list[Path]) -> int:
    labels: set[str] = set()
    for path in annotation_files[:200]:
        if path.suffix.lower() != ".txt":
            continue
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            parts = line.strip().split()
            if parts:
                labels.add(parts[0])
    return len(labels)


def safe_relative(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root)).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")


def dataset_from_row(row: sqlite3.Row) -> IngestionDatasetRecord:
    return IngestionDatasetRecord(
        id=row["id"],
        name=row["name"],
        sourceType=row["source_type"],
        sourcePath=row["source_path"],
        storedPath=row["stored_path"],
        detectedFormat=row["detected_format"],
        status=row["status"],
        imageCount=row["image_count"],
        annotationCount=row["annotation_count"],
        categoryCount=row["category_count"],
        sampleFiles=json.loads(row["sample_files_json"]),
        directoryTree=json.loads(row["directory_tree_json"]),
        createdAt=row["created_at"],
        updatedAt=row["updated_at"],
    )


def job_from_row(row: sqlite3.Row) -> IngestionJobRecord:
    return IngestionJobRecord(
        id=row["id"],
        datasetId=row["dataset_id"],
        datasetName=row["dataset_name"],
        method=row["method"],
        status=row["status"],
        duration=row["duration"],
        createdAt=row["created_at"],
        action=row["action"],
    )
