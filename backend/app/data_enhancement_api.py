from __future__ import annotations

import base64
import binascii
import json
import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Literal
from urllib.parse import quote

import httpx

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/enhancement", tags=["data-enhancement"])

WORKSPACE_DIR = Path(__file__).resolve().parents[1] / "workspace" / "enhancement"
STATIC_EXAMPLES_DIR = Path(__file__).resolve().parent / "enhancement_examples"
UPLOAD_DIR = WORKSPACE_DIR / "uploads"
OUTPUT_DIR = WORKSPACE_DIR / "outputs"
DEMO_DIR = WORKSPACE_DIR / "demo"
EXAMPLE_ASSET_DIR = DEMO_DIR / "examples"
EXAMPLES_FILE = WORKSPACE_DIR / "pedestrian_examples.json"
VIEW_EXAMPLES_FILE = WORKSPACE_DIR / "view_examples.json"
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".svg"}
RASTER_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
PEDESTRIAN_SERVICE_BASE_URL = os.getenv("PEDESTRIAN_SERVICE_BASE_URL", "").strip().rstrip("/")
PEDESTRIAN_SERVICE_TIMEOUT_SECONDS = float(os.getenv("PEDESTRIAN_SERVICE_TIMEOUT_SECONDS", "300"))


class EnhancementImage(BaseModel):
    path: str
    url: str
    name: str


class EnhancementDemoAssets(BaseModel):
    pedestrianInput: EnhancementImage
    pedestrianResult: EnhancementImage
    viewInput: EnhancementImage
    viewResult: EnhancementImage
    demoRoot: str


class PedestrianExample(BaseModel):
    id: str
    label: str
    input: EnhancementImage | None = None
    result: EnhancementImage | None = None
    x: float | None = None
    y: float | None = None


class PedestrianExamplesPayload(BaseModel):
    examples: list[PedestrianExample]


class ViewExample(BaseModel):
    id: str
    label: str
    input: EnhancementImage | None = None
    result: EnhancementImage | None = None


class ViewExamplesPayload(BaseModel):
    examples: list[ViewExample]


class PedestrianGenerateRequest(BaseModel):
    mode: Literal["manual", "coordinate", "batch"] = "manual"
    inputPath: str | None = None
    x: float = Field(default=0.82, ge=0, le=1)
    y: float = Field(default=0.64, ge=0, le=1)
    batchDir: str | None = None


class ViewPrompt(BaseModel):
    prompt: str
    azimuth: str | None = None
    elevation: str | None = None
    distance: str | None = None


class ViewSynthesisRequest(BaseModel):
    inputPath: str | None = None
    batchMode: bool = False
    batchDir: str | None = None
    prompts: list[ViewPrompt] = Field(default_factory=list)


class EnhancementGenerateResponse(BaseModel):
    jobId: str
    status: str
    mode: str
    input: EnhancementImage
    result: EnhancementImage
    outputDir: str
    message: str
    promptCount: int = 0
    batchCount: int = 0


def _ensure_dirs() -> None:
    for directory in [UPLOAD_DIR, OUTPUT_DIR, DEMO_DIR / "pedestrian", DEMO_DIR / "view", EXAMPLE_ASSET_DIR]:
        directory.mkdir(parents=True, exist_ok=True)
    _ensure_svg(DEMO_DIR / "pedestrian" / "input.svg", "输入图像", "点击或输入点位")
    _ensure_svg(DEMO_DIR / "pedestrian" / "result.svg", "生成结果", "行人增强 Demo")
    _ensure_svg(DEMO_DIR / "view" / "input.svg", "输入图像", "原始视角")
    _ensure_svg(DEMO_DIR / "view" / "result.svg", "生成结果", "视角合成 Demo")
    _ensure_static_examples()


def _ensure_static_examples() -> None:
    if not STATIC_EXAMPLES_DIR.exists():
        return
    for source in STATIC_EXAMPLES_DIR.rglob("*"):
        if not source.is_file() or source.suffix.lower() not in IMAGE_SUFFIXES:
            continue
        target = EXAMPLE_ASSET_DIR / source.relative_to(STATIC_EXAMPLES_DIR)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.stat().st_size != source.stat().st_size:
            shutil.copyfile(source, target)


def _ensure_svg(path: Path, title: str, subtitle: str) -> None:
    if path.exists():
        return
    path.write_text(
        f"""<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1280\" height=\"720\" viewBox=\"0 0 1280 720\">
  <defs>
    <linearGradient id=\"sky\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\"><stop offset=\"0\" stop-color=\"#8dc7ef\"/><stop offset=\"1\" stop-color=\"#d7ebfb\"/></linearGradient>
    <linearGradient id=\"road\" x1=\"0\" y1=\"0\" x2=\"1\" y2=\"1\"><stop offset=\"0\" stop-color=\"#3f4c55\"/><stop offset=\"1\" stop-color=\"#6b747c\"/></linearGradient>
  </defs>
  <rect width=\"1280\" height=\"260\" fill=\"url(#sky)\"/>
  <rect y=\"260\" width=\"1280\" height=\"95\" fill=\"#5aa66f\"/>
  <rect y=\"355\" width=\"1280\" height=\"365\" fill=\"#526b73\"/>
  <polygon points=\"470,310 810,310 1035,720 245,720\" fill=\"url(#road)\"/>
  <line x1=\"565\" y1=\"335\" x2=\"485\" y2=\"720\" stroke=\"#eaf2f7\" stroke-width=\"5\" opacity=\".82\"/>
  <line x1=\"715\" y1=\"335\" x2=\"795\" y2=\"720\" stroke=\"#eaf2f7\" stroke-width=\"5\" opacity=\".82\"/>
  <line x1=\"640\" y1=\"360\" x2=\"640\" y2=\"690\" stroke=\"#f8fbff\" stroke-width=\"7\" stroke-dasharray=\"70 35\" opacity=\".9\"/>
  <g opacity=\".7\" fill=\"#4d7897\"><rect x=\"150\" y=\"185\" width=\"50\" height=\"95\"/><rect x=\"215\" y=\"145\" width=\"58\" height=\"135\"/><rect x=\"288\" y=\"205\" width=\"58\" height=\"75\"/><rect x=\"995\" y=\"160\" width=\"65\" height=\"120\"/></g>
  <text x=\"48\" y=\"64\" fill=\"#10234d\" font-size=\"34\" font-family=\"Arial, sans-serif\" font-weight=\"700\">{title}</text>
  <text x=\"48\" y=\"108\" fill=\"#31557f\" font-size=\"24\" font-family=\"Arial, sans-serif\">{subtitle}</text>
</svg>
""",
        encoding="utf-8",
    )


def _relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(WORKSPACE_DIR.resolve()).as_posix()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="文件不在数据扩展增强工作目录内。") from exc


def _image(path: Path) -> EnhancementImage:
    rel = _relative(path)
    return EnhancementImage(path=str(path), url=f"/api/enhancement/files/{quote(rel)}", name=path.name)


def _read_static_manifest(name: str) -> list[dict[str, object]]:
    path = STATIC_EXAMPLES_DIR / name
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    examples = data.get("examples", [])
    return examples if isinstance(examples, list) else []


def _static_example_image(relative_path: object) -> EnhancementImage | None:
    if not isinstance(relative_path, str) or not relative_path:
        return None
    path = (EXAMPLE_ASSET_DIR / relative_path).resolve()
    try:
        path.relative_to(EXAMPLE_ASSET_DIR.resolve())
    except ValueError:
        return None
    if not path.exists() or not path.is_file() or path.suffix.lower() not in IMAGE_SUFFIXES:
        return None
    return _image(path)


def _resolve_workspace_path(relative_path: str | None) -> Path | None:
    if not relative_path:
        return None
    path = Path(relative_path)
    if not path.is_absolute():
        path = WORKSPACE_DIR / relative_path
    try:
        path.resolve().relative_to(WORKSPACE_DIR.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="仅支持访问数据扩展增强工作目录内的文件。") from exc
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail=f"图像不存在：{relative_path}")
    return path


def _first_image(directory: Path, fallback: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    images = sorted(path for path in directory.iterdir() if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES)
    return images[0] if images else fallback


def _count_images(directory: str | None) -> int:
    if not directory:
        return 0
    root = Path(directory)
    if not root.exists() or not root.is_dir():
        return 0
    return sum(1 for path in root.rglob("*") if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES)


def _copy_result(kind: str, source: Path | None, preferred_demo: Path) -> tuple[str, Path, Path]:
    job_id = f"{kind}-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8]}"
    output_dir = OUTPUT_DIR / job_id
    output_dir.mkdir(parents=True, exist_ok=True)
    input_path = source or _first_image(DEMO_DIR / kind, DEMO_DIR / kind / "input.svg")
    demo_result = _first_image(DEMO_DIR / kind / "results", preferred_demo)
    result_source = demo_result if demo_result.exists() else input_path
    result_path = output_dir / f"result{result_source.suffix.lower() or '.svg'}"
    input_copy = output_dir / f"input{input_path.suffix.lower() or '.svg'}"
    shutil.copyfile(input_path, input_copy)
    shutil.copyfile(result_source, result_path)
    return job_id, input_copy, result_path


def _write_job_manifest(output_dir: Path, payload: dict[str, object]) -> None:
    (output_dir / "manifest.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _default_pedestrian_examples() -> list[PedestrianExample]:
    examples: list[PedestrianExample] = []
    for index, item in enumerate(_read_static_manifest("pedestrian_examples.json"), start=1):
        examples.append(PedestrianExample(
            id=str(item.get("id") or f"ped-example-{index}"),
            label=str(item.get("label") or f"示例 {index}"),
            input=_static_example_image(item.get("input")),
            result=_static_example_image(item.get("result")),
            x=item.get("x") if isinstance(item.get("x"), (int, float)) else None,
            y=item.get("y") if isinstance(item.get("y"), (int, float)) else None,
        ))
    return examples or [PedestrianExample(id=f"ped-example-{index}", label=f"示例 {index}") for index in range(1, 7)]


def _read_pedestrian_examples() -> list[PedestrianExample]:
    _ensure_dirs()
    if not EXAMPLES_FILE.exists():
        return _default_pedestrian_examples()
    try:
        data = json.loads(EXAMPLES_FILE.read_text(encoding="utf-8"))
        loaded = [PedestrianExample(**item) for item in data.get("examples", [])]
    except Exception:
        return _default_pedestrian_examples()
    by_id = {item.id: item for item in loaded}
    return [by_id.get(item.id, item) for item in _default_pedestrian_examples()]


def _write_pedestrian_examples(examples: list[PedestrianExample]) -> None:
    _ensure_dirs()
    EXAMPLES_FILE.write_text(
        json.dumps({"examples": [item.model_dump() for item in examples]}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _default_view_examples() -> list[ViewExample]:
    examples: list[ViewExample] = []
    for index, item in enumerate(_read_static_manifest("view_examples.json"), start=1):
        examples.append(ViewExample(
            id=str(item.get("id") or f"view-example-{index}"),
            label=str(item.get("label") or f"示例 {index}"),
            input=_static_example_image(item.get("input")),
            result=_static_example_image(item.get("result")),
        ))
    return examples or [ViewExample(id=f"view-example-{index}", label=f"示例 {index}") for index in range(1, 8)]


def _read_view_examples() -> list[ViewExample]:
    _ensure_dirs()
    if not VIEW_EXAMPLES_FILE.exists():
        return _default_view_examples()
    try:
        data = json.loads(VIEW_EXAMPLES_FILE.read_text(encoding="utf-8"))
        loaded = [ViewExample(**item) for item in data.get("examples", [])]
    except Exception:
        return _default_view_examples()
    by_id = {item.id: item for item in loaded}
    return [by_id.get(item.id, item) for item in _default_view_examples()]


def _write_view_examples(examples: list[ViewExample]) -> None:
    _ensure_dirs()
    VIEW_EXAMPLES_FILE.write_text(
        json.dumps({"examples": [item.model_dump() for item in examples]}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


@router.get("/demo-assets", response_model=EnhancementDemoAssets)
def get_demo_assets() -> EnhancementDemoAssets:
    _ensure_dirs()
    pedestrian_example = _default_pedestrian_examples()[0]
    view_example = _default_view_examples()[0]
    pedestrian_input = Path(pedestrian_example.input.path) if pedestrian_example.input else _first_image(DEMO_DIR / "pedestrian" / "inputs", DEMO_DIR / "pedestrian" / "input.svg")
    pedestrian_result = Path(pedestrian_example.result.path) if pedestrian_example.result else _first_image(DEMO_DIR / "pedestrian" / "results", DEMO_DIR / "pedestrian" / "result.svg")
    view_input = Path(view_example.input.path) if view_example.input else _first_image(DEMO_DIR / "view" / "inputs", DEMO_DIR / "view" / "input.svg")
    view_result = Path(view_example.result.path) if view_example.result else _first_image(DEMO_DIR / "view" / "results", DEMO_DIR / "view" / "result.svg")
    return EnhancementDemoAssets(
        pedestrianInput=_image(pedestrian_input),
        pedestrianResult=_image(pedestrian_result),
        viewInput=_image(view_input),
        viewResult=_image(view_result),
        demoRoot=str(DEMO_DIR),
    )


@router.get("/pedestrian/examples", response_model=PedestrianExamplesPayload)
def get_pedestrian_examples() -> PedestrianExamplesPayload:
    return PedestrianExamplesPayload(examples=_read_pedestrian_examples())


@router.put("/pedestrian/examples", response_model=PedestrianExamplesPayload)
def save_pedestrian_examples(payload: PedestrianExamplesPayload) -> PedestrianExamplesPayload:
    existing = {item.id: item for item in payload.examples}
    examples = [existing.get(item.id, item) for item in _default_pedestrian_examples()]
    _write_pedestrian_examples(examples)
    return PedestrianExamplesPayload(examples=examples)


@router.get("/view-synthesis/examples", response_model=ViewExamplesPayload)
def get_view_examples() -> ViewExamplesPayload:
    return ViewExamplesPayload(examples=_read_view_examples())


@router.put("/view-synthesis/examples", response_model=ViewExamplesPayload)
def save_view_examples(payload: ViewExamplesPayload) -> ViewExamplesPayload:
    existing = {item.id: item for item in payload.examples}
    examples = [existing.get(item.id, item) for item in _default_view_examples()]
    _write_view_examples(examples)
    return ViewExamplesPayload(examples=examples)


@router.post("/upload", response_model=EnhancementImage)
def upload_enhancement_image(file: UploadFile = File(...)) -> EnhancementImage:
    _ensure_dirs()
    suffix = Path(file.filename or "image").suffix.lower()
    if suffix not in IMAGE_SUFFIXES:
        raise HTTPException(status_code=400, detail="仅支持图片文件上传。")
    target = UPLOAD_DIR / f"{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8]}{suffix}"
    with target.open("wb") as fh:
        shutil.copyfileobj(file.file, fh)
    return _image(target)


@router.post("/pedestrian/generate", response_model=EnhancementGenerateResponse)
def generate_pedestrian(request: PedestrianGenerateRequest) -> EnhancementGenerateResponse:
    _ensure_dirs()
    source = _resolve_workspace_path(request.inputPath)
    batch_count = _count_images(request.batchDir) if request.mode == "batch" else 1
    service_pos = _service_pos(request.x, request.y)
    service_configured = bool(PEDESTRIAN_SERVICE_BASE_URL)
    can_call_service = source is not None and source.suffix.lower() in RASTER_IMAGE_SUFFIXES and request.mode != "batch"
    if can_call_service and service_configured:
        job_id, input_copy, result_path = _run_pedestrian_service(source, request.x, request.y)
        message = f"\u70b9\u4f4d\u884c\u4eba\u751f\u6210\u5df2\u5b8c\u6210\uff0c\u670d\u52a1\u5750\u6807\uff1a{service_pos}\u3002"
    elif can_call_service:
        job_id, input_copy, result_path = _copy_result("pedestrian", source, DEMO_DIR / "pedestrian" / "result.svg")
        message = "\u70b9\u4f4d\u884c\u4eba\u751f\u6210 demo \u5df2\u5b8c\u6210\uff1b\u914d\u7f6e PEDESTRIAN_SERVICE_BASE_URL \u540e\u5c06\u8c03\u7528\u771f\u5b9e /predict \u670d\u52a1\u3002"
    else:
        job_id, input_copy, result_path = _copy_result("pedestrian", source, DEMO_DIR / "pedestrian" / "result.svg")
        message = "\u70b9\u4f4d\u884c\u4eba\u751f\u6210 demo \u5df2\u5b8c\u6210\uff0c\u4e0a\u4f20 JPG/PNG/WebP/BMP \u5355\u56fe\u540e\u5c06\u8c03\u7528\u771f\u5b9e\u670d\u52a1\u3002"
    output_dir = result_path.parent
    _write_job_manifest(output_dir, {
        "jobId": job_id,
        "type": "pedestrian",
        "mode": request.mode,
        "x": request.x,
        "y": request.y,
        "servicePos": service_pos,
        "serviceBaseUrl": PEDESTRIAN_SERVICE_BASE_URL if source is not None and service_configured else None,
        "serviceConfigured": service_configured,
        "batchDir": request.batchDir,
        "batchCount": batch_count,
        "createdAt": datetime.now().isoformat(timespec="seconds"),
    })
    return EnhancementGenerateResponse(
        jobId=job_id,
        status="completed",
        mode=request.mode,
        input=_image(input_copy),
        result=_image(result_path),
        outputDir=str(output_dir),
        message=message,
        batchCount=batch_count,
    )


def _service_pos(x: float, y: float) -> list[int]:
    return [
        max(0, min(1000, int(round(x * 1000)))),
        max(0, min(1000, int(round(y * 1000)))),
    ]


def _run_pedestrian_service(source: Path, x: float, y: float) -> tuple[str, Path, Path]:
    job_id = f"pedestrian-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8]}"
    output_dir = OUTPUT_DIR / job_id
    output_dir.mkdir(parents=True, exist_ok=True)
    input_copy = output_dir / f"input{source.suffix.lower() or '.jpg'}"
    result_path = output_dir / "result.jpg"
    shutil.copyfile(source, input_copy)

    payload = {
        "image_base64": base64.b64encode(source.read_bytes()).decode("utf-8"),
        "pos": _service_pos(x, y),
    }
    try:
        response = httpx.post(f"{PEDESTRIAN_SERVICE_BASE_URL}/predict", json=payload, timeout=PEDESTRIAN_SERVICE_TIMEOUT_SECONDS)
        response.raise_for_status()
        result_base64 = response.json().get("result")
        if not isinstance(result_base64, str) or not result_base64:
            raise ValueError("service response missing result")
        if result_base64.startswith("data:") and "," in result_base64:
            result_base64 = result_base64.split(",", 1)[1]
        result_path.write_bytes(base64.b64decode(result_base64))
    except (httpx.HTTPError, ValueError, KeyError, binascii.Error) as exc:
        raise HTTPException(status_code=502, detail=f"\u70b9\u4f4d\u884c\u4eba\u751f\u6210\u670d\u52a1\u8c03\u7528\u5931\u8d25\uff1a{exc}") from exc
    return job_id, input_copy, result_path


@router.post("/view-synthesis/generate", response_model=EnhancementGenerateResponse)
def generate_view_synthesis(request: ViewSynthesisRequest) -> EnhancementGenerateResponse:
    _ensure_dirs()
    source = _resolve_workspace_path(request.inputPath)
    job_id, input_copy, result_path = _copy_result("view", source, DEMO_DIR / "view" / "result.svg")
    output_dir = result_path.parent
    batch_count = _count_images(request.batchDir) if request.batchMode else 1
    _write_job_manifest(output_dir, {
        "jobId": job_id,
        "type": "view-synthesis",
        "batchMode": request.batchMode,
        "batchDir": request.batchDir,
        "promptCount": len(request.prompts),
        "prompts": [prompt.model_dump() for prompt in request.prompts],
        "batchCount": batch_count,
        "createdAt": datetime.now().isoformat(timespec="seconds"),
    })
    return EnhancementGenerateResponse(
        jobId=job_id,
        status="completed",
        mode="batch" if request.batchMode else "single",
        input=_image(input_copy),
        result=_image(result_path),
        outputDir=str(output_dir),
        message="视角合成 demo 已完成，结果来自 demo 生成图或输入图复制。",
        promptCount=len(request.prompts),
        batchCount=batch_count,
    )


@router.get("/files/{relative_path:path}")
def get_enhancement_file(relative_path: str) -> FileResponse:
    _ensure_dirs()
    path = (WORKSPACE_DIR / relative_path).resolve()
    try:
        path.relative_to(WORKSPACE_DIR.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="非法文件路径。") from exc
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail=f"文件不存在：{relative_path}")
    return FileResponse(path)
