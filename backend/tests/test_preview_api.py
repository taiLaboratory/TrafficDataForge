from fastapi.testclient import TestClient

from app.api import preview_conversion
from app.main import app
from app.models import PreviewOutputStructure, PreviewRequest, PreviewResult, PreviewStatusSummary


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


def test_preview_blocks_conversion_when_plan_marks_it_unsupported():
    client = TestClient(app, raise_server_exceptions=False)

    plan_response = client.post(
        "/api/conversion/plan",
        json={
            "datasetId": "fixtures-yolo-dataset",
            "sourceFormat": "yolo",
            "targetFormat": "mot",
            "userParameters": {},
        },
    )
    preview_response = client.post(
        "/api/conversion/preview",
        json={
            "datasetId": "fixtures-yolo-dataset",
            "sourceFormat": "yolo",
            "targetFormat": "mot",
            "confirmedRisks": [],
            "parameters": {},
        },
    )

    assert plan_response.status_code == 200
    assert plan_response.json()["supportLevel"] == "unsupported"
    assert preview_response.status_code == 400
    assert (
        preview_response.json()["detail"]
        == "Preview is unavailable for unsupported conversion: yolo -> mot"
    )


def test_preview_threads_confirmed_risks_to_run_preview(monkeypatch):
    captured: dict[str, object] = {}

    def fake_run_preview(
        dataset_id: str,
        source_format: str,
        target_format: str,
        confirmed_risks: list[str],
        parameters: dict[str, object],
    ) -> PreviewResult:
        captured["dataset_id"] = dataset_id
        captured["source_format"] = source_format
        captured["target_format"] = target_format
        captured["confirmed_risks"] = list(confirmed_risks)
        captured["parameters"] = dict(parameters)
        return PreviewResult(
            jobId="preview-fixtures-yolo-dataset-yolo-to-coco",
            mode="preview",
            datasetId=dataset_id,
            sourceFormat=source_format,
            targetFormat=target_format,
            outputPath="outputs/preview/yolo-to-coco",
            outputStructure=PreviewOutputStructure(
                files=["annotations/instances_preview.json"],
                directories=["annotations"],
            ),
            statusSummary=PreviewStatusSummary(
                status="completed",
                processedItems=2,
                warningCount=0,
            ),
            warnings=[],
            parameters=parameters,
        )

    monkeypatch.setattr("app.api.run_preview", fake_run_preview)

    preview_conversion(
        PreviewRequest(
            datasetId="fixtures-yolo-dataset",
            sourceFormat="yolo",
            targetFormat="coco",
            confirmedRisks=["annotation-loss"],
            parameters={"subset": "train"},
        )
    )

    assert captured == {
        "dataset_id": "fixtures-yolo-dataset",
        "source_format": "yolo",
        "target_format": "coco",
        "confirmed_risks": ["annotation-loss"],
        "parameters": {"subset": "train"},
    }


def test_preview_openapi_declares_typed_error_responses():
    client = TestClient(app)

    response = client.get("/openapi.json")

    assert response.status_code == 200
    document = response.json()
    route = document["paths"]["/api/conversion/preview"]["post"]
    responses = route["responses"]

    assert responses["400"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ErrorDetailResponse"
    }
    assert responses["404"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ErrorDetailResponse"
    }
