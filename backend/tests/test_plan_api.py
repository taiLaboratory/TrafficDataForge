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


def test_plan_rejects_runtime_unsupported_registered_source(monkeypatch):
    import app.capability as capability
    from app.models import IngestionDatasetRecord

    dataset = IngestionDatasetRecord(
        id="ds_real",
        name="real",
        sourceType="local",
        sourcePath="C:/datasets/real",
        storedPath="C:/datasets/real",
        detectedFormat="YOLO",
        status="识别成功",
        imageCount=3,
        annotationCount=2,
        categoryCount=1,
        sampleFiles=[],
        directoryTree=[],
        createdAt="2026-05-11T00:00:00+00:00",
        updatedAt="2026-05-11T00:00:00+00:00",
    )
    monkeypatch.setattr(capability, "get_dataset", lambda dataset_id: dataset)
    monkeypatch.setattr(
        capability,
        "get_datumaro_runtime_formats",
        lambda: {"input": {"coco"}, "output": {"coco"}, "all": {"coco"}},
    )

    client = TestClient(app)
    response = client.post(
        "/api/conversion/plan",
        json={
            "datasetId": "ds_real",
            "sourceFormat": "yolo",
            "targetFormat": "coco",
            "userParameters": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["supportLevel"] == "unsupported"
    assert "not support input format" in payload["feasibilityReason"]



def test_plan_rejects_csv_manifest_registered_dataset(monkeypatch):
    import app.capability as capability
    from app.models import IngestionDatasetRecord

    dataset = IngestionDatasetRecord(
        id="ds_dataeval",
        name="dataEval 示例交通数据集",
        sourceType="local",
        sourcePath="/datasets/sample_traffic_dataset",
        storedPath="/datasets/sample_traffic_dataset",
        detectedFormat="CSV Manifest",
        status="识别成功",
        imageCount=0,
        annotationCount=1,
        categoryCount=0,
        sampleFiles=["events.csv", "manifest.json"],
        directoryTree=["events.csv", "manifest.json"],
        createdAt="2026-05-11T00:00:00+00:00",
        updatedAt="2026-05-11T00:00:00+00:00",
    )
    monkeypatch.setattr(capability, "get_dataset", lambda dataset_id: dataset)

    client = TestClient(app)
    response = client.post(
        "/api/conversion/plan",
        json={
            "datasetId": "ds_dataeval",
            "sourceFormat": "csv_manifest",
            "targetFormat": "coco",
            "userParameters": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["supportLevel"] == "unsupported"
    assert "结构化表格" in payload["feasibilityReason"]


def test_plan_returns_404_for_unknown_dataset_id():
    client = TestClient(app, raise_server_exceptions=False)

    response = client.post(
        "/api/conversion/plan",
        json={
            "datasetId": "missing-dataset",
            "sourceFormat": "yolo",
            "targetFormat": "coco",
            "userParameters": {},
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Unsupported dataset fixture id: missing-dataset"


def test_plan_returns_400_for_unknown_target_format():
    client = TestClient(app, raise_server_exceptions=False)

    response = client.post(
        "/api/conversion/plan",
        json={
            "datasetId": "fixtures-yolo-dataset",
            "sourceFormat": "yolo",
            "targetFormat": "unknown_target",
            "userParameters": {},
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported target format: unknown_target"


def test_plan_supports_registered_dataset(monkeypatch):
    import app.capability as capability
    from app.models import IngestionDatasetRecord

    dataset = IngestionDatasetRecord(
        id="ds_real",
        name="real",
        sourceType="local",
        sourcePath="C:/datasets/real",
        storedPath="C:/datasets/real",
        detectedFormat="YOLO",
        status="识别成功",
        imageCount=3,
        annotationCount=2,
        categoryCount=1,
        sampleFiles=[],
        directoryTree=[],
        createdAt="2026-05-11T00:00:00+00:00",
        updatedAt="2026-05-11T00:00:00+00:00",
    )
    monkeypatch.setattr(capability, "get_dataset", lambda dataset_id: dataset)

    client = TestClient(app)
    response = client.post(
        "/api/conversion/plan",
        json={
            "datasetId": "ds_real",
            "sourceFormat": "yolo",
            "targetFormat": "coco",
            "userParameters": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["supportLevel"] == "supported"
    assert payload["riskItems"]
    assert payload["confirmations"]


def test_plan_normalizes_detected_yolo_ultralytics_display_name(monkeypatch):
    import app.capability as capability
    from app.models import IngestionDatasetRecord

    dataset = IngestionDatasetRecord(
        id="ds_yolo_ultralytics",
        name="coco_tt.zip",
        sourceType="upload",
        sourcePath="C:/datasets/coco_tt.zip",
        storedPath="C:/datasets/coco_tt",
        detectedFormat="YOLO (Ultralytics)",
        status="识别成功",
        imageCount=2,
        annotationCount=2,
        categoryCount=1,
        sampleFiles=["archive/images/a.jpg", "archive/labels/a.txt"],
        directoryTree=["coco_tt.zip", "archive/images/a.jpg", "archive/labels/a.txt"],
        createdAt="2026-05-11T00:00:00+00:00",
        updatedAt="2026-05-11T00:00:00+00:00",
    )
    monkeypatch.setattr(capability, "get_dataset", lambda dataset_id: dataset)

    client = TestClient(app)
    response = client.post(
        "/api/conversion/plan",
        json={
            "datasetId": "ds_yolo_ultralytics",
            "sourceFormat": "YOLO (Ultralytics)",
            "targetFormat": "coco",
            "userParameters": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["supportLevel"] == "supported"
    assert payload["confirmations"]


def test_plan_warns_when_bbox_dataset_targets_segmentation_format(monkeypatch):
    import app.capability as capability
    from app.models import IngestionDatasetRecord

    dataset = IngestionDatasetRecord(
        id="ds_bbox",
        name="bbox-only",
        sourceType="local",
        sourcePath="C:/datasets/bbox",
        storedPath="C:/datasets/bbox",
        detectedFormat="YOLO",
        status="识别成功",
        imageCount=3,
        annotationCount=2,
        categoryCount=1,
        sampleFiles=[],
        directoryTree=[],
        createdAt="2026-05-11T00:00:00+00:00",
        updatedAt="2026-05-11T00:00:00+00:00",
    )
    monkeypatch.setattr(capability, "get_dataset", lambda dataset_id: dataset)

    client = TestClient(app)
    response = client.post(
        "/api/conversion/plan",
        json={
            "datasetId": "ds_bbox",
            "sourceFormat": "yolo",
            "targetFormat": "cityscapes",
            "userParameters": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    risks = {item["code"]: item for item in payload["riskItems"]}
    assert payload["supportLevel"] == "not_recommended"
    assert "bbox-to-mask-missing" in risks
    assert risks["bbox-to-mask-missing"]["severity"] == "not_recommended"
    assert risks["bbox-to-mask-missing"]["requiresConfirmation"] is True
    assert "Cityscapes exporter only serializes mask annotations" in risks["bbox-to-mask-missing"]["evidence"]
    assert any(item["code"] == "bbox-to-mask-missing" for item in payload["confirmations"])


def test_plan_warns_when_rich_annotations_target_yolo_ultralytics(monkeypatch):
    import app.capability as capability
    from app.models import IngestionDatasetRecord

    dataset = IngestionDatasetRecord(
        id="ds_rich_to_ultralytics",
        name="rich",
        sourceType="local",
        sourcePath="C:/datasets/rich",
        storedPath="C:/datasets/rich",
        detectedFormat="COCO",
        status="识别成功",
        imageCount=3,
        annotationCount=2,
        categoryCount=1,
        sampleFiles=["annotations/keypoints.json"],
        directoryTree=["annotations/masks/a.png", "annotations/polygon.json", "annotations/keypoints.json"],
        createdAt="2026-05-11T00:00:00+00:00",
        updatedAt="2026-05-11T00:00:00+00:00",
    )
    monkeypatch.setattr(capability, "get_dataset", lambda dataset_id: dataset)

    client = TestClient(app)
    response = client.post(
        "/api/conversion/plan",
        json={
            "datasetId": "ds_rich_to_ultralytics",
            "sourceFormat": "coco",
            "targetFormat": "yolo_ultralytics",
            "userParameters": {},
        },
    )

    assert response.status_code == 200
    risks = {item["code"]: item for item in response.json()["riskItems"]}
    assert "non-bbox-dropped-for-yolo_ultralytics" in risks
    assert "YOLO exporter iterates item annotations" in risks["non-bbox-dropped-for-yolo_ultralytics"]["evidence"]



def test_plan_registered_bbox_dataset_to_mot_is_confirmable_tracking_risk(monkeypatch):
    import app.capability as capability
    from app.models import IngestionDatasetRecord

    dataset = IngestionDatasetRecord(
        id="ds_mot",
        name="bbox-to-mot",
        sourceType="local",
        sourcePath="C:/datasets/mot",
        storedPath="C:/datasets/mot",
        detectedFormat="YOLO",
        status="识别成功",
        imageCount=3,
        annotationCount=2,
        categoryCount=1,
        sampleFiles=[],
        directoryTree=[],
        createdAt="2026-05-11T00:00:00+00:00",
        updatedAt="2026-05-11T00:00:00+00:00",
    )
    monkeypatch.setattr(capability, "get_dataset", lambda dataset_id: dataset)

    client = TestClient(app)
    response = client.post(
        "/api/conversion/plan",
        json={
            "datasetId": "ds_mot",
            "sourceFormat": "yolo",
            "targetFormat": "mot",
            "userParameters": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    risks = {item["code"]: item for item in payload["riskItems"]}
    assert payload["supportLevel"] == "not_recommended"
    assert "tracking-id-missing" in risks
    assert risks["tracking-id-missing"]["requiresConfirmation"] is True
    assert any(item["code"] == "tracking-id-missing" for item in payload["confirmations"])

def test_plan_risk_item_schema_includes_datumaro_evidence_fields():
    client = TestClient(app)

    response = client.get("/openapi.json")

    assert response.status_code == 200
    risk_item = response.json()["components"]["schemas"]["RiskItem"]["properties"]
    assert {"code", "message", "title", "severity", "source", "evidence", "requiresConfirmation"}.issubset(risk_item)


def test_plan_openapi_uses_typed_submodels_for_plan_lists():
    client = TestClient(app)

    response = client.get("/openapi.json")

    assert response.status_code == 200
    document = response.json()
    route = document["paths"]["/api/conversion/plan"]["post"]
    responses = route["responses"]
    conversion_plan = document["components"]["schemas"]["ConversionPlan"]
    properties = conversion_plan["properties"]

    assert "400" in responses
    assert "404" in responses
    assert responses["400"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ErrorDetailResponse"
    }
    assert responses["404"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ErrorDetailResponse"
    }
    assert properties["statusBadges"]["items"] == {"$ref": "#/components/schemas/StatusBadge"}
    assert properties["riskItems"]["items"] == {"$ref": "#/components/schemas/RiskItem"}
    assert properties["confirmations"]["items"] == {"$ref": "#/components/schemas/Confirmation"}
    assert properties["bestPractices"]["items"] == {"$ref": "#/components/schemas/BestPractice"}
