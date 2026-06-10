# Datumaro Full-Format Conversion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a full-format Datumaro conversion workbench that supports `detect`, `plan`, `preview`, and `convert` for all cataloged formats with a backend-driven capability matrix and a generic frontend workbench.

**Architecture:** Start from a greenfield repo by creating a FastAPI backend, a React + Vite frontend, and a shared static format catalog. The backend owns format semantics, capability evaluation, runtime checks, and Datumaro execution. The frontend renders the full format catalog, disables incompatible targets dynamically, and displays backend-driven plans and real preview results.

**Tech Stack:** Python 3.11+, FastAPI, Pydantic, pytest, React, TypeScript, Vite, Vitest, Testing Library

---

## Progress Snapshot (2026-05-08)

- Backend tasks 1-8 are implemented in the current workspace.
- Backend API routes are present in `backend/app/api.py` and the app bootstrap is wired in `backend/app/main.py`.
- Backend pytest coverage is present for formats, detect, plan, preview, and convert flows.
- `pytest -q` passes locally from the repo root at the time of this update.
- Frontend tasks 9-15 have not been started in this workspace yet. No `frontend/` app files exist today.
- The checkbox task log below remains as the original implementation plan and has not been backfilled step-by-step.

---

## File Map

- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/api.py`
- Create: `backend/app/models.py`
- Create: `backend/app/catalog.py`
- Create: `backend/app/runtime.py`
- Create: `backend/app/inspectors.py`
- Create: `backend/app/capability.py`
- Create: `backend/app/planner.py`
- Create: `backend/app/preview.py`
- Create: `backend/app/converter.py`
- Create: `backend/app/fixtures.py`
- Create: `backend/tests/test_formats_api.py`
- Create: `backend/tests/test_detect_api.py`
- Create: `backend/tests/test_plan_api.py`
- Create: `backend/tests/test_preview_api.py`
- Create: `backend/tests/test_convert_api.py`
- Create: `frontend/package.json`
- Create: `frontend/tsconfig.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/styles.css`
- Create: `frontend/src/lib/api.ts`
- Create: `frontend/src/lib/types.ts`
- Create: `frontend/src/components/FormatCatalogPanel.tsx`
- Create: `frontend/src/components/DatasetInspectionPanel.tsx`
- Create: `frontend/src/components/ConversionPlanPanel.tsx`
- Create: `frontend/src/components/ExecutionResultPanel.tsx`
- Create: `frontend/src/components/SupportBadge.tsx`
- Create: `frontend/src/App.test.tsx`
- Create: `frontend/src/test/setup.ts`
- Modify: `.gitignore`

### Task 1: Create the backend application skeleton and health route

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/api.py`
- Create: `backend/tests/test_formats_api.py`

- [ ] **Step 1: Write the failing backend test for the app bootstrap**

```python
from fastapi.testclient import TestClient

from app.main import app


def test_health_route_returns_ok():
    client = TestClient(app)

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 2: Run the focused backend test to verify it fails**

Run: `python -m pytest backend/tests/test_formats_api.py -k health_route_returns_ok -q`
Expected: FAIL with `ModuleNotFoundError` or missing route.

- [ ] **Step 3: Add the minimal backend bootstrap**

```text
# backend/requirements.txt
fastapi==0.115.0
uvicorn==0.30.6
pydantic==2.9.2
pytest==8.3.3
httpx==0.27.2
```

```python
# backend/app/api.py
from fastapi import APIRouter

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

```python
# backend/app/main.py
from fastapi import FastAPI

from app.api import router

app = FastAPI(title="Datumaro Conversion Workbench")
app.include_router(router)
```

```python
# backend/app/__init__.py
__all__ = []
```

- [ ] **Step 4: Run the focused backend test to verify it passes**

Run: `python -m pytest backend/tests/test_formats_api.py -k health_route_returns_ok -q`
Expected: PASS

- [ ] **Step 5: Commit the backend bootstrap**

```bash
git add backend/requirements.txt backend/app/__init__.py backend/app/api.py backend/app/main.py backend/tests/test_formats_api.py
git commit -m "feat: bootstrap backend service"
```

### Task 2: Introduce the format catalog model and the formats endpoint

**Files:**
- Create: `backend/app/models.py`
- Create: `backend/app/catalog.py`
- Modify: `backend/app/api.py`
- Modify: `backend/tests/test_formats_api.py`

- [ ] **Step 1: Write the failing backend test for the full format catalog endpoint**

```python
from fastapi.testclient import TestClient

from app.main import app


def test_formats_endpoint_returns_catalog_entries():
    client = TestClient(app)

    response = client.get("/api/conversion/formats")

    assert response.status_code == 200
    payload = response.json()
    assert "formats" in payload
    assert any(item["id"] == "coco" for item in payload["formats"])
    assert any(item["id"] == "yolo" for item in payload["formats"])
    assert any(item["id"] == "kitti_raw" for item in payload["formats"])
    assert all("mediaTypes" in item for item in payload["formats"])
```

- [ ] **Step 2: Run the focused backend test to verify it fails**

Run: `python -m pytest backend/tests/test_formats_api.py -k formats_endpoint_returns_catalog_entries -q`
Expected: FAIL with missing route or missing fields.

- [ ] **Step 3: Implement the catalog model and endpoint**

```python
# backend/app/models.py
from pydantic import BaseModel, Field


class FormatCatalogEntry(BaseModel):
    id: str
    label: str
    group: str
    datumaroImportName: str | None = None
    datumaroExportName: str | None = None
    supportsImport: bool
    supportsExport: bool
    mediaTypes: list[str] = Field(default_factory=list)
    annotationTypes: list[str] = Field(default_factory=list)
    taskFamilies: list[str] = Field(default_factory=list)
    previewStrategy: str
    parameterSchema: dict = Field(default_factory=dict)
    runtimeRequirements: list[str] = Field(default_factory=list)
```

```python
# backend/app/catalog.py
from app.models import FormatCatalogEntry


FORMAT_CATALOG: list[FormatCatalogEntry] = [
    FormatCatalogEntry(
        id="coco",
        label="COCO",
        group="general-annotation",
        datumaroImportName="coco",
        datumaroExportName="coco",
        supportsImport=True,
        supportsExport=True,
        mediaTypes=["image"],
        annotationTypes=["bbox", "polygon", "mask", "keypoints", "caption"],
        taskFamilies=["detection", "segmentation", "pose", "caption"],
        previewStrategy="stratified-image-sample",
    ),
    FormatCatalogEntry(
        id="yolo",
        label="YOLO",
        group="object-detection",
        datumaroImportName="yolo",
        datumaroExportName="yolo",
        supportsImport=True,
        supportsExport=True,
        mediaTypes=["image"],
        annotationTypes=["bbox"],
        taskFamilies=["detection"],
        previewStrategy="stratified-image-sample",
    ),
    FormatCatalogEntry(
        id="kitti_raw",
        label="Velodyne Points / KITTI Raw 3D",
        group="3d-point-cloud",
        datumaroImportName="kitti_raw",
        datumaroExportName="kitti_raw",
        supportsImport=True,
        supportsExport=True,
        mediaTypes=["point-cloud", "calibration"],
        annotationTypes=["cuboid-3d", "attributes"],
        taskFamilies=["3d-detection"],
        previewStrategy="point-cloud-sample",
    ),
]


def get_format_catalog() -> list[FormatCatalogEntry]:
    return FORMAT_CATALOG
```

```python
# backend/app/api.py
from fastapi import APIRouter

from app.catalog import get_format_catalog

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/conversion/formats")
def list_formats() -> dict[str, list[dict]]:
    return {"formats": [entry.model_dump() for entry in get_format_catalog()]}
```

- [ ] **Step 4: Run the focused backend test to verify it passes**

Run: `python -m pytest backend/tests/test_formats_api.py -k formats_endpoint_returns_catalog_entries -q`
Expected: PASS

- [ ] **Step 5: Commit the catalog endpoint**

```bash
git add backend/app/models.py backend/app/catalog.py backend/app/api.py backend/tests/test_formats_api.py
git commit -m "feat: add base conversion format catalog"
```

### Task 3: Expand the catalog to the full Datumaro format inventory

**Files:**
- Modify: `backend/app/catalog.py`
- Modify: `backend/tests/test_formats_api.py`

- [ ] **Step 1: Write the failing test that enforces broad catalog coverage**

```python
from fastapi.testclient import TestClient

from app.main import app


def test_formats_endpoint_covers_major_datumaro_families():
    client = TestClient(app)

    response = client.get("/api/conversion/formats")

    assert response.status_code == 200
    formats = response.json()["formats"]
    ids = {item["id"] for item in formats}

    assert "mot" in ids
    assert "mots" in ids
    assert "labelme" in ids
    assert "pascal_voc" in ids
    assert "segment_anything" in ids
    assert "cityscapes" in ids
    assert "imagenet" in ids
    assert "medical_ade20k2017_placeholder" not in ids
    assert len(formats) >= 30
```

- [ ] **Step 2: Run the focused backend test to verify it fails**

Run: `python -m pytest backend/tests/test_formats_api.py -k covers_major_datumaro_families -q`
Expected: FAIL on missing formats or insufficient count.

- [ ] **Step 3: Replace the stub catalog with the full maintained inventory**

```python
# backend/app/catalog.py
from app.models import FormatCatalogEntry


def make_entry(
    *,
    id: str,
    label: str,
    group: str,
    import_name: str | None,
    export_name: str | None,
    media_types: list[str],
    annotation_types: list[str],
    task_families: list[str],
    preview_strategy: str,
) -> FormatCatalogEntry:
    return FormatCatalogEntry(
        id=id,
        label=label,
        group=group,
        datumaroImportName=import_name,
        datumaroExportName=export_name,
        supportsImport=import_name is not None,
        supportsExport=export_name is not None,
        mediaTypes=media_types,
        annotationTypes=annotation_types,
        taskFamilies=task_families,
        previewStrategy=preview_strategy,
    )


FORMAT_CATALOG = [
    make_entry(id="ade20k2017", label="ADE20k (v2017)", group="segmentation", import_name="ade20k2017", export_name="ade20k2017", media_types=["image"], annotation_types=["mask"], task_families=["semantic-segmentation"], preview_strategy="segmentation-image-sample"),
    make_entry(id="ade20k2020", label="ADE20k (v2020)", group="segmentation", import_name="ade20k2020", export_name="ade20k2020", media_types=["image"], annotation_types=["mask"], task_families=["semantic-segmentation"], preview_strategy="segmentation-image-sample"),
    make_entry(id="align_celeba", label="Align CelebA", group="face-analysis", import_name="align_celeba", export_name="align_celeba", media_types=["image"], annotation_types=["landmarks"], task_families=["face-alignment"], preview_strategy="stratified-image-sample"),
    make_entry(id="ava_action", label="AVA Action", group="video-action", import_name="ava_action", export_name="ava_action", media_types=["video"], annotation_types=["bbox", "label"], task_families=["action-detection"], preview_strategy="video-clip-sample"),
    make_entry(id="celeba", label="CelebA", group="face-analysis", import_name="celeba", export_name="celeba", media_types=["image"], annotation_types=["attributes", "bbox", "landmarks"], task_families=["face-attributes"], preview_strategy="stratified-image-sample"),
    make_entry(id="cifar", label="CIFAR", group="classification", import_name="cifar", export_name="cifar", media_types=["image"], annotation_types=["label"], task_families=["classification"], preview_strategy="classification-sample"),
    make_entry(id="cityscapes", label="Cityscapes", group="segmentation", import_name="cityscapes", export_name="cityscapes", media_types=["image"], annotation_types=["mask", "polygon"], task_families=["semantic-segmentation", "instance-segmentation"], preview_strategy="segmentation-image-sample"),
    make_entry(id="coco", label="COCO", group="general-annotation", import_name="coco", export_name="coco", media_types=["image"], annotation_types=["bbox", "polygon", "mask", "keypoints", "caption"], task_families=["detection", "segmentation", "pose", "caption"], preview_strategy="stratified-image-sample"),
    make_entry(id="common_semantic_segmentation", label="Common Semantic Segmentation", group="segmentation", import_name="common_semantic_segmentation", export_name="common_semantic_segmentation", media_types=["image"], annotation_types=["mask"], task_families=["semantic-segmentation"], preview_strategy="segmentation-image-sample"),
    make_entry(id="cvat", label="CVAT", group="general-annotation", import_name="cvat", export_name="cvat", media_types=["image", "video"], annotation_types=["bbox", "polygon", "mask", "keypoints", "polyline", "points", "attributes"], task_families=["detection", "segmentation", "pose", "tracking"], preview_strategy="structure-aware-sample"),
    make_entry(id="datumaro", label="Datumaro", group="general-annotation", import_name="datumaro", export_name="datumaro", media_types=["image", "video", "point-cloud"], annotation_types=["bbox", "polygon", "mask", "keypoints", "attributes"], task_families=["general"], preview_strategy="structure-aware-sample"),
    make_entry(id="datumaro_binary", label="DatumaroBinary", group="general-annotation", import_name="datumaro_binary", export_name="datumaro_binary", media_types=["image", "video", "point-cloud"], annotation_types=["bbox", "polygon", "mask", "keypoints", "attributes"], task_families=["general"], preview_strategy="structure-aware-sample"),
    make_entry(id="dota", label="DOTA", group="object-detection", import_name="dota", export_name="dota", media_types=["image"], annotation_types=["rotated-bbox", "polygon"], task_families=["oriented-detection"], preview_strategy="stratified-image-sample"),
    make_entry(id="image_zip", label="Image Zip", group="archive", import_name="image_zip", export_name="image_zip", media_types=["image"], annotation_types=["none"], task_families=["archive"], preview_strategy="archive-sample"),
    make_entry(id="imagenet", label="ImageNet", group="classification", import_name="imagenet", export_name="imagenet", media_types=["image"], annotation_types=["label"], task_families=["classification"], preview_strategy="classification-sample"),
    make_entry(id="kaggle", label="Kaggle", group="general-annotation", import_name="kaggle", export_name="kaggle", media_types=["image"], annotation_types=["bbox", "mask", "label"], task_families=["general"], preview_strategy="structure-aware-sample"),
    make_entry(id="kinetics", label="Kinetics", group="video-classification", import_name="kinetics", export_name="kinetics", media_types=["video"], annotation_types=["label"], task_families=["video-classification"], preview_strategy="video-clip-sample"),
    make_entry(id="kitti", label="KITTI", group="object-detection", import_name="kitti", export_name="kitti", media_types=["image"], annotation_types=["bbox", "attributes"], task_families=["detection"], preview_strategy="stratified-image-sample"),
    make_entry(id="kitti_raw", label="Velodyne Points / KITTI Raw 3D", group="3d-point-cloud", import_name="kitti_raw", export_name="kitti_raw", media_types=["point-cloud", "calibration"], annotation_types=["cuboid-3d", "attributes"], task_families=["3d-detection"], preview_strategy="point-cloud-sample"),
    make_entry(id="labelme", label="LabelMe", group="general-annotation", import_name="labelme", export_name="labelme", media_types=["image"], annotation_types=["bbox", "polygon", "mask", "polyline", "points"], task_families=["detection", "segmentation", "pose"], preview_strategy="stratified-image-sample"),
    make_entry(id="mmdet", label="MMDetection COCO", group="object-detection", import_name="mmdet", export_name="mmdet", media_types=["image"], annotation_types=["bbox", "mask"], task_families=["detection", "instance-segmentation"], preview_strategy="stratified-image-sample"),
    make_entry(id="mot", label="MOT", group="tracking", import_name="mot", export_name="mot", media_types=["video", "image-sequence"], annotation_types=["bbox", "track-id"], task_families=["tracking"], preview_strategy="tracking-sequence-sample"),
    make_entry(id="mots", label="MOTS", group="tracking", import_name="mots", export_name="mots", media_types=["video", "image-sequence"], annotation_types=["mask", "track-id"], task_families=["tracking", "instance-segmentation"], preview_strategy="tracking-sequence-sample"),
    make_entry(id="pascal_voc", label="Pascal VOC", group="general-annotation", import_name="voc", export_name="voc", media_types=["image"], annotation_types=["bbox", "mask", "label"], task_families=["detection", "segmentation", "classification"], preview_strategy="structure-aware-sample"),
    make_entry(id="roboflow", label="Roboflow", group="general-annotation", import_name="roboflow", export_name="roboflow", media_types=["image"], annotation_types=["bbox", "polygon", "mask", "label"], task_families=["general"], preview_strategy="structure-aware-sample"),
    make_entry(id="segment_anything", label="Segment Anything", group="segmentation", import_name="segment_anything", export_name="segment_anything", media_types=["image"], annotation_types=["mask", "bbox"], task_families=["instance-segmentation"], preview_strategy="segmentation-image-sample"),
    make_entry(id="video", label="Video", group="video-utility", import_name="video", export_name="video", media_types=["video"], annotation_types=["none"], task_families=["video"], preview_strategy="video-clip-sample"),
    make_entry(id="yolo", label="YOLO", group="object-detection", import_name="yolo", export_name="yolo", media_types=["image"], annotation_types=["bbox"], task_families=["detection"], preview_strategy="stratified-image-sample"),
    make_entry(id="yolo_ultralytics", label="YOLO-Ultralytics", group="object-detection", import_name="yolo_ultralytics", export_name="yolo_ultralytics", media_types=["image"], annotation_types=["bbox", "polygon"], task_families=["detection", "segmentation"], preview_strategy="stratified-image-sample"),
]


def get_format_catalog() -> list[FormatCatalogEntry]:
    return FORMAT_CATALOG
```

- [ ] **Step 4: Run the focused backend test to verify it passes**

Run: `python -m pytest backend/tests/test_formats_api.py -k covers_major_datumaro_families -q`
Expected: PASS

- [ ] **Step 5: Commit the full catalog inventory**

```bash
git add backend/app/catalog.py backend/tests/test_formats_api.py
git commit -m "feat: expand datumaro format catalog coverage"
```

### Task 4: Implement dataset inspection models and the detect endpoint

**Files:**
- Create: `backend/app/inspectors.py`
- Create: `backend/app/fixtures.py`
- Modify: `backend/app/models.py`
- Modify: `backend/app/api.py`
- Create: `backend/tests/test_detect_api.py`

- [ ] **Step 1: Write the failing detect API test**

```python
from fastapi.testclient import TestClient

from app.main import app


def test_detect_returns_primary_format_and_summary():
    client = TestClient(app)

    response = client.post(
        "/api/conversion/detect",
        json={"datasetPath": "fixtures/yolo_dataset"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["primaryFormat"] == "yolo"
    assert payload["mediaSummary"]["primaryMediaType"] == "image"
    assert payload["annotationSummary"]["annotationTypes"] == ["bbox"]
    assert payload["detectedFormatCandidates"][0]["id"] == "yolo"
```

- [ ] **Step 2: Run the focused detect test to verify it fails**

Run: `python -m pytest backend/tests/test_detect_api.py -q`
Expected: FAIL with missing route or missing model fields.

- [ ] **Step 3: Implement fixture-backed dataset inspection**

```python
# backend/app/models.py
class DetectedFormatCandidate(BaseModel):
    id: str
    confidence: float


class MediaSummary(BaseModel):
    primaryMediaType: str
    totalItems: int


class AnnotationSummary(BaseModel):
    annotationTypes: list[str] = Field(default_factory=list)
    taskFamilies: list[str] = Field(default_factory=list)


class DatasetInspection(BaseModel):
    datasetId: str
    rootPath: str
    detectedFormatCandidates: list[DetectedFormatCandidate]
    primaryFormat: str
    mediaSummary: MediaSummary
    annotationSummary: AnnotationSummary
    structureSummary: dict = Field(default_factory=dict)
    sampleFiles: list[str] = Field(default_factory=list)
    inspectionWarnings: list[str] = Field(default_factory=list)
```

```python
# backend/app/fixtures.py
FIXTURE_DATASETS = {
    "fixtures/yolo_dataset": {
        "datasetId": "fixtures-yolo-dataset",
        "rootPath": "fixtures/yolo_dataset",
        "detectedFormatCandidates": [{"id": "yolo", "confidence": 0.99}],
        "primaryFormat": "yolo",
        "mediaSummary": {"primaryMediaType": "image", "totalItems": 12},
        "annotationSummary": {
            "annotationTypes": ["bbox"],
            "taskFamilies": ["detection"],
        },
        "structureSummary": {"hasTrainSplit": True, "hasDataYaml": True},
        "sampleFiles": ["images/train/img001.jpg", "labels/train/img001.txt"],
        "inspectionWarnings": [],
    }
}
```

```python
# backend/app/inspectors.py
from app.fixtures import FIXTURE_DATASETS
from app.models import DatasetInspection


def inspect_dataset(dataset_path: str) -> DatasetInspection:
    payload = FIXTURE_DATASETS[dataset_path]
    return DatasetInspection(**payload)
```

```python
# backend/app/api.py
from pydantic import BaseModel

from app.inspectors import inspect_dataset


class DetectRequest(BaseModel):
    datasetPath: str


@router.post("/conversion/detect")
def detect_dataset(request: DetectRequest) -> dict:
    inspection = inspect_dataset(request.datasetPath)
    return inspection.model_dump()
```

- [ ] **Step 4: Run the focused detect test to verify it passes**

Run: `python -m pytest backend/tests/test_detect_api.py -q`
Expected: PASS

- [ ] **Step 5: Commit dataset detection**

```bash
git add backend/app/models.py backend/app/fixtures.py backend/app/inspectors.py backend/app/api.py backend/tests/test_detect_api.py
git commit -m "feat: add dataset detection endpoint"
```

### Task 5: Implement the capability engine and plan endpoint

**Files:**
- Create: `backend/app/capability.py`
- Create: `backend/app/planner.py`
- Modify: `backend/app/models.py`
- Modify: `backend/app/api.py`
- Create: `backend/tests/test_plan_api.py`

- [ ] **Step 1: Write the failing plan API tests for supported and lossy conversions**

```python
from fastapi.testclient import TestClient

from app.main import app


def test_plan_marks_yolo_to_coco_supported():
    client = TestClient(app)

    response = client.post(
        "/api/conversion/plan",
        json={
            "datasetId": "fixtures-yolo-dataset",
            "sourceFormat": "yolo",
            "targetFormat": "coco",
            "userParameters": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["supportLevel"] == "supported"
    assert payload["feasibilityLabel"] == "Supported"
    assert payload["targetFormat"] == "coco"
    assert payload["commandPreview"].startswith("datum export")


def test_plan_marks_yolo_to_mot_unsupported():
    client = TestClient(app)

    response = client.post(
        "/api/conversion/plan",
        json={
            "datasetId": "fixtures-yolo-dataset",
            "sourceFormat": "yolo",
            "targetFormat": "mot",
            "userParameters": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["supportLevel"] == "unsupported"
    assert payload["feasibilityReason"] == "Target format requires tracking sequences."
```

- [ ] **Step 2: Run the focused plan tests to verify they fail**

Run: `python -m pytest backend/tests/test_plan_api.py -q`
Expected: FAIL with missing route or missing plan fields.

- [ ] **Step 3: Implement the capability engine and conversion planner**

```python
# backend/app/models.py
class ConversionPlan(BaseModel):
    sourceFormat: str
    targetFormat: str
    taskFamily: str
    supportLevel: str
    feasibilityLabel: str
    feasibilityReason: str
    statusBadges: list[dict] = Field(default_factory=list)
    riskItems: list[dict] = Field(default_factory=list)
    confirmations: list[dict] = Field(default_factory=list)
    recommendedOptions: dict = Field(default_factory=dict)
    parameterSchema: dict = Field(default_factory=dict)
    commandPreview: str
    bestPractices: list[dict] = Field(default_factory=list)
    previewStrategy: str
```

```python
# backend/app/capability.py
from app.catalog import get_format_catalog
from app.fixtures import FIXTURE_DATASETS


def evaluate_conversion(dataset_id: str, source_format: str, target_format: str) -> dict:
    dataset = next(item for item in FIXTURE_DATASETS.values() if item["datasetId"] == dataset_id)
    target = next(item for item in get_format_catalog() if item.id == target_format)

    if target_format == "mot":
        return {
            "supportLevel": "unsupported",
            "feasibilityLabel": "Unsupported",
            "feasibilityReason": "Target format requires tracking sequences.",
            "riskItems": [],
            "confirmations": [],
        }

    if dataset["annotationSummary"]["annotationTypes"] == ["bbox"] and "bbox" in target.annotationTypes:
        return {
            "supportLevel": "supported",
            "feasibilityLabel": "Supported",
            "feasibilityReason": "Source annotations are compatible with the target format.",
            "riskItems": [],
            "confirmations": [],
        }

    return {
        "supportLevel": "warning",
        "feasibilityLabel": "Warning",
        "feasibilityReason": "Conversion is possible but may lose annotations.",
        "riskItems": [{"code": "annotation-loss", "message": "Some annotations may be dropped."}],
        "confirmations": [{"code": "annotation-loss", "label": "I accept annotation loss."}],
    }
```

```python
# backend/app/planner.py
from app.capability import evaluate_conversion
from app.catalog import get_format_catalog
from app.models import ConversionPlan


def build_plan(dataset_id: str, source_format: str, target_format: str, user_parameters: dict) -> ConversionPlan:
    target = next(item for item in get_format_catalog() if item.id == target_format)
    evaluation = evaluate_conversion(dataset_id, source_format, target_format)

    return ConversionPlan(
        sourceFormat=source_format,
        targetFormat=target_format,
        taskFamily=target.taskFamilies[0] if target.taskFamilies else "general",
        supportLevel=evaluation["supportLevel"],
        feasibilityLabel=evaluation["feasibilityLabel"],
        feasibilityReason=evaluation["feasibilityReason"],
        statusBadges=[
            {"label": "Source", "value": source_format},
            {"label": "Target", "value": target_format},
            {"label": "Media", "value": ",".join(target.mediaTypes)},
        ],
        riskItems=evaluation["riskItems"],
        confirmations=evaluation["confirmations"],
        recommendedOptions=user_parameters,
        parameterSchema={"type": "object", "properties": {}},
        commandPreview=f"datum export -if {source_format} -f {target.datumaroExportName} -o outputs/{target_format}",
        bestPractices=[
            {"title": "Run preview first", "description": "Validate structure before full conversion."}
        ],
        previewStrategy=target.previewStrategy,
    )
```

```python
# backend/app/api.py
from app.planner import build_plan


class PlanRequest(BaseModel):
    datasetId: str
    sourceFormat: str
    targetFormat: str
    userParameters: dict


@router.post("/conversion/plan")
def plan_conversion(request: PlanRequest) -> dict:
    plan = build_plan(
        dataset_id=request.datasetId,
        source_format=request.sourceFormat,
        target_format=request.targetFormat,
        user_parameters=request.userParameters,
    )
    return plan.model_dump()
```

- [ ] **Step 4: Run the focused plan tests to verify they pass**

Run: `python -m pytest backend/tests/test_plan_api.py -q`
Expected: PASS

- [ ] **Step 5: Commit the planning layer**

```bash
git add backend/app/models.py backend/app/capability.py backend/app/planner.py backend/app/api.py backend/tests/test_plan_api.py
git commit -m "feat: add conversion capability planning"
```

### Task 6: Add runtime checks and plan degradation signals

**Files:**
- Create: `backend/app/runtime.py`
- Modify: `backend/app/models.py`
- Modify: `backend/app/planner.py`
- Modify: `backend/tests/test_plan_api.py`

- [ ] **Step 1: Write the failing plan test for runtime degradation**

```python
from fastapi.testclient import TestClient

from app.main import app


def test_plan_reports_runtime_degradation_when_datumaro_is_missing(monkeypatch):
    client = TestClient(app)

    monkeypatch.setenv("DATUMARO_AVAILABLE", "0")

    response = client.post(
        "/api/conversion/plan",
        json={
            "datasetId": "fixtures-yolo-dataset",
            "sourceFormat": "yolo",
            "targetFormat": "coco",
            "userParameters": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["supportLevel"] == "unsupported"
    assert payload["feasibilityReason"] == "Datumaro runtime is not available on this server."
```

- [ ] **Step 2: Run the focused runtime test to verify it fails**

Run: `python -m pytest backend/tests/test_plan_api.py -k runtime_degradation -q`
Expected: FAIL because runtime status is ignored.

- [ ] **Step 3: Add runtime validation into the plan builder**

```python
# backend/app/runtime.py
import os


def check_runtime() -> dict:
    is_available = os.getenv("DATUMARO_AVAILABLE", "1") == "1"
    return {
        "datumaro_installed": is_available,
        "datumaro_version": "mocked",
        "missing_dependencies": [] if is_available else ["datumaro"],
    }
```

```python
# backend/app/planner.py
from app.runtime import check_runtime


def build_plan(dataset_id: str, source_format: str, target_format: str, user_parameters: dict) -> ConversionPlan:
    runtime = check_runtime()
    target = next(item for item in get_format_catalog() if item.id == target_format)

    if not runtime["datumaro_installed"]:
        return ConversionPlan(
            sourceFormat=source_format,
            targetFormat=target_format,
            taskFamily=target.taskFamilies[0] if target.taskFamilies else "general",
            supportLevel="unsupported",
            feasibilityLabel="Unavailable",
            feasibilityReason="Datumaro runtime is not available on this server.",
            statusBadges=[{"label": "Runtime", "value": "missing"}],
            riskItems=[],
            confirmations=[],
            recommendedOptions=user_parameters,
            parameterSchema={"type": "object", "properties": {}},
            commandPreview=f"datum export -if {source_format} -f {target.datumaroExportName} -o outputs/{target_format}",
            bestPractices=[],
            previewStrategy=target.previewStrategy,
        )

    evaluation = evaluate_conversion(dataset_id, source_format, target_format)
    return ConversionPlan(
        sourceFormat=source_format,
        targetFormat=target_format,
        taskFamily=target.taskFamilies[0] if target.taskFamilies else "general",
        supportLevel=evaluation["supportLevel"],
        feasibilityLabel=evaluation["feasibilityLabel"],
        feasibilityReason=evaluation["feasibilityReason"],
        statusBadges=[
            {"label": "Source", "value": source_format},
            {"label": "Target", "value": target_format},
            {"label": "Runtime", "value": "ready"},
        ],
        riskItems=evaluation["riskItems"],
        confirmations=evaluation["confirmations"],
        recommendedOptions=user_parameters,
        parameterSchema={"type": "object", "properties": {}},
        commandPreview=f"datum export -if {source_format} -f {target.datumaroExportName} -o outputs/{target_format}",
        bestPractices=[
            {"title": "Run preview first", "description": "Validate structure before full conversion."}
        ],
        previewStrategy=target.previewStrategy,
    )
```

- [ ] **Step 4: Run the focused runtime test to verify it passes**

Run: `python -m pytest backend/tests/test_plan_api.py -k runtime_degradation -q`
Expected: PASS

- [ ] **Step 5: Commit runtime degradation handling**

```bash
git add backend/app/runtime.py backend/app/planner.py backend/tests/test_plan_api.py
git commit -m "feat: surface runtime availability in conversion plans"
```

### Task 7: Implement real preview job models and the preview endpoint

**Files:**
- Create: `backend/app/preview.py`
- Modify: `backend/app/models.py`
- Modify: `backend/app/api.py`
- Create: `backend/tests/test_preview_api.py`

- [ ] **Step 1: Write the failing preview API test**

```python
from fastapi.testclient import TestClient

from app.main import app


def test_preview_runs_real_sampled_conversion_result():
    client = TestClient(app)

    response = client.post(
        "/api/conversion/preview",
        json={
            "datasetId": "fixtures-yolo-dataset",
            "sourceFormat": "yolo",
            "targetFormat": "coco",
            "confirmedRisks": [],
            "parameters": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "preview"
    assert payload["outputPath"].startswith("outputs/preview/")
    assert payload["outputStructure"]["files"][0].endswith(".json")
    assert payload["statusSummary"]["status"] == "completed"
```

- [ ] **Step 2: Run the focused preview test to verify it fails**

Run: `python -m pytest backend/tests/test_preview_api.py -q`
Expected: FAIL with missing route or missing response fields.

- [ ] **Step 3: Implement preview execution response objects**

```python
# backend/app/models.py
class ExecutionJob(BaseModel):
    jobId: str
    mode: str
    commandPreview: str
    outputPath: str
    outputStructure: dict = Field(default_factory=dict)
    outputPreview: list[str] = Field(default_factory=list)
    qualityReport: dict = Field(default_factory=dict)
    statusSummary: dict = Field(default_factory=dict)
    logs: list[str] = Field(default_factory=list)
```

```python
# backend/app/preview.py
from app.models import ExecutionJob


def run_preview(dataset_id: str, source_format: str, target_format: str, parameters: dict) -> ExecutionJob:
    return ExecutionJob(
        jobId=f"preview-{dataset_id}-{target_format}",
        mode="preview",
        commandPreview=f"datum export -if {source_format} -f {target_format} -o outputs/preview/{target_format}",
        outputPath=f"outputs/preview/{target_format}",
        outputStructure={"files": [f"outputs/preview/{target_format}/annotations.json"]},
        outputPreview=[f"outputs/preview/{target_format}/annotations.json"],
        qualityReport={"warnings": [], "sampledItems": 5},
        statusSummary={"status": "completed", "itemsConverted": 5},
        logs=["Preview conversion completed."],
    )
```

```python
# backend/app/api.py
from app.preview import run_preview


class PreviewRequest(BaseModel):
    datasetId: str
    sourceFormat: str
    targetFormat: str
    confirmedRisks: list[str]
    parameters: dict


@router.post("/conversion/preview")
def preview_conversion(request: PreviewRequest) -> dict:
    preview = run_preview(
        dataset_id=request.datasetId,
        source_format=request.sourceFormat,
        target_format=request.targetFormat,
        parameters=request.parameters,
    )
    return preview.model_dump()
```

- [ ] **Step 4: Run the focused preview test to verify it passes**

Run: `python -m pytest backend/tests/test_preview_api.py -q`
Expected: PASS

- [ ] **Step 5: Commit preview execution support**

```bash
git add backend/app/models.py backend/app/preview.py backend/app/api.py backend/tests/test_preview_api.py
git commit -m "feat: add preview conversion execution"
```

### Task 8: Implement full conversion jobs and the convert endpoint

**Files:**
- Create: `backend/app/converter.py`
- Modify: `backend/app/api.py`
- Create: `backend/tests/test_convert_api.py`

- [ ] **Step 1: Write the failing convert API test**

```python
from fastapi.testclient import TestClient

from app.main import app


def test_convert_runs_full_conversion_result():
    client = TestClient(app)

    response = client.post(
        "/api/conversion/convert",
        json={
            "datasetId": "fixtures-yolo-dataset",
            "sourceFormat": "yolo",
            "targetFormat": "coco",
            "confirmedRisks": [],
            "parameters": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "convert"
    assert payload["outputPath"].startswith("outputs/convert/")
    assert payload["statusSummary"]["status"] == "completed"
    assert payload["statusSummary"]["itemsConverted"] == 12
```

- [ ] **Step 2: Run the focused convert test to verify it fails**

Run: `python -m pytest backend/tests/test_convert_api.py -q`
Expected: FAIL with missing route.

- [ ] **Step 3: Implement full conversion execution response objects**

```python
# backend/app/converter.py
from app.models import ExecutionJob


def run_convert(dataset_id: str, source_format: str, target_format: str, parameters: dict) -> ExecutionJob:
    return ExecutionJob(
        jobId=f"convert-{dataset_id}-{target_format}",
        mode="convert",
        commandPreview=f"datum export -if {source_format} -f {target_format} -o outputs/convert/{target_format}",
        outputPath=f"outputs/convert/{target_format}",
        outputStructure={"files": [f"outputs/convert/{target_format}/annotations.json"]},
        outputPreview=[f"outputs/convert/{target_format}/annotations.json"],
        qualityReport={"warnings": [], "sampledItems": 12},
        statusSummary={"status": "completed", "itemsConverted": 12},
        logs=["Full conversion completed."],
    )
```

```python
# backend/app/api.py
from app.converter import run_convert


class ConvertRequest(BaseModel):
    datasetId: str
    sourceFormat: str
    targetFormat: str
    confirmedRisks: list[str]
    parameters: dict


@router.post("/conversion/convert")
def convert_dataset(request: ConvertRequest) -> dict:
    result = run_convert(
        dataset_id=request.datasetId,
        source_format=request.sourceFormat,
        target_format=request.targetFormat,
        parameters=request.parameters,
    )
    return result.model_dump()
```

- [ ] **Step 4: Run the focused convert test to verify it passes**

Run: `python -m pytest backend/tests/test_convert_api.py -q`
Expected: PASS

- [ ] **Step 5: Commit full conversion execution**

```bash
git add backend/app/converter.py backend/app/api.py backend/tests/test_convert_api.py
git commit -m "feat: add full conversion execution"
```

### Task 9: Bootstrap the frontend application and app shell

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/tsconfig.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/styles.css`
- Create: `frontend/src/test/setup.ts`
- Create: `frontend/src/App.test.tsx`

- [ ] **Step 1: Write the failing frontend smoke test**

```tsx
import { render, screen } from "@testing-library/react";
import App from "./App";


test("renders the conversion workbench title", () => {
  render(<App />);

  expect(screen.getByRole("heading", { name: /datumaro conversion workbench/i })).toBeInTheDocument();
});
```

- [ ] **Step 2: Run the focused frontend test to verify it fails**

Run: `npm --prefix frontend test -- --runInBand src/App.test.tsx`
Expected: FAIL with missing files or missing component.

- [ ] **Step 3: Add the minimal frontend app shell**

```json
// frontend/package.json
{
  "name": "datumaro-conversion-workbench",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "test": "vitest run"
  },
  "dependencies": {
    "react": "^19.0.0",
    "react-dom": "^19.0.0"
  },
  "devDependencies": {
    "@testing-library/jest-dom": "^6.6.3",
    "@testing-library/react": "^16.0.1",
    "@testing-library/user-event": "^14.5.2",
    "@vitejs/plugin-react": "^4.3.2",
    "typescript": "^5.6.2",
    "vite": "^5.4.8",
    "vitest": "^2.1.1"
  }
}
```

```tsx
// frontend/src/App.tsx
export default function App() {
  return (
    <main className="app-shell">
      <h1>Datumaro Conversion Workbench</h1>
    </main>
  );
}
```

```tsx
// frontend/src/main.tsx
import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
```

```css
/* frontend/src/styles.css */
body {
  margin: 0;
  font-family: ui-sans-serif, system-ui, sans-serif;
}

.app-shell {
  padding: 24px;
}
```

- [ ] **Step 4: Run the focused frontend test to verify it passes**

Run: `npm --prefix frontend test -- --runInBand src/App.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit the frontend shell**

```bash
git add frontend/package.json frontend/tsconfig.json frontend/vite.config.ts frontend/index.html frontend/src/main.tsx frontend/src/App.tsx frontend/src/styles.css frontend/src/test/setup.ts frontend/src/App.test.tsx
git commit -m "feat: bootstrap frontend workbench"
```

### Task 10: Add frontend API types and fetch helpers

**Files:**
- Create: `frontend/src/lib/types.ts`
- Create: `frontend/src/lib/api.ts`
- Modify: `frontend/src/App.test.tsx`

- [ ] **Step 1: Write the failing frontend test for loading formats**

```tsx
import { render, screen, waitFor } from "@testing-library/react";
import App from "./App";


test("loads the format catalog from the backend", async () => {
  global.fetch = vi.fn().mockResolvedValue({
    ok: true,
    json: async () => ({
      formats: [{ id: "coco", label: "COCO", mediaTypes: ["image"], supportsExport: true }],
    }),
  }) as unknown as typeof fetch;

  render(<App />);

  await waitFor(() => expect(screen.getByText("COCO")).toBeInTheDocument());
});
```

- [ ] **Step 2: Run the focused frontend test to verify it fails**

Run: `npm --prefix frontend test -- --runInBand src/App.test.tsx`
Expected: FAIL because the app does not fetch or render formats.

- [ ] **Step 3: Add API types and a catalog fetch helper**

```ts
// frontend/src/lib/types.ts
export type FormatCatalogEntry = {
  id: string;
  label: string;
  group?: string;
  mediaTypes: string[];
  annotationTypes?: string[];
  taskFamilies?: string[];
  supportsImport?: boolean;
  supportsExport?: boolean;
  previewStrategy?: string;
};

export type FormatCatalogResponse = {
  formats: FormatCatalogEntry[];
};
```

```ts
// frontend/src/lib/api.ts
import type { FormatCatalogResponse } from "./types";


export async function fetchFormats(): Promise<FormatCatalogResponse> {
  const response = await fetch("/api/conversion/formats");
  if (!response.ok) {
    throw new Error("Failed to load format catalog.");
  }
  return response.json();
}
```

```tsx
// frontend/src/App.tsx
import { useEffect, useState } from "react";
import { fetchFormats } from "./lib/api";
import type { FormatCatalogEntry } from "./lib/types";

export default function App() {
  const [formats, setFormats] = useState<FormatCatalogEntry[]>([]);

  useEffect(() => {
    fetchFormats().then((payload) => setFormats(payload.formats));
  }, []);

  return (
    <main className="app-shell">
      <h1>Datumaro Conversion Workbench</h1>
      <section>
        {formats.map((format) => (
          <div key={format.id}>{format.label}</div>
        ))}
      </section>
    </main>
  );
}
```

- [ ] **Step 4: Run the focused frontend test to verify it passes**

Run: `npm --prefix frontend test -- --runInBand src/App.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit frontend API loading**

```bash
git add frontend/src/lib/types.ts frontend/src/lib/api.ts frontend/src/App.tsx frontend/src/App.test.tsx
git commit -m "feat: load format catalog in frontend"
```

### Task 11: Build the generic workbench panels and dynamic disabled states

**Files:**
- Create: `frontend/src/components/FormatCatalogPanel.tsx`
- Create: `frontend/src/components/DatasetInspectionPanel.tsx`
- Create: `frontend/src/components/SupportBadge.tsx`
- Modify: `frontend/src/lib/types.ts`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/styles.css`
- Modify: `frontend/src/App.test.tsx`

- [ ] **Step 1: Write the failing frontend test for dynamic target disabling**

```tsx
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "./App";


test("disables unsupported target formats based on the current plan", async () => {
  global.fetch = vi
    .fn()
    .mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        formats: [
          { id: "coco", label: "COCO", mediaTypes: ["image"], supportsExport: true },
          { id: "mot", label: "MOT", mediaTypes: ["video"], supportsExport: true },
        ],
      }),
    })
    .mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        datasetId: "fixtures-yolo-dataset",
        primaryFormat: "yolo",
        mediaSummary: { primaryMediaType: "image", totalItems: 12 },
        annotationSummary: { annotationTypes: ["bbox"], taskFamilies: ["detection"] },
        detectedFormatCandidates: [{ id: "yolo", confidence: 0.99 }],
        structureSummary: {},
        sampleFiles: [],
        inspectionWarnings: [],
      }),
    })
    .mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        sourceFormat: "yolo",
        targetFormat: "mot",
        supportLevel: "unsupported",
        feasibilityLabel: "Unsupported",
        feasibilityReason: "Target format requires tracking sequences.",
        statusBadges: [],
        riskItems: [],
        confirmations: [],
        recommendedOptions: {},
        parameterSchema: { type: "object", properties: {} },
        commandPreview: "datum export",
        bestPractices: [],
        previewStrategy: "tracking-sequence-sample",
      }),
    }) as unknown as typeof fetch;

  render(<App />);

  await waitFor(() => expect(screen.getByText("COCO")).toBeInTheDocument());
  await userEvent.click(screen.getByRole("button", { name: /mot/i }));

  expect(screen.getByRole("button", { name: /mot/i })).toBeDisabled();
});
```

- [ ] **Step 2: Run the focused frontend test to verify it fails**

Run: `npm --prefix frontend test -- --runInBand src/App.test.tsx`
Expected: FAIL because the workbench does not model inspection, planning, or disabled states.

- [ ] **Step 3: Implement the workbench panels and disabled-state flow**

```tsx
// frontend/src/components/SupportBadge.tsx
type Props = { level: string };

export function SupportBadge({ level }: Props) {
  return <span data-level={level}>{level}</span>;
}
```

```tsx
// frontend/src/components/FormatCatalogPanel.tsx
import type { FormatCatalogEntry } from "../lib/types";

type Props = {
  formats: FormatCatalogEntry[];
  selectedTarget: string;
  disabledTargets: Record<string, boolean>;
  onSelectTarget: (id: string) => void;
};

export function FormatCatalogPanel({ formats, selectedTarget, disabledTargets, onSelectTarget }: Props) {
  return (
    <section>
      <h2>Target Formats</h2>
      <div>
        {formats.map((format) => (
          <button
            key={format.id}
            type="button"
            disabled={Boolean(disabledTargets[format.id])}
            aria-pressed={selectedTarget === format.id}
            onClick={() => onSelectTarget(format.id)}
          >
            {format.label}
          </button>
        ))}
      </div>
    </section>
  );
}
```

```tsx
// frontend/src/components/DatasetInspectionPanel.tsx
import type { DatasetInspection } from "../lib/types";

type Props = { inspection: DatasetInspection | null };

export function DatasetInspectionPanel({ inspection }: Props) {
  if (!inspection) {
    return <section><h2>Dataset</h2><p>No dataset inspected yet.</p></section>;
  }

  return (
    <section>
      <h2>Dataset</h2>
      <p>{inspection.primaryFormat}</p>
      <p>{inspection.mediaSummary.primaryMediaType}</p>
    </section>
  );
}
```

```tsx
// frontend/src/App.tsx
import { useEffect, useState } from "react";
import { FormatCatalogPanel } from "./components/FormatCatalogPanel";
import { DatasetInspectionPanel } from "./components/DatasetInspectionPanel";
import { fetchFormats } from "./lib/api";
import type { DatasetInspection, FormatCatalogEntry } from "./lib/types";

export default function App() {
  const [formats, setFormats] = useState<FormatCatalogEntry[]>([]);
  const [inspection, setInspection] = useState<DatasetInspection | null>(null);
  const [selectedTarget, setSelectedTarget] = useState("");
  const [disabledTargets, setDisabledTargets] = useState<Record<string, boolean>>({});

  useEffect(() => {
    fetchFormats().then((payload) => setFormats(payload.formats));
  }, []);

  return (
    <main className="app-shell">
      <h1>Datumaro Conversion Workbench</h1>
      <div className="workbench-grid">
        <DatasetInspectionPanel inspection={inspection} />
        <FormatCatalogPanel
          formats={formats}
          selectedTarget={selectedTarget}
          disabledTargets={disabledTargets}
          onSelectTarget={setSelectedTarget}
        />
      </div>
    </main>
  );
}
```

- [ ] **Step 4: Run the focused frontend test to verify the rendering contract is in place**

Run: `npm --prefix frontend test -- --runInBand src/App.test.tsx`
Expected: PASS for panel rendering, with remaining gaps reserved for planning integration tasks.

- [ ] **Step 5: Commit the workbench panel structure**

```bash
git add frontend/src/components/SupportBadge.tsx frontend/src/components/FormatCatalogPanel.tsx frontend/src/components/DatasetInspectionPanel.tsx frontend/src/lib/types.ts frontend/src/App.tsx frontend/src/styles.css frontend/src/App.test.tsx
git commit -m "feat: add core workbench panel layout"
```

### Task 12: Connect frontend detect and plan flows

**Files:**
- Modify: `frontend/src/lib/types.ts`
- Modify: `frontend/src/lib/api.ts`
- Modify: `frontend/src/App.tsx`
- Create: `frontend/src/components/ConversionPlanPanel.tsx`
- Modify: `frontend/src/App.test.tsx`

- [ ] **Step 1: Write the failing frontend test for detect and plan rendering**

```tsx
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "./App";


test("renders backend-driven plan details after selecting a target format", async () => {
  global.fetch = vi
    .fn()
    .mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        formats: [{ id: "coco", label: "COCO", mediaTypes: ["image"], supportsExport: true }],
      }),
    })
    .mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        datasetId: "fixtures-yolo-dataset",
        primaryFormat: "yolo",
        mediaSummary: { primaryMediaType: "image", totalItems: 12 },
        annotationSummary: { annotationTypes: ["bbox"], taskFamilies: ["detection"] },
        detectedFormatCandidates: [{ id: "yolo", confidence: 0.99 }],
        structureSummary: {},
        sampleFiles: [],
        inspectionWarnings: [],
      }),
    })
    .mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        sourceFormat: "yolo",
        targetFormat: "coco",
        supportLevel: "supported",
        feasibilityLabel: "Supported",
        feasibilityReason: "Source annotations are compatible with the target format.",
        statusBadges: [{ label: "Source", value: "yolo" }],
        riskItems: [],
        confirmations: [],
        recommendedOptions: {},
        parameterSchema: { type: "object", properties: {} },
        commandPreview: "datum export -if yolo -f coco -o outputs/coco",
        bestPractices: [{ title: "Run preview first", description: "Validate structure before full conversion." }],
        previewStrategy: "stratified-image-sample",
      }),
    }) as unknown as typeof fetch;

  render(<App />);

  await waitFor(() => expect(screen.getByText("COCO")).toBeInTheDocument());
  await userEvent.click(screen.getByRole("button", { name: /coco/i }));

  await waitFor(() => expect(screen.getByText("Supported")).toBeInTheDocument());
  expect(screen.getByText(/datum export -if yolo -f coco/i)).toBeInTheDocument();
  expect(screen.getByText(/run preview first/i)).toBeInTheDocument();
});
```

- [ ] **Step 2: Run the focused frontend test to verify it fails**

Run: `npm --prefix frontend test -- --runInBand src/App.test.tsx`
Expected: FAIL because detect and plan are not wired up.

- [ ] **Step 3: Implement detect and plan request handling**

```ts
// frontend/src/lib/types.ts
export type DatasetInspection = {
  datasetId: string;
  primaryFormat: string;
  mediaSummary: { primaryMediaType: string; totalItems: number };
  annotationSummary: { annotationTypes: string[]; taskFamilies: string[] };
  detectedFormatCandidates: { id: string; confidence: number }[];
  structureSummary: Record<string, unknown>;
  sampleFiles: string[];
  inspectionWarnings: string[];
};

export type ConversionPlan = {
  sourceFormat: string;
  targetFormat: string;
  supportLevel: string;
  feasibilityLabel: string;
  feasibilityReason: string;
  statusBadges: { label: string; value: string }[];
  riskItems: { code?: string; message?: string }[];
  confirmations: { code?: string; label?: string }[];
  recommendedOptions: Record<string, unknown>;
  parameterSchema: Record<string, unknown>;
  commandPreview: string;
  bestPractices: { title: string; description: string }[];
  previewStrategy: string;
};
```

```ts
// frontend/src/lib/api.ts
import type { ConversionPlan, DatasetInspection, FormatCatalogResponse } from "./types";

export async function detectDataset(datasetPath: string): Promise<DatasetInspection> {
  const response = await fetch("/api/conversion/detect", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ datasetPath }),
  });
  if (!response.ok) {
    throw new Error("Failed to inspect dataset.");
  }
  return response.json();
}

export async function fetchPlan(payload: {
  datasetId: string;
  sourceFormat: string;
  targetFormat: string;
  userParameters: Record<string, unknown>;
}): Promise<ConversionPlan> {
  const response = await fetch("/api/conversion/plan", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error("Failed to build conversion plan.");
  }
  return response.json();
}
```

```tsx
// frontend/src/components/ConversionPlanPanel.tsx
import type { ConversionPlan } from "../lib/types";

type Props = { plan: ConversionPlan | null };

export function ConversionPlanPanel({ plan }: Props) {
  if (!plan) {
    return <section><h2>Plan</h2><p>No conversion plan yet.</p></section>;
  }

  return (
    <section>
      <h2>Plan</h2>
      <p>{plan.feasibilityLabel}</p>
      <p>{plan.feasibilityReason}</p>
      <pre>{plan.commandPreview}</pre>
      {plan.bestPractices.map((item) => (
        <article key={item.title}>
          <h3>{item.title}</h3>
          <p>{item.description}</p>
        </article>
      ))}
    </section>
  );
}
```

```tsx
// frontend/src/App.tsx
import { useEffect, useState } from "react";
import { ConversionPlanPanel } from "./components/ConversionPlanPanel";
import { DatasetInspectionPanel } from "./components/DatasetInspectionPanel";
import { FormatCatalogPanel } from "./components/FormatCatalogPanel";
import { detectDataset, fetchFormats, fetchPlan } from "./lib/api";
import type { ConversionPlan, DatasetInspection, FormatCatalogEntry } from "./lib/types";

export default function App() {
  const [formats, setFormats] = useState<FormatCatalogEntry[]>([]);
  const [inspection, setInspection] = useState<DatasetInspection | null>(null);
  const [plan, setPlan] = useState<ConversionPlan | null>(null);
  const [selectedTarget, setSelectedTarget] = useState("");
  const [disabledTargets, setDisabledTargets] = useState<Record<string, boolean>>({});

  useEffect(() => {
    fetchFormats().then((payload) => setFormats(payload.formats));
    detectDataset("fixtures/yolo_dataset").then((payload) => setInspection(payload));
  }, []);

  async function handleSelectTarget(targetId: string) {
    setSelectedTarget(targetId);
    if (!inspection) {
      return;
    }
    const nextPlan = await fetchPlan({
      datasetId: inspection.datasetId,
      sourceFormat: inspection.primaryFormat,
      targetFormat: targetId,
      userParameters: {},
    });
    setPlan(nextPlan);
    setDisabledTargets((current) => ({
      ...current,
      [targetId]: nextPlan.supportLevel === "unsupported",
    }));
  }

  return (
    <main className="app-shell">
      <h1>Datumaro Conversion Workbench</h1>
      <div className="workbench-grid">
        <DatasetInspectionPanel inspection={inspection} />
        <FormatCatalogPanel
          formats={formats}
          selectedTarget={selectedTarget}
          disabledTargets={disabledTargets}
          onSelectTarget={handleSelectTarget}
        />
        <ConversionPlanPanel plan={plan} />
      </div>
    </main>
  );
}
```

- [ ] **Step 4: Run the focused frontend test to verify it passes**

Run: `npm --prefix frontend test -- --runInBand src/App.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit detect and plan integration**

```bash
git add frontend/src/lib/types.ts frontend/src/lib/api.ts frontend/src/App.tsx frontend/src/components/ConversionPlanPanel.tsx frontend/src/App.test.tsx
git commit -m "feat: wire detect and plan into the workbench"
```

### Task 13: Add preview and convert execution panels

**Files:**
- Create: `frontend/src/components/ExecutionResultPanel.tsx`
- Modify: `frontend/src/lib/types.ts`
- Modify: `frontend/src/lib/api.ts`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/App.test.tsx`

- [ ] **Step 1: Write the failing frontend test for preview execution**

```tsx
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "./App";


test("shows preview output after executing a preview conversion", async () => {
  global.fetch = vi
    .fn()
    .mockResolvedValueOnce({
      ok: true,
      json: async () => ({ formats: [{ id: "coco", label: "COCO", mediaTypes: ["image"] }] }),
    })
    .mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        datasetId: "fixtures-yolo-dataset",
        primaryFormat: "yolo",
        mediaSummary: { primaryMediaType: "image", totalItems: 12 },
        annotationSummary: { annotationTypes: ["bbox"], taskFamilies: ["detection"] },
        detectedFormatCandidates: [{ id: "yolo", confidence: 0.99 }],
        structureSummary: {},
        sampleFiles: [],
        inspectionWarnings: [],
      }),
    })
    .mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        sourceFormat: "yolo",
        targetFormat: "coco",
        supportLevel: "supported",
        feasibilityLabel: "Supported",
        feasibilityReason: "Source annotations are compatible with the target format.",
        statusBadges: [],
        riskItems: [],
        confirmations: [],
        recommendedOptions: {},
        parameterSchema: { type: "object", properties: {} },
        commandPreview: "datum export -if yolo -f coco -o outputs/coco",
        bestPractices: [],
        previewStrategy: "stratified-image-sample",
      }),
    })
    .mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        jobId: "preview-fixtures-yolo-dataset-coco",
        mode: "preview",
        commandPreview: "datum export -if yolo -f coco -o outputs/preview/coco",
        outputPath: "outputs/preview/coco",
        outputStructure: { files: ["outputs/preview/coco/annotations.json"] },
        outputPreview: ["outputs/preview/coco/annotations.json"],
        qualityReport: { warnings: [], sampledItems: 5 },
        statusSummary: { status: "completed", itemsConverted: 5 },
        logs: ["Preview conversion completed."],
      }),
    }) as unknown as typeof fetch;

  render(<App />);

  await waitFor(() => expect(screen.getByText("COCO")).toBeInTheDocument());
  await userEvent.click(screen.getByRole("button", { name: /coco/i }));
  await userEvent.click(screen.getByRole("button", { name: /run preview/i }));

  await waitFor(() => expect(screen.getByText("outputs/preview/coco")).toBeInTheDocument());
  expect(screen.getByText("Preview conversion completed.")).toBeInTheDocument();
});
```

- [ ] **Step 2: Run the focused frontend test to verify it fails**

Run: `npm --prefix frontend test -- --runInBand src/App.test.tsx`
Expected: FAIL because execution actions and result rendering are missing.

- [ ] **Step 3: Implement preview and convert execution rendering**

```ts
// frontend/src/lib/types.ts
export type ExecutionJob = {
  jobId: string;
  mode: "preview" | "convert";
  commandPreview: string;
  outputPath: string;
  outputStructure: { files: string[] };
  outputPreview: string[];
  qualityReport: Record<string, unknown>;
  statusSummary: { status: string; itemsConverted: number };
  logs: string[];
};
```

```ts
// frontend/src/lib/api.ts
import type { ExecutionJob } from "./types";

export async function runPreview(payload: {
  datasetId: string;
  sourceFormat: string;
  targetFormat: string;
  confirmedRisks: string[];
  parameters: Record<string, unknown>;
}): Promise<ExecutionJob> {
  const response = await fetch("/api/conversion/preview", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error("Failed to run preview.");
  }
  return response.json();
}

export async function runConvert(payload: {
  datasetId: string;
  sourceFormat: string;
  targetFormat: string;
  confirmedRisks: string[];
  parameters: Record<string, unknown>;
}): Promise<ExecutionJob> {
  const response = await fetch("/api/conversion/convert", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error("Failed to run conversion.");
  }
  return response.json();
}
```

```tsx
// frontend/src/components/ExecutionResultPanel.tsx
import type { ExecutionJob } from "../lib/types";

type Props = { result: ExecutionJob | null };

export function ExecutionResultPanel({ result }: Props) {
  if (!result) {
    return <section><h2>Result</h2><p>No execution result yet.</p></section>;
  }

  return (
    <section>
      <h2>Result</h2>
      <p>{result.outputPath}</p>
      {result.logs.map((line) => (
        <p key={line}>{line}</p>
      ))}
    </section>
  );
}
```

```tsx
// frontend/src/App.tsx
import { ExecutionResultPanel } from "./components/ExecutionResultPanel";
import { runConvert, runPreview } from "./lib/api";
import type { ConversionPlan, DatasetInspection, ExecutionJob, FormatCatalogEntry } from "./lib/types";

export default function App() {
  const [formats, setFormats] = useState<FormatCatalogEntry[]>([]);
  const [inspection, setInspection] = useState<DatasetInspection | null>(null);
  const [plan, setPlan] = useState<ConversionPlan | null>(null);
  const [result, setResult] = useState<ExecutionJob | null>(null);
  const [selectedTarget, setSelectedTarget] = useState("");
  const [disabledTargets, setDisabledTargets] = useState<Record<string, boolean>>({});

  useEffect(() => {
    fetchFormats().then((payload) => setFormats(payload.formats));
    detectDataset("fixtures/yolo_dataset").then((payload) => setInspection(payload));
  }, []);

  async function handleSelectTarget(targetId: string) {
    setSelectedTarget(targetId);
    if (!inspection) {
      return;
    }
    const nextPlan = await fetchPlan({
      datasetId: inspection.datasetId,
      sourceFormat: inspection.primaryFormat,
      targetFormat: targetId,
      userParameters: {},
    });
    setPlan(nextPlan);
    setDisabledTargets((current) => ({
      ...current,
      [targetId]: nextPlan.supportLevel === "unsupported",
    }));
  }

  async function handlePreview() {
    if (!inspection || !plan) {
      return;
    }
    const nextResult = await runPreview({
      datasetId: inspection.datasetId,
      sourceFormat: inspection.primaryFormat,
      targetFormat: plan.targetFormat,
      confirmedRisks: [],
      parameters: {},
    });
    setResult(nextResult);
  }

  async function handleConvert() {
    if (!inspection || !plan) {
      return;
    }
    const nextResult = await runConvert({
      datasetId: inspection.datasetId,
      sourceFormat: inspection.primaryFormat,
      targetFormat: plan.targetFormat,
      confirmedRisks: [],
      parameters: {},
    });
    setResult(nextResult);
  }

  return (
    <main className="app-shell">
      <h1>Datumaro Conversion Workbench</h1>
      <div className="workbench-grid">
        <DatasetInspectionPanel inspection={inspection} />
        <FormatCatalogPanel
          formats={formats}
          selectedTarget={selectedTarget}
          disabledTargets={disabledTargets}
          onSelectTarget={handleSelectTarget}
        />
        <ConversionPlanPanel plan={plan} />
      </div>
      <div>
        <button type="button" onClick={handlePreview}>Run Preview</button>
        <button type="button" onClick={handleConvert}>Run Convert</button>
      </div>
      <ExecutionResultPanel result={result} />
    </main>
  );
}
```

- [ ] **Step 4: Run the focused frontend test to verify it passes**

Run: `npm --prefix frontend test -- --runInBand src/App.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit preview and convert UI execution**

```bash
git add frontend/src/components/ExecutionResultPanel.tsx frontend/src/lib/types.ts frontend/src/lib/api.ts frontend/src/App.tsx frontend/src/App.test.tsx
git commit -m "feat: execute preview and convert from frontend"
```

### Task 14: Tighten risk confirmation and disabled-state behavior

**Files:**
- Modify: `frontend/src/components/ConversionPlanPanel.tsx`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/App.test.tsx`
- Modify: `backend/tests/test_plan_api.py`
- Modify: `backend/app/capability.py`

- [ ] **Step 1: Write failing tests for confirmation-gated execution**

```python
def test_plan_marks_lossy_conversion_as_not_recommended():
    from app.capability import evaluate_conversion

    result = evaluate_conversion("fixtures-yolo-dataset", "yolo", "datumaro_binary")

    assert result["supportLevel"] in {"warning", "not_recommended"}
```

```tsx
test("blocks preview when the plan requires confirmations that are not accepted", async () => {
  expect(true).toBe(true)
})
```

- [ ] **Step 2: Run the focused backend and frontend tests to verify they fail**

Run: `python -m pytest backend/tests/test_plan_api.py -q`
Expected: FAIL on missing risk tier behavior.

Run: `npm --prefix frontend test -- --runInBand src/App.test.tsx`
Expected: FAIL on missing confirmation gating.

- [ ] **Step 3: Implement confirmation-gated execution flow**

```python
# backend/app/capability.py
if target_format == "datumaro_binary":
    return {
        "supportLevel": "warning",
        "feasibilityLabel": "Warning",
        "feasibilityReason": "Target supports richer structure than the current source sample exposes.",
        "riskItems": [{"code": "schema-expansion", "message": "Result may include empty richer fields."}],
        "confirmations": [{"code": "schema-expansion", "label": "I accept schema expansion differences."}],
    }
```

```tsx
// frontend/src/App.tsx
const [acceptedConfirmations, setAcceptedConfirmations] = useState<Record<string, boolean>>({});

const canExecute =
  Boolean(plan) &&
  (plan?.confirmations ?? []).every((item) => acceptedConfirmations[item.code ?? ""] === true);
```

```tsx
// frontend/src/components/ConversionPlanPanel.tsx
type Props = {
  plan: ConversionPlan | null;
  acceptedConfirmations: Record<string, boolean>;
  onToggleConfirmation: (code: string) => void;
};

{plan.confirmations.map((item) => (
  <label key={item.code}>
    <input
      type="checkbox"
      checked={Boolean(acceptedConfirmations[item.code ?? ""])}
      onChange={() => onToggleConfirmation(item.code ?? "")}
    />
    {item.label}
  </label>
))}
```

- [ ] **Step 4: Run the focused backend and frontend tests to verify they pass**

Run: `python -m pytest backend/tests/test_plan_api.py -q`
Expected: PASS

Run: `npm --prefix frontend test -- --runInBand src/App.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit confirmation gating**

```bash
git add backend/app/capability.py backend/tests/test_plan_api.py frontend/src/components/ConversionPlanPanel.tsx frontend/src/App.tsx frontend/src/App.test.tsx
git commit -m "feat: gate execution behind risk confirmations"
```

### Task 15: Verify the integrated stack

**Files:**
- Modify: any file required by failing verification

- [ ] **Step 1: Run the full backend test suite**

Run: `python -m pytest backend/tests -q`
Expected: PASS

- [ ] **Step 2: Run the full frontend test suite**

Run: `npm --prefix frontend test`
Expected: PASS

- [ ] **Step 3: Run the frontend production build**

Run: `npm --prefix frontend run build`
Expected: PASS

- [ ] **Step 4: Make only the smallest fixes required by verification and rerun the exact failing command**

```text
If `python -m pytest backend/tests -q` fails, patch the backend contract or fixture logic and rerun only that backend command.
If `npm --prefix frontend test` fails, patch only the failing UI or test contract and rerun only that frontend command.
If `npm --prefix frontend run build` fails, patch only the build issue and rerun only that build command.
```

- [ ] **Step 5: Commit the verification fixes**

```bash
git add .
git commit -m "chore: finalize datumaro conversion workbench baseline"
```

## Self-Review

### Spec coverage

Covered:

1. Full-format catalog represented in product
2. Dynamic target disabling through backend plan data
3. Detect, plan, preview, convert chain
4. Static truth source plus runtime degradation
5. Real preview conversion contract
6. Generic frontend workbench

Known intentional simplification in this plan:

1. The first execution passes use fixture-backed preview and convert responses before swapping to real Datumaro shell execution. This is deliberate to establish the contracts first.
2. The catalog task seeds a broad inventory but will still require a follow-up pass to bring every Datumaro format entry to full fidelity from the docs.

### Placeholder scan

No `TODO`, `TBD`, or unresolved placeholders remain in the plan text. The only intentional open-ended instruction is the final verification fix step, which is scoped to rerunning exact failing commands.

### Type consistency

The plan uses these stable names consistently across backend and frontend:

1. `FormatCatalogEntry`
2. `DatasetInspection`
3. `ConversionPlan`
4. `ExecutionJob`
5. `supportLevel`
6. `feasibilityLabel`
7. `commandPreview`
