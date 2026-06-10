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


def test_conversion_output_file_endpoint_serves_result_file(tmp_path):
    output_dir = tmp_path / "conversion"
    output_dir.mkdir()
    (output_dir / "result.json").write_text('{"ok": true}', encoding="utf-8")

    client = TestClient(app)
    response = client.get(
        "/api/conversion/output-file",
        params={"outputPath": str(output_dir), "relativePath": "result.json"},
    )

    assert response.status_code == 200
    assert response.text == '{"ok": true}'


def test_conversion_output_file_endpoint_rejects_path_escape(tmp_path):
    output_dir = tmp_path / "conversion"
    output_dir.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("secret", encoding="utf-8")

    client = TestClient(app)
    response = client.get(
        "/api/conversion/output-file",
        params={"outputPath": str(output_dir), "relativePath": "../secret.txt"},
    )

    assert response.status_code == 400


def test_conversion_output_file_endpoint_resolves_project_relative_output(monkeypatch, tmp_path):
    import app.converter as converter

    project_root = tmp_path / "project"
    output_dir = project_root / "backend" / "workspace" / "conversions" / "run"
    output_dir.mkdir(parents=True)
    (output_dir / "result.json").write_text('{"ok": true}', encoding="utf-8")
    monkeypatch.setattr(converter.Path, "resolve", lambda self: project_root / "backend" / "app" / "converter.py" if str(self).endswith("converter.py") else self.absolute())

    client = TestClient(app)
    response = client.get(
        "/api/conversion/output-file",
        params={"outputPath": "backend/workspace/conversions/run", "relativePath": "result.json"},
    )

    assert response.status_code == 200
    assert response.text == '{"ok": true}'


def test_open_output_dir_resolves_project_relative_output(monkeypatch, tmp_path):
    import app.converter as converter

    project_root = tmp_path / "project"
    output_dir = project_root / "backend" / "workspace" / "conversions" / "run"
    output_dir.mkdir(parents=True)
    monkeypatch.setattr(converter, "subprocess", type("NoopSubprocess", (), {"Popen": staticmethod(lambda *args, **kwargs: None)}))
    monkeypatch.setattr(converter.Path, "resolve", lambda self: project_root / "backend" / "app" / "converter.py" if str(self).endswith("converter.py") else self.absolute())

    client = TestClient(app)
    response = client.post(
        "/api/conversion/open-output-dir",
        json={"outputPath": "backend/workspace/conversions/run"},
    )

    assert response.status_code == 200
    assert response.json()["openedPath"] == str(output_dir.absolute())


def test_convert_uses_datumaro_for_registered_dataset(tmp_path, monkeypatch):
    import app.converter as converter
    from app.models import IngestionDatasetRecord

    dataset_dir = tmp_path / "dataset"
    dataset_dir.mkdir()
    (dataset_dir / "obj.names").write_text("car\n", encoding="utf-8")

    class FakeDataset:
        exported: dict[str, object] = {}
        imported_has_metadata = False

        def __len__(self):
            return 2

        @classmethod
        def import_from(cls, source_path, source_format):
            cls.exported["source_path"] = source_path
            cls.exported["source_format"] = source_format
            root = converter.Path(source_path)
            cls.imported_has_metadata = (root / "obj.names").exists() and (root / "obj.data").exists() and (root / "train.txt").exists()
            return cls()

        def export(self, save_dir, format, **kwargs):
            self.exported["save_dir"] = save_dir
            self.exported["format"] = format
            self.exported["kwargs"] = kwargs
            output = tmp_path / save_dir if not str(save_dir).startswith(str(tmp_path)) else save_dir
            output = converter.Path(output)
            (output / "annotations").mkdir(parents=True)
            (output / "annotations" / "instances_default.json").write_text("{}", encoding="utf-8")

    class FakeDatumaro:
        Dataset = FakeDataset

    dataset = IngestionDatasetRecord(
        id="ds_real",
        name="real",
        sourceType="local",
        sourcePath=str(dataset_dir),
        storedPath=str(dataset_dir),
        detectedFormat="YOLO",
        status="识别成功",
        imageCount=2,
        annotationCount=2,
        categoryCount=1,
        sampleFiles=[],
        directoryTree=[],
        createdAt="2026-05-11T00:00:00+00:00",
        updatedAt="2026-05-11T00:00:00+00:00",
    )

    monkeypatch.setattr(converter, "get_dataset", lambda dataset_id: dataset)
    import app.capability as capability
    monkeypatch.setattr(capability, "get_dataset", lambda dataset_id: dataset)
    monkeypatch.setattr(converter, "get_conversion_workspace", lambda: tmp_path / "conversions")
    monkeypatch.setattr(converter, "load_datumaro", lambda: FakeDatumaro)

    result = converter.run_convert(
        dataset_id="ds_real",
        source_format="yolo",
        target_format="coco",
        confirmed_risks=["semantic-loss"],
        parameters={"saveMedia": True},
    )

    assert result.mode == "convert"
    assert result.statusSummary.status == "completed"
    assert result.statusSummary.itemsConverted == 2
    assert result.outputStructure.files == ["annotations/instances_default.json", "convert_report.json"]
    assert result.outputStructure.previews["annotations/instances_default.json"] == "{}"
    assert "convert_report.json" in result.outputStructure.previews
    assert FakeDataset.exported["source_path"] != str(dataset_dir)
    assert FakeDataset.imported_has_metadata is True
    assert FakeDataset.exported["source_format"] == "yolo"
    assert FakeDataset.exported["format"] == "coco"
    assert FakeDataset.exported["kwargs"]["save_media"] is True


def test_load_datumaro_initializes_missing_image_backend(monkeypatch):
    import app.converter as converter
    from datumaro.util.image import IMAGE_BACKEND, ImageBackend

    token = IMAGE_BACKEND.set(ImageBackend.cv2)
    IMAGE_BACKEND.reset(token)

    converter.load_datumaro()

    assert IMAGE_BACKEND.get() == ImageBackend.cv2


def test_convert_honors_output_dir_version_and_version_note(tmp_path, monkeypatch):
    import json
    import app.converter as converter
    from app.models import IngestionDatasetRecord

    dataset_dir = tmp_path / "dataset"
    dataset_dir.mkdir()
    (dataset_dir / "obj.names").write_text("car\n", encoding="utf-8")
    output_root = tmp_path / "custom-output"

    class FakeDataset:
        @classmethod
        def import_from(cls, source_path, source_format):
            return cls()

        def __len__(self):
            return 1

        def export(self, save_dir, format, **kwargs):
            output = converter.Path(save_dir)
            (output / "annotations").mkdir(parents=True)
            (output / "annotations" / "instances_default.json").write_text("{}", encoding="utf-8")

    class FakeDatumaro:
        Dataset = FakeDataset

    dataset = IngestionDatasetRecord(
        id="ds_real",
        name="real",
        sourceType="local",
        sourcePath=str(dataset_dir),
        storedPath=str(dataset_dir),
        detectedFormat="YOLO",
        status="识别成功",
        imageCount=1,
        annotationCount=1,
        categoryCount=1,
        sampleFiles=[],
        directoryTree=[],
        createdAt="2026-05-11T00:00:00+00:00",
        updatedAt="2026-05-11T00:00:00+00:00",
    )
    monkeypatch.setattr(converter, "get_dataset", lambda dataset_id: dataset)
    import app.capability as capability
    monkeypatch.setattr(capability, "get_dataset", lambda dataset_id: dataset)
    monkeypatch.setattr(converter, "load_datumaro", lambda: FakeDatumaro)

    result = converter.run_convert(
        dataset_id="ds_real",
        source_format="yolo",
        target_format="coco",
        confirmed_risks=["semantic-loss"],
        parameters={"outputDir": str(output_root), "version": "v002", "versionNote": "smoke"},
    )

    assert result.outputPath.startswith(str(output_root))
    assert "_v002_" in result.outputPath
    report = json.loads((converter.Path(result.outputPath) / "convert_report.json").read_text(encoding="utf-8"))
    assert report["version"] == "v002"
    assert report["versionNote"] == "smoke"


def test_convert_can_skip_convert_report(tmp_path, monkeypatch):
    import app.converter as converter
    from app.models import IngestionDatasetRecord

    dataset_dir = tmp_path / "dataset"
    dataset_dir.mkdir()
    (dataset_dir / "obj.names").write_text("car\n", encoding="utf-8")
    output_root = tmp_path / "custom-output"

    class FakeDataset:
        @classmethod
        def import_from(cls, source_path, source_format):
            return cls()

        def __len__(self):
            return 1

        def export(self, save_dir, format, **kwargs):
            output = converter.Path(save_dir)
            (output / "annotations").mkdir(parents=True)
            (output / "annotations" / "instances_default.json").write_text("{}", encoding="utf-8")

    class FakeDatumaro:
        Dataset = FakeDataset

    dataset = IngestionDatasetRecord(
        id="ds_real",
        name="real",
        sourceType="local",
        sourcePath=str(dataset_dir),
        storedPath=str(dataset_dir),
        detectedFormat="YOLO",
        status="识别成功",
        imageCount=1,
        annotationCount=1,
        categoryCount=1,
        sampleFiles=[],
        directoryTree=[],
        createdAt="2026-05-11T00:00:00+00:00",
        updatedAt="2026-05-11T00:00:00+00:00",
    )
    monkeypatch.setattr(converter, "get_dataset", lambda dataset_id: dataset)
    import app.capability as capability
    monkeypatch.setattr(capability, "get_dataset", lambda dataset_id: dataset)
    monkeypatch.setattr(converter, "load_datumaro", lambda: FakeDatumaro)

    result = converter.run_convert(
        dataset_id="ds_real",
        source_format="yolo",
        target_format="coco",
        confirmed_risks=["semantic-loss"],
        parameters={"outputDir": str(output_root), "generateReport": False},
    )

    assert result.outputStructure.files == ["annotations/instances_default.json"]
    assert not (converter.Path(result.outputPath) / "convert_report.json").exists()


def test_convert_resolves_nested_yolo_dataset_root(tmp_path, monkeypatch):
    import app.converter as converter
    from app.models import IngestionDatasetRecord

    upload_root = tmp_path / "upload"
    nested = upload_root / "archive"
    (nested / "images").mkdir(parents=True)
    (nested / "labels").mkdir()
    (nested / "images" / "a.jpg").write_bytes(b"fake")
    (nested / "labels" / "a.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")

    class FakeDataset:
        imported_path = ""
        imported_has_required_files = False

        def __len__(self):
            return 1

        @classmethod
        def import_from(cls, source_path, source_format):
            cls.imported_path = source_path
            root = converter.Path(source_path)
            cls.imported_has_required_files = (
                (root / "images" / "a.jpg").exists()
                and (root / "labels" / "a.txt").exists()
                and (root / "obj.names").exists()
                and (root / "obj.data").exists()
                and (root / "train.txt").exists()
            )
            return cls()

        def export(self, save_dir, format, **kwargs):
            output = converter.Path(save_dir)
            output.mkdir(parents=True, exist_ok=True)
            (output / "out.txt").write_text("ok", encoding="utf-8")

    class FakeDatumaro:
        Dataset = FakeDataset

    dataset = IngestionDatasetRecord(
        id="ds_nested",
        name="nested",
        sourceType="upload",
        sourcePath=str(upload_root / "dataset.zip"),
        storedPath=str(upload_root),
        detectedFormat="YOLO (Ultralytics)",
        status="识别成功",
        imageCount=1,
        annotationCount=1,
        categoryCount=1,
        sampleFiles=[],
        directoryTree=[],
        createdAt="2026-05-11T00:00:00+00:00",
        updatedAt="2026-05-11T00:00:00+00:00",
    )

    monkeypatch.setattr(converter, "get_dataset", lambda dataset_id: dataset)
    import app.capability as capability
    monkeypatch.setattr(capability, "get_dataset", lambda dataset_id: dataset)
    monkeypatch.setattr(converter, "get_conversion_workspace", lambda: tmp_path / "conversions")
    monkeypatch.setattr(converter, "load_datumaro", lambda: FakeDatumaro)

    converter.run_convert("ds_nested", "yolo", "coco", ["semantic-loss"], {})

    imported = converter.Path(FakeDataset.imported_path)
    assert imported != nested
    assert FakeDataset.imported_has_required_files is True


def test_convert_registered_dataset_requires_all_plan_confirmations(monkeypatch):
    import app.converter as converter
    from app.models import IngestionDatasetRecord

    dataset_dir = converter.Path("backend/workspace/test-risk-confirmation-dataset")
    if dataset_dir.exists():
        converter.shutil.rmtree(dataset_dir)
    dataset_dir.mkdir()
    (dataset_dir / "obj.names").write_text("car\n", encoding="utf-8")

    dataset = IngestionDatasetRecord(
        id="ds_real",
        name="real",
        sourceType="local",
        sourcePath=str(dataset_dir),
        storedPath=str(dataset_dir),
        detectedFormat="YOLO",
        status="识别成功",
        imageCount=2,
        annotationCount=2,
        categoryCount=1,
        sampleFiles=[],
        directoryTree=[],
        createdAt="2026-05-11T00:00:00+00:00",
        updatedAt="2026-05-11T00:00:00+00:00",
    )

    monkeypatch.setattr(converter, "get_dataset", lambda dataset_id: dataset)
    import app.capability as capability
    monkeypatch.setattr(capability, "get_dataset", lambda dataset_id: dataset)

    try:
        converter.run_convert(
            dataset_id="ds_real",
            source_format="yolo",
            target_format="cityscapes",
            confirmed_risks=[],
            parameters={},
        )
    except converter.MissingConvertRiskConfirmationError as exc:
        assert "bbox-to-mask-missing" in str(exc)
    else:
        raise AssertionError("Expected missing risk confirmation to block conversion")
    finally:
        converter.shutil.rmtree(dataset_dir, ignore_errors=True)
