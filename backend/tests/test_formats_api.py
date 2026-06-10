from fastapi.testclient import TestClient

from app import api
from app.catalog import make_entry
from app.main import app


def test_health_route_returns_ok():
    client = TestClient(app)

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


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

    coco_entry = next(item for item in payload["formats"] if item["id"] == "coco")
    assert set(coco_entry) == {
        "id",
        "label",
        "group",
        "datumaroImportName",
        "datumaroExportName",
        "supportsImport",
        "supportsExport",
        "mediaTypes",
        "annotationTypes",
        "taskFamilies",
        "previewStrategy",
        "parameterSchema",
        "runtimeRequirements",
    }
    assert coco_entry["label"] == "COCO"
    assert coco_entry["datumaroImportName"] == "coco"
    assert coco_entry["datumaroExportName"] == "coco"
    assert coco_entry["supportsImport"] is True
    assert coco_entry["supportsExport"] is True
    assert coco_entry["mediaTypes"] == ["image"]
    assert coco_entry["annotationTypes"] == [
        "bbox",
        "polygon",
        "mask",
        "keypoints",
        "caption",
    ]


def test_formats_endpoint_openapi_declares_response_model():
    client = TestClient(app)

    response = client.get("/openapi.json")

    assert response.status_code == 200
    document = response.json()
    response_schema = document["paths"]["/api/conversion/formats"]["get"]["responses"]["200"][
        "content"
    ]["application/json"]["schema"]
    assert response_schema == {"$ref": "#/components/schemas/FormatCatalogResponse"}


def test_formats_endpoint_covers_major_datumaro_families():
    client = TestClient(app)

    response = client.get("/api/conversion/formats")

    assert response.status_code == 200
    payload = response.json()
    format_ids = {item["id"] for item in payload["formats"]}

    assert len(payload["formats"]) >= 45
    assert {
        "mot",
        "mots",
        "labelme",
        "pascal_voc",
        "segment_anything",
        "cityscapes",
        "imagenet",
    }.issubset(format_ids)

    formats = {item["id"]: item for item in payload["formats"]}
    assert formats["pascal_voc"]["datumaroImportName"] == "voc"
    assert formats["pascal_voc"]["datumaroExportName"] == "voc"
    assert formats["labelme"]["datumaroImportName"] == "label_me"
    assert formats["labelme"]["datumaroExportName"] == "label_me"


def test_formats_endpoint_preserves_nullable_import_name(monkeypatch):
    client = TestClient(app)

    def fake_catalog():
        return [
            make_entry(
                id="export_only_format",
                label="Export Only Format",
                group="Test",
                media_types=["image"],
                annotation_types=["bbox"],
                task_families=["detection"],
                datumaro_import_name=None,
                datumaro_export_name="export_only_format",
                supports_import=False,
                supports_export=True,
            )
        ]

    monkeypatch.setattr(api, "get_format_catalog", fake_catalog)

    response = client.get("/api/conversion/formats")

    assert response.status_code == 200
    entry = response.json()["formats"][0]
    assert entry["id"] == "export_only_format"
    assert entry["supportsImport"] is False
    assert entry["datumaroImportName"] is None
    assert entry["datumaroExportName"] == "export_only_format"


def test_formats_endpoint_preserves_nullable_export_name(monkeypatch):
    client = TestClient(app)

    def fake_catalog():
        return [
            make_entry(
                id="import_only_format",
                label="Import Only Format",
                group="Test",
                media_types=["image"],
                annotation_types=["bbox"],
                task_families=["detection"],
                datumaro_import_name="import_only_format",
                datumaro_export_name=None,
                supports_import=True,
                supports_export=False,
            )
        ]

    monkeypatch.setattr(api, "get_format_catalog", fake_catalog)

    response = client.get("/api/conversion/formats")

    assert response.status_code == 200
    entry = response.json()["formats"][0]
    assert entry["id"] == "import_only_format"
    assert entry["supportsExport"] is False
    assert entry["datumaroImportName"] == "import_only_format"
    assert entry["datumaroExportName"] is None


def test_formats_endpoint_reflects_datumaro_runtime_capabilities(monkeypatch):
    client = TestClient(app)

    monkeypatch.setattr(
        api,
        "get_datumaro_runtime_formats",
        lambda: {"input": {"coco"}, "output": {"yolo"}, "all": {"coco", "yolo"}},
    )

    response = client.get("/api/conversion/formats")

    assert response.status_code == 200
    formats = {item["id"]: item for item in response.json()["formats"]}
    assert formats["coco"]["supportsImport"] is True
    assert formats["coco"]["supportsExport"] is False
    assert formats["yolo"]["supportsImport"] is False
    assert formats["yolo"]["supportsExport"] is True
