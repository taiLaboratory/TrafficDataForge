import io
import tarfile
import zipfile
import importlib

from fastapi.testclient import TestClient

from app import api
from app import ingestion
from app.main import app


def use_temp_workspace(monkeypatch, tmp_path):
    monkeypatch.setenv("INGESTION_WORKSPACE", str(tmp_path / "workspace"))
    importlib.reload(ingestion)
    api.upload_dataset = ingestion.upload_dataset
    api.register_local_dataset = ingestion.register_local_dataset
    api.detect_registered_dataset = ingestion.detect_registered_dataset
    api.delete_dataset = ingestion.delete_dataset
    api.resolve_dataset_file = ingestion.resolve_dataset_file
    api.ingestion_summary = ingestion.ingestion_summary
    api.list_datasets = ingestion.list_datasets
    api.list_jobs = ingestion.list_jobs


def test_ingestion_summary_reports_detector_supported_formats(monkeypatch, tmp_path):
    use_temp_workspace(monkeypatch, tmp_path)
    client = TestClient(app)

    response = client.get("/api/ingestion/summary")

    assert response.status_code == 200
    assert response.json()["recognizableFormats"] == ingestion.SUPPORTED_RECOGNIZABLE_FORMAT_COUNT


def make_yolo_zip() -> io.BytesIO:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("data.yaml", "names: [car]\n")
        archive.writestr("images/train/sample.jpg", b"not-real-image")
        archive.writestr("labels/train/sample.txt", "0 0.5 0.5 0.2 0.2\n")
    buffer.seek(0)
    return buffer


def make_large_yolo_zip() -> io.BytesIO:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("data.yaml", "names: [car]\n")
        for index in range(60):
            archive.writestr(f"train/images/sample_{index:03d}.jpg", b"not-real-image")
        archive.writestr("train/labels/sample_000.txt", "0 0.5 0.5 0.2 0.2\n")
    buffer.seek(0)
    return buffer


def make_yolo_tar_gz() -> io.BytesIO:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        data = b"names: [car]\n"
        info = tarfile.TarInfo("data.yaml")
        info.size = len(data)
        archive.addfile(info, io.BytesIO(data))
        image = b"not-real-image"
        image_info = tarfile.TarInfo("images/train/sample.jpg")
        image_info.size = len(image)
        archive.addfile(image_info, io.BytesIO(image))
        label = b"0 0.5 0.5 0.2 0.2\n"
        label_info = tarfile.TarInfo("labels/train/sample.txt")
        label_info.size = len(label)
        archive.addfile(label_info, io.BytesIO(label))
    buffer.seek(0)
    return buffer


def make_unknown_video_zip() -> io.BytesIO:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("video/cctv052x2004080517x000001.mp4", b"not-real-video")
        archive.writestr("info.txt", "filename,date,timestamp,direction\n")
    buffer.seek(0)
    return buffer


def make_zip_with_traversal() -> io.BytesIO:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("../escaped.txt", "should not be written")
        archive.writestr("images/train/sample.jpg", b"not-real-image")
    buffer.seek(0)
    return buffer


def test_upload_zip_registers_dataset_and_job(monkeypatch, tmp_path):
    use_temp_workspace(monkeypatch, tmp_path)
    client = TestClient(app)

    response = client.post(
        "/api/ingestion/upload",
        files={"file": ("traffic.zip", make_yolo_zip(), "application/zip")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["dataset"]["name"] == "traffic.zip"
    assert payload["dataset"]["sourceType"] == "upload"
    assert payload["dataset"]["detectedFormat"] == "YOLO (Ultralytics)"
    assert payload["job"]["method"] == "压缩包上传"


def test_upload_zip_tree_preview_keeps_sibling_label_directory(monkeypatch, tmp_path):
    use_temp_workspace(monkeypatch, tmp_path)
    client = TestClient(app)

    response = client.post(
        "/api/ingestion/upload",
        files={"file": ("large-yolo.zip", make_large_yolo_zip(), "application/zip")},
    )

    assert response.status_code == 200
    directory_tree = response.json()["dataset"]["directoryTree"]
    assert "train/images/" in directory_tree
    assert "train/labels/" in directory_tree
    image_samples = [path for path in directory_tree if path.startswith("train/images/") and path.endswith(".jpg")]
    assert len(image_samples) == 10
    assert any(path.startswith("train/labels/") and path.endswith(".txt") for path in directory_tree)


def test_upload_unknown_video_dataset_marks_detection_failed(monkeypatch, tmp_path):
    use_temp_workspace(monkeypatch, tmp_path)
    client = TestClient(app)

    response = client.post(
        "/api/ingestion/upload",
        files={"file": ("archive.zip", make_unknown_video_zip(), "application/zip")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["dataset"]["name"] == "archive.zip"
    assert payload["dataset"]["detectedFormat"] is None
    assert payload["dataset"]["status"] == "识别失败"
    assert payload["dataset"]["annotationCount"] == 1


def test_upload_tar_gz_registers_dataset_and_job(monkeypatch, tmp_path):
    use_temp_workspace(monkeypatch, tmp_path)
    client = TestClient(app)

    response = client.post(
        "/api/ingestion/upload",
        files={"file": ("traffic.tar.gz", make_yolo_tar_gz(), "application/gzip")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["dataset"]["name"] == "traffic.tar.gz"
    assert payload["dataset"]["detectedFormat"] == "YOLO (Ultralytics)"
    assert payload["job"]["method"] == "压缩包上传"


def test_upload_zip_rejects_path_traversal(monkeypatch, tmp_path):
    use_temp_workspace(monkeypatch, tmp_path)
    client = TestClient(app)

    response = client.post(
        "/api/ingestion/upload",
        files={"file": ("evil.zip", make_zip_with_traversal(), "application/zip")},
    )

    assert response.status_code == 400
    assert not (tmp_path / "workspace" / "uploads" / "escaped.txt").exists()



def test_pick_local_folder_returns_503_when_display_unavailable(monkeypatch):
    import sys
    import types

    fake_tkinter = types.ModuleType("tkinter")

    class FakeTk:
        def __init__(self):
            raise RuntimeError("no display name and no $DISPLAY environment variable")

    fake_tkinter.Tk = FakeTk
    fake_tkinter.filedialog = types.SimpleNamespace(askdirectory=lambda title: "")
    monkeypatch.setitem(sys.modules, "tkinter", fake_tkinter)
    monkeypatch.setitem(sys.modules, "tkinter.filedialog", fake_tkinter.filedialog)
    client = TestClient(app)

    response = client.post("/api/ingestion/pick-local-folder")

    assert response.status_code == 503
    assert "手动填写" in response.json()["detail"]

def test_register_local_dataset_and_detect_missing_path(monkeypatch, tmp_path):
    use_temp_workspace(monkeypatch, tmp_path)
    client = TestClient(app)
    missing_path = tmp_path / "missing_dataset"

    response = client.post(
        "/api/ingestion/register-local",
        json={"path": str(missing_path), "name": "sample_yolo"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["dataset"]["sourceType"] == "local"
    assert payload["dataset"]["status"] == "已登记"

    detect = client.post("/api/ingestion/detect", json={"datasetId": payload["dataset"]["id"]})
    assert detect.status_code == 200
    assert detect.json()["dataset"]["status"] == "路径不存在"



def test_register_dataeval_manifest_csv_is_not_detected_as_datumaro(monkeypatch, tmp_path):
    use_temp_workspace(monkeypatch, tmp_path)
    client = TestClient(app)
    local_dir = tmp_path / "sample_traffic_dataset"
    local_dir.mkdir()
    (local_dir / "manifest.json").write_text(
        '{"dataset_id":"traffic-events-demo","files":[{"path":"events.csv","format":"csv"}]}',
        encoding="utf-8",
    )
    (local_dir / "events.csv").write_text(
        "event_id,event_type,description\nE001,事故,两车追尾\n",
        encoding="utf-8",
    )

    response = client.post(
        "/api/ingestion/register-local",
        json={"path": str(local_dir), "name": "dataEval 示例交通数据集"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["dataset"]["detectedFormat"] == "CSV Manifest"


def test_delete_upload_dataset_removes_record_and_uploaded_files(monkeypatch, tmp_path):
    use_temp_workspace(monkeypatch, tmp_path)
    client = TestClient(app)
    upload = client.post(
        "/api/ingestion/upload",
        files={"file": ("traffic.zip", make_yolo_zip(), "application/zip")},
    ).json()
    dataset = upload["dataset"]

    response = client.delete(f"/api/ingestion/datasets/{dataset['id']}")

    assert response.status_code == 200
    assert response.json()["deleted"] is True
    assert not (tmp_path / "workspace" / "uploads" / dataset["id"]).exists()
    listed = client.get("/api/ingestion/datasets").json()["datasets"]
    assert all(item["id"] != dataset["id"] for item in listed)


def test_delete_local_dataset_keeps_original_folder(monkeypatch, tmp_path):
    use_temp_workspace(monkeypatch, tmp_path)
    client = TestClient(app)
    local_dir = tmp_path / "local_yolo"
    local_dir.mkdir()
    (local_dir / "data.yaml").write_text("names: [car]\n", encoding="utf-8")

    registered = client.post(
        "/api/ingestion/register-local",
        json={"path": str(local_dir), "name": "local_yolo"},
    ).json()
    response = client.delete(f"/api/ingestion/datasets/{registered['dataset']['id']}")

    assert response.status_code == 200
    assert local_dir.exists()


def test_get_ingestion_file_serves_dataset_relative_file(monkeypatch, tmp_path):
    use_temp_workspace(monkeypatch, tmp_path)
    client = TestClient(app)
    local_dir = tmp_path / "local_yolo"
    image_dir = local_dir / "images"
    image_dir.mkdir(parents=True)
    sample = image_dir / "sample.jpg"
    sample.write_bytes(b"fake-image")

    registered = client.post(
        "/api/ingestion/register-local",
        json={"path": str(local_dir), "name": "local_yolo"},
    ).json()

    response = client.get(f"/api/ingestion/datasets/{registered['dataset']['id']}/files/images/sample.jpg")

    assert response.status_code == 200
    assert response.content == b"fake-image"


def test_get_ingestion_file_rejects_path_traversal(monkeypatch, tmp_path):
    use_temp_workspace(monkeypatch, tmp_path)
    client = TestClient(app)
    local_dir = tmp_path / "local_yolo"
    local_dir.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("secret", encoding="utf-8")
    registered = client.post(
        "/api/ingestion/register-local",
        json={"path": str(local_dir), "name": "local_yolo"},
    ).json()

    response = client.get(f"/api/ingestion/datasets/{registered['dataset']['id']}/files/../secret.txt")

    assert response.status_code in {400, 404}
    assert response.text != "secret"


def test_ingestion_lists_and_summary_are_available(monkeypatch, tmp_path):
    use_temp_workspace(monkeypatch, tmp_path)
    client = TestClient(app)

    datasets = client.get("/api/ingestion/datasets")
    jobs = client.get("/api/ingestion/jobs")
    summary = client.get("/api/ingestion/summary")

    assert datasets.status_code == 200
    assert jobs.status_code == 200
    assert summary.status_code == 200
    assert "datasets" in datasets.json()
    assert "jobs" in jobs.json()
    assert summary.json()["recognizableFormats"] > 0
