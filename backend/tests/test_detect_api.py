from fastapi.testclient import TestClient

from app import api
from app.inspectors import inspect_dataset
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


def test_detect_returns_500_for_unexpected_value_error(monkeypatch):
    client = TestClient(app, raise_server_exceptions=False)

    def fake_inspect_dataset(dataset_path: str):
        raise ValueError(f"bad dataset: {dataset_path}")

    monkeypatch.setattr(api, "inspect_dataset", fake_inspect_dataset)

    response = client.post(
        "/api/conversion/detect",
        json={"datasetPath": "fixtures/yolo_dataset"},
    )

    assert response.status_code == 500


def test_detect_returns_404_for_unsupported_fixture_path():
    client = TestClient(app)

    response = client.post(
        "/api/conversion/detect",
        json={"datasetPath": "fixtures/unknown_dataset"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Unsupported dataset fixture: fixtures/unknown_dataset"


def test_detect_openapi_declares_typed_404_error_response():
    client = TestClient(app)

    response = client.get("/openapi.json")

    assert response.status_code == 200
    document = response.json()
    route = document["paths"]["/api/conversion/detect"]["post"]
    responses = route["responses"]

    assert "404" in responses
    assert responses["404"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ErrorDetailResponse"
    }


def test_inspect_dataset_returns_fresh_copy_per_call():
    first = inspect_dataset("fixtures/yolo_dataset")
    first.mediaSummary.mediaTypes.append("video")
    first.annotationSummary.annotationTypes.append("mask")
    first.structureSummary["splits"].append("val")
    first.sampleFiles.append("images/train/sample_003.jpg")
    first.detectedFormatCandidates[0].reasons.append("mutated")
    first.warnings.append("warning")

    second = inspect_dataset("fixtures/yolo_dataset")

    assert second.mediaSummary.mediaTypes == ["image"]
    assert second.annotationSummary.annotationTypes == ["bbox"]
    assert second.structureSummary["splits"] == ["train"]
    assert second.sampleFiles == [
        "images/train/sample_001.jpg",
        "images/train/sample_002.jpg",
        "labels/train/sample_001.txt",
    ]
    assert second.detectedFormatCandidates[0].reasons == [
        "Found YOLO-style label text files paired with image assets.",
        "Detected a dataset config file and images/labels directory layout.",
    ]
    assert second.warnings == []
