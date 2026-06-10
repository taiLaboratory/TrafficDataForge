from __future__ import annotations

import json
import shutil
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.custom_convert_schemas import (
    CodeGenerationResponse,
    ConvertPlanResponse,
    ConvertPlanUpdateRequest,
    CustomTaskCreateRequest,
    CustomTaskCreateResponse,
    DeepSeekConfigRequest,
    DeepSeekConfigResponse,
    DeepSeekDeleteResponse,
    DeepSeekTestResponse,
    ExecutionReport,
    OutputValidationReport,
    PublishTemplateRequest,
    PublishTemplateResponse,
    TemplateDeleteResponse,
    TemplateListResponse,
    TemplateRunRequest,
    TemplateUpdateRequest,
    TemplateUpdateResponse,
    TemplateRunResponse,
    SampleSummaryResponse,
    SecurityReport,
    ScriptUpdateRequest,
)
from app.custom_convert_store import (
    create_task,
    create_template,
    delete_template,
    list_templates,
    output_dir,
    input_dir,
    read_script,
    read_deepseek_config,
    read_task_json,
    read_task_meta,
    read_template_meta,
    reset_task_output,
    task_file,
    template_file,
    update_task_meta,
    update_template_meta,
    delete_deepseek_config,
    write_script,
    write_deepseek_config,
    write_task_json,
)
from app.custom_llm_client import DeepSeekClient, DeepSeekConfigError, DeepSeekResponseError
from app.custom_output_validator import validate_output
from app.custom_sample_parser import candidate_annotation_paths, parse_sample
from app.custom_sandbox_runner import run_local_validation
from app.custom_security_checker import check_python_code
from app.ingestion import get_dataset, register_local_dataset


router = APIRouter(prefix="/api/custom-convert", tags=["custom-convert"])


@router.get("/deepseek-config", response_model=DeepSeekConfigResponse)
def get_deepseek_config() -> DeepSeekConfigResponse:
    return build_deepseek_config_response()


@router.put("/deepseek-config", response_model=DeepSeekConfigResponse)
def update_deepseek_config(request: DeepSeekConfigRequest) -> DeepSeekConfigResponse:
    write_deepseek_config({
        "api_key": request.api_key,
        "base_url": request.base_url,
        "model": request.model,
    })
    return build_deepseek_config_response()


@router.delete("/deepseek-config", response_model=DeepSeekDeleteResponse)
def delete_deepseek_config_route() -> DeepSeekDeleteResponse:
    delete_deepseek_config()
    return DeepSeekDeleteResponse(deleted=True)


@router.post("/deepseek-config/test", response_model=DeepSeekTestResponse)
def test_deepseek_config() -> DeepSeekTestResponse:
    client = DeepSeekClient()
    try:
        result = client.test_connection()
    except DeepSeekConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DeepSeekResponseError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return DeepSeekTestResponse(**result)




@router.get("/templates", response_model=TemplateListResponse)
def list_custom_templates() -> TemplateListResponse:
    return TemplateListResponse(templates=list_templates())


@router.put("/templates/{template_id}", response_model=TemplateUpdateResponse)
def update_custom_template(template_id: str, request: TemplateUpdateRequest) -> TemplateUpdateResponse:
    try:
        template = update_template_meta(template_id, request.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown template: {template_id}") from exc
    return TemplateUpdateResponse(template=template)


@router.delete("/templates/{template_id}", response_model=TemplateDeleteResponse)
def delete_custom_template(template_id: str) -> TemplateDeleteResponse:
    try:
        delete_template(template_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown template: {template_id}") from exc
    return TemplateDeleteResponse(deleted=True)


@router.post("/templates/{template_id}/run", response_model=TemplateRunResponse)
def run_template_conversion(template_id: str, request: TemplateRunRequest) -> TemplateRunResponse:
    try:
        template_meta = read_template_meta(template_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown template: {template_id}") from exc
    try:
        dataset = get_dataset(request.dataset_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown dataset: {request.dataset_id}") from exc

    script_path = template_file(template_id, "convert_script.py")
    if not script_path.exists():
        raise HTTPException(status_code=400, detail="Template script is missing.")
    try:
        convert_plan = read_template_json(template_id, "convert_plan.json")
    except FileNotFoundError:
        convert_plan = {"target_format": "datumaro"}

    task_meta = create_task({
        "dataset_id": dataset.id,
        "dataset_name": dataset.name,
        "dataset_path": dataset.storedPath,
        "target_format": "datumaro",
        "template_id": template_id,
        "template_name": template_meta.get("template_name", template_id),
        "user_requirement": "template_reuse",
    })
    task_id = str(task_meta["task_id"])
    write_script(task_id, script_path.read_text(encoding="utf-8"))
    write_task_json(task_id, "convert_plan.json", convert_plan)

    security_report = check_python_code(script_path.read_text(encoding="utf-8"))
    write_task_json(task_id, "security_report.json", security_report)
    if not security_report["passed"]:
        update_task_meta(task_id, {"status": "template_security_failed"})
        raise HTTPException(status_code=400, detail="Template security check failed.")

    out_dir = reset_task_output(task_id)
    output_dataset_name = (request.output_dataset_name or "").strip() or build_template_output_name(dataset.name, str(template_meta.get("template_name", template_id)))
    output_dataset_version = (request.output_dataset_version or "v001").strip() or "v001"
    output_dataset_desc = request.output_dataset_desc or ""
    execution_report = run_local_validation(
        script_path=task_file(task_id, "convert_script.py"),
        dataset_path=Path(dataset.storedPath),
        output_dir=out_dir,
        config={"convert_plan": convert_plan, "task_meta": task_meta, "template_meta": template_meta},
    )
    write_task_json(task_id, "execution_report.json", execution_report)
    if not execution_report["passed"]:
        update_task_meta(task_id, {"status": "template_execution_failed"})
        validation_report = validate_output(out_dir, "datumaro")
        write_task_json(task_id, "validation_report.json", validation_report)
        write_output_dataset_meta(out_dir, output_dataset_name, output_dataset_version, output_dataset_desc, dataset.name, template_meta)
        return TemplateRunResponse(
            task_id=task_id,
            template_id=template_id,
            dataset_id=dataset.id,
            output_dataset_name=output_dataset_name,
            output_dataset_version=output_dataset_version,
            output_dataset_desc=output_dataset_desc,
            output_path=str(out_dir),
            status="template_execution_failed",
            execution_report=ExecutionReport(**execution_report),
            validation_report=OutputValidationReport(**validation_report),
        )

    validation_report = validate_output(out_dir, "datumaro")
    write_task_json(task_id, "validation_report.json", validation_report)
    status = "template_run_passed" if validation_report["passed"] else "template_output_invalid"
    write_output_dataset_meta(out_dir, output_dataset_name, output_dataset_version, output_dataset_desc, dataset.name, template_meta)
    registered_dataset = None
    if validation_report["passed"]:
        registered_dataset, _ = register_local_dataset(str(out_dir), output_dataset_name)
    update_task_meta(task_id, {"status": status, "output_dataset_name": output_dataset_name, "output_dataset_version": output_dataset_version})
    return TemplateRunResponse(
        task_id=task_id,
        template_id=template_id,
        dataset_id=dataset.id,
        output_dataset_name=output_dataset_name,
        output_dataset_version=output_dataset_version,
        output_dataset_desc=output_dataset_desc,
        output_path=str(out_dir),
        status=status,
        registered_dataset=registered_dataset,
        execution_report=ExecutionReport(**execution_report),
        validation_report=OutputValidationReport(**validation_report),
    )



def write_output_dataset_meta(
    out_dir: Path,
    name: str,
    version: str,
    desc: str,
    source_dataset_name: str,
    template_meta: dict[str, object],
) -> None:
    payload = {
        "name": name,
        "version": version,
        "description": desc,
        "source_dataset_name": source_dataset_name,
        "template_id": template_meta.get("template_id"),
        "template_name": template_meta.get("template_name"),
        "format": "Datumaro Format",
    }
    (out_dir / "dataset_meta.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

def build_template_output_name(dataset_name: str, template_name: str) -> str:
    clean_dataset = dataset_name.strip() or "dataset"
    clean_template = template_name.strip() or "custom_template"
    return f"{clean_dataset}_{clean_template}_Datumaro"

def read_template_json(template_id: str, name: str) -> dict[str, object]:
    path = template_file(template_id, name)
    if not path.exists():
        raise FileNotFoundError(name)
    import json

    return json.loads(path.read_text(encoding="utf-8"))


@router.post("/tasks", response_model=CustomTaskCreateResponse)
def create_custom_task(request: CustomTaskCreateRequest) -> CustomTaskCreateResponse:
    try:
        dataset = get_dataset(request.dataset_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown dataset: {request.dataset_id}") from exc
    meta = create_task({
        "dataset_id": dataset.id,
        "dataset_name": dataset.name,
        "dataset_path": dataset.storedPath,
        "target_format": "datumaro",
        "user_requirement": request.user_requirement,
    })
    return CustomTaskCreateResponse(task_id=meta["task_id"], status=meta["status"], dataset_id=dataset.id)


@router.post("/tasks/{task_id}/parse-sample", response_model=SampleSummaryResponse)
def parse_custom_sample(task_id: str) -> SampleSummaryResponse:
    meta = get_meta_or_404(task_id)
    try:
        summary = parse_sample(str(meta["dataset_path"]))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    write_task_json(task_id, "sample_summary.json", summary)
    update_task_meta(task_id, {"status": "sample_parsed"})
    return SampleSummaryResponse(task_id=task_id, status="sample_parsed", sample_summary=summary)


@router.post("/tasks/{task_id}/generate-plan", response_model=ConvertPlanResponse)
def generate_custom_plan(task_id: str) -> ConvertPlanResponse:
    meta = get_meta_or_404(task_id)
    try:
        sample_summary = read_task_json(task_id, "sample_summary.json")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail="Please parse sample before generating a plan.") from exc
    try:
        plan = DeepSeekClient().generate_convert_plan(
            sample_summary=sample_summary,
            user_requirement=str(meta["user_requirement"]),
            target_format="datumaro",
        )
    except DeepSeekConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DeepSeekResponseError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    write_task_json(task_id, "convert_plan.json", plan)
    update_task_meta(task_id, {"status": "plan_generated"})
    return ConvertPlanResponse(task_id=task_id, status="plan_generated", convert_plan=plan)


@router.put("/tasks/{task_id}/convert-plan", response_model=ConvertPlanResponse)
def update_custom_plan(task_id: str, request: ConvertPlanUpdateRequest) -> ConvertPlanResponse:
    get_meta_or_404(task_id)
    write_task_json(task_id, "convert_plan.json", request.convert_plan)
    update_task_meta(task_id, {"status": "plan_confirmed"})
    return ConvertPlanResponse(task_id=task_id, status="plan_confirmed", convert_plan=request.convert_plan)


@router.post("/tasks/{task_id}/generate-code", response_model=CodeGenerationResponse)
def generate_custom_code(task_id: str) -> CodeGenerationResponse:
    get_meta_or_404(task_id)
    try:
        sample_summary = read_task_json(task_id, "sample_summary.json")
        convert_plan = read_task_json(task_id, "convert_plan.json")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail="Please generate a plan before generating code.") from exc
    try:
        code = DeepSeekClient().generate_convert_code(sample_summary, convert_plan)
    except DeepSeekConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DeepSeekResponseError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    script_path = write_script(task_id, code)
    script_id = script_path.stem
    update_task_meta(task_id, {"status": "code_generated", "script_id": script_id})
    return CodeGenerationResponse(task_id=task_id, script_id=script_id, code_preview=code[:12000])


@router.put("/tasks/{task_id}/script", response_model=CodeGenerationResponse)
def update_custom_script(task_id: str, request: ScriptUpdateRequest) -> CodeGenerationResponse:
    get_meta_or_404(task_id)
    script_path = write_script(task_id, request.code)
    script_id = script_path.stem
    update_task_meta(task_id, {"status": "code_confirmed", "script_id": script_id})
    return CodeGenerationResponse(task_id=task_id, script_id=script_id, code_preview=request.code)


@router.post("/tasks/{task_id}/security-check", response_model=SecurityReport)
def run_security_check(task_id: str) -> SecurityReport:
    get_meta_or_404(task_id)
    try:
        code = read_script(task_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail="Please generate code before security check.") from exc
    report = check_python_code(code)
    write_task_json(task_id, "security_report.json", report)
    update_task_meta(task_id, {"status": "security_passed" if report["passed"] else "security_failed"})
    return SecurityReport(**report)


@router.post("/tasks/{task_id}/run-validation", response_model=ExecutionReport)
def run_validation(task_id: str) -> ExecutionReport:
    meta = get_meta_or_404(task_id)
    try:
        security = read_task_json(task_id, "security_report.json")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail="Please run security check before validation.") from exc
    if not security.get("passed"):
        raise HTTPException(status_code=400, detail="Security check did not pass.")
    try:
        convert_plan = read_task_json(task_id, "convert_plan.json")
    except FileNotFoundError:
        convert_plan = {}
    try:
        sample_summary = read_task_json(task_id, "sample_summary.json")
    except FileNotFoundError:
        sample_summary = {}
    script_path = task_file(task_id, "convert_script.py")
    if not script_path.exists():
        raise HTTPException(status_code=400, detail="Please generate code before validation.")
    validation_input = prepare_validation_sample_input(
        task_id=task_id,
        dataset_path=Path(str(meta["dataset_path"])),
        sample_summary=sample_summary,
    )
    out_dir = reset_task_output(task_id)
    report = run_local_validation(
        script_path=script_path,
        dataset_path=validation_input,
        output_dir=out_dir,
        config={"convert_plan": convert_plan, "task_meta": meta, "sample_mode": True},
    )
    if not report["passed"]:
        repaired_report = try_repair_and_rerun_validation(
            task_id=task_id,
            script_path=script_path,
            dataset_path=validation_input,
            convert_plan=convert_plan,
            task_meta=meta,
            failed_report=report,
        )
        if repaired_report is not None:
            report = repaired_report
    if report["passed"]:
        media_report = ensure_output_media_files(
            dataset_path=validation_input,
            out_dir=output_dir(task_id),
        )
        if media_report["copied"] or media_report["missing"]:
            report.setdefault("output_summary", {})["media_sync"] = media_report
            report["output_summary"] = summarize_custom_output(output_dir(task_id), report.get("output_summary", {}))
    write_task_json(task_id, "execution_report.json", report)
    update_task_meta(task_id, {"status": "validation_passed" if report["passed"] else "validation_failed"})
    return ExecutionReport(**report)


def prepare_validation_sample_input(*, task_id: str, dataset_path: Path, sample_summary: dict[str, object], limit: int = 80) -> Path:
    source_root = dataset_path.parent if dataset_path.is_file() else dataset_path
    sample_root = input_dir(task_id)
    shutil.rmtree(sample_root, ignore_errors=True)
    sample_root.mkdir(parents=True, exist_ok=True)
    selected = select_sample_relative_paths(sample_summary, limit=limit)
    copied = 0
    for rel in selected:
        source = (source_root / rel).resolve()
        if source_root.resolve() not in source.parents and source != source_root.resolve():
            continue
        if not source.is_file():
            continue
        target = sample_root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied += 1
    return sample_root if copied else source_root


def select_sample_relative_paths(sample_summary: dict[str, object], *, limit: int) -> list[str]:
    validation_files = [item for item in sample_summary.get("validation_files", []) if isinstance(item, str)]
    if validation_files:
        return validation_files
    image_files = [item for item in sample_summary.get("image_files", []) if isinstance(item, str)]
    annotation_files = [item for item in sample_summary.get("annotation_files", []) if isinstance(item, str)]
    selected: list[str] = []
    seen: set[str] = set()

    def add(path: str) -> None:
        normalized = path.replace("\\", "/")
        if normalized not in seen:
            seen.add(normalized)
            selected.append(normalized)

    annotation_set = set(annotation_files)
    for image in image_files[:limit]:
        add(image)
        for label in candidate_annotation_paths(image):
            if label in annotation_set:
                add(label)
                break
    for annotation in annotation_files[:limit]:
        add(annotation)
    return selected


def ensure_output_media_files(*, dataset_path: Path, out_dir: Path) -> dict[str, object]:
    annotation_file = out_dir / "annotations" / "default.json"
    if not annotation_file.exists():
        return {"copied": 0, "missing": []}
    try:
        data = json.loads(annotation_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"copied": 0, "missing": []}
    source_root = dataset_path.parent if dataset_path.is_file() else dataset_path
    source_index = build_source_media_index(source_root)
    copied = 0
    rewritten = 0
    missing: list[str] = []
    for item in data.get("items", []):
        if not isinstance(item, dict):
            continue
        image = item.get("image")
        if not isinstance(image, dict):
            continue
        image_path = image.get("path")
        if not isinstance(image_path, str) or not image_path.strip():
            continue
        relative_path = image_path.strip().replace("\\", "/")
        normalized_output_path = f"images/{Path(relative_path).name}"
        if image.get("path") != normalized_output_path:
            image["path"] = normalized_output_path
            rewritten += 1
        target = (out_dir / normalized_output_path).resolve()
        if target.exists():
            continue
        source = resolve_source_media(source_root, source_index, relative_path)
        if source is None:
            missing.append(relative_path)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied += 1
    if copied or rewritten:
        annotation_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"copied": copied, "rewritten": rewritten, "missing": missing[:50]}


def build_source_media_index(source_root: Path) -> dict[str, Path]:
    index: dict[str, Path] = {}
    for path in source_root.rglob("*"):
        if not path.is_file():
            continue
        rel = str(path.relative_to(source_root)).replace("\\", "/")
        index.setdefault(rel, path)
        index.setdefault(path.name, path)
        if "/" in rel:
            index.setdefault("/".join(rel.split("/")[-2:]), path)
    return index


def resolve_source_media(source_root: Path, source_index: dict[str, Path], relative_path: str) -> Path | None:
    candidates = [
        relative_path,
        relative_path.removeprefix("images/"),
        f"train/{relative_path}",
        f"train/images/{Path(relative_path).name}",
        Path(relative_path).name,
    ]
    for candidate in candidates:
        direct = source_root / candidate
        if direct.is_file():
            return direct
        indexed = source_index.get(candidate)
        if indexed is not None and indexed.is_file():
            return indexed
    return None


def summarize_custom_output(out_dir: Path, current_summary: object) -> dict[str, object]:
    files = sorted(str(path.relative_to(out_dir)).replace("\\", "/") for path in out_dir.rglob("*") if path.is_file())
    summary = dict(current_summary) if isinstance(current_summary, dict) else {}
    media_sync = summary.get("media_sync")
    summary.update({"file_count": len(files), "files": files[:100]})
    if media_sync is not None:
        summary["media_sync"] = media_sync
    return summary


def try_repair_and_rerun_validation(
    *,
    task_id: str,
    script_path: Path,
    dataset_path: Path,
    convert_plan: dict[str, object],
    task_meta: dict[str, object],
    failed_report: dict[str, object],
) -> dict[str, object] | None:
    error_log = "\n".join(
        str(failed_report.get(key, ""))
        for key in ("stderr", "stdout")
        if failed_report.get(key)
    ).strip()
    if not error_log:
        error_log = "Generated conversion script failed without stderr."
    current_code = script_path.read_text(encoding="utf-8")
    try:
        validation_report = validate_output(output_dir(task_id), "datumaro")
        repaired_code = DeepSeekClient().repair_convert_code(current_code, error_log, validation_report)
    except (DeepSeekConfigError, DeepSeekResponseError, OSError, ValueError):
        return None
    repaired_code = repaired_code.strip() + "\n"
    security_report = check_python_code(repaired_code)
    if not security_report["passed"]:
        write_task_json(task_id, "security_report.json", security_report)
        return None
    write_script(task_id, repaired_code)
    write_task_json(task_id, "security_report.json", security_report)
    repaired_out_dir = reset_task_output(task_id)
    repaired_report = run_local_validation(
        script_path=task_file(task_id, "convert_script.py"),
        dataset_path=dataset_path,
        output_dir=repaired_out_dir,
        config={"convert_plan": convert_plan, "task_meta": task_meta, "repair": {"source": "deepseek", "previous_error": error_log[:2000]}},
    )
    if repaired_report["passed"]:
        update_task_meta(task_id, {"status": "validation_repaired"})
    return repaired_report


@router.post("/tasks/{task_id}/validate-output", response_model=OutputValidationReport)
def validate_custom_output(task_id: str) -> OutputValidationReport:
    meta = get_meta_or_404(task_id)
    report = validate_output(output_dir(task_id), str(meta["target_format"]))
    write_task_json(task_id, "validation_report.json", report)
    update_task_meta(task_id, {"status": "output_valid" if report["passed"] else "output_invalid"})
    return OutputValidationReport(**report)


@router.get("/tasks/{task_id}/output-file/{relative_path:path}")
def get_custom_output_file(task_id: str, relative_path: str) -> FileResponse:
    get_meta_or_404(task_id)
    root = output_dir(task_id).resolve()
    requested = (root / relative_path).resolve()
    if requested != root and root not in requested.parents:
        raise HTTPException(status_code=400, detail="File path escapes custom conversion output directory.")
    if not requested.is_file():
        raise HTTPException(status_code=404, detail=f"Unknown output file: {relative_path}")
    return FileResponse(requested)

@router.post("/tasks/{task_id}/publish-template", response_model=PublishTemplateResponse)
def publish_template(task_id: str, request: PublishTemplateRequest) -> PublishTemplateResponse:
    get_meta_or_404(task_id)
    try:
        security = read_task_json(task_id, "security_report.json")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail="Security report is required before publishing.") from exc
    if not security.get("passed"):
        raise HTTPException(status_code=400, detail="Cannot publish template when security check failed.")
    try:
        validation = read_task_json(task_id, "validation_report.json")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail="Output validation report is required before publishing.") from exc
    if not validation.get("passed"):
        raise HTTPException(status_code=400, detail="Cannot publish template when output validation failed.")
    template = create_template(task_id, request.model_dump())
    update_task_meta(task_id, {"status": "template_published", "template_id": template["template_id"]})
    return PublishTemplateResponse(template_id=template["template_id"], status=template["status"])


def get_meta_or_404(task_id: str) -> dict[str, object]:
    try:
        return read_task_meta(task_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown custom convert task: {task_id}") from exc


def build_deepseek_config_response() -> DeepSeekConfigResponse:
    import os

    stored = read_deepseek_config()
    env_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    key = env_key or str(stored.get("api_key", "")).strip()
    source = "environment" if env_key else ("local" if key else "none")
    base_url = os.getenv("DEEPSEEK_BASE_URL") or str(stored.get("base_url", "https://api.deepseek.com"))
    model = os.getenv("DEEPSEEK_MODEL") or str(stored.get("model", "deepseek-v4-flash"))
    return DeepSeekConfigResponse(
        configured=bool(key),
        source=source,
        base_url=base_url,
        model=model,
        api_key_masked=mask_api_key(key),
    )


def mask_api_key(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 8:
        return "*" * len(key)
    return f"{key[:4]}...{key[-4:]}"
