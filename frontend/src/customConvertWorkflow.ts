import type {
  CustomExecutionReport,
  CustomSampleSummary,
  CustomSecurityReport,
  CustomValidationReport
} from './api';

export interface CustomTaskResponse {
  task_id: string;
  status: string;
  dataset_id: string;
}

export interface CustomPlanResponse {
  task_id: string;
  status: string;
  convert_plan: Record<string, unknown>;
}

export interface CustomCodeResponse {
  task_id: string;
  script_id: string;
  language: string;
  entrypoint: string;
  code_preview: string;
}

export interface SmallSampleConversionServices {
  createTask(input: { dataset_id: string; user_requirement: string }): Promise<CustomTaskResponse>;
  parseSample(taskId: string): Promise<{ task_id: string; status: string; sample_summary: CustomSampleSummary }>;
  generatePlan(taskId: string): Promise<CustomPlanResponse>;
  generateCode(taskId: string): Promise<CustomCodeResponse>;
  runSecurityCheck?(taskId: string): Promise<CustomSecurityReport>;
  runValidation?(taskId: string): Promise<CustomExecutionReport>;
  validateOutput?(taskId: string): Promise<CustomValidationReport>;
}

export interface SmallSampleConversionCallbacks {
  onNotice?: (message: string) => void;
  onTaskCreated?: (taskId: string) => void;
  onParsed?: (summary: CustomSampleSummary) => void;
  onPlan?: (plan: Record<string, unknown>) => void;
  onCode?: (codePreview: string) => void;
  onSecurity?: (report: CustomSecurityReport) => void;
  onExecution?: (report: CustomExecutionReport) => void;
  onValidation?: (report: CustomValidationReport) => void;
}

export interface SmallSampleConversionInput extends SmallSampleConversionCallbacks {
  datasetId: string;
  requirement: string;
  services: SmallSampleConversionServices;
}

export interface SmallSampleConversionResult {
  taskId: string;
  sampleSummary: CustomSampleSummary;
  convertPlan: Record<string, unknown>;
  codePreview?: string;
  securityReport?: CustomSecurityReport;
  executionReport?: CustomExecutionReport;
  validationReport?: CustomValidationReport;
}

export async function runSmallSampleConversionTest({
  datasetId,
  requirement,
  services,
  onNotice,
  onTaskCreated,
  onParsed,
  onPlan,
  onCode,
  onSecurity,
  onExecution,
  onValidation
}: SmallSampleConversionInput): Promise<SmallSampleConversionResult> {
  onNotice?.('正在创建小样本转换任务...');
  const task = await services.createTask({ dataset_id: datasetId, user_requirement: requirement });
  onTaskCreated?.(task.task_id);

  onNotice?.(`任务已创建：${task.task_id}，正在解析小样本...`);
  const parsed = await services.parseSample(task.task_id);
  onParsed?.(parsed.sample_summary);

  onNotice?.('正在调用 DeepSeek 生成转换方案...');
  const plan = await services.generatePlan(task.task_id);
  onPlan?.(plan.convert_plan);

  onNotice?.('转换方案已生成，请确认或修改转换方案后再生成脚本。');
  return {
    taskId: task.task_id,
    sampleSummary: parsed.sample_summary,
    convertPlan: plan.convert_plan,
    codePreview: undefined,
    securityReport: undefined,
    executionReport: undefined,
    validationReport: undefined
  };
}
