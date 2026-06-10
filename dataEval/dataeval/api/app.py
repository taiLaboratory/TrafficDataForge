from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from dataeval.services.evaluation_service import (
    evaluate_and_store,
    load_dataset_manifest_payload,
    load_dataset_profile_payload,
    platform_payload,
    sync_operator_registry,
)
from dataeval.storage import repository
from dataeval.storage.database import DEFAULT_DB_PATH, connect, initialize, resolve_db_path


class EvaluationRequest(BaseModel):
    manifest_path: str
    operator_ids: list[str] | None = None


def create_app(db_path: str | Path = DEFAULT_DB_PATH) -> FastAPI:
    app = FastAPI(title="dataEval 数据集质量评估平台", version="0.1.0")
    project_root = Path(__file__).resolve().parents[2]
    frontend_dir = project_root / "frontend"
    reports_dir = project_root / "reports"
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @contextmanager
    def get_conn():
        conn = connect(db_path)
        try:
            initialize(conn)
            yield conn
        finally:
            conn.close()

    @app.get("/api/health")
    def health():
        with get_conn() as conn:
            sync_operator_registry(conn)
            counts = {
                "datasets": conn.execute("SELECT COUNT(*) FROM datasets").fetchone()[0],
                "operators": conn.execute("SELECT COUNT(*) FROM operators").fetchone()[0],
                "reports": conn.execute("SELECT COUNT(*) FROM evaluation_reports").fetchone()[0],
                "tasks": conn.execute("SELECT COUNT(*) FROM evaluation_tasks").fetchone()[0],
            }
        return {
            "status": "ok",
            "db_path": str(resolve_db_path(db_path)),
            "counts": counts,
            "ready": counts["datasets"] > 0 and counts["operators"] > 0,
        }

    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse(url="/frontend/")

    @app.get("/api/platform")
    def platform():
        with get_conn() as conn:
            sync_operator_registry(conn)
            payload = platform_payload(conn)
        return payload

    @app.get("/api/datasets")
    def datasets():
        with get_conn() as conn:
            return {"items": repository.list_datasets(conn)}

    @app.get("/api/datasets/{dataset_id}/manifest")
    def dataset_manifest(dataset_id: str):
        with get_conn() as conn:
            try:
                return load_dataset_manifest_payload(conn, dataset_id)
            except LookupError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/datasets/{dataset_id}/scan-profile")
    def dataset_scan_profile(dataset_id: str):
        with get_conn() as conn:
            try:
                return load_dataset_profile_payload(conn, dataset_id)
            except LookupError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/reports")
    def reports():
        with get_conn() as conn:
            return {"items": repository.list_reports(conn)}

    @app.get("/api/reports/latest")
    def latest_report():
        with get_conn() as conn:
            report = repository.latest_report(conn)
        if report is None:
            raise HTTPException(status_code=404, detail="暂无评估报告")
        return report

    @app.get("/api/reports/{report_id}")
    def report_detail(report_id: int):
        with get_conn() as conn:
            report = repository.get_report(conn, report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="评估报告不存在")
        return report

    @app.get("/api/tasks")
    def tasks():
        with get_conn() as conn:
            return {"items": repository.list_tasks(conn)}

    @app.get("/api/operators")
    def operators():
        with get_conn() as conn:
            sync_operator_registry(conn)
            return {"items": repository.list_operators(conn)}

    @app.post("/api/evaluations")
    def run_evaluation(request: EvaluationRequest):
        manifest_path = Path(request.manifest_path)
        if not manifest_path.exists():
            raise HTTPException(status_code=400, detail="manifest_path 不存在")
        with get_conn() as conn:
            report = evaluate_and_store(conn, manifest_path, operator_ids=request.operator_ids)
        return report

    if reports_dir.exists():
        app.mount("/reports", StaticFiles(directory=reports_dir), name="reports")
    if frontend_dir.exists():
        app.mount("/frontend", StaticFiles(directory=frontend_dir, html=True), name="frontend")

    return app


app = create_app()
