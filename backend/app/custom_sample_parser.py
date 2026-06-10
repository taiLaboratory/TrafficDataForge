from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
ANNOTATION_EXTENSIONS = {".json", ".txt", ".xml", ".csv", ".yaml", ".yml"}
MAX_TREE_FILES = 1200
MAX_SAMPLE_CHARS = 6000
MAX_PREVIEW_PER_GROUP = 500


def parse_sample(dataset_path: str) -> dict[str, Any]:
    root = Path(dataset_path)
    if root.is_file():
        root = root.parent
    if not root.exists():
        raise FileNotFoundError(dataset_path)

    files = sorted(path for path in root.rglob("*") if path.is_file())
    image_files = [relative(root, path) for path in files if path.suffix.lower() in IMAGE_EXTENSIONS]
    annotation_files = [relative(root, path) for path in files if path.suffix.lower() in ANNOTATION_EXTENSIONS]
    file_tree = build_preview_file_tree(root, files, image_files, annotation_files)
    sample_annotation = read_sample_annotation(root, annotation_files[:5])

    validation_files = select_validation_sample_files(image_files, annotation_files)

    return {
        "file_tree": file_tree,
        "detected_files": file_tree[:50],
        "sample_annotation": sample_annotation,
        "image_files": image_files[:MAX_PREVIEW_PER_GROUP],
        "annotation_files": annotation_files[:MAX_PREVIEW_PER_GROUP],
        "validation_files": validation_files,
    }


def select_validation_sample_files(image_files: list[str], annotation_files: list[str], limit: int = 80) -> list[str]:
    selected: list[str] = []
    seen: set[str] = set()
    annotation_set = set(annotation_files)

    def add(path: str) -> None:
        normalized = path.replace("\\", "/")
        if normalized not in seen:
            seen.add(normalized)
            selected.append(normalized)

    for image in image_files[:limit]:
        add(image)
        for label in candidate_annotation_paths(image):
            if label in annotation_set:
                add(label)
                break
    for annotation in annotation_files[:limit]:
        add(annotation)
    return selected


def candidate_annotation_paths(image_path: str) -> list[str]:
    path = Path(image_path.replace("\\", "/"))
    stem = path.stem
    candidates = [str(path.with_suffix(ext)).replace("\\", "/") for ext in (".txt", ".json", ".xml", ".csv", ".yaml", ".yml")]
    text = image_path.replace("\\", "/")
    for image_dir, label_dir in (("/images/", "/labels/"), ("images/", "labels/"), ("/JPEGImages/", "/Annotations/")):
        if image_dir in text:
            base = text.replace(image_dir, label_dir)
            candidates.extend(str(Path(base).with_suffix(ext)).replace("\\", "/") for ext in (".txt", ".json", ".xml"))
    candidates.extend([f"labels/{stem}.txt", f"train/labels/{stem}.txt", f"annotations/{stem}.json", f"ann/{stem}.json"])
    return candidates


def build_preview_file_tree(root: Path, files: list[Path], image_files: list[str], annotation_files: list[str]) -> list[str]:
    selected: list[str] = []
    seen: set[str] = set()

    def add(relative_path: str) -> None:
        if relative_path in seen or len(selected) >= MAX_TREE_FILES:
            return
        seen.add(relative_path)
        selected.append(relative_path)

    # Keep root-level files and common metadata visible first.
    for path in files:
        rel = relative(root, path)
        lower = rel.lower()
        if "/" not in rel or lower.endswith(("manifest.json", "data.yaml", "dataset.yaml", "classes.txt", "obj.names", "labels.cache")):
            add(rel)

    # Then include balanced samples from media and annotation groups so sibling folders such as
    # images/ and labels/ both appear in the UI even for large datasets.
    half_budget = max(100, MAX_TREE_FILES // 2)
    for rel in image_files[:half_budget]:
        add(rel)
    for rel in annotation_files[:half_budget]:
        add(rel)

    for path in files:
        add(relative(root, path))
        if len(selected) >= MAX_TREE_FILES:
            break
    return selected


def read_sample_annotation(root: Path, annotation_files: list[str]) -> dict[str, Any]:
    samples: dict[str, Any] = {}
    for rel_path in annotation_files:
        path = (root / rel_path).resolve()
        if root.resolve() not in path.parents and path != root.resolve():
            continue
        try:
            if path.suffix.lower() == ".json":
                samples[rel_path] = json.loads(path.read_text(encoding="utf-8")[:MAX_SAMPLE_CHARS])
            elif path.suffix.lower() == ".csv":
                with path.open("r", encoding="utf-8", newline="") as handle:
                    rows = list(csv.DictReader(handle))[:5]
                samples[rel_path] = rows
            else:
                samples[rel_path] = path.read_text(encoding="utf-8", errors="replace")[:MAX_SAMPLE_CHARS]
        except Exception as exc:
            samples[rel_path] = {"error": str(exc)}
    return samples


def relative(root: Path, path: Path) -> str:
    return str(path.relative_to(root)).replace("\\", "/")
