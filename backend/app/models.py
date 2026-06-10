from __future__ import annotations

from typing import TypedDict

from pydantic import BaseModel, Field


class FormatCatalogEntry(BaseModel):
    id: str
    label: str
    group: str
    datumaroImportName: str | None
    datumaroExportName: str | None
    supportsImport: bool
    supportsExport: bool
    mediaTypes: list[str]
    annotationTypes: list[str]
    taskFamilies: list[str]
    previewStrategy: str
    parameterSchema: dict[str, object]
    runtimeRequirements: list[str]


class FormatCatalogResponse(BaseModel):
    formats: list[FormatCatalogEntry]


class DetectedFormatCandidate(BaseModel):
    id: str
    confidence: float
    reasons: list[str]


class MediaSummary(BaseModel):
    primaryMediaType: str
    mediaTypes: list[str]
    totalFiles: int


class AnnotationSummary(BaseModel):
    annotationTypes: list[str]
    taskFamilies: list[str]
    annotatedItems: int


class FixtureMediaSummary(TypedDict):
    primaryMediaType: str
    mediaTypes: list[str]
    totalFiles: int


class FixtureAnnotationSummary(TypedDict):
    annotationTypes: list[str]
    taskFamilies: list[str]
    annotatedItems: int


class FixtureDetectedFormatCandidate(TypedDict):
    id: str
    confidence: float
    reasons: list[str]


class FixtureDataset(TypedDict):
    datasetId: str
    primaryFormat: str
    mediaSummary: FixtureMediaSummary
    annotationSummary: FixtureAnnotationSummary
    structureSummary: dict[str, object]
    sampleFiles: list[str]
    warnings: list[str]
    detectedFormatCandidates: list[FixtureDetectedFormatCandidate]


class RuntimeStatus(TypedDict):
    datumaro_installed: bool
    datumaro_version: str | None
    missing_dependencies: list[str]


class DetectRequest(BaseModel):
    datasetPath: str


class DatasetInspection(BaseModel):
    datasetId: str
    primaryFormat: str
    mediaSummary: MediaSummary
    annotationSummary: AnnotationSummary
    structureSummary: dict[str, object]
    sampleFiles: list[str]
    warnings: list[str]
    detectedFormatCandidates: list[DetectedFormatCandidate]


class IngestionDatasetRecord(BaseModel):
    id: str
    name: str
    sourceType: str
    sourcePath: str
    storedPath: str
    detectedFormat: str | None = None
    status: str
    imageCount: int = 0
    annotationCount: int = 0
    categoryCount: int = 0
    sampleFiles: list[str] = Field(default_factory=list)
    directoryTree: list[str] = Field(default_factory=list)
    createdAt: str
    updatedAt: str


class IngestionJobRecord(BaseModel):
    id: str
    datasetId: str
    datasetName: str
    method: str
    status: str
    duration: str
    createdAt: str
    action: str


class IngestionSummary(BaseModel):
    uploadedDatasets: int
    localDatasets: int
    recognizableFormats: int
    todayAdded: int


class RegisterLocalRequest(BaseModel):
    path: str
    name: str | None = None


class DetectIngestionRequest(BaseModel):
    datasetId: str


class IngestionDatasetResponse(BaseModel):
    dataset: IngestionDatasetRecord
    job: IngestionJobRecord | None = None


class IngestionListResponse(BaseModel):
    datasets: list[IngestionDatasetRecord]


class IngestionJobsResponse(BaseModel):
    jobs: list[IngestionJobRecord]


class PickFolderResponse(BaseModel):
    path: str | None = None


class PlanRequest(BaseModel):
    datasetId: str
    sourceFormat: str
    targetFormat: str
    userParameters: dict[str, object] = Field(default_factory=dict)


class PreviewRequest(BaseModel):
    datasetId: str
    sourceFormat: str
    targetFormat: str
    confirmedRisks: list[str] = Field(default_factory=list)
    parameters: dict[str, object] = Field(default_factory=dict)


class ConvertRequest(BaseModel):
    datasetId: str
    sourceFormat: str
    targetFormat: str
    confirmedRisks: list[str] = Field(default_factory=list)
    parameters: dict[str, object] = Field(default_factory=dict)


class StatusBadge(BaseModel):
    label: str
    value: str


class RiskItem(BaseModel):
    code: str
    message: str
    title: str = ""
    severity: str = "warning"
    source: str = "Datumaro"
    evidence: str = ""
    requiresConfirmation: bool = True


class Confirmation(BaseModel):
    code: str
    label: str


class BestPractice(BaseModel):
    title: str
    description: str


class ErrorDetailResponse(BaseModel):
    detail: str


class PreviewOutputStructure(BaseModel):
    files: list[str] = Field(default_factory=list)
    directories: list[str] = Field(default_factory=list)
    previews: dict[str, str] = Field(default_factory=dict)


class PreviewStatusSummary(BaseModel):
    status: str
    processedItems: int
    warningCount: int


class PreviewResult(BaseModel):
    jobId: str
    mode: str
    datasetId: str
    sourceFormat: str
    targetFormat: str
    outputPath: str
    outputStructure: PreviewOutputStructure
    statusSummary: PreviewStatusSummary
    warnings: list[str] = Field(default_factory=list)
    parameters: dict[str, object] = Field(default_factory=dict)


class ConvertStatusSummary(BaseModel):
    status: str
    itemsConverted: int
    warningCount: int


class ConvertResult(BaseModel):
    jobId: str
    mode: str
    datasetId: str
    sourceFormat: str
    targetFormat: str
    outputPath: str
    outputStructure: PreviewOutputStructure
    statusSummary: ConvertStatusSummary
    warnings: list[str] = Field(default_factory=list)
    parameters: dict[str, object] = Field(default_factory=dict)
    registeredDataset: IngestionDatasetRecord | None = None


class PlanEvaluation(BaseModel):
    supportLevel: str
    feasibilityLabel: str
    feasibilityReason: str
    riskItems: list[RiskItem] = Field(default_factory=list)
    confirmations: list[Confirmation] = Field(default_factory=list)


class ConversionPlan(BaseModel):
    sourceFormat: str
    targetFormat: str
    taskFamily: str
    supportLevel: str
    feasibilityLabel: str
    feasibilityReason: str
    statusBadges: list[StatusBadge] = Field(default_factory=list)
    riskItems: list[RiskItem] = Field(default_factory=list)
    confirmations: list[Confirmation] = Field(default_factory=list)
    recommendedOptions: dict[str, object] = Field(default_factory=dict)
    parameterSchema: dict[str, object] = Field(default_factory=dict)
    commandPreview: str
    bestPractices: list[BestPractice] = Field(default_factory=list)
    previewStrategy: str
