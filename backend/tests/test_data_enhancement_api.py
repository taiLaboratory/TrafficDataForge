import base64

from fastapi.testclient import TestClient

from app.main import app


def test_enhancement_demo_assets_are_available():
    client = TestClient(app)

    response = client.get("/api/enhancement/demo-assets")

    assert response.status_code == 200
    payload = response.json()
    assert payload["pedestrianInput"]["url"].startswith("/api/enhancement/files/")
    assert payload["pedestrianResult"]["url"].startswith("/api/enhancement/files/")
    assert payload["viewInput"]["url"].startswith("/api/enhancement/files/")
    assert payload["viewResult"]["url"].startswith("/api/enhancement/files/")


def test_default_pedestrian_examples_include_tracked_images():
    client = TestClient(app)

    response = client.get("/api/enhancement/pedestrian/examples")

    assert response.status_code == 200
    examples = response.json()["examples"]
    assert len(examples) == 6
    assert examples[0]["label"] == "示例 1"
    assert examples[0]["input"]["url"].startswith("/api/enhancement/files/")
    assert examples[0]["result"]["url"].startswith("/api/enhancement/files/")
    assert examples[0]["x"] == 0.581
    assert examples[0]["y"] == 0.728

    file_response = client.get(examples[0]["input"]["url"])
    assert file_response.status_code == 200
    assert file_response.headers["content-type"].startswith("image/")


def test_default_view_examples_include_tracked_images():
    client = TestClient(app)

    response = client.get("/api/enhancement/view-synthesis/examples")

    assert response.status_code == 200
    examples = response.json()["examples"]
    assert len(examples) == 7
    assert examples[0]["label"] == "示例 1"
    assert examples[0]["input"]["url"].startswith("/api/enhancement/files/")
    assert examples[0]["result"]["url"].startswith("/api/enhancement/files/")

    file_response = client.get(examples[0]["result"]["url"])
    assert file_response.status_code == 200
    assert file_response.headers["content-type"].startswith("image/")


def test_pedestrian_demo_generation_returns_result_image():
    client = TestClient(app)

    response = client.post(
        "/api/enhancement/pedestrian/generate",
        json={"mode": "coordinate", "x": 0.5, "y": 0.5},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["input"]["url"].startswith("/api/enhancement/files/")
    assert payload["result"]["url"].startswith("/api/enhancement/files/")
    assert payload["outputDir"]


def test_view_synthesis_demo_generation_counts_prompts():
    client = TestClient(app)

    response = client.post(
        "/api/enhancement/view-synthesis/generate",
        json={
            "batchMode": False,
            "prompts": [
                {"prompt": "<sks> front view eye-level shot medium shot", "azimuth": "0"}
            ],
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["promptCount"] == 1
    assert payload["result"]["url"].startswith("/api/enhancement/files/")


def test_pedestrian_examples_preserve_clicked_coordinates(tmp_path, monkeypatch):
    from app import data_enhancement_api

    monkeypatch.setattr(data_enhancement_api, "EXAMPLES_FILE", tmp_path / "pedestrian_examples.json")
    client = TestClient(app)

    response = client.put(
        "/api/enhancement/pedestrian/examples",
        json={
            "examples": [
                {"id": "ped-example-1", "label": "示例 1", "input": None, "result": None, "x": 0.688, "y": 0.85}
            ]
        },
    )

    assert response.status_code == 200
    payload = client.get("/api/enhancement/pedestrian/examples").json()
    assert payload["examples"][0]["x"] == 0.688
    assert payload["examples"][0]["y"] == 0.85


def test_pedestrian_generation_calls_service_with_scaled_coordinates(tmp_path, monkeypatch):
    from app import data_enhancement_api

    source = tmp_path / "input.jpg"
    source.write_bytes(b"source-image")
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"result": base64.b64encode(b"result-image").decode("utf-8")}

    def fake_post(url, json, timeout):
        captured["url"] = url
        captured["json"] = json
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(data_enhancement_api, "_resolve_workspace_path", lambda value: source)
    monkeypatch.setattr(data_enhancement_api, "PEDESTRIAN_SERVICE_BASE_URL", "http://example.test")
    monkeypatch.setattr(data_enhancement_api.httpx, "post", fake_post)
    client = TestClient(app)

    response = client.post(
        "/api/enhancement/pedestrian/generate",
        json={"mode": "coordinate", "x": 0.283, "y": 0.849, "inputPath": str(source)},
    )

    assert response.status_code == 200
    assert captured["url"] == "http://example.test/predict"
    assert captured["json"]["pos"] == [283, 849]
    assert captured["json"]["image_base64"] == base64.b64encode(b"source-image").decode("utf-8")
    assert captured["timeout"] == data_enhancement_api.PEDESTRIAN_SERVICE_TIMEOUT_SECONDS
    assert response.json()["result"]["url"].startswith("/api/enhancement/files/")


def test_pedestrian_generation_without_config_uses_demo_result(tmp_path, monkeypatch):
    from app import data_enhancement_api

    source = tmp_path / "input.jpg"
    source.write_bytes(b"source-image")

    def fail_post(*args, **kwargs):
        raise AssertionError("external pedestrian service should not be called without config")

    monkeypatch.setattr(data_enhancement_api, "_resolve_workspace_path", lambda value: source)
    monkeypatch.setattr(data_enhancement_api, "PEDESTRIAN_SERVICE_BASE_URL", "")
    monkeypatch.setattr(data_enhancement_api.httpx, "post", fail_post)
    client = TestClient(app)

    response = client.post(
        "/api/enhancement/pedestrian/generate",
        json={"mode": "coordinate", "x": 0.5, "y": 0.6, "inputPath": str(source)},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert "PEDESTRIAN_SERVICE_BASE_URL" in payload["message"]
    assert payload["result"]["url"].startswith("/api/enhancement/files/")
