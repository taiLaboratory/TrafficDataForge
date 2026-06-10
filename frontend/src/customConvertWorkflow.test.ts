import { describe, expect, test, vi } from 'vitest';
import { runSmallSampleConversionTest } from './customConvertWorkflow';

describe('runSmallSampleConversionTest', () => {
  test('stops after creating, parsing, and generating an editable plan', async () => {
    const calls: string[] = [];
    const services = {
      createTask: vi.fn(async () => { calls.push('create'); return { task_id: 'cct_1', status: 'created', dataset_id: 'ds_1' }; }),
      parseSample: vi.fn(async () => { calls.push('parse'); return { task_id: 'cct_1', status: 'sample_parsed', sample_summary: { file_tree: ['events.csv'], detected_files: ['events.csv'], sample_annotation: {}, image_files: [], annotation_files: ['events.csv'], validation_files: ['events.csv'] } }; }),
      generatePlan: vi.fn(async () => { calls.push('plan'); return { task_id: 'cct_1', status: 'plan_generated', convert_plan: { target_format: 'datumaro' } }; }),
      generateCode: vi.fn(async () => { calls.push('code'); return { task_id: 'cct_1', script_id: 'script_1', language: 'python', entrypoint: 'convert', code_preview: 'def convert(): pass' }; }),
      runSecurityCheck: vi.fn(async () => { calls.push('security'); return { passed: true, blocked_items: [], warnings: [] }; }),
      runValidation: vi.fn(async () => { calls.push('execute'); return { passed: true, stdout: '', stderr: '', exit_code: 0, duration_ms: 10, output_summary: { files: ['annotations/default.json'] } }; }),
      validateOutput: vi.fn(async () => { calls.push('validate'); return { passed: true, format: 'Datumaro Format', errors: [], warnings: [], summary: { items: 1 } }; })
    };
    const notices: string[] = [];

    const result = await runSmallSampleConversionTest({
      datasetId: 'ds_1',
      requirement: 'convert to datumaro',
      services,
      onNotice: (message) => notices.push(message)
    });

    expect(calls).toEqual(['create', 'parse', 'plan']);
    expect(services.generateCode).not.toHaveBeenCalled();
    expect(services.runSecurityCheck).not.toHaveBeenCalled();
    expect(result.taskId).toBe('cct_1');
    expect(result.convertPlan).toEqual({ target_format: 'datumaro' });
    expect(result.convertPlan).toEqual({ target_format: 'datumaro' });
    expect(notices.at(-1)).toContain('请确认或修改转换方案');
  });

});
