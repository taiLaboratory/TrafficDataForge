# TrafficDataForge

![Status](https://img.shields.io/badge/status-MVP-blue)
![Frontend](https://img.shields.io/badge/frontend-React%20%2B%20Vite-61dafb)
![Backend](https://img.shields.io/badge/backend-FastAPI-009688)
![DataEval](https://img.shields.io/badge/DataEval-30%20operators-orange)
![License](https://img.shields.io/badge/license-research-lightgrey)

TrafficDataForge is a traffic data governance platform for dataset discovery, ingestion, format conversion, quality evaluation, and data enhancement.

200+ traffic datasets · DataEval quality evaluation · 3 dimensions · 17 indicators · 30 operators · Datumaro conversion · DeepSeek-assisted custom conversion · pedestrian generation demo

[English](README.en.md) | [中文](README.zh.md)

---

## Overview

TrafficDataForge turns scattered traffic data files and ad hoc processing scripts into manageable, evaluable, reusable, and traceable traffic data assets.

The platform focuses on the full lifecycle of traffic data assets:

- public traffic dataset discovery
- dataset ingestion and structure parsing
- standard format conversion
- custom conversion with LLM-assisted script generation
- data quality evaluation with DataEval
- operator management
- pedestrian generation and data enhancement demos
- asset traceability and future quality feedback loops

This repository is currently a demonstrable MVP rather than a production-ready data governance system.

---

## Why This Exists

| Without TrafficDataForge | With TrafficDataForge |
| --- | --- |
| Scattered traffic datasets | Searchable traffic data asset repository |
| Manual format inspection | Dataset ingestion, parsing, and format detection |
| One-off conversion scripts | Standard Datumaro conversion and reusable custom templates |
| Quality judged manually | DataEval scoring, risk levels, indicators, and reports |
| Hard-to-track processing history | Task records, outputs, reports, and asset traces |
| Long-tail samples are hard to supplement | Pedestrian generation demo and planned multi-view enhancement |

---

## Core Capabilities

| Capability | Status | Notes |
| --- | --- | --- |
| Traffic dataset discovery | Supported | 200+ public traffic datasets |
| Dataset ingestion | Supported | Archive upload, local path registration, directory tree, and sample preview |
| Standard conversion | Supported | Datumaro-based conversion for COCO, YOLO, VOC, CVAT, LabelMe, Datumaro, and more |
| Custom conversion | Supported | DeepSeek-assisted conversion plan and Python script generation |
| Script safety checks | Supported | Python AST checks, small-sample execution, and output validation |
| DataEval quality evaluation | MVP supported | 3 dimensions, 17 indicators, and 30 detection operators |
| Operator management | Partially supported | Operator list, coverage view, and registered operator display |
| Pedestrian generation | Demo/adapted | Supports external `/predict` service; demo fallback is included |
| Multi-view synthesis | Planned | Page and parameter design exist; real model service is future work |
| Asset writeback loop | Planned | Quality result writeback and version tracing remain future work |

---

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd <repository-name>
```

### 2. Install backend dependencies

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

### 3. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

---

## Start Services

### Main backend

```bash
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

### DataEval service

```bash
cd dataEval
python -m uvicorn dataeval.api.app:app --host 127.0.0.1 --port 8010
```

### Frontend

```bash
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open:

```text
http://127.0.0.1:5173/
```

---

## Service Checks

```text
http://127.0.0.1:8000/api/health
http://127.0.0.1:8010/api/health
http://127.0.0.1:5173/
```

---

## Optional Configuration

### DeepSeek

Custom conversion requires DeepSeek or an OpenAI-compatible model service.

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

### Pedestrian Generation Service

The real pedestrian generation service is optional. If it is not configured, the platform still starts and returns demo results.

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

The external service contract is:

```http
POST /predict
```

```json
{
  "image_base64": "base64-encoded image",
  "pos": [500, 600]
}
```

Environment variables must be set before starting the main backend. If the pedestrian generation service configuration changes, restart the main backend.

---

## Repository Layout

```text
TrafficDataForge/
├── README.md
├── README.en.md
├── README.zh.md
├── report.md
├── report.en.md
├── backend/
│   ├── app/
│   │   ├── enhancement_examples/
│   │   ├── public_datasets.json
│   │   └── ...
│   └── requirements.txt
├── dataEval/
│   ├── dataeval/
│   ├── runtime/
│   └── scripts/
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
├── docs/
├── images/
└── scripts/
```

---

## DataEval Evaluation System

DataEval currently provides:

| Dimension | Indicators | Operators |
| --- | ---: | ---: |
| Documentation indicators | 4 | 4 |
| Data quality indicators | 8 | 16 |
| Model application indicators | 5 | 10 |
| Total | 17 | 30 |

The current evaluation main path is Manifest + CSV structured data. JSON, GeoJSON, YOLO, COCO, image, video, and custom directory auto-profiling still require further work.

---

## What This Repository Does Not Do Yet

- It is not a production-grade multi-user data governance platform.
- It does not fully automate Manifest generation for every dataset type.
- It does not yet write DataEval quality results back into the main asset repository.
- It does not provide production-grade custom script sandboxing.
- It does not yet include a real multi-view synthesis model service.
- It does not replace manual review for dataset quality and conversion correctness.

---

## Roadmap

### Phase 1: MVP Foundation

- Public traffic dataset repository
- Dataset ingestion and preview
- Datumaro-based standard conversion
- DeepSeek-assisted custom conversion
- DataEval service integration
- Pedestrian generation demo

### Phase 2: Quality Loop

- Automatic Manifest generation
- Quality result writeback
- Issue sample lists
- Governance recommendations
- Re-evaluation comparison
- Version and lineage tracking

### Phase 3: Productionization

- Task queue and progress tracking
- Strong sandbox for custom conversion
- Batch enhancement management
- Real multi-view synthesis service
- Deployment and operations hardening

---

## References

- Datumaro: https://github.com/open-edge-platform/datumaro
- FastAPI: https://fastapi.tiangolo.com/
- Vite: https://vite.dev/
- Qwen-Image-Edit: https://github.com/QwenLM/Qwen-Image
- Qwen-Image-Edit-Multiple-Angles-LoRA: https://huggingface.co/Fonedo/Qwen-Image-Edit-2511-Multiple-Angles-LoRA
