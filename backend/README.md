# TrafficDataForge Backend

`backend` 是 TrafficDataForge 交通数据平台的主后端服务，基于 FastAPI 构建，负责公开数据资产、数据集接入、标准格式转换、自定义转换和数据扩展增强等平台能力。

## 主要能力

- 公开交通数据资产检索、筛选、统计和详情查询。
- 数据集上传、本地路径登记、目录结构解析和样本预览。
- 基于 Datumaro 的标准格式转换能力。
- 自定义转换方案生成、脚本生成、安全检查、小样本执行和模板管理。
- 数据扩展增强接口，包括点位行人生成服务适配和视角合成演示入口。
- 本地 workspace 管理，用于保存上传文件、转换结果、增强结果和运行缓存。

标准格式转换能力基于开源项目 Datumaro：

```text
https://github.com/open-edge-platform/datumaro
```

## 目录结构

```text
backend/
  app/                         FastAPI 应用源码
    enhancement_examples/      GitHub 版本内置的数据增强示例图
    public_datasets.json       公开交通数据资产清单
  prompts/                     自定义转换相关提示词
  tests/                       后端测试
  requirements.txt             后端依赖
  README_CUSTOM_CONVERT.md     自定义转换说明
```

运行后会自动生成：

```text
backend/workspace/
```

该目录用于保存本地上传数据、转换结果和增强运行结果，属于运行产物，不需要提交到 GitHub。

## 环境要求

- Python 3.10 及以上版本。
- 建议使用 Python 3.11。
- 如需运行标准转换，需安装 `backend/requirements.txt` 中的 Datumaro 依赖。

## 安装依赖

在项目根目录执行：

```bash
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
```

Windows PowerShell 也可以使用：

```powershell
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
```

## 启动服务

在项目根目录执行：

```bash
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

启动后访问：

```text
http://127.0.0.1:8000
```

## 常用检查接口

```text
GET http://127.0.0.1:8000/api/health
GET http://127.0.0.1:8000/api/public-datasets/stats
GET http://127.0.0.1:8000/api/enhancement/pedestrian/examples
GET http://127.0.0.1:8000/api/enhancement/view-synthesis/examples
```

公开数据资产统计接口中，GitHub 版本应返回 `total = 225`。

## 可选配置

### DeepSeek

自定义转换中的方案生成和脚本生成需要配置 DeepSeek 或兼容模型服务。不要把真实 API Key、内网地址或账号信息提交到 GitHub。

Windows PowerShell 示例：

```powershell
$env:DEEPSEEK_API_KEY="<your-api-key>"
$env:DEEPSEEK_BASE_URL="<your-service-url>"
$env:DEEPSEEK_MODEL="<your-model-name>"
```

Linux / macOS 示例：

```bash
export DEEPSEEK_API_KEY="<your-api-key>"
export DEEPSEEK_BASE_URL="<your-service-url>"
export DEEPSEEK_MODEL="<your-model-name>"
```

未配置时，平台仍可启动，但 AI 辅助生成能力可能不可用。

### 点位行人生成服务

点位行人生成真实效果依赖外部 `/predict` 服务。未配置时，平台仍可启动，并使用演示或本地复制结果逻辑。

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

启动主后端前配置：

```bash
export PEDESTRIAN_SERVICE_BASE_URL="http://your-service-host:port"
export PEDESTRIAN_SERVICE_TIMEOUT_SECONDS="300"
```

Windows PowerShell：

```powershell
$env:PEDESTRIAN_SERVICE_BASE_URL="http://your-service-host:port"
$env:PEDESTRIAN_SERVICE_TIMEOUT_SECONDS="300"
```

只有满足以下条件时才会调用真实服务：

- 输入是上传后的真实图片文件。
- 图片后缀是 `.jpg`、`.jpeg`、`.png`、`.webp` 或 `.bmp`。
- 请求模式不是批量模式。
- 后端启动前已设置 `PEDESTRIAN_SERVICE_BASE_URL`。

## 数据增强示例图

GitHub 版本已内置示例图：

```text
backend/app/enhancement_examples/
```

其中包括：

- 点位行人生成示例：6 组输入图和结果图。
- 视角合成示例：7 组输入图和结果图。

后端启动或访问增强接口时，会把这些示例图复制到本地 workspace 缓存中，并通过 `/api/enhancement/files/...` 提供访问。

## 测试

在项目根目录执行：

```bash
python -m pytest backend/tests -q
```

常用重点测试：

```bash
python -m pytest backend/tests/test_public_datasets_api.py backend/tests/test_data_enhancement_api.py -q
```

## GitHub 提交注意事项

不要提交以下内容：

- `backend/workspace/`
- 日志文件
- 本地上传数据
- 转换输出
- 增强输出
- 真实服务地址、账号、密钥或内网配置

