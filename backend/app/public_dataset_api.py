from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import Response

from app.public_datasets import (
    build_template_csv,
    get_public_dataset,
    get_public_dataset_stats,
    import_public_dataset_file,
    search_public_datasets,
)

router = APIRouter(prefix="/api/public-datasets", tags=["public-datasets"])


@router.get("")
def list_public_datasets(
    q: str | None = None,
    businessCategory: str | None = None,
    primaryCategory: str | None = None,
    dataModal: str | None = None,
    taskTypes: str | None = None,
    trafficScenario: str | None = None,
    formats: str | None = None,
    commercialUse: str | None = None,
    recommendation: str | None = None,
    scaleLevel: str | None = None,
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=10, ge=1, le=100),
    sort: str = "recommendation",
):
    filters = {
        "q": q,
        "businessCategory": businessCategory,
        "primaryCategory": primaryCategory,
        "dataModal": dataModal,
        "taskTypes": taskTypes,
        "trafficScenario": trafficScenario,
        "formats": formats,
        "commercialUse": commercialUse,
        "recommendation": recommendation,
        "scaleLevel": scaleLevel,
    }
    return search_public_datasets(filters, page, pageSize, sort)


@router.get("/stats")
def public_dataset_stats():
    return get_public_dataset_stats()


@router.get("/template")
def download_public_dataset_template():
    return Response(
        content=build_template_csv(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=public_dataset_template.csv"},
    )


@router.post("/import")
async def import_public_dataset_table(file: UploadFile = File(...)):
    content = await file.read()
    try:
        result = import_public_dataset_file(file.filename or "public_datasets.csv", content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"表格导入失败：{exc}") from exc
    return {**result, "stats": get_public_dataset_stats()}


@router.get("/{dataset_id}")
def public_dataset_detail(dataset_id: str):
    item = get_public_dataset(dataset_id)
    if not item:
        raise HTTPException(status_code=404, detail="Public dataset not found")
    return item
