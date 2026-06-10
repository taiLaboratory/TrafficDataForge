from __future__ import annotations

from pydantic import BaseModel, Field


class CustomTaskCreateRequest(BaseModel):
    dataset_id: str
    target_format: str = "datumaro"
    user_requirement: str


class CustomTaskCreateResponse(BaseModel):
    task_id: str
    status: str
    dataset_id: str


class DeepSeekConfigRequest(BaseModel):
    api_key: str | None = None
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-v4-flash"


class DeepSeekConfigResponse(BaseModel):
    configured: bool
    source: str
    base_url: str
    model: str
    api_key_masked: str = ""


class DeepSeekDeleteResponse(BaseModel):
    deleted: bool


class DeepSeekTestResponse(BaseModel):
    ok: bool
    reply: str
    model: str
    base_url: str


class SampleSummary(BaseModel):
    file_tree: list[str] = Field(default_factory=list)
    detected_files: list[str] = Field(default_factory=list)
    sample_annotation: dict[str, object] = Field(default_factory=dict)
    image_files: list[str] = Field(default_factory=list)
    annotation_files: list[str] = Field(default_factory=list)
    validation_files: list[str] = Field(default_factory=list)


class SampleSummaryResponse(BaseModel):
    task_id: str
    status: str
    sample_summary: SampleSummary


class ConvertPlanResponse(BaseModel):
    task_id: str
    status: str
    convert_plan: dict[str, object]


class ConvertPlanUpdateRequest(BaseModel):
    convert_plan: dict[str, object]


class ScriptUpdateRequest(BaseModel):
    code: str


class CodeGenerationResponse(BaseModel):
    task_id: str
    script_id: str
    language: str = "python"
    entrypoint: str = "convert"
    code_preview: str


class SecurityReport(BaseModel):
    passed: bool
    blocked_items: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ExecutionReport(BaseModel):
    passed: bool
    stdout: str = ""
    stderr: str = ""
    exit_code: int
    duration_ms: int
    output_summary: dict[str, object] = Field(default_factory=dict)


class OutputValidationReport(BaseModel):
    passed: bool
    format: str
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    summary: dict[str, object] = Field(default_factory=dict)


class PublishTemplateRequest(BaseModel):
    template_name: str
    template_desc: str = ""
    version: str = "v001"


class PublishTemplateResponse(BaseModel):
    template_id: str
    status: str


class TemplateUpdateRequest(BaseModel):
    template_name: str
    template_desc: str = ""
    version: str = "v001"
    generated_script: str | None = None


class TemplateUpdateResponse(BaseModel):
    template: dict[str, object]


class TemplateDeleteResponse(BaseModel):
    deleted: bool


class TemplateListResponse(BaseModel):
    templates: list[dict[str, object]] = Field(default_factory=list)


class TemplateRunRequest(BaseModel):
    dataset_id: str
    output_dataset_name: str | None = None
    output_dataset_version: str = "v001"
    output_dataset_desc: str = ""


class TemplateRunResponse(BaseModel):
    task_id: str
    template_id: str
    dataset_id: str
    output_dataset_name: str
    output_dataset_version: str = "v001"
    output_dataset_desc: str = ""
    output_path: str
    status: str
    registered_dataset: object | None = None
    execution_report: ExecutionReport
    validation_report: OutputValidationReport
