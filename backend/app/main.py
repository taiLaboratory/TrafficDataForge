from __future__ import annotations

from fastapi import FastAPI

from app.api import router
from app.custom_convert_api import router as custom_convert_router
from app.data_enhancement_api import router as data_enhancement_router
from app.public_dataset_api import router as public_dataset_router

app = FastAPI(title="Datumaro Conversion Workbench")
app.include_router(router)
app.include_router(custom_convert_router)
app.include_router(data_enhancement_router)
app.include_router(public_dataset_router)
