export interface FormatEntry {
  id: string;
  label: string;
  group: string;
  datumaroImportName: string | null;
  datumaroExportName: string | null;
  supportsImport: boolean;
  supportsExport: boolean;
  mediaTypes: string[];
  annotationTypes: string[];
  taskFamilies: string[];
  previewStrategy: string;
}

export interface DatasetInspection {
  datasetId: string;
  primaryFormat: string;
  mediaSummary: { primaryMediaType: string; mediaTypes: string[]; totalFiles: number };
  annotationSummary: { annotationTypes: string[]; taskFamilies: string[]; annotatedItems: number };
  structureSummary: Record<string, unknown>;
  sampleFiles: string[];
  warnings: string[];
  detectedFormatCandidates: Array<{ id: string; confidence: number; reasons: string[] }>;
}

export interface ConversionPlan {
  sourceFormat: string;
  targetFormat: string;
  taskFamily: string;
  supportLevel: string;
  feasibilityLabel: string;
  feasibilityReason: string;
  statusBadges: Array<{ label: string; value: string }>;
  riskItems: Array<{
    code: string;
    message: string;
    title?: string;
    severity?: string;
    source?: string;
    evidence?: string;
    requiresConfirmation?: boolean;
  }>;
  confirmations: Array<{ code: string; label: string }>;
  recommendedOptions: Record<string, unknown>;
  parameterSchema: Record<string, unknown>;
  commandPreview: string;
  bestPractices: Array<{ title: string; description: string }>;
  previewStrategy: string;
}

export interface ExecutionResult {
  jobId: string;
  mode: string;
  datasetId: string;
  sourceFormat: string;
  targetFormat: string;
  outputPath: string;
  outputStructure: { files: string[]; directories: string[]; previews?: Record<string, string> };
  statusSummary: { status: string; processedItems?: number; itemsConverted?: number; warningCount: number };
  warnings: string[];
  parameters: Record<string, unknown>;
  registeredDataset?: IngestionDataset | null;
}

export interface IngestionDataset {
  id: string;
  name: string;
  sourceType: string;
  sourcePath: string;
  storedPath: string;
  detectedFormat: string | null;
  status: string;
  imageCount: number;
  annotationCount: number;
  categoryCount: number;
  sampleFiles: string[];
  directoryTree: string[];
  createdAt: string;
  updatedAt: string;
}

export interface IngestionJob {
  id: string;
  datasetId: string;
  datasetName: string;
  method: string;
  status: string;
  duration: string;
  createdAt: string;
  action: string;
}

export interface IngestionSummary {
  uploadedDatasets: number;
  localDatasets: number;
  recognizableFormats: number;
  todayAdded: number;
}

export interface CustomSampleSummary {
  file_tree: string[];
  detected_files: string[];
  sample_annotation: Record<string, unknown>;
  image_files: string[];
  annotation_files: string[];
  validation_files: string[];
}

export interface CustomSecurityReport {
  passed: boolean;
  blocked_items: string[];
  warnings: string[];
}

export interface CustomExecutionReport {
  passed: boolean;
  stdout: string;
  stderr: string;
  exit_code: number;
  duration_ms: number;
  output_summary: Record<string, unknown>;
}

export interface CustomValidationReport {
  passed: boolean;
  format: string;
  errors: string[];
  warnings: string[];
  summary: Record<string, unknown>;
}


export interface CustomTemplate {
  template_id: string;
  task_id: string;
  status: string;
  created_at: string;
  template_name: string;
  template_desc: string;
  version: string;
  generated_script?: string;
}

export interface TemplateRunResult {
  task_id: string;
  template_id: string;
  dataset_id: string;
  output_dataset_name: string;
  output_dataset_version: string;
  output_dataset_desc: string;
  output_path: string;
  status: string;
  registered_dataset?: IngestionDataset | null;
  execution_report: CustomExecutionReport;
  validation_report: CustomValidationReport;
}

export interface DeepSeekConfig {
  configured: boolean;
  source: string;
  base_url: string;
  model: string;
  api_key_masked: string;
}

export interface DeepSeekTestResult {
  ok: boolean;
  reply: string;
  model: string;
  base_url: string;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      'content-type': 'application/json',
      ...(init?.headers ?? {})
    }
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(String(body.detail ?? `Request failed: ${response.status}`));
  }
  return body as T;
}

export function getFormats() {
  return request<{ formats: FormatEntry[] }>('/api/conversion/formats');
}

export function detectDataset(datasetPath: string) {
  return request<DatasetInspection>('/api/conversion/detect', {
    method: 'POST',
    body: JSON.stringify({ datasetPath })
  });
}

export function getPlan(input: { datasetId: string; sourceFormat: string; targetFormat: string }) {
  return request<ConversionPlan>('/api/conversion/plan', {
    method: 'POST',
    body: JSON.stringify({ ...input, userParameters: {} })
  });
}

export function runPreview(input: {
  datasetId: string;
  sourceFormat: string;
  targetFormat: string;
  confirmedRisks: string[];
}) {
  return request<ExecutionResult>('/api/conversion/preview', {
    method: 'POST',
    body: JSON.stringify({ ...input, parameters: {} })
  });
}

export function runConvert(input: {
  datasetId: string;
  sourceFormat: string;
  targetFormat: string;
  confirmedRisks: string[];
  parameters?: Record<string, unknown>;
}) {
  return request<ExecutionResult>('/api/conversion/convert', {
    method: 'POST',
    body: JSON.stringify({ ...input, parameters: input.parameters ?? {} })
  });
}

export function openConversionOutputDir(outputPath: string) {
  return request<{ openedPath: string }>('/api/conversion/open-output-dir', {
    method: 'POST',
    body: JSON.stringify({ outputPath })
  });
}

export function getIngestionSummary() {
  return request<IngestionSummary>('/api/ingestion/summary');
}

export function listIngestionDatasets() {
  return request<{ datasets: IngestionDataset[] }>('/api/ingestion/datasets');
}

export function listIngestionJobs() {
  return request<{ jobs: IngestionJob[] }>('/api/ingestion/jobs');
}

export function pickLocalFolder() {
  return request<{ path: string | null }>('/api/ingestion/pick-local-folder', {
    method: 'POST'
  });
}

export async function uploadIngestionDataset(file: File) {
  const form = new FormData();
  form.append('file', file);
  const response = await fetch('/api/ingestion/upload', { method: 'POST', body: form });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(String(body.detail ?? `Upload failed: ${response.status}`));
  return body as { dataset: IngestionDataset; job: IngestionJob };
}

export function registerLocalDataset(path: string, name?: string) {
  return request<{ dataset: IngestionDataset; job: IngestionJob }>('/api/ingestion/register-local', {
    method: 'POST',
    body: JSON.stringify({ path, name })
  });
}

export function detectIngestionDataset(datasetId: string) {
  return request<{ dataset: IngestionDataset; job: IngestionJob }>('/api/ingestion/detect', {
    method: 'POST',
    body: JSON.stringify({ datasetId })
  });
}

export function deleteIngestionDataset(datasetId: string) {
  return request<{ deleted: boolean }>(`/api/ingestion/datasets/${encodeURIComponent(datasetId)}`, {
    method: 'DELETE'
  });
}

export function createCustomConvertTask(input: {
  dataset_id: string;
  user_requirement: string;
}) {
  return request<{ task_id: string; status: string; dataset_id: string }>('/api/custom-convert/tasks', {
    method: 'POST',
    body: JSON.stringify(input)
  });
}

export function parseCustomSample(taskId: string) {
  return request<{ task_id: string; status: string; sample_summary: CustomSampleSummary }>(`/api/custom-convert/tasks/${encodeURIComponent(taskId)}/parse-sample`, {
    method: 'POST'
  });
}

export function generateCustomPlan(taskId: string) {
  return request<{ task_id: string; status: string; convert_plan: Record<string, unknown> }>(`/api/custom-convert/tasks/${encodeURIComponent(taskId)}/generate-plan`, {
    method: 'POST'
  });
}

export function updateCustomPlan(taskId: string, convertPlan: Record<string, unknown>) {
  return request<{ task_id: string; status: string; convert_plan: Record<string, unknown> }>(`/api/custom-convert/tasks/${encodeURIComponent(taskId)}/convert-plan`, {
    method: 'PUT',
    body: JSON.stringify({ convert_plan: convertPlan })
  });
}

export function generateCustomCode(taskId: string) {
  return request<{ task_id: string; script_id: string; language: string; entrypoint: string; code_preview: string }>(`/api/custom-convert/tasks/${encodeURIComponent(taskId)}/generate-code`, {
    method: 'POST'
  });
}

export function updateCustomScript(taskId: string, code: string) {
  return request<{ task_id: string; script_id: string; language: string; entrypoint: string; code_preview: string }>(`/api/custom-convert/tasks/${encodeURIComponent(taskId)}/script`, {
    method: 'PUT',
    body: JSON.stringify({ code })
  });
}

export function runCustomSecurityCheck(taskId: string) {
  return request<CustomSecurityReport>(`/api/custom-convert/tasks/${encodeURIComponent(taskId)}/security-check`, {
    method: 'POST'
  });
}

export function runCustomValidation(taskId: string) {
  return request<CustomExecutionReport>(`/api/custom-convert/tasks/${encodeURIComponent(taskId)}/run-validation`, {
    method: 'POST'
  });
}

export function validateCustomOutput(taskId: string) {
  return request<CustomValidationReport>(`/api/custom-convert/tasks/${encodeURIComponent(taskId)}/validate-output`, {
    method: 'POST'
  });
}

export function publishCustomTemplate(taskId: string, input: { template_name: string; template_desc: string; version: string }) {
  return request<{ template_id: string; status: string }>(`/api/custom-convert/tasks/${encodeURIComponent(taskId)}/publish-template`, {
    method: 'POST',
    body: JSON.stringify(input)
  });
}

export function getDeepSeekConfig() {
  return request<DeepSeekConfig>('/api/custom-convert/deepseek-config');
}

export function updateDeepSeekConfig(input: { api_key?: string; base_url: string; model: string }) {
  return request<DeepSeekConfig>('/api/custom-convert/deepseek-config', {
    method: 'PUT',
    body: JSON.stringify(input)
  });
}

export function testDeepSeekConfig() {
  return request<DeepSeekTestResult>('/api/custom-convert/deepseek-config/test', {
    method: 'POST'
  });
}

export function deleteDeepSeekConfig() {
  return request<{ deleted: boolean }>('/api/custom-convert/deepseek-config', {
    method: 'DELETE'
  });
}

export function listCustomTemplates() {
  return request<{ templates: CustomTemplate[] }>('/api/custom-convert/templates');
}

export function updateCustomTemplate(templateId: string, input: { template_name: string; template_desc: string; version: string; generated_script?: string }) {
  return request<{ template: CustomTemplate }>(`/api/custom-convert/templates/${encodeURIComponent(templateId)}`, {
    method: 'PUT',
    body: JSON.stringify(input)
  });
}

export function deleteCustomTemplate(templateId: string) {
  return request<{ deleted: boolean }>(`/api/custom-convert/templates/${encodeURIComponent(templateId)}`, {
    method: 'DELETE'
  });
}

export function runCustomTemplate(
  templateId: string,
  datasetId: string,
  output?: { output_dataset_name?: string; output_dataset_version?: string; output_dataset_desc?: string }
) {
  return request<TemplateRunResult>(`/api/custom-convert/templates/${encodeURIComponent(templateId)}/run`, {
    method: 'POST',
    body: JSON.stringify({ dataset_id: datasetId, ...(output ?? {}) })
  });
}


export interface EnhancementImage {
  path: string;
  url: string;
  name: string;
}

export interface EnhancementDemoAssets {
  pedestrianInput: EnhancementImage;
  pedestrianResult: EnhancementImage;
  viewInput: EnhancementImage;
  viewResult: EnhancementImage;
  demoRoot: string;
}


export interface ViewExampleItem {
  id: string;
  label: string;
  input: EnhancementImage | null;
  result: EnhancementImage | null;
}

export interface PedestrianExampleItem {
  id: string;
  label: string;
  input: EnhancementImage | null;
  result: EnhancementImage | null;
  x?: number | null;
  y?: number | null;
}

export interface EnhancementGenerateResult {
  jobId: string;
  status: string;
  mode: string;
  input: EnhancementImage;
  result: EnhancementImage;
  outputDir: string;
  message: string;
  promptCount: number;
  batchCount: number;
}

export interface PublicDatasetLink {
  label?: string;
  url?: string;
}

export interface PublicDatasetItem {
  id: string;
  index: string;
  name: string;
  primaryCategory: string;
  secondaryCategory: string;
  dataModal: string;
  taskTypes: string;
  trafficScenario: string;
  recommendation: string;
  recommendationScore: number;
  recommendationLevel: string;
  stars: string;
  classificationReason: string;
  riskNote: string;
  usageRestriction?: string;
  dataFeatures?: string;
  isFree?: string;
  isDownloaded?: string;
  fitProject?: string;
  remarks?: string;
  originalDataType?: string;
  coverageScenario?: string;
  source: string;
  year: string;
  scale: string;
  formats: string;
  accessMethod: string;
  adaptableTasks: string;
  businessCategory: string;
  businessSubcategory: string;
  businessReason: string;
  commercialUse: string;
  scaleLevel: string;
  tags: string[];
  links: PublicDatasetLink[];
}

export interface PublicDatasetDistributionItem {
  label: string;
  value: number;
  percentage: number;
}

export interface PublicDatasetStats {
  total: number;
  businessDistribution: PublicDatasetDistributionItem[];
  dataTypeDistribution: PublicDatasetDistributionItem[];
  modalDistribution: PublicDatasetDistributionItem[];
  trafficScenarioDistribution: PublicDatasetDistributionItem[];
  taskTypeDistribution: PublicDatasetDistributionItem[];
  overviewTrafficScenarioDistribution: PublicDatasetDistributionItem[];
  overviewTaskTypeDistribution: PublicDatasetDistributionItem[];
  recommendationDistribution: PublicDatasetDistributionItem[];
  filterOptions: Record<string, string[]>;
  hotKeywords: string[];
}

export interface PublicDatasetSearchResponse {
  items: PublicDatasetItem[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

export function getPublicDatasetStats() {
  return request<PublicDatasetStats>('/api/public-datasets/stats');
}

export function searchPublicDatasets(params: Record<string, string | number | undefined>) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== '') query.set(key, String(value));
  });
  return request<PublicDatasetSearchResponse>(`/api/public-datasets?${query.toString()}`);
}

export function getPublicDataset(datasetId: string) {
  return request<PublicDatasetItem>(`/api/public-datasets/${encodeURIComponent(datasetId)}`);
}

export interface PublicDatasetImportResult {
  imported: number;
  sourceFile: string;
  stats: PublicDatasetStats;
}

export function publicDatasetTemplateUrl() {
  return '/api/public-datasets/template';
}

export async function importPublicDatasets(file: File) {
  const form = new FormData();
  form.append('file', file);
  const response = await fetch('/api/public-datasets/import', { method: 'POST', body: form });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(String(body.detail ?? `Import failed: ${response.status}`));
  return body as PublicDatasetImportResult;
}

export function getEnhancementDemoAssets() {
  return request<EnhancementDemoAssets>('/api/enhancement/demo-assets');
}

export async function uploadEnhancementImage(file: File) {
  const form = new FormData();
  form.append('file', file);
  const response = await fetch('/api/enhancement/upload', { method: 'POST', body: form });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(String(body.detail ?? `Upload failed: ${response.status}`));
  return body as EnhancementImage;
}

export function runPedestrianEnhancement(input: {
  mode: 'manual' | 'coordinate' | 'batch';
  inputPath?: string;
  x: number;
  y: number;
  batchDir?: string;
}) {
  return request<EnhancementGenerateResult>('/api/enhancement/pedestrian/generate', {
    method: 'POST',
    body: JSON.stringify(input)
  });
}

export function runViewSynthesisEnhancement(input: {
  inputPath?: string;
  batchMode: boolean;
  batchDir?: string;
  prompts: Array<{ prompt: string; azimuth?: string; elevation?: string; distance?: string }>;
}) {
  return request<EnhancementGenerateResult>('/api/enhancement/view-synthesis/generate', {
    method: 'POST',
    body: JSON.stringify(input)
  });
}

export function getPedestrianExamples() {
  return request<{ examples: PedestrianExampleItem[] }>('/api/enhancement/pedestrian/examples');
}

export function savePedestrianExamples(examples: PedestrianExampleItem[]) {
  return request<{ examples: PedestrianExampleItem[] }>('/api/enhancement/pedestrian/examples', {
    method: 'PUT',
    body: JSON.stringify({ examples })
  });
}

export function getViewSynthesisExamples() {
  return request<{ examples: ViewExampleItem[] }>('/api/enhancement/view-synthesis/examples');
}

export function saveViewSynthesisExamples(examples: ViewExampleItem[]) {
  return request<{ examples: ViewExampleItem[] }>('/api/enhancement/view-synthesis/examples', {
    method: 'PUT',
    body: JSON.stringify({ examples })
  });
}
