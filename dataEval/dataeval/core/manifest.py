from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from dataeval.core.models import DatasetManifest


def load_manifest(path: str | Path) -> tuple[DatasetManifest, Path]:
    manifest_path = Path(path).resolve()
    with manifest_path.open("r", encoding="utf-8") as f:
        raw: dict[str, Any] = json.load(f)

    required = ["dataset_id", "name", "dataset_type", "domain", "files"]
    missing = [key for key in required if key not in raw]
    if missing:
        raise ValueError(f"Manifest missing required fields: {', '.join(missing)}")

    manifest = DatasetManifest(
        dataset_id=raw["dataset_id"],
        name=raw["name"],
        dataset_type=raw["dataset_type"],
        domain=raw["domain"],
        files=raw["files"],
        documentation=raw.get("documentation", {}),
        schema=raw.get("schema", {}),
        labels=raw.get("labels", {}),
        expectations=raw.get("expectations", {}),
    )
    return manifest, manifest_path.parent
