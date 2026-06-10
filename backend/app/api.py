from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.capability import UnsupportedPlanDatasetError, UnsupportedTargetFormatError
from app.catalog import get_format_catalog
from app.converter import (
    DatumaroRuntimeError,
    MissingConvertRiskConfirmationError,
    UnsupportedConvertExecutionError,
    open_conversion_directory,
    resolve_conversion_file,
    run_convert,
)
from app.inspectors import UnsupportedDatasetPathError, inspect_dataset
from app.ingestion import (
    delete_dataset,
    detect_registered_dataset,
    ingestion_summary,
    list_datasets,
    list_jobs,
    register_local_dataset,
    resolve_dataset_file,
    upload_dataset,
)
from app.models import (
    ConversionPlan,
    ConvertRequest,
    ConvertResult,
    DatasetInspection,
    DetectRequest,
    DetectIngestionRequest,
    ErrorDetailResponse,
    FormatCatalogResponse,
    IngestionDatasetResponse,
    IngestionJobsResponse,
    IngestionListResponse,
    IngestionSummary,
    PickFolderResponse,
    PlanRequest,
    PreviewRequest,
    PreviewResult,
    RegisterLocalRequest,
)
from app.planner import build_plan
from app.preview import (
    UnsupportedPreviewConversionError,
    UnsupportedPreviewDatasetError,
    UnsupportedPreviewTargetFormatError,
    run_preview,
)
from app.runtime import get_datumaro_runtime_formats

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/conversion/formats", response_model=FormatCatalogResponse)
def get_formats() -> FormatCatalogResponse:
    formats = get_format_catalog()
    runtime_formats = get_datumaro_runtime_formats()
    if runtime_formats["all"]:
        formats = [
            format.model_copy(update={
                "supportsImport": bool(format.datumaroImportName and format.datumaroImportName in runtime_formats["input"]),
                "supportsExport": bool(format.datumaroExportName and format.datumaroExportName in runtime_formats["output"]),
            })
            for format in formats
        ]
    return FormatCatalogResponse(formats=formats)


@router.get("/ingestion/summary", response_model=IngestionSummary)
def get_ingestion_summary() -> IngestionSummary:
    return ingestion_summary()


@router.get("/ingestion/datasets", response_model=IngestionListResponse)
def get_ingestion_datasets() -> IngestionListResponse:
    return IngestionListResponse(datasets=list_datasets())


@router.get("/ingestion/jobs", response_model=IngestionJobsResponse)
def get_ingestion_jobs() -> IngestionJobsResponse:
    return IngestionJobsResponse(jobs=list_jobs())


@router.post("/ingestion/pick-local-folder", response_model=PickFolderResponse)
def pick_local_folder() -> PickFolderResponse:
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception as exc:
        raise HTTPException(status_code=503, detail="当前后端环境不支持打开文件夹选择器。") from exc

    try:
        root = tk.Tk()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="当前后端环境无法打开图形化文件夹选择器，请手动填写服务器可访问的数据集路径。",
        ) from exc
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        selected = filedialog.askdirectory(title="选择本地数据集文件夹")
    finally:
        root.destroy()
    return PickFolderResponse(path=selected or None)


@router.post("/ingestion/upload", response_model=IngestionDatasetResponse)
def upload_ingestion_dataset(file: UploadFile = File(...)) -> IngestionDatasetResponse:
    dataset, job = upload_dataset(file)
    return IngestionDatasetResponse(dataset=dataset, job=job)


@router.post("/ingestion/register-local", response_model=IngestionDatasetResponse)
def register_ingestion_local(request: RegisterLocalRequest) -> IngestionDatasetResponse:
    dataset, job = register_local_dataset(request.path, request.name)
    return IngestionDatasetResponse(dataset=dataset, job=job)


@router.post("/ingestion/detect", response_model=IngestionDatasetResponse)
def detect_ingestion_dataset(request: DetectIngestionRequest) -> IngestionDatasetResponse:
    try:
        dataset, job = detect_registered_dataset(request.datasetId)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown dataset: {request.datasetId}") from exc
    return IngestionDatasetResponse(dataset=dataset, job=job)


@router.delete("/ingestion/datasets/{dataset_id}")
def delete_ingestion_dataset(dataset_id: str) -> dict[str, bool]:
    try:
        deleted = delete_dataset(dataset_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown dataset: {dataset_id}") from exc
    return {"deleted": deleted}


@router.get("/ingestion/datasets/{dataset_id}/files/{relative_path:path}")
def get_ingestion_dataset_file(dataset_id: str, relative_path: str) -> FileResponse:
    try:
        file_path = resolve_dataset_file(dataset_id, relative_path)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown dataset: {dataset_id}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown file: {relative_path}") from exc
    return FileResponse(file_path)


@router.get("/conversion/output-file")
def get_conversion_output_file(outputPath: str, relativePath: str) -> FileResponse:
    try:
        file_path = resolve_conversion_file(outputPath, relativePath)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown output file: {relativePath}") from exc
    return FileResponse(file_path)


@router.post("/conversion/open-output-dir")
def open_conversion_output_dir(payload: dict[str, str]) -> dict[str, str]:
    output_path = payload.get("outputPath", "")
    try:
        opened = open_conversion_directory(output_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown output directory: {output_path}") from exc
    return {"openedPath": str(opened)}


@router.post(
    "/conversion/detect",
    response_model=DatasetInspection,
    responses={
        404: {
            "model": ErrorDetailResponse,
            "description": "Unsupported dataset fixture path",
        }
    },
)
def detect_dataset(request: DetectRequest) -> DatasetInspection:
    try:
        return inspect_dataset(request.datasetPath)
    except UnsupportedDatasetPathError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/conversion/plan",
    response_model=ConversionPlan,
    responses={
        400: {
            "model": ErrorDetailResponse,
            "description": "Unsupported target format",
        },
        404: {
            "model": ErrorDetailResponse,
            "description": "Unsupported dataset fixture id",
        },
    },
)
def plan_conversion(request: PlanRequest) -> ConversionPlan:
    try:
        return build_plan(
            dataset_id=request.datasetId,
            source_format=request.sourceFormat,
            target_format=request.targetFormat,
            user_parameters=request.userParameters,
        )
    except UnsupportedPlanDatasetError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except UnsupportedTargetFormatError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post(
    "/conversion/preview",
    response_model=PreviewResult,
    responses={
        400: {
            "model": ErrorDetailResponse,
            "description": "Unsupported target format",
        },
        404: {
            "model": ErrorDetailResponse,
            "description": "Unsupported dataset fixture id",
        },
    },
)
def preview_conversion(request: PreviewRequest) -> PreviewResult:
    try:
        return run_preview(
            dataset_id=request.datasetId,
            source_format=request.sourceFormat,
            target_format=request.targetFormat,
            confirmed_risks=request.confirmedRisks,
            parameters=request.parameters,
        )
    except UnsupportedPreviewDatasetError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except UnsupportedPreviewConversionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except UnsupportedPreviewTargetFormatError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post(
    "/conversion/convert",
    response_model=ConvertResult,
    responses={
        400: {
            "model": ErrorDetailResponse,
            "description": "Unsupported conversion or missing confirmations",
        },
        404: {
            "model": ErrorDetailResponse,
            "description": "Unsupported dataset fixture id",
        },
    },
)
def convert_dataset(request: ConvertRequest) -> ConvertResult:
    try:
        return run_convert(
            dataset_id=request.datasetId,
            source_format=request.sourceFormat,
            target_format=request.targetFormat,
            confirmed_risks=request.confirmedRisks,
            parameters=request.parameters,
        )
    except UnsupportedPlanDatasetError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except UnsupportedTargetFormatError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MissingConvertRiskConfirmationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except DatumaroRuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except UnsupportedConvertExecutionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
