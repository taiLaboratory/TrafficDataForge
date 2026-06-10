# TrafficDataForge Traffic Data Platform

TrafficDataForge is a technical platform for traffic data asset governance, dataset ingestion, format conversion, quality evaluation, and data enhancement. It is designed to help transform scattered traffic data files and ad hoc scripts into manageable, evaluable, reusable, and traceable data assets.

The platform currently supports public traffic dataset discovery, dataset ingestion, standard format conversion, custom conversion, DataEval quality evaluation, and data enhancement workflows.

## Key Features

- Public traffic dataset search, filtering, statistics, and import, Collected over 200 transportation-domain datasets
- Dataset archive upload, local path registration, directory parsing, and sample preview
- Standard format conversion based on Datumaro, including common formats such as COCO, YOLO, CVAT, LabelMe, and Datumaro
- DeepSeek-assisted custom conversion plan and script generation
- Conversion script security checks, small-sample execution, and output validation
- DataEval quality evaluation service with 3 dimensions, 17 indicators, and 30 detection operators
- Integrated pages for dataset management, automated evaluation, evaluation results, and operator management
- Pedestrian generation service adapter, with multi-view synthesis and other enhancement capabilities planned

## Tech Stack

- Frontend: React, Vite, TypeScript
- Backend: FastAPI, Uvicorn, Pydantic
- Standard Conversion: Datumaro
- Custom Conversion: DeepSeek API, Python AST security checks
- Quality Evaluation: DataEval, SQLite
- Data Enhancement: external pedestrian generation service adapter

## Installation and Startup

### 1. Prepare the Environment

Install the following dependencies first:

- Python 3.11+
- Node.js 20.19+ or 22.12+
- npm

Enter the project root:

```bash
cd <project-root>
```

### 2. Install Python Dependencies

Windows PowerShell:

```powershell
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt

cd dataEval
python -m pip install -e .
cd ..
```

Linux / macOS:

```bash
python3 -m pip install --upgrade pip
python3 -m pip install -r backend/requirements.txt

cd dataEval
python3 -m pip install -e .
cd ..
```

### 3. Install Frontend Dependencies

```bash
cd frontend
npm install
cd ..
```

### 4. Optional: Initialize DataEval Demo Data

Run this step if you want the quality evaluation pages to show demo data after startup.

Windows PowerShell:

```powershell
cd dataEval
python scripts\init_demo_db.py
cd ..
```

Linux / macOS:

```bash
cd dataEval
python3 scripts/init_demo_db.py
cd ..
```

### 5. Start the Main Backend

Windows PowerShell:

```powershell
cd <project-root>
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Linux / macOS:

```bash
cd <project-root>
python3 -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

### 6. Start the DataEval Service

Windows PowerShell:

```powershell
cd <project-root>\dataEval
python -m uvicorn dataeval.api.app:app --host 127.0.0.1 --port 8010
```

Linux / macOS:

```bash
cd <project-root>/dataEval
python3 -m uvicorn dataeval.api.app:app --host 127.0.0.1 --port 8010
```

### 7. Start the Frontend

```bash
cd <project-root>/frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Windows PowerShell:

```powershell
cd <project-root>\frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open:

```text
http://127.0.0.1:5173/
```

## Service Checks

```text
http://127.0.0.1:8000/api/health
http://127.0.0.1:8010/api/health
http://127.0.0.1:5173/
```

## Optional Configuration

Custom conversion requires DeepSeek access configuration.

Windows PowerShell:

```powershell
$env:DEEPSEEK_API_KEY="<your-api-key>"
$env:DEEPSEEK_BASE_URL="https://api.deepseek.com"
$env:DEEPSEEK_MODEL="deepseek-v4-flash"
```

Linux / macOS:

```bash
export DEEPSEEK_API_KEY="<your-api-key>"
export DEEPSEEK_BASE_URL="https://api.deepseek.com"
export DEEPSEEK_MODEL="deepseek-v4-flash"
```

The real pedestrian generation service is optional. If it is not configured, the platform can still start and the pedestrian generation workflow returns demo results. If it is configured, the main backend calls the external service's `/predict` endpoint.

Set these environment variables before starting the main backend. If you change the pedestrian generation service configuration, restart the main backend for the changes to take effect.

Windows PowerShell:

```powershell
$env:PEDESTRIAN_SERVICE_BASE_URL="http://<host>:<port>"
$env:PEDESTRIAN_SERVICE_TIMEOUT_SECONDS="300"
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Linux / macOS:

```bash
export PEDESTRIAN_SERVICE_BASE_URL="http://<host>:<port>"
export PEDESTRIAN_SERVICE_TIMEOUT_SECONDS="300"
python3 -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

External service contract:

```http
POST /predict
```

Request body:

```json
{
  "image_base64": "base64-encoded image",
  "pos": [500, 600]
}
```

Response body:

```json
{
  "result": "base64-encoded result image"
}
```

The frontend point selection coordinates are in the 0-1 range. The main backend converts them into integer coordinates in the 0-1000 range. The real external service is called only for single-image JPG, JPEG, PNG, WebP, or BMP uploads when the request is not in batch mode.

By default, the platform automatically creates a local workspace under the project directory. Manual workspace path configuration is not required.

## Current Status

This project is currently a demonstrable MVP. It supports public data asset discovery, dataset ingestion, standard conversion, custom conversion, quality evaluation page integration, and pedestrian generation service adaptation.

Large-scale task queues, quality result writeback to the asset repository, automatic Manifest generation, re-evaluation tracing, and real multi-view synthesis service integration are still planned for future work.

## References

- Datumaro: https://github.com/open-edge-platform/datumaro
- FastAPI: https://fastapi.tiangolo.com/
- Vite: https://vite.dev/
- Qwen-Image-Edit: https://github.com/QwenLM/Qwen-Image
- Qwen-Image-Edit-Multiple-Angles-LoRA: https://huggingface.co/Fonedo/Qwen-Image-Edit-2511-Multiple-Angles-LoRA
