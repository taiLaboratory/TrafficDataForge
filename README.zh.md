# TrafficDataForge 交通数据平台

TrafficDataForge 是面向交通数据资产治理、数据集接入、格式转换、质量评估和数据扩展增强的技术平台。平台围绕交通数据从分散文件和临时脚本到可管理、可评估、可复用、可追溯数据资产的过程建设，支持公开数据资产检索、数据集接入、标准格式转换、自定义转换、质量评估和数据增强等能力。

## 主要能力

- 公开交通数据资产检索、筛选、统计和导入，累计收集200+交通领域数据集
- 数据集压缩包上传、本地路径登记、目录结构解析和样本预览
- 基于 Datumaro 的标准格式转换，支持 COCO、YOLO、CVAT、LabelMe、Datumaro 等常见格式
- 基于 DeepSeek 的自定义转换方案和脚本辅助生成
- 转换脚本安全检查、小样本执行和输出校验
- DataEval 数据质量评估服务，支持 3 类维度、17 项指标、30 个检测算子
- 数据集管理、自动化评估、评估结果和算子管理页面集成
- 点位行人生成服务适配，以及多视角合成等增强能力规划

## 技术栈

- Frontend: React, Vite, TypeScript
- Backend: FastAPI, Uvicorn, Pydantic
- Standard Conversion: Datumaro
- Custom Conversion: DeepSeek API, Python AST security checks
- Quality Evaluation: DataEval, SQLite
- Data Enhancement: external pedestrian generation service adapter

## 安装与启动

### 1. 准备环境

请先安装：

- Python 3.11+
- Node.js 20.19+ 或 22.12+
- npm

进入项目根目录：

```bash
cd <project-root>
```

### 2. 安装 Python 依赖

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

### 3. 安装前端依赖

```bash
cd frontend
npm install
cd ..
```

### 4. 可选：初始化 DataEval 示例数据

如果希望质量评估页面启动后有示例数据，可以执行。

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

### 5. 启动主后端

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

### 6. 启动 DataEval 服务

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

### 7. 启动前端

```bash
cd <project-root>/frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Windows PowerShell 也可以写成：

```powershell
cd <project-root>\frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

访问：

```text
http://127.0.0.1:5173/
```

## 服务检查

```text
http://127.0.0.1:8000/api/health
http://127.0.0.1:8010/api/health
http://127.0.0.1:5173/
```

## 可选配置

自定义转换需要 DeepSeek 访问配置：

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

点位行人生成真实服务为可选配置。未配置时平台仍可启动，点位行人生成会返回演示结果；配置后，主后端会调用外部服务的 `/predict` 接口。

环境变量需在启动主后端前设置；如果修改点位行人生成服务配置，需要重启主后端后生效。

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

外部服务契约：

```http
POST /predict
```

请求体：

```json
{
  "image_base64": "base64-encoded image",
  "pos": [500, 600]
}
```

返回体：

```json
{
  "result": "base64-encoded result image"
}
```

前端点选坐标为 0-1 范围，主后端会转换为 0-1000 的整数坐标。只有上传 JPG、JPEG、PNG、WebP 或 BMP 单图，且请求模式不是批量模式时，才会调用真实服务。

默认情况下，平台会在项目目录下自动创建本地工作区，不需要手动配置工作区路径。

## 当前状态

当前项目为可演示 MVP，已具备数据资产检索、数据集接入、标准转换、自定义转换、质量评估页面集成和点位行人生成适配能力。大规模任务队列、质量结果回写资产库、Manifest 自动生成、复评追溯、真实视角合成服务接入等能力仍在后续规划中。

## 参考

- Datumaro: https://github.com/open-edge-platform/datumaro
- FastAPI: https://fastapi.tiangolo.com/
- Vite: https://vite.dev/
- Qwen-Image-Edit：https://github.com/QwenLM/Qwen-Image
- Qwen-Image-Edit-Multiple-Angles-LoRA：https://huggingface.co/Fonedo/Qwen-Image-Edit-2511-Multiple-Angles-LoRA
