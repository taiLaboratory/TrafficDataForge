# Custom Convert MVP

This MVP adds a local custom conversion pipeline on top of the existing ingestion datasets.

## Start Backend

```powershell
uvicorn app.main:app --app-dir backend --reload
```

## DeepSeek Configuration

```powershell
$env:DEEPSEEK_API_KEY="your-api-key"
$env:DEEPSEEK_BASE_URL="https://api.deepseek.com"
$env:DEEPSEEK_MODEL="deepseek-v4-flash"
```

`DEEPSEEK_BASE_URL` and `DEEPSEEK_MODEL` are optional. The API uses OpenAI-compatible `/chat/completions`.

## Storage

Default local storage:

```text
backend/workspace/custom_convert/
  tasks/{task_id}/
  templates/{template_id}/
```

Override with:

```powershell
$env:CUSTOM_CONVERT_ROOT="D:\custom_convert"
```

## Example Flow

```powershell
curl -X POST http://127.0.0.1:8000/api/custom-convert/tasks ^
  -H "Content-Type: application/json" ^
  -d "{\"dataset_id\":\"ds_xxx\",\"target_format\":\"COCO\",\"task_type\":\"detection\",\"user_requirement\":\"objects contains label and bbox [x1,y1,x2,y2], convert to COCO detection\"}"

curl -X POST http://127.0.0.1:8000/api/custom-convert/tasks/{task_id}/parse-sample
curl -X POST http://127.0.0.1:8000/api/custom-convert/tasks/{task_id}/generate-plan
curl -X POST http://127.0.0.1:8000/api/custom-convert/tasks/{task_id}/generate-code
curl -X POST http://127.0.0.1:8000/api/custom-convert/tasks/{task_id}/security-check
curl -X POST http://127.0.0.1:8000/api/custom-convert/tasks/{task_id}/run-validation
curl -X POST http://127.0.0.1:8000/api/custom-convert/tasks/{task_id}/validate-output
curl -X POST http://127.0.0.1:8000/api/custom-convert/tasks/{task_id}/publish-template ^
  -H "Content-Type: application/json" ^
  -d "{\"template_name\":\"Custom JSON to COCO\",\"template_desc\":\"objects + bbox custom json\",\"version\":\"v001\"}"
```

## Safety Notes

This MVP runs generated Python locally after static security checks. It is suitable for development validation only. Production should replace the runner with a Docker or container sandbox.
