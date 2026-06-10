import json

from fastapi.testclient import TestClient

from app.main import app
from app.models import IngestionDatasetRecord


client = TestClient(app)


def make_dataset(tmp_path):
    dataset_dir = tmp_path / "dataset"
    (dataset_dir / "images").mkdir(parents=True)
    (dataset_dir / "ann").mkdir()
    (dataset_dir / "images" / "a.jpg").write_bytes(b"fake")
    (dataset_dir / "ann" / "a.json").write_text(
        json.dumps({"image_path": "images/a.jpg", "objects": [{"label": "car", "bbox": [1, 2, 11, 22]}]}),
        encoding="utf-8",
    )
    return IngestionDatasetRecord(
        id="ds_custom",
        name="custom",
        sourceType="local",
        sourcePath=str(dataset_dir),
        storedPath=str(dataset_dir),
        detectedFormat="custom",
        status="识别成功",
        imageCount=1,
        annotationCount=1,
        categoryCount=1,
        sampleFiles=["ann/a.json"],
        directoryTree=["images/a.jpg", "ann/a.json"],
        createdAt="2026-05-12T00:00:00+00:00",
        updatedAt="2026-05-12T00:00:00+00:00",
    )


def create_task(monkeypatch, tmp_path):
    import app.custom_convert_api as api
    import app.custom_convert_store as store

    dataset = make_dataset(tmp_path)
    monkeypatch.setattr(api, "get_dataset", lambda dataset_id: dataset)
    monkeypatch.setattr(store, "get_custom_convert_root", lambda: tmp_path / "custom_convert")
    response = client.post(
        "/api/custom-convert/tasks",
        json={
            "dataset_id": "ds_custom",
            "user_requirement": "convert custom json to Datumaro Format",
        },
    )
    assert response.status_code == 200
    return response.json()["task_id"], dataset


def test_custom_task_create_and_parse_sample(tmp_path, monkeypatch):
    task_id, _ = create_task(monkeypatch, tmp_path)

    response = client.post(f"/api/custom-convert/tasks/{task_id}/parse-sample")

    assert response.status_code == 200
    summary = response.json()["sample_summary"]
    assert "ann/a.json" in summary["annotation_files"]
    assert "images/a.jpg" in summary["image_files"]
    assert "ann/a.json" in summary["sample_annotation"]


def test_deepseek_config_can_be_saved_and_masked(tmp_path, monkeypatch):
    import app.custom_convert_store as store

    monkeypatch.setattr(store, "get_custom_convert_root", lambda: tmp_path / "custom_convert")
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_BASE_URL", raising=False)
    monkeypatch.delenv("DEEPSEEK_MODEL", raising=False)

    response = client.put(
        "/api/custom-convert/deepseek-config",
        json={"api_key": "sk-1234567890", "base_url": "https://api.deepseek.com", "model": "deepseek-v4-flash"},
    )
    fetched = client.get("/api/custom-convert/deepseek-config")

    assert response.status_code == 200
    assert fetched.json()["configured"] is True
    assert fetched.json()["source"] == "local"
    assert fetched.json()["api_key_masked"] == "sk-1...7890"


def test_deepseek_client_reads_local_config(tmp_path, monkeypatch):
    import app.custom_convert_store as store
    from app.custom_llm_client import DeepSeekClient

    monkeypatch.setattr(store, "get_custom_convert_root", lambda: tmp_path / "custom_convert")
    store.write_deepseek_config({"api_key": "sk-local", "base_url": "https://api.deepseek.com", "model": "deepseek-v4-flash"})
    client = DeepSeekClient()

    assert client.api_key == "sk-local"


def test_deepseek_test_endpoint_uses_client(monkeypatch, tmp_path):
    import app.custom_convert_api as api
    import app.custom_convert_store as store

    monkeypatch.setattr(store, "get_custom_convert_root", lambda: tmp_path / "custom_convert")

    class FakeClient:
        def test_connection(self):
            return {"ok": True, "reply": "pong", "model": "x", "base_url": "y"}

    monkeypatch.setattr(api, "DeepSeekClient", lambda: FakeClient())

    response = client.post("/api/custom-convert/deepseek-config/test")

    assert response.status_code == 200
    assert response.json()["ok"] is True


def test_deepseek_config_can_be_deleted(tmp_path, monkeypatch):
    import app.custom_convert_store as store

    monkeypatch.setattr(store, "get_custom_convert_root", lambda: tmp_path / "custom_convert")
    store.write_deepseek_config({"api_key": "sk-local", "base_url": "https://api.deepseek.com", "model": "deepseek-v4-flash"})

    response = client.delete("/api/custom-convert/deepseek-config")
    fetched = client.get("/api/custom-convert/deepseek-config")

    assert response.status_code == 200
    assert response.json()["deleted"] is True
    assert fetched.json()["configured"] is False


def test_custom_task_unknown_dataset_returns_404(monkeypatch, tmp_path):
    import app.custom_convert_api as api
    import app.custom_convert_store as store

    monkeypatch.setattr(api, "get_dataset", lambda dataset_id: (_ for _ in ()).throw(KeyError(dataset_id)))
    monkeypatch.setattr(store, "get_custom_convert_root", lambda: tmp_path / "custom_convert")

    response = client.post(
        "/api/custom-convert/tasks",
        json={"dataset_id": "missing", "user_requirement": "x"},
    )

    assert response.status_code == 404


def test_custom_generate_plan_requires_deepseek_key(tmp_path, monkeypatch):
    task_id, _ = create_task(monkeypatch, tmp_path)
    client.post(f"/api/custom-convert/tasks/{task_id}/parse-sample")
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)

    response = client.post(f"/api/custom-convert/tasks/{task_id}/generate-plan")

    assert response.status_code == 503
    assert "DEEPSEEK_API_KEY" in response.json()["detail"]


def test_custom_generate_plan_forces_datumaro_without_task_type(tmp_path, monkeypatch):
    import app.custom_convert_api as api

    task_id, _ = create_task(monkeypatch, tmp_path)
    client.post(f"/api/custom-convert/tasks/{task_id}/parse-sample")
    captured = {}

    class FakeClient:
        def generate_convert_plan(self, **kwargs):
            captured.update(kwargs)
            return {"target_format": "datumaro", "output_files": ["annotations/default.json"]}

    monkeypatch.setattr(api, "DeepSeekClient", lambda: FakeClient())

    plan_response = client.post(f"/api/custom-convert/tasks/{task_id}/generate-plan")

    assert plan_response.status_code == 200
    assert captured["target_format"] == "datumaro"
    assert "task_type" not in captured
    assert plan_response.json()["convert_plan"]["target_format"] == "datumaro"


def test_custom_generate_code_with_mock_llm(tmp_path, monkeypatch):
    import app.custom_convert_api as api

    task_id, _ = create_task(monkeypatch, tmp_path)
    client.post(f"/api/custom-convert/tasks/{task_id}/parse-sample")
    class FakeClient:
        def generate_convert_plan(self, **kwargs):
            return {"target_format": "datumaro", "output_files": ["annotations/default.json"]}

        def generate_convert_code(self, sample_summary, convert_plan):
            return "def convert(input_dir: str, output_dir: str, config: dict) -> dict:\n    return {'ok': True}\n"

    monkeypatch.setattr(api, "DeepSeekClient", lambda: FakeClient())

    client.post(f"/api/custom-convert/tasks/{task_id}/generate-plan")
    code_response = client.post(f"/api/custom-convert/tasks/{task_id}/generate-code")

    assert code_response.status_code == 200
    assert "def convert" in code_response.json()["code_preview"]



def test_manual_plan_and_script_updates_are_persisted(tmp_path, monkeypatch):
    import app.custom_convert_store as store

    task_id, _ = create_task(monkeypatch, tmp_path)
    edited_plan = {
        "target_format": "datumaro",
        "output_files": ["annotations/default.json"],
        "field_mapping": {"id": "ann/*.json"},
    }
    edited_script = "def convert(input_dir: str, output_dir: str, config: dict) -> dict:\n    return {'manual': True}\n"

    plan_response = client.put(
        f"/api/custom-convert/tasks/{task_id}/convert-plan",
        json={"convert_plan": edited_plan},
    )
    script_response = client.put(
        f"/api/custom-convert/tasks/{task_id}/script",
        json={"code": edited_script},
    )

    assert plan_response.status_code == 200
    assert plan_response.json()["status"] == "plan_confirmed"
    assert plan_response.json()["convert_plan"] == edited_plan
    assert store.read_task_json(task_id, "convert_plan.json") == edited_plan
    assert script_response.status_code == 200
    assert script_response.json()["script_id"] == "convert_script"
    assert script_response.json()["code_preview"] == edited_script
    assert store.read_script(task_id) == edited_script

def test_security_check_blocks_dangerous_code(tmp_path, monkeypatch):
    import app.custom_convert_store as store

    task_id, _ = create_task(monkeypatch, tmp_path)
    store.write_script(task_id, "import subprocess\ndef convert(input_dir: str, output_dir: str, config: dict) -> dict:\n    return {}\n")

    response = client.post(f"/api/custom-convert/tasks/{task_id}/security-check")

    assert response.status_code == 200
    assert response.json()["passed"] is False
    assert any("subprocess" in item for item in response.json()["blocked_items"])


def test_local_validation_and_datumaro_output_publish_template(tmp_path, monkeypatch):
    import app.custom_convert_store as store

    task_id, _ = create_task(monkeypatch, tmp_path)
    store.write_task_json(task_id, "convert_plan.json", {"target_format": "datumaro"})
    store.write_script(
        task_id,
        """
import json
from pathlib import Path

def convert(input_dir: str, output_dir: str, config: dict) -> dict:
    out = Path(output_dir) / "annotations"
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "dm_format_version": "1.0",
        "info": {"task": "custom_conversion"},
        "categories": {"label": {"labels": [{"name": "car", "parent": "", "attributes": []}]}},
        "items": [{"id": "a", "annotations": [{"id": 0, "type": "label", "attributes": {}, "group": 0, "label_id": 0}]}],
    }
    (out / "default.json").write_text(json.dumps(payload), encoding="utf-8")
    return {"items": 1}
""",
    )
    security = client.post(f"/api/custom-convert/tasks/{task_id}/security-check")
    execution = client.post(f"/api/custom-convert/tasks/{task_id}/run-validation")
    validation = client.post(f"/api/custom-convert/tasks/{task_id}/validate-output")
    publish = client.post(
        f"/api/custom-convert/tasks/{task_id}/publish-template",
        json={"template_name": "Custom to Datumaro", "template_desc": "demo", "version": "v001"},
    )

    assert security.json()["passed"] is True
    assert execution.status_code == 200
    assert execution.json()["passed"] is True
    assert validation.json()["passed"] is True
    assert publish.status_code == 200
    assert publish.json()["status"] == "published"



def test_custom_output_file_can_be_read_from_task_output(tmp_path, monkeypatch):
    import app.custom_convert_store as store

    task_id, _ = create_task(monkeypatch, tmp_path)
    output = store.output_dir(task_id) / "annotations"
    output.mkdir(parents=True, exist_ok=True)
    (output / "default.json").write_text("{\"items\": []}", encoding="utf-8")

    response = client.get(f"/api/custom-convert/tasks/{task_id}/output-file/annotations/default.json")
    missing = client.get(f"/api/custom-convert/tasks/{task_id}/output-file/annotations/missing.json")

    assert response.status_code == 200
    assert response.text == "{\"items\": []}"
    assert missing.status_code == 404

def test_datumaro_output_validation_rejects_missing_items(tmp_path, monkeypatch):
    import app.custom_convert_store as store

    task_id, _ = create_task(monkeypatch, tmp_path)
    annotations = store.output_dir(task_id) / "annotations"
    annotations.mkdir(parents=True)
    (annotations / "default.json").write_text(
        json.dumps({"dm_format_version": "1.0", "categories": {}}),
        encoding="utf-8",
    )

    response = client.post(f"/api/custom-convert/tasks/{task_id}/validate-output")

    assert response.status_code == 200
    assert response.json()["format"] == "Datumaro Format"
    assert response.json()["passed"] is False
    assert any("items" in error for error in response.json()["errors"])


def test_list_templates_and_run_template_on_registered_dataset(tmp_path, monkeypatch):
    import app.custom_convert_api as api
    import app.custom_convert_store as store

    monkeypatch.setattr(store, "get_custom_convert_root", lambda: tmp_path / "custom_convert")
    task_id, dataset = create_task(monkeypatch, tmp_path)
    monkeypatch.setattr(api, "get_dataset", lambda dataset_id: dataset)
    store.write_task_json(task_id, "convert_plan.json", {"target_format": "datumaro"})
    store.write_task_json(task_id, "validation_report.json", {"passed": True, "format": "Datumaro Format", "errors": [], "warnings": [], "summary": {"items": 1}})
    store.write_script(
        task_id,
        """
import json
from pathlib import Path

def convert(input_dir: str, output_dir: str, config: dict) -> dict:
    rows = list((Path(input_dir) / "ann").glob("*.json"))
    out = Path(output_dir) / "annotations"
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "dm_format_version": "1.0",
        "info": {"template_id": config.get("template_meta", {}).get("template_id")},
        "categories": {"label": {"labels": [{"name": "car", "parent": "", "attributes": []}]}},
        "items": [{"id": path.stem, "annotations": [{"id": index, "type": "label", "attributes": {}, "group": 0, "label_id": 0}]} for index, path in enumerate(rows)],
    }
    (out / "default.json").write_text(json.dumps(payload), encoding="utf-8")
    return {"items": len(rows), "output_format": "datumaro"}
""",
    )
    template = store.create_template(task_id, {"template_name": "Datumaro Template", "template_desc": "demo", "version": "v001"})

    listed = client.get("/api/custom-convert/templates")
    run = client.post(
        f"/api/custom-convert/templates/{template['template_id']}/run",
        json={"dataset_id": "ds_custom"},
    )

    assert listed.status_code == 200
    assert listed.json()["templates"][0]["template_id"] == template["template_id"]
    assert run.status_code == 200
    payload = run.json()
    assert payload["template_id"] == template["template_id"]
    assert payload["dataset_id"] == "ds_custom"
    assert payload["output_dataset_name"] == "custom_Datumaro Template_Datumaro"
    assert payload["output_path"].endswith(f"{payload['task_id']}/output")
    assert payload["execution_report"]["passed"] is True
    assert payload["validation_report"]["passed"] is True
    assert "annotations/default.json" in payload["execution_report"]["output_summary"]["files"]

def test_update_and_delete_custom_template(tmp_path, monkeypatch):
    import app.custom_convert_store as store

    monkeypatch.setattr(store, "get_custom_convert_root", lambda: tmp_path / "custom_convert")
    task_id, _ = create_task(monkeypatch, tmp_path)
    store.write_task_json(task_id, "convert_plan.json", {"target_format": "datumaro"})
    store.write_script(
        task_id,
        """
def convert(input_dir, output_dir, config):
    return {}
""",
    )
    template = store.create_template(task_id, {"template_name": "Old Template", "template_desc": "old", "version": "v001"})
    template_id = template["template_id"]

    updated_script = """
def convert(input_dir, output_dir, config):
    return {"updated": True}
"""
    updated = client.put(
        f"/api/custom-convert/templates/{template_id}",
        json={
            "template_name": "Updated Template",
            "template_desc": "new desc",
            "version": "v002",
            "generated_script": updated_script,
        },
    )
    listed = client.get("/api/custom-convert/templates")
    assert store.template_file(template_id, "convert_script.py").read_text(encoding="utf-8") == updated_script
    deleted = client.delete(f"/api/custom-convert/templates/{template_id}")
    listed_after_delete = client.get("/api/custom-convert/templates")
    run_after_delete = client.post(
        f"/api/custom-convert/templates/{template_id}/run",
        json={"dataset_id": "ds_custom"},
    )

    assert updated.status_code == 200
    assert updated.json()["template"]["template_name"] == "Updated Template"
    assert updated.json()["template"]["template_desc"] == "new desc"
    assert updated.json()["template"]["version"] == "v002"
    assert updated.json()["template"]["generated_script"] == updated_script
    assert listed.json()["templates"][0]["template_name"] == "Updated Template"
    assert listed.json()["templates"][0]["generated_script"] == updated_script
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True
    assert listed_after_delete.json()["templates"] == []
    assert run_after_delete.status_code == 404

