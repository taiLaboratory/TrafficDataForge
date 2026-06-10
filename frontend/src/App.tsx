import { type MouseEvent, useEffect, useMemo, useRef, useState } from 'react';
import {
  FormatEntry,
  IngestionDataset,
  IngestionJob,
  IngestionSummary,
  ExecutionResult,
  ConversionPlan,
  CustomExecutionReport,
  CustomSampleSummary,
  CustomSecurityReport,
  CustomValidationReport,
  DeepSeekConfig,
  CustomTemplate,
  TemplateRunResult,
  PublicDatasetItem,
  PublicDatasetStats,
  createCustomConvertTask,
  deleteCustomTemplate,
  deleteIngestionDataset,
  detectIngestionDataset,
  generateCustomCode,
  generateCustomPlan,
  getDeepSeekConfig,
  getFormats,
  getIngestionSummary,
  getPlan,
  listIngestionDatasets,
  listIngestionJobs,
  listCustomTemplates,
  pickLocalFolder,
  publishCustomTemplate,
  registerLocalDataset,
  runCustomSecurityCheck,
  runCustomValidation,
  runConvert,
  runCustomTemplate,
  parseCustomSample,
  deleteDeepSeekConfig,
  validateCustomOutput,
  openConversionOutputDir,
  uploadIngestionDataset,
  updateDeepSeekConfig,
  updateCustomPlan,
  updateCustomScript,
  updateCustomTemplate,
  testDeepSeekConfig,
  getPublicDataset,
  getPublicDatasetStats,
  searchPublicDatasets,
  importPublicDatasets,
  publicDatasetTemplateUrl,
  getEnhancementDemoAssets,
  uploadEnhancementImage,
  runPedestrianEnhancement,
  runViewSynthesisEnhancement,
  getPedestrianExamples,
  savePedestrianExamples,
  getViewSynthesisExamples,
  saveViewSynthesisExamples
} from './api';
import { QualityDatasetManagementPage, QualityEvaluationPage, QualityOperatorManagementPage, QualityResultsPage } from './qualityPages';
import { runSmallSampleConversionTest } from './customConvertWorkflow';

const DEEPSEEK_MODEL_OPTIONS = ['deepseek-v4-flash', 'deepseek-v4-pro'] as const;

type AppPage = 'overview' | 'publicSearch' | 'ingestion' | 'standard' | 'custom' | 'qualityDataset' | 'qualityEvaluation' | 'qualityResults' | 'qualityOperators' | 'dataEnhancement';

const NAV_ITEMS: Array<{ label: string; icon: string; page: AppPage | null }> = [
  { label: '总览', icon: '⌂', page: 'overview' },
  { label: '数据集资产', icon: '⌕', page: 'publicSearch' },
  { label: '数据集接入', icon: '⇧', page: 'ingestion' },
  { label: '标准转换', icon: '↔', page: 'standard' },
  { label: '自定义转换', icon: '</>', page: 'custom' },
  { label: '数据集管理', icon: '▱', page: 'qualityDataset' },
  { label: '自动化评估', icon: '◴', page: 'qualityEvaluation' },
  { label: '评估结果', icon: '⌞', page: 'qualityResults' },
  { label: '算子管理', icon: '▦', page: 'qualityOperators' },
  { label: '数据扩展增强', icon: '✦', page: 'dataEnhancement' },
  { label: '系统配置', icon: '⚙', page: null }
];

export default function App() {
  const [formats, setFormats] = useState<FormatEntry[]>([]);
  const [datasets, setDatasets] = useState<IngestionDataset[]>([]);
  const [jobs, setJobs] = useState<IngestionJob[]>([]);
  const [summary, setSummary] = useState<IngestionSummary>({ uploadedDatasets: 0, localDatasets: 0, recognizableFormats: 0, todayAdded: 0 });
  const [assetStats, setAssetStats] = useState<PublicDatasetStats | null>(null);
  const [activePage, setActivePage] = useState<AppPage>('overview');
  const [currentDataset, setCurrentDataset] = useState<IngestionDataset | null>(null);
  const [activeTab, setActiveTab] = useState<'zip' | 'local'>('zip');
  const [currentStep, setCurrentStep] = useState(1);
  const [registered, setRegistered] = useState(false);
  const [selectedFile, setSelectedFile] = useState<string | null>(null);
  const [expandedDirs, setExpandedDirs] = useState<string[]>([]);
  const [previewText, setPreviewText] = useState('');
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState('');
  const [ingestStatus, setIngestStatus] = useState({ title: '等待接入', detail: '请选择上传压缩包或加载本地路径。', tone: 'idle' });
  const [selectedJob, setSelectedJob] = useState<IngestionJob | null>(null);
  const [datasetPage, setDatasetPage] = useState(1);
  const [jobPage, setJobPage] = useState(1);
  const [statusText, setStatusText] = useState('请选择 ZIP 上传或本地路径接入方式。');
  const [localPath, setLocalPath] = useState('D:/datasets/traffic_yolo/');
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const uploadInputRef = useRef<HTMLInputElement | null>(null);

  const formatLookup = useMemo(() => new Map(formats.map((format) => [format.id, format])), [formats]);
  const sampleFiles = currentDataset?.sampleFiles ?? [];
  const selectedPreviewFile = selectedFile ?? sampleFiles[0] ?? null;
  const selectedFileUrl = currentDataset && selectedPreviewFile ? ingestionFileUrl(currentDataset.id, selectedPreviewFile) : '';
  const directoryTree = useMemo(() => buildDirectoryTree(currentDataset?.directoryTree ?? []), [currentDataset?.directoryTree]);
  const expandedDirSet = useMemo(() => new Set(expandedDirs), [expandedDirs]);
  const datasetPagination = paginate(datasets, datasetPage, 6);
  const jobPagination = paginate(jobs, jobPage, 6);

  useEffect(() => {
    refreshAll();
  }, []);

  useEffect(() => {
    const dirs = collectDirectoryPaths(currentDataset?.directoryTree ?? []);
    setExpandedDirs(dirs.slice(0, 12));
  }, [currentDataset?.id, currentDataset?.directoryTree]);

  useEffect(() => {
    setDatasetPage((page) => Math.min(page, Math.max(1, Math.ceil(datasets.length / 6))));
  }, [datasets.length]);

  useEffect(() => {
    setJobPage((page) => Math.min(page, Math.max(1, Math.ceil(jobs.length / 6))));
  }, [jobs.length]);

  useEffect(() => {
    let cancelled = false;
    setPreviewText('');
    setPreviewError('');
    if (!selectedFileUrl || !selectedPreviewFile || !isTextPreviewFile(selectedPreviewFile)) return;
    setPreviewLoading(true);
    fetch(selectedFileUrl)
      .then((response) => {
        if (!response.ok) throw new Error(`文件读取失败：${response.status}`);
        return response.text();
      })
      .then((text) => {
        if (!cancelled) setPreviewText(text.slice(0, 12000));
      })
      .catch((err) => {
        if (!cancelled) setPreviewError(err instanceof Error ? err.message : String(err));
      })
      .finally(() => {
        if (!cancelled) setPreviewLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedFileUrl, selectedPreviewFile]);

  async function refreshAll() {
    const [formatPayload, summaryPayload, datasetPayload, jobPayload, assetStatsPayload] = await Promise.all([
      getFormats(),
      getIngestionSummary(),
      listIngestionDatasets(),
      listIngestionJobs(),
      getPublicDatasetStats()
    ]);
    setFormats(formatPayload.formats);
    setSummary(summaryPayload);
    setDatasets(datasetPayload.datasets);
    setJobs(jobPayload.jobs);
    setAssetStats(assetStatsPayload);
    setCurrentDataset((current) => current ?? datasetPayload.datasets[0] ?? null);
    return datasetPayload.datasets;
  }

  async function runAction(label: string, action: () => Promise<void>) {
    setBusy(label);
    setError('');
    try {
      await action();
      await refreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy('');
    }
  }

  async function removeDataset(dataset: IngestionDataset) {
    const confirmed = window.confirm(`删除数据集登记：${dataset.name}？上传数据集会同时删除已上传文件，本地路径只删除登记记录。`);
    if (!confirmed) return;
    await runAction('delete', async () => {
      await deleteIngestionDataset(dataset.id);
      if (currentDataset?.id === dataset.id) {
        setCurrentDataset(null);
        setSelectedFile(null);
        setRegistered(false);
      }
      setCurrentStep(1);
      setStatusText(`已删除数据集登记：${dataset.name}`);
    });
  }

  async function detectDatasetFromTable(dataset: IngestionDataset) {
    setCurrentDataset(dataset);
    setSelectedFile(dataset.sampleFiles[0] ?? null);
    setIngestStatus({ title: '识别中', detail: `正在扫描 ${dataset.name}...`, tone: 'running' });
    const result = await detectIngestionDataset(dataset.id);
    setCurrentDataset(result.dataset);
    setSelectedFile(result.dataset.sampleFiles[0] ?? null);
    setCurrentStep(3);
    setStatusText(`数据集识别完成：${result.dataset.detectedFormat ?? '未知格式'}。`);
    setIngestStatus({
      title: result.dataset.detectedFormat ? '识别完成' : result.dataset.status,
      detail: `格式：${result.dataset.detectedFormat ?? '未知'}，图片 ${result.dataset.imageCount}，标注 ${result.dataset.annotationCount}`,
      tone: result.dataset.detectedFormat ? 'done' : 'warning'
    });
  }

  const supportGroups = [
    ['检测/识别类', ['coco', 'yolo', 'yolo_ultralytics']],
    ['标注工具类', ['cvat', 'labelme', 'datumaro', 'pascal_voc']],
    ['视频追踪类', ['mot']]
  ];

  function toggleDir(path: string) {
    setExpandedDirs((current) => current.includes(path) ? current.filter((item) => item !== path) : [...current, path]);
  }

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-logo"><span>TD</span></div>
          <div>
            <strong>交通数据平台</strong>
            <span>Traffic Data Platform</span>
          </div>
        </div>
        <nav className="nav">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.label}
              className={item.page && activePage === item.page ? 'active' : ''}
              onClick={() => {
                if (item.page) setActivePage(item.page);
              }}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.label}
            </button>
          ))}
        </nav>
        <div className="user-card">
          <div className="avatar">●</div>
          <div>
            <strong>admin</strong>
            <span>超级管理员</span>
          </div>
          <span>⌄</span>
        </div>
      </aside>

      <main className="page">
        <header className="topbar">
          <div className="hamburger">☰</div>
          <h1>交通数据平台</h1>
          <div className="status-stack">
            <StatusPill icon="PY" label="Python" value="3.13.11" />
            <StatusPill dot label="Datumaro" value="可用" />
            <StatusPill icon="DS" label="DeepSeek" value="已配置" />
            <StatusPill icon="▣" label="任务队列" value="0" />
            <StatusPill icon="▤" label="存储" value="data" />
            <div className="top-avatar">TD</div>
          </div>
        </header>

        <section className="content">
          {activePage === 'overview' ? (
            <OverviewDashboard summary={summary} jobs={jobs} assetStats={assetStats} onNavigate={setActivePage} />
          ) : activePage === 'publicSearch' ? (
            <PublicDatasetSearchPage />
          ) : activePage === 'standard' ? (
            <StandardConversionPage
              dataset={currentDataset}
              datasets={datasets}
              formats={formats}
              onDatasetChange={setCurrentDataset}
              onDatasetsRefresh={refreshAll}
            />
          ) : activePage === 'custom' ? (
            <CustomConversionPage dataset={currentDataset} datasets={datasets} onDatasetChange={setCurrentDataset} onDatasetsRefresh={refreshAll} />
          ) : activePage === 'qualityDataset' ? (
            <QualityDatasetManagementPage dataset={currentDataset} datasets={datasets} onDatasetChange={setCurrentDataset} />
          ) : activePage === 'qualityEvaluation' ? (
            <QualityEvaluationPage dataset={currentDataset} datasets={datasets} onDatasetChange={setCurrentDataset} />
          ) : activePage === 'qualityResults' ? (
            <QualityResultsPage />
          ) : activePage === 'qualityOperators' ? (
            <QualityOperatorManagementPage />
          ) : activePage === 'dataEnhancement' ? (
            <DataEnhancementPage />
          ) : (
          <>
          <div className="breadcrumb">数据处理　/　<strong>数据集接入</strong></div>
          <h2 className="page-title">数据集接入</h2>
          <p className="page-subtitle">上传或登记本地数据集，自动识别格式并进入后续转换、质检与治理流程。</p>
          {error ? <div className="error-banner">{error}</div> : null}

          <section className="steps-card">
            {['选择接入方式', '上传/加载数据', '自动识别与预览', '数据集登记', '进入后续处理'].map((step, index) => (
              <button
                key={step}
                type="button"
                className={index + 1 <= currentStep ? 'step active' : 'step'}
                onClick={() => {
                  if (index + 1 <= currentStep) setCurrentStep(index + 1);
                }}
              >
                <span>{index + 1}</span>
                <strong>{step}</strong>
                {index < 4 ? <b>→</b> : null}
              </button>
            ))}
          </section>
          <div className="flow-status">
            <strong>当前步骤：{currentStep}</strong>
            <span>{statusText}</span>
          </div>

          <section className="kpi-grid">
            <KpiCard tone="blue" icon="▧" label="已上传数据集" value={String(summary.uploadedDatasets)} />
            <KpiCard tone="green" icon="▧" label="本地路径登记" value={String(summary.localDatasets)} />
            <KpiCard tone="purple" icon="▱" label="可识别格式" value={String(summary.recognizableFormats)} />
            <KpiCard tone="orange" icon="⌁" label="今日新增" value={String(summary.todayAdded)} />
          </section>

          <section className="dashboard-grid">
            <section className="card ingest-card">
              <h3>接入方式</h3>
              <div className="tabs">
                  <button
                    className={activeTab === 'zip' ? 'active' : ''}
                    onClick={() => {
                      setActiveTab('zip');
                      setCurrentStep(1);
                      setStatusText('已选择压缩包上传方式，请选择或拖拽数据集压缩包。');
                      setIngestStatus({ title: '等待上传', detail: '支持 ZIP、TAR、TAR.GZ、TGZ 压缩包。', tone: 'idle' });
                    }}
                  >
                    上传数据集压缩包
                  </button>
                  <button
                    className={activeTab === 'local' ? 'active' : ''}
                    onClick={() => {
                      setActiveTab('local');
                      setCurrentStep(1);
                      setStatusText('已选择本地路径方式，请选择或填写本地文件夹路径。');
                      setIngestStatus({ title: '等待加载', detail: '选择或填写后端可访问的本地文件夹路径。', tone: 'idle' });
                    }}
                  >
                    加载本地路径
                  </button>
                </div>
              <div className={`ingest-status ${ingestStatus.tone}`}>
                <strong>{ingestStatus.title}</strong>
                <span>{ingestStatus.detail}</span>
              </div>
              {activeTab === 'zip' ? (
                <label
                  className="dropzone"
                >
                <input
                  ref={uploadInputRef}
                  type="file"
                  accept=".zip,.tar,.gz,.tgz,.tar.gz,application/zip,application/gzip,application/x-tar"
                  onChange={(event) => {
                    const input = event.currentTarget;
                    const file = input.files?.[0];
                    if (!file) return;
                    runAction('upload', async () => {
                      try {
                        setIngestStatus({ title: '上传中', detail: `正在上传并解析 ${file.name}...`, tone: 'running' });
                        const result = await uploadIngestionDataset(file);
                        setCurrentDataset(result.dataset);
                        setSelectedFile(result.dataset.sampleFiles[0] ?? null);
                        setCurrentStep(2);
                        setRegistered(true);
                        setStatusText(`已上传 ${result.dataset.name}，可执行自动识别与预览。`);
                        setIngestStatus({
                          title: '上传完成',
                          detail: `${result.dataset.name} 已写入 SQLite，识别结果：${result.dataset.detectedFormat ?? '待识别'}`,
                          tone: 'done'
                        });
                      } finally {
                        input.value = '';
                      }
                    });
                  }}
                />
                <div className="upload-icon" aria-hidden="true">
                  <span className="zip-folder" />
                  <i>ZIP</i>
                </div>
                <strong>拖拽或选择数据集压缩包</strong>
                <span>{busy === 'upload' ? '正在上传并解析...' : '支持 ZIP、TAR、TAR.GZ、TGZ'}</span>
                <button type="button" onClick={() => uploadInputRef.current?.click()}>选择数据集压缩包</button>
              </label>
              ) : (
                <>
              <label className="field">
                本地路径
                <div className="path-input">
                  <input value={localPath} onChange={(event) => setLocalPath(event.target.value)} />
                  <button
                    type="button"
                    title="选择本地文件夹"
                    onClick={() => {
                      runAction('pick-folder', async () => {
                        setIngestStatus({ title: '选择文件夹', detail: '请在弹出的窗口中选择本地数据集文件夹。', tone: 'running' });
                        try {
                          const result = await pickLocalFolder();
                          if (result.path) {
                            setLocalPath(result.path);
                            setIngestStatus({ title: '已选择文件夹', detail: result.path, tone: 'done' });
                          } else {
                            setIngestStatus({ title: '未选择文件夹', detail: '你可以继续手动填写路径。', tone: 'warning' });
                          }
                        } catch (error) {
                          setIngestStatus({
                            title: '请手动填写服务器路径',
                            detail: error instanceof Error ? error.message : '当前远端环境无法打开图形化文件夹选择器。',
                            tone: 'warning'
                          });
                        }
                      });
                    }}
                  >
                    📁
                  </button>
                </div>
              </label>
                <div className="button-row single-action">
                  <button
                    className="primary-button"
                    onClick={() => {
                      runAction('register-detect-local', async () => {
                        setIngestStatus({ title: '登记中', detail: `正在登记 ${localPath}...`, tone: 'running' });
                        const registeredDataset = await registerLocalDataset(localPath);
                        setIngestStatus({ title: '识别中', detail: `正在扫描 ${registeredDataset.dataset.name}...`, tone: 'running' });
                        const result = await detectIngestionDataset(registeredDataset.dataset.id);
                        setCurrentDataset(result.dataset);
                        setSelectedFile(result.dataset.sampleFiles[0] ?? null);
                        setRegistered(true);
                        setCurrentStep(3);
                        setStatusText(`本地路径识别完成：${result.dataset.detectedFormat ?? '未知格式'}。`);
                        setIngestStatus({
                          title: result.dataset.detectedFormat ? '本地路径识别完成' : result.dataset.status,
                          detail: `格式：${result.dataset.detectedFormat ?? '未知'}，图片 ${result.dataset.imageCount}，标注 ${result.dataset.annotationCount}`,
                          tone: result.dataset.detectedFormat ? 'done' : 'warning'
                        });
                      });
                    }}
                  >
                    ⚡　{busy === 'register-detect-local' ? '识别中...' : '加载并识别本地路径'}
                  </button>
                </div>
              <p className="hint">本地路径会先写入后端 SQLite，再由后端扫描目录识别格式；如果路径不存在，会显示“路径不存在”。</p>
                </>
              )}
              <p className="help-text">识别格式支持：COCO、YOLO、YOLO-Ultralytics、Pascal VOC、CVAT、KITTI、DOTA、MOT、LabelMe、Datumaro 等。</p>
            </section>

            <section className="card preview-card">
              <h3>数据集预览</h3>
              <div className="preview-grid">
                <div className="tree-panel">
                  {directoryTree.length ? directoryTree.map((node) => (
                    <TreeNodeView
                      key={node.path}
                      node={node}
                      selectedFile={selectedPreviewFile}
                      expandedDirs={expandedDirSet}
                      onToggleDir={toggleDir}
                      onSelectFile={setSelectedFile}
                    />
                  )) : <div className="tree-empty">接入数据集后显示目录结构</div>}
                </div>
                <div className="sample-panel">
                  <div className="sample-title">{selectedPreviewFile ?? '内容预览'}</div>
                  {selectedPreviewFile ? (
                    <div className="file-preview">
                      {isImageFile(selectedPreviewFile) ? (
                        <div className="image-preview">
                          <img src={selectedFileUrl} alt={selectedPreviewFile} />
                          <a href={selectedFileUrl} target="_blank" rel="noreferrer">打开原图</a>
                        </div>
                      ) : isTextPreviewFile(selectedPreviewFile) ? (
                        <pre>{previewLoading ? '正在读取文件...' : previewError || previewText || '文件为空'}</pre>
                      ) : (
                        <div>
                          <span>{selectedPreviewFile.split('.').pop()?.toUpperCase() ?? 'FILE'}</span>
                          <strong title={selectedPreviewFile}>{selectedPreviewFile}</strong>
                          <a href={selectedFileUrl} target="_blank" rel="noreferrer">打开文件</a>
                        </div>
                      )}
                    </div>
                  ) : <div className="file-preview empty">从左侧目录选择文件后显示预览</div>}
                </div>
              </div>
            </section>

            <section className="card current-card">
              <div className="card-title-row">
                <h3>当前数据集</h3>
                <span className="success-badge">{currentDataset?.status ?? '待接入'}</span>
              </div>
              <dl className="meta-list">
                <div><dt>文件名</dt><dd>{currentDataset?.name ?? '-'}</dd></div>
                <div><dt>检测格式</dt><dd><Badge tone="blue">{currentDataset?.detectedFormat ?? '待识别'}</Badge></dd></div>
                <div><dt>图片数量</dt><dd>{currentDataset?.imageCount ?? 0}</dd></div>
                <div><dt>标注数量</dt><dd>{currentDataset?.annotationCount ?? 0}</dd></div>
                <div><dt>类别数量</dt><dd>{currentDataset?.categoryCount ?? 0}</dd></div>
                <div className="path-row"><dt>数据集路径</dt><dd title={currentDataset?.storedPath ?? ''}>{currentDataset?.storedPath ?? '-'}</dd></div>
                </dl>
                <div className="button-row single-action">
                  <button
                    className="primary-button"
                    onClick={() => {
                      if (!currentDataset) {
                        setError('请先上传压缩包或加载本地路径。');
                        return;
                      }
                      setCurrentStep(5);
                      setStatusText('已进入标准转换。');
                      setActivePage('standard');
                    }}
                  >
                    ↪　进入标准转换
                  </button>
                </div>
              </section>

            <section className="card table-card">
              <div className="card-title-row">
                <h3>接入数据集</h3>
                <button
                  type="button"
                  className="link-button"
                  onClick={() => runAction('refresh-datasets', async () => { await refreshAll(); })}
                >
                  ⟳ 刷新
                </button>
              </div>
              <div className="dataset-table-wrap">
                <table className="dataset-table">
                  <thead><tr><th>数据集名称</th><th>来源</th><th>检测格式</th><th>状态</th><th>操作</th></tr></thead>
                <tbody>
                  {datasetPagination.items.map((row) => (
                    <tr
                      key={row.id}
                      onClick={() => {
                        setCurrentDataset(row);
                        setSelectedFile(row.sampleFiles[0] ?? null);
                      }}
                    >
                      <td>{row.name}</td>
                      <td>{row.sourceType === 'upload' ? '上传' : '本地路径'}</td>
                      <td><Badge tone={formatTone(row.detectedFormat ?? '')}>{row.detectedFormat ?? '待识别'}</Badge></td>
                      <td><Badge tone={statusTone(row.status)}>{row.status}</Badge></td>
                      <td className="dataset-actions-cell">
                        <div className="dataset-row-actions">
                          <button
                          type="button"
                          className="table-action"
                          onClick={(event) => {
                            event.stopPropagation();
                            runAction('detect', async () => {
                              await detectDatasetFromTable(row);
                            });
                          }}
                        >
                          {busy === 'detect' && currentDataset?.id === row.id ? '识别中' : '识别格式'}
                        </button>
                        <button
                          type="button"
                          className="table-action"
                          onClick={(event) => {
                            event.stopPropagation();
                            setCurrentDataset(row);
                            setSelectedFile(row.sampleFiles[0] ?? null);
                            setCurrentStep(5);
                            setStatusText('已进入标准转换。');
                            setActivePage('standard');
                          }}
                        >
                          转换
                        </button>
                        <button
                          type="button"
                          className="table-action danger"
                          onClick={(event) => {
                            event.stopPropagation();
                            removeDataset(row);
                          }}
                        >
                          删除
                        </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
                </table>
              </div>
              <PaginationFooter
                total={datasets.length}
                page={datasetPage}
                pageCount={datasetPagination.pageCount}
                onPrev={() => setDatasetPage((page) => Math.max(1, page - 1))}
                onNext={() => setDatasetPage((page) => Math.min(datasetPagination.pageCount, page + 1))}
              />
            </section>

            <section className="card support-card">
              <div className="card-title-row">
                <h3>格式支持</h3>
                <a>查看文档</a>
              </div>
              {supportGroups.map(([title, ids]) => (
                <div key={title as string} className="support-group">
                  <span>{title}</span>
                  <div>
                    {(ids as string[]).map((id) => (
                      <button key={id}>{formatLookup.get(id)?.label ?? id}</button>
                    ))}
                  </div>
                </div>
              ))}
            </section>

            <section className="card task-card">
              <div className="card-title-row">
                <h3>接入任务</h3>
                <span className="subtle-note">后端 SQLite 记录</span>
              </div>
              <table>
                <thead><tr><th>任务 ID</th><th>任务名称</th><th>接入方式</th><th>状态</th><th>耗时</th><th>创建时间</th><th>操作</th></tr></thead>
                <tbody>
                  {jobPagination.items.map((job) => (
                    <tr
                      key={job.id}
                      className={selectedJob?.id === job.id ? 'selected-row' : ''}
                      onClick={() => setSelectedJob(job)}
                    >
                      <td>{job.id}</td>
                      <td>{job.datasetName}</td>
                      <td>{job.method}</td>
                      <td><Badge tone={job.status === '失败' ? 'red' : 'green'}>{job.status}</Badge></td>
                      <td>{job.duration}</td>
                      <td>{formatDate(job.createdAt)}</td>
                      <td>
                        <button
                          type="button"
                          className="table-action"
                          onClick={(event) => {
                            event.stopPropagation();
                            setSelectedJob(job);
                          }}
                        >
                          {job.action}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {selectedJob ? (
                <div className="job-detail">
                  <div><span>任务 ID</span><strong>{selectedJob.id}</strong></div>
                  <div><span>数据集</span><strong>{selectedJob.datasetName}</strong></div>
                  <div><span>任务来源</span><strong>{selectedJob.method}</strong></div>
                  <div><span>状态</span><strong>{selectedJob.status}</strong></div>
                  <div><span>创建时间</span><strong>{formatDate(selectedJob.createdAt)}</strong></div>
                  <div><span>说明</span><strong>该任务由后端接入接口写入 SQLite，用于追踪上传、登记和识别过程。</strong></div>
                </div>
              ) : null}
              <PaginationFooter
                total={jobs.length}
                page={jobPage}
                pageCount={jobPagination.pageCount}
                onPrev={() => setJobPage((page) => Math.max(1, page - 1))}
                onNext={() => setJobPage((page) => Math.min(jobPagination.pageCount, page + 1))}
              />
            </section>
          </section>
          </>
          )}
        </section>
      </main>
    </div>
  );
}

function OverviewDashboard({
  summary,
  jobs,
  assetStats,
  onNavigate
}: {
  summary: IngestionSummary;
  jobs: IngestionJob[];
  assetStats: PublicDatasetStats | null;
  onNavigate: (page: AppPage) => void;
}) {
  const recentTasks = jobs.slice(0, 2).map((job) => ({
    time: formatDate(job.createdAt),
    type: job.method === 'upload' ? '数据接入' : '本地登记',
    name: job.datasetName,
    status: job.status,
    duration: job.duration || '00:00:01',
    action: '查看'
  }));
  const taskRows = [
    ...recentTasks,
    { time: '2025/5/28 11:40:16', type: '自定义转换', name: 'DeepSeek 车道线集', status: '已发布', duration: '--', action: '编辑' },
    { time: '2025/5/28 19:27:04', type: '自动化评估', name: '道路事件个体统计轨迹', status: '已完成', duration: '00:01:20', action: '查看结果' },
    { time: '2025/5/28 12:00:35', type: '数据扩展增强', name: '南京行人流仿真任务_20250528_01', status: '已完成', duration: '00:00:18', action: '预览' }
  ].slice(0, 5);
  const assetTotal = assetStats?.total ?? 0;
  const overviewCards = [
    { tone: 'blue', icon: '▰', label: '接入数据集数', value: String(summary.uploadedDatasets + summary.localDatasets), sub: '含原始数据、数据增强、压缩包上传等方式' },
    { tone: 'green', icon: '▣', label: '数据集资产数', value: String(assetTotal), sub: '已完成登记并纳入资产管理' },
    { tone: 'purple', icon: '↔', label: '转换任务数', value: '48', sub: '包含标准转换与自定义转换' },
    { tone: 'orange', icon: '▤', label: '评估任务数', value: '16', sub: '已完成自动化质量评估' },
    { tone: 'cyan', icon: '✦', label: '增强任务数', value: '6', sub: '包含合成行人生成与数据合成任务' }
  ];
  const moduleCards = [
    { icon: '▣', title: '数据集资产', desc: '查询、检索和管理已接入的数据集资产。', meta: `当前资产：${assetTotal} 个`, button: '进入资产库', page: 'publicSearch' as AppPage },
    { icon: '⬆', title: '数据集接入', desc: '支持压缩包上传、本地路径登记和格式自动识别。', meta: '最新接入：custom_Datumaro Template...', button: '开始接入', page: 'ingestion' as AppPage },
    { icon: '↔', title: '标准转换', desc: '基于 Datumaro 支持 COCO、YOLO、VOC、LabelMe 等格式转换。', meta: '当前引擎：Datumaro → COCO', button: '进入转换', page: 'standard' as AppPage },
    { icon: '</>', title: '自定义转换', desc: '基于 DeepSeek 自动生成转换脚本，支持样本验证和模板管理。', meta: '已配置模型：DeepSeek', button: '进入自定义转换', page: 'custom' as AppPage },
    { icon: '◔', title: '自动化评估', desc: '基于质量评测和指标打分，生成评估结果。', meta: '最近任务分：92.26 分', button: '开始评估', page: 'qualityEvaluation' as AppPage },
    { icon: '▰', title: '数据扩展增强', desc: '支持仿真扩充生成图像和标注，扩展数据增强样本。', meta: '增强任务：6 个', button: '进入增强', page: 'dataEnhancement' as AppPage }
  ];
  return (
    <div className="overview-page">
      <div className="overview-head">
        <div>
          <h2>总览</h2>
          <p>集中展示交通数据平台的数据资产、处理任务、质量评估、系统状态与核心功能入口。</p>
        </div>
        <div className="overview-actions">
          <button type="button" onClick={() => onNavigate('ingestion')}>＋ 接入数据集</button>
          <button type="button" onClick={() => onNavigate('qualityEvaluation')}>◎ 开始自动化评估</button>
        </div>
      </div>

      <section className="overview-metrics">
        {overviewCards.map((card) => (
          <div key={card.label} className="overview-metric-card">
            <div className={`overview-metric-icon ${card.tone}`}>{card.icon}</div>
            <div><span>{card.label}</span><strong>{card.value}<em>个</em></strong><p>{card.sub}</p></div>
          </div>
        ))}
      </section>

      <section className="overview-module-grid">
        {moduleCards.map((card) => (
          <article key={card.title} className="overview-module-card">
            <div className={`overview-module-icon ${card.page}`}>{card.icon}</div>
            <h3>{card.title}</h3>
            <p>{card.desc}</p>
            <span>{card.meta}</span>
            <button type="button" onClick={() => onNavigate(card.page)}>{card.button}</button>
          </article>
        ))}
      </section>

      <section className="overview-main-grid">
        <div className="overview-card overview-tasks-card">
          <div className="overview-card-head"><h3>最近任务 <span className="planning-badge">规划中</span></h3><button type="button">查看更多 &gt;</button></div>
          <table className="overview-task-table"><thead><tr><th>时间</th><th>任务类型</th><th>数据集 / 任务名称</th><th>状态</th><th>耗时</th><th>操作</th></tr></thead><tbody>
            {taskRows.map((task) => <tr key={`${task.time}-${task.name}`}><td>{task.time}</td><td>{task.type}</td><td>{task.name}</td><td><span className={`overview-status ${task.status.includes('失败') ? 'warn' : 'done'}`}>{task.status}</span></td><td>{task.duration}</td><td><a>{task.action}</a></td></tr>)}
          </tbody></table>
        </div>
        <div className="overview-card quality-summary-card">
          <h3>质量评估摘要 <span className="planning-badge">规划中</span></h3>
          <div className="quality-score"><strong>92.26</strong><span>分</span></div>
          <p>风险等级：<em>低风险</em></p>
          <dl><div><dt>高风险点位</dt><dd>5</dd></div><div><dt>模型覆盖率</dt><dd>80.7%</dd></div><div><dt>因子覆盖</dt><dd>30 / 30</dd></div><div><dt>最近评估任务</dt><dd>已完成</dd></div></dl>
          <div className="quality-bars"><span>低分指标摘要</span><label>内容多样性<i style={{ width: '49%' }} /></label><label>内容完整性<i style={{ width: '66%' }} /></label><label>内容准确性<i style={{ width: '71%' }} /></label><label>辅助数据质量<i style={{ width: '81%' }} /></label></div>
        </div>
        <div className="overview-card system-card"><h3>系统状态</h3>{['Datumaro|可用', 'DeepSeek|已配置', '后端服务|正常', '任务队列|空闲 (0)', '存储空间|正常 (data)', 'Python 环境|3.13.11'].map((item) => { const [name, value] = item.split('|'); return <div key={name} className="system-row"><span>{name}</span><b /> <em>{value}</em></div>; })}</div>
      </section>

      <section className="overview-distribution-grid">
        <DistributionCard title="业务分类分布" items={assetStats?.businessDistribution ?? []} />
        <DistributionCard title="主交通场景分布" items={assetStats?.overviewTrafficScenarioDistribution ?? []} />
        <DistributionCard title="主任务类型分布" items={assetStats?.overviewTaskTypeDistribution ?? []} />
        <OverviewRatingCard items={assetStats?.recommendationDistribution ?? []} />
      </section>

      <section className="overview-eval-workbench overview-card">
        <div><h3>自动化评估工作台</h3><p>从 Manifest 到评估结果，一站式配置、发起和查看。</p></div>
        <div className="eval-mini-cards"><span><strong>92.26</strong>当前总得分</span><span><strong>80.7</strong>高风险点位</span><span><strong>已完成</strong>最近任务</span><span><strong>30 / 30</strong>因子覆盖</span></div>
        <div className="eval-actions"><button type="button" onClick={() => onNavigate('qualityEvaluation')}>开始自动化评估</button><button type="button" onClick={() => onNavigate('qualityResults')}>查看评估结果</button><button type="button" onClick={() => onNavigate('qualityOperators')}>算子管理</button></div>
      </section>
    </div>
  );
}

function DistributionCard({ title, items }: { title: string; items: PublicDatasetStats['businessDistribution'] }) {
  const total = items.reduce((sum, item) => sum + item.value, 0);
  const topItems = items.slice(0, 5);
  const topValueTotal = topItems.reduce((sum, item) => sum + item.value, 0);
  const topPercentageTotal = topItems.reduce((sum, item) => sum + item.percentage, 0);
  const otherValue = Math.max(0, total - topValueTotal);
  const otherPercentage = Math.max(0, Number((100 - topPercentageTotal).toFixed(1)));
  const displayItems = otherValue > 0
    ? [...topItems, { label: '其他', value: otherValue, percentage: otherPercentage }]
    : topItems;
  const colors = buildOverviewDonutStops(displayItems);
  return (
    <div className="overview-card distribution-card">
      <h3>{title}</h3>
      <div className="distribution-body">
        <div className="donut" style={{ background: colors }} />
        <ul>{displayItems.map((item, index) => <li key={item.label} className={item.label === '其他' ? 'distribution-color-other' : `distribution-color-${index + 1}`}><i /><span className="distribution-label" title={item.label}>{item.label}</span><span className="distribution-value">{item.value} ({item.percentage}%)</span></li>)}</ul>
      </div>
      <p>总计 {total}</p>
    </div>
  );
}

function MultiLabelDistributionCard({ title, items, total }: { title: string; items: PublicDatasetStats['businessDistribution']; total: number }) {
  const displayItems = items.slice(0, 5);
  return (
    <div className="overview-card distribution-card multi-label-distribution-card">
      <h3>{title}</h3>
      <div className="distribution-bars">
        {displayItems.map((item, index) => (
          <div key={item.label} className={`distribution-bar-row distribution-color-${index + 1}`}>
            <div><i /><span title={item.label}>{item.label}</span><em>{item.value} ({item.percentage}%)</em></div>
            <b><strong style={{ width: `${Math.min(100, item.percentage)}%` }} /></b>
          </div>
        ))}
      </div>
      <p>按 {total} 个数据集统计，单个数据集可包含多个标签</p>
    </div>
  );
}

function OverviewRatingCard({ items }: { items: PublicDatasetStats['recommendationDistribution'] }) {
  const total = items.reduce((sum, item) => sum + item.value, 0);
  const max = Math.max(1, ...items.map((item) => item.value));
  return (
    <div className="overview-card rating-card">
      <h3>推荐等级分布</h3>
      {items.map((item) => <div key={item.label} className="rating-row"><span>{recommendationStars(item.label)}</span><i><b style={{ width: `${Math.max(6, item.value / max * 100)}%` }} /></i><em>{item.value}</em></div>)}
      <p>总计 {total}</p>
    </div>
  );
}

function buildOverviewDonutStops(items: PublicDatasetStats['businessDistribution']) {
  const colors = ['#1473ff', '#23c4ad', '#ff7a59', '#ffb32c', '#8e62ff', '#e2e8f0'];
  let start = 0;
  const stops = items.map((item, index) => {
    const end = start + item.percentage;
    const stop = `${colors[index % colors.length]} ${start}% ${end}%`;
    start = end;
    return stop;
  });
  return stops.length ? `conic-gradient(${stops.join(', ')})` : '#e8eff9';
}

function StatusPill({ icon, label, value, dot }: { icon?: string; label: string; value: string; dot?: boolean }) {
  return (
    <div className="status-pill">
      {dot ? <i /> : <span>{icon}</span>}
      <strong>{label}</strong>
      <em>{value}</em>
    </div>
  );
}

function KpiCard({ tone, icon, label, value }: { tone: string; icon: string; label: string; value: string }) {
  return (
    <div className="kpi-card">
      <div className={`kpi-icon ${tone}`}>{icon}</div>
      <div>
        <span>{label}</span>
        <strong>{value}</strong>
      </div>
    </div>
  );
}

function CustomConversionPage({
  dataset,
  datasets,
  onDatasetChange,
  onDatasetsRefresh
}: {
  dataset: IngestionDataset | null;
  datasets: IngestionDataset[];
  onDatasetChange: (dataset: IngestionDataset | null) => void;
  onDatasetsRefresh: () => Promise<IngestionDataset[]>;
}) {
  const [requirement, setRequirement] = useState('读取给定小样本数据集，自动分析字段、标签和媒体文件，生成 Datumaro Format 输出：annotations/default.json 必须包含 dm_format_version、info、categories、items，可将源字段保存在 attributes 中。');
  const [taskId, setTaskId] = useState('');
  const [sampleSummary, setSampleSummary] = useState<CustomSampleSummary | null>(null);
  const [convertPlan, setConvertPlan] = useState<Record<string, unknown> | null>(null);
  const [convertPlanDraft, setConvertPlanDraft] = useState('');
  const [codePreview, setCodePreview] = useState('');
  const [codeDraft, setCodeDraft] = useState('');
  const [securityReport, setSecurityReport] = useState<CustomSecurityReport | null>(null);
  const [executionReport, setExecutionReport] = useState<CustomExecutionReport | null>(null);
  const [validationReport, setValidationReport] = useState<CustomValidationReport | null>(null);
  const [templateName, setTemplateName] = useState('自定义数据转 Datumaro Format');
  const [templateDesc, setTemplateDesc] = useState('基于小样本生成的 Datumaro Format 转换模板，可用于同结构大规模数据集。');
  const [templateVersion, setTemplateVersion] = useState('v001');
  const [templateResult, setTemplateResult] = useState('');
  const [templates, setTemplates] = useState<CustomTemplate[]>([]);
  const [selectedTemplateId, setSelectedTemplateId] = useState('');
  const [templateEditName, setTemplateEditName] = useState('');
  const [templateEditDesc, setTemplateEditDesc] = useState('');
  const [templateEditVersion, setTemplateEditVersion] = useState('');
  const [templateEditScript, setTemplateEditScript] = useState('');
  const [templateDatasetId, setTemplateDatasetId] = useState('');
  const [templateOutputName, setTemplateOutputName] = useState('');
  const [templateOutputVersion, setTemplateOutputVersion] = useState('v001');
  const [templateOutputDesc, setTemplateOutputDesc] = useState('');
  const [templateRunResult, setTemplateRunResult] = useState<TemplateRunResult | null>(null);
  const [directoryPreview, setDirectoryPreview] = useState<DirectoryPreviewState | null>(null);
  const [directoryPreviewText, setDirectoryPreviewText] = useState('');
  const [directoryPreviewError, setDirectoryPreviewError] = useState('');
  const [taskNotice, setTaskNotice] = useState('');
  const [deepSeekConfig, setDeepSeekConfig] = useState<DeepSeekConfig | null>(null);
  const [deepSeekKey, setDeepSeekKey] = useState('');
  const [deepSeekBaseUrl, setDeepSeekBaseUrl] = useState('https://api.deepseek.com');
  const [deepSeekModel, setDeepSeekModel] = useState('deepseek-v4-flash');
  const [deepSeekTestResult, setDeepSeekTestResult] = useState('');
  const [deepSeekLoadError, setDeepSeekLoadError] = useState('');
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const uploadInputRef = useRef<HTMLInputElement | null>(null);
  const selectedDataset = dataset ?? datasets[0] ?? null;
  const selectedTemplate = templates.find((item) => item.template_id === selectedTemplateId) ?? null;
  const selectedTemplateDataset = datasets.find((item) => item.id === (templateDatasetId || selectedDataset?.id)) ?? selectedDataset;

  const loadDeepSeekConfig = async () => {
    try {
      const config = await getDeepSeekConfig();
      setDeepSeekConfig(config);
      setDeepSeekBaseUrl(config.base_url);
      setDeepSeekModel(config.model);
      setDeepSeekLoadError('');
    } catch (err) {
      setDeepSeekLoadError(err instanceof Error ? err.message : String(err));
    }
  };

  useEffect(() => {
    loadDeepSeekConfig();
    refreshTemplates().catch((err) => setTaskNotice(`模板读取失败：${err instanceof Error ? err.message : String(err)}`));
  }, []);

  useEffect(() => {
    if (!templateDatasetId && selectedDataset) setTemplateDatasetId(selectedDataset.id);
  }, [selectedDataset?.id, templateDatasetId]);

  useEffect(() => {
    setTemplateEditName(selectedTemplate?.template_name ?? '');
    setTemplateEditDesc(selectedTemplate?.template_desc ?? '');
    setTemplateEditVersion(selectedTemplate?.version ?? '');
    setTemplateEditScript(selectedTemplate?.generated_script ?? '');
  }, [selectedTemplate?.template_id]);

  useEffect(() => {
    const sourceName = selectedTemplateDataset?.name ?? selectedDataset?.name ?? 'dataset';
    const templateLabel = selectedTemplate?.template_name ?? 'Datumaro';
    setTemplateOutputName(`${sourceName}_${templateLabel}_Datumaro`);
    setTemplateOutputVersion(selectedTemplate?.version ?? 'v001');
    setTemplateOutputDesc(selectedTemplate?.template_desc ?? '');
  }, [selectedTemplate?.template_id, selectedTemplateDataset?.id]);

  const refreshTemplates = async () => {
    const payload = await listCustomTemplates();
    setTemplates(payload.templates);
    setSelectedTemplateId((current) => payload.templates.some((item) => item.template_id === current) ? current : payload.templates[0]?.template_id || '');
  };

  const runStep = async (label: string, action: () => Promise<void>) => {
    setBusy(label);
    setError('');
    try {
      await action();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy('');
    }
  };

  const createTask = () => runStep('create', async () => {
    if (!selectedDataset) throw new Error('请先在数据集接入中上传或登记数据集。');
    setTaskId('');
    setTaskNotice('');
    setSampleSummary(null);
    setConvertPlan(null);
    setConvertPlanDraft('');
    setCodePreview('');
    setCodeDraft('');
    setSecurityReport(null);
    setExecutionReport(null);
    setValidationReport(null);
    setTemplateResult('');
    setTemplateRunResult(null);
    setDirectoryPreview(null);
    setDirectoryPreviewText('');
    setDirectoryPreviewError('');
    await runSmallSampleConversionTest({
      datasetId: selectedDataset.id,
      requirement,
      services: {
        createTask: createCustomConvertTask,
        parseSample: parseCustomSample,
        generatePlan: generateCustomPlan,
        generateCode: generateCustomCode,
        runSecurityCheck: runCustomSecurityCheck,
        runValidation: runCustomValidation,
        validateOutput: validateCustomOutput
      },
      onNotice: setTaskNotice,
      onTaskCreated: setTaskId,
      onParsed: setSampleSummary,
      onPlan: (plan) => {
        setConvertPlan(plan);
        setConvertPlanDraft(JSON.stringify(plan, null, 2));
      },
      onCode: (code) => {
        setCodePreview(code);
        setCodeDraft(code);
      },
      onSecurity: setSecurityReport,
      onExecution: setExecutionReport,
      onValidation: setValidationReport
    });
  });

  const parsePlanDraft = () => {
    try {
      const parsed = JSON.parse(convertPlanDraft);
      if (!parsed || Array.isArray(parsed) || typeof parsed !== 'object') {
        throw new Error('转换方案必须是 JSON 对象。');
      }
      return parsed as Record<string, unknown>;
    } catch (err) {
      throw new Error(`转换方案 JSON 无法解析：${err instanceof Error ? err.message : String(err)}`);
    }
  };

  const generatePlanStep = () => runStep('plan', async () => {
    const response = await generateCustomPlan(taskId);
    setConvertPlan(response.convert_plan);
    setConvertPlanDraft(JSON.stringify(response.convert_plan, null, 2));
    setCodePreview('');
    setCodeDraft('');
    setSecurityReport(null);
    setExecutionReport(null);
    setValidationReport(null);
    setTaskNotice('转换方案已生成，请确认或修改转换方案后再生成脚本。');
  });

  const confirmPlanAndGenerateCode = () => runStep('code', async () => {
    const editedPlan = parsePlanDraft();
    const saved = await updateCustomPlan(taskId, editedPlan);
    setConvertPlan(saved.convert_plan);
    setConvertPlanDraft(JSON.stringify(saved.convert_plan, null, 2));
    const code = await generateCustomCode(taskId);
    setCodePreview(code.code_preview);
    setCodeDraft(code.code_preview);
    setSecurityReport(null);
    setExecutionReport(null);
    setValidationReport(null);
    setTaskNotice('转换脚本已生成，请确认或修改脚本后再执行小样本转换。');
  });

  const confirmScriptAndRunSample = () => runStep('execute-sample', async () => {
    const editedCode = codeDraft.trimEnd() + '\n';
    await updateCustomScript(taskId, editedCode);
    setCodePreview(editedCode);
    const security = await runCustomSecurityCheck(taskId);
    setSecurityReport(security);
    if (!security.passed) {
      throw new Error(`安全检查未通过：${security.blocked_items.join('，') || '存在风险项'}`);
    }
    const execution = await runCustomValidation(taskId);
    setExecutionReport(execution);
    if (!execution.passed) {
      throw new Error(`小样本转换执行失败：${execution.stderr || execution.stdout || `exit ${execution.exit_code}`}`);
    }
    const validation = await validateCustomOutput(taskId);
    setValidationReport(validation);
    if (!validation.passed) {
      throw new Error(`输出校验未通过：${validation.errors.join('，') || 'Datumaro Format 不完整'}`);
    }
    setTaskNotice(`小样本转换测试完成：${taskId}`);
  });

  const canParse = Boolean(taskId);
  const canPlan = Boolean(sampleSummary);
  const canCode = Boolean(convertPlan && convertPlanDraft.trim());
  const canSecurity = Boolean(codePreview && codeDraft.trim());
  const canExecute = Boolean(securityReport?.passed);
  const canValidate = Boolean(executionReport?.passed);
  const canPublish = Boolean(securityReport?.passed && validationReport?.passed);
  const templateOutputFiles = Array.isArray(templateRunResult?.execution_report?.output_summary?.files)
    ? templateRunResult.execution_report.output_summary.files.filter((file): file is string => typeof file === 'string')
    : [];
  const sampleOutputFiles = Array.isArray(executionReport?.output_summary?.files)
    ? executionReport.output_summary.files.filter((file): file is string => typeof file === 'string')
    : [];
  const outputComparisonFiles = templateOutputFiles.length ? templateOutputFiles : sampleOutputFiles;
  const sourceComparisonFiles = templateRunResult
    ? (selectedTemplateDataset?.directoryTree ?? [])
    : (sampleSummary?.validation_files?.length ? sampleSummary.validation_files : (sampleSummary?.file_tree ?? []));
  const sourceComparisonDatasetId = templateRunResult ? selectedTemplateDataset?.id : selectedDataset?.id;
  const outputComparisonTaskId = templateRunResult?.task_id ?? (executionReport ? taskId : '');
  useEffect(() => {
    let cancelled = false;
    setDirectoryPreviewText('');
    setDirectoryPreviewError('');
    if (!directoryPreview || !isTextPreviewFile(directoryPreview.path)) return;
    fetch(directoryPreview.url)
      .then((response) => {
        if (!response.ok) throw new Error(`文件读取失败：${response.status}`);
        return response.text();
      })
      .then((text) => {
        if (!cancelled) setDirectoryPreviewText(text.slice(0, 20000));
      })
      .catch((err) => {
        if (!cancelled) setDirectoryPreviewError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      cancelled = true;
    };
  }, [directoryPreview?.url]);

  const openDirectoryFile = (side: 'source' | 'output', path: string) => {
    if (side === 'source') {
      if (!sourceComparisonDatasetId) return;
      setDirectoryPreview({ side, path, url: ingestionFileUrl(sourceComparisonDatasetId, path) });
      return;
    }
    if (!outputComparisonTaskId) return;
    setDirectoryPreview({ side, path, url: customOutputFileUrl(outputComparisonTaskId, path) });
  };

  const saveDeepSeekConfig = () => runStep('deepseek-config', async () => {
    const config = await updateDeepSeekConfig({
      api_key: deepSeekKey.trim() || undefined,
      base_url: deepSeekBaseUrl,
      model: deepSeekModel
    });
    setDeepSeekConfig(config);
    setDeepSeekKey('');
  });
  const testDeepSeek = () => runStep('deepseek-test', async () => {
    setDeepSeekTestResult('正在测试连接...');
    try {
      const result = await testDeepSeekConfig();
      setDeepSeekTestResult(result.ok ? `连通成功：${result.reply}` : `已返回响应，但内容不是 pong：${result.reply}`);
    } catch (err) {
      setDeepSeekTestResult(`测试失败：${err instanceof Error ? err.message : String(err)}`);
      throw err;
    }
  });
  const deleteDeepSeek = () => runStep('deepseek-delete', async () => {
    await deleteDeepSeekConfig();
    setDeepSeekConfig({ configured: false, source: 'none', base_url: deepSeekBaseUrl, model: deepSeekModel, api_key_masked: '' });
    setDeepSeekKey('');
    setDeepSeekTestResult('已删除本地配置');
  });

  return (
    <section>
      <div className="breadcrumb">数据处理　/　<strong>自定义转换</strong></div>
      <h2 className="page-title">自定义转换</h2>
      <p className="page-subtitle">基于已接入数据集的小样本调用 DeepSeek 生成 Datumaro Format 转换脚本，并通过安全检查、本地验证、输出校验后发布模板。</p>
      {error ? <div className="error-banner">{error}</div> : null}

      <div className="custom-convert-grid">
        <section className="standard-card custom-config-status-card">
          <h3>DeepSeek 配置</h3>
          {deepSeekLoadError ? (
            <div className="custom-config-error">
              <span>配置读取失败：{deepSeekLoadError}</span>
              <button type="button" className="inline-retry-button" onClick={loadDeepSeekConfig}>重新读取</button>
            </div>
          ) : null}
          <div className={`deepseek-status ${deepSeekConfig?.configured ? 'done' : 'missing'}`}>
            <strong>{deepSeekConfig?.configured ? '已配置' : '未配置'}</strong>
            <span>{deepSeekConfig?.configured ? `${deepSeekConfig.api_key_masked} · ${deepSeekConfig.source}` : '请填写 API Key 后再生成方案和脚本'}</span>
          </div>
          <div className="form-row two">
            <label><span>Base URL</span><input value={deepSeekBaseUrl} onChange={(event) => setDeepSeekBaseUrl(event.target.value)} /></label>
            <label><span>模型</span><select value={deepSeekModel} onChange={(event) => setDeepSeekModel(event.target.value)}>
              {DEEPSEEK_MODEL_OPTIONS.map((model) => <option key={model} value={model}>{model}</option>)}
            </select></label>
          </div>
          <label className="custom-requirement compact">
            <span>API Key（留空则保留已有配置）</span>
            <input type="password" value={deepSeekKey} onChange={(event) => setDeepSeekKey(event.target.value)} placeholder={deepSeekConfig?.api_key_masked || 'sk-...'} />
          </label>
          <div className="custom-card-actions">
            <button className="primary-button" type="button" disabled={busy === 'deepseek-config'} onClick={saveDeepSeekConfig}>
              {busy === 'deepseek-config' ? '保存中...' : '保存 DeepSeek 配置'}
            </button>
            <button className="mini-button" type="button" disabled={busy === 'deepseek-test'} onClick={testDeepSeek}>
              {busy === 'deepseek-test' ? '测试中...' : '测试连接'}
            </button>
            <button className="mini-button" type="button" disabled={busy === 'deepseek-delete'} onClick={deleteDeepSeek}>
              {busy === 'deepseek-delete' ? '删除中...' : '删除配置'}
            </button>
          </div>
          {deepSeekTestResult ? <p className={`collapsed-hint ${deepSeekTestResult.startsWith('测试失败') ? 'failed' : ''}`}>{deepSeekTestResult}</p> : null}
        </section>

        <section className="standard-card custom-config-card">
          <h3>任务配置</h3>
          <div className="form-row">
            <label>
              <span>已接入数据集</span>
              <select value={selectedDataset?.id ?? ''} onChange={(event) => onDatasetChange(datasets.find((item) => item.id === event.target.value) ?? null)}>
                {datasets.length ? datasets.map((item) => (
                  <option key={item.id} value={item.id}>{item.name} | {item.detectedFormat ?? '待识别'}</option>
                )) : <option value="">暂无数据集</option>}
              </select>
            </label>
          </div>
          <div className="form-row">
            <label><span>目标格式</span><input readOnly value="Datumaro Format" /></label>
          </div>
          <label className="custom-requirement">
            <span>格式描述与转换要求</span>
            <textarea value={requirement} onChange={(event) => setRequirement(event.target.value)} />
          </label>
          <div className="custom-card-actions">
            <button className="primary-button" type="button" disabled={busy === 'create'} onClick={createTask}>
              {busy === 'create' ? '测试准备中...' : '小样本转换测试'}
            </button>
          </div>
          {taskNotice ? <p className="output-path">{taskNotice}</p> : taskId ? <p className="output-path">任务 ID：{taskId}</p> : null}
        </section>

        <section className="standard-card custom-flow-card">
          <div className="custom-flow-heading">
            <h3>流水线执行</h3>
            <span>生成方案和生成脚本后都会暂停，需人工确认后继续。</span>
          </div>
          <div className="custom-step-actions">
            <FlowStepButton
              index={1}
              title="解析样例"
              description="读取小样本目录和标注结构"
              status={sampleSummary ? 'done' : canParse ? 'ready' : 'locked'}
              statusText={sampleSummary ? '已完成' : canParse ? '可执行' : '先创建任务'}
              disabled={!canParse || busy === 'parse'}
              actionText={busy === 'parse' ? '解析中...' : sampleSummary ? '重新解析' : '解析样例'}
              onClick={() => runStep('parse', async () => {
                setSampleSummary((await parseCustomSample(taskId)).sample_summary);
                setTaskNotice(`小样本解析完成：${taskId}`);
              })}
            />
            <FlowStepButton
              index={2}
              title="生成方案"
              description="调用模型生成可编辑转换方案"
              status={convertPlan ? 'done' : canPlan ? 'ready' : 'locked'}
              statusText={convertPlan ? '待确认' : canPlan ? '可生成' : '先解析样例'}
              disabled={!canPlan || busy === 'plan'}
              actionText={busy === 'plan' ? '生成中...' : convertPlan ? '重新生成方案' : '生成方案'}
              onClick={generatePlanStep}
            />
            <FlowStepButton
              index={3}
              title="确认方案并生成脚本"
              description="检查或修改方案后点击确认"
              status={codePreview ? 'done' : canCode ? 'confirm' : 'locked'}
              statusText={codePreview ? '已确认' : canCode ? '需人工确认' : '等待方案'}
              disabled={!canCode || busy === 'code'}
              actionText={busy === 'code' ? '生成中...' : codePreview ? '重新确认并生成' : '确认方案并生成脚本'}
              onClick={confirmPlanAndGenerateCode}
            />
            <FlowStepButton
              index={4}
              title="确认脚本并执行测试"
              description="检查或修改脚本后运行小样本"
              status={validationReport?.passed ? 'done' : canSecurity ? 'confirm' : securityReport?.passed === false || validationReport?.passed === false ? 'failed' : 'locked'}
              statusText={validationReport?.passed ? '测试通过' : canSecurity ? '需人工确认' : securityReport?.passed === false || validationReport?.passed === false ? '未通过' : '等待脚本'}
              disabled={!canSecurity || busy === 'execute-sample'}
              actionText={busy === 'execute-sample' ? '测试中...' : validationReport?.passed ? '重新执行测试' : '确认脚本并执行测试'}
              onClick={confirmScriptAndRunSample}
            />
          </div>
          {busy ? <p className="collapsed-hint">正在执行：{busy}</p> : null}
        </section>

        <DirectoryComparePanel
          sourceFiles={sourceComparisonFiles}
          outputFiles={outputComparisonFiles}
          preview={directoryPreview}
          previewText={directoryPreviewText}
          previewError={directoryPreviewError}
          onFileClick={openDirectoryFile}
        />

        <section className="standard-card custom-result-card">
          <h3>结果详情</h3>
          <div className="custom-result-tabs">
            <PreviewBlock title="样例摘要" value={sampleSummary} />
            <EditablePreviewBlock
              title="转换方案（可编辑）"
              value={convertPlanDraft}
              placeholder="生成方案后可在此修改 JSON，再点击确认方案并生成脚本。"
              onChange={setConvertPlanDraft}
            />
            <EditablePreviewBlock
              title="转换脚本（可编辑）"
              value={codeDraft}
              placeholder="确认方案生成脚本后可在此修改 Python 代码，再点击确认脚本并执行测试。"
              onChange={setCodeDraft}
              code
            />
            <PreviewBlock title="安全报告" value={securityReport} />
            <PreviewBlock title="执行报告" value={executionReport} />
            <PreviewBlock title="校验报告" value={validationReport} />
          </div>
        </section>

        <section className="standard-card custom-template-card">
          <h3>发布模板</h3>
          <div className="form-row">
            <label><span>模板名称</span><input value={templateName} onChange={(event) => setTemplateName(event.target.value)} /></label>
            <label><span>版本号</span><input value={templateVersion} onChange={(event) => setTemplateVersion(event.target.value)} /></label>
          </div>
          <label className="custom-requirement compact">
            <span>模板说明</span>
            <textarea value={templateDesc} onChange={(event) => setTemplateDesc(event.target.value)} />
          </label>
          <button
            className="execute-button"
            disabled={!canPublish || busy === 'publish'}
            onClick={() => runStep('publish', async () => {
              const result = await publishCustomTemplate(taskId, { template_name: templateName, template_desc: templateDesc, version: templateVersion });
              setTemplateResult(`模板已发布：${result.template_id}`);
              await refreshTemplates();
              setSelectedTemplateId(result.template_id);
            })}
          >
            {busy === 'publish' ? '发布中...' : '发布转换模板'}
          </button>
          {templateResult ? <p className="output-path">{templateResult}</p> : <p className="collapsed-hint">安全检查和输出校验通过后可发布模板。</p>}
          <div className="template-run-panel">
            <h4>模板化批量转换</h4>
            <div className="form-row two">
              <label><span>已有模板</span><select value={selectedTemplateId} onChange={(event) => setSelectedTemplateId(event.target.value)}>
                {templates.length ? templates.map((item) => (
                  <option key={item.template_id} value={item.template_id}>{item.template_name} | {item.version}</option>
                )) : <option value="">暂无模板</option>}
              </select></label>
              <label><span>目标数据集</span><select value={templateDatasetId || selectedDataset?.id || ''} onChange={(event) => setTemplateDatasetId(event.target.value)}>
                {datasets.length ? datasets.map((item) => (
                  <option key={item.id} value={item.id}>{item.name} | {item.detectedFormat ?? '待识别'}</option>
                )) : <option value="">暂无数据集</option>}
              </select></label>
            </div>
            <div className="form-row two">
              <label><span>保存数据集名称</span><input value={templateOutputName} onChange={(event) => setTemplateOutputName(event.target.value)} /></label>
              <label><span>保存版本号</span><input value={templateOutputVersion} onChange={(event) => setTemplateOutputVersion(event.target.value)} /></label>
            </div>
            <label className="custom-requirement compact">
              <span>保存描述</span>
              <textarea value={templateOutputDesc} onChange={(event) => setTemplateOutputDesc(event.target.value)} />
            </label>
            <button
              className="execute-button"
              disabled={!selectedTemplateId || !(templateDatasetId || selectedDataset?.id) || busy === 'template-run'}
              onClick={() => runStep('template-run', async () => {
                const datasetId = templateDatasetId || selectedDataset?.id;
                if (!datasetId) throw new Error('请先选择要转换的数据集。');
                setTaskNotice('正在加载模板并转换目标数据集...');
                const result = await runCustomTemplate(selectedTemplateId, datasetId, {
                  output_dataset_name: templateOutputName.trim(),
                  output_dataset_version: templateOutputVersion.trim() || 'v001',
                  output_dataset_desc: templateOutputDesc
                });
                setTemplateRunResult(result);
                if (result.registered_dataset) {
                  await onDatasetsRefresh();
                  onDatasetChange(result.registered_dataset);
                }
                setDirectoryPreview(null);
                setDirectoryPreviewText('');
                setDirectoryPreviewError('');
                setTaskNotice(`模板转换完成：${result.task_id}`);
              })}
            >
              {busy === 'template-run' ? '模板转换中...' : '使用模板转换数据集'}
            </button>
            {templateRunResult ? (
              <div className="template-output-summary">
                <p>模板运行任务：{templateRunResult.task_id}，状态：{templateRunResult.status}</p>
                <p><strong>生成数据集名称</strong><span>{templateRunResult.output_dataset_name}</span></p>
                <p><strong>版本</strong><span>{templateRunResult.output_dataset_version}</span></p>
                <p><strong>描述</strong><span>{templateRunResult.output_dataset_desc || '无'}</span></p>
                <p><strong>生成数据集路径</strong><span>{templateRunResult.output_path}</span></p>
              </div>
            ) : <p className="collapsed-hint">选择模板和已接入数据集后，可直接复用模板脚本进行大规模转换。</p>}
            <div className="template-manage-panel">
              <div className="template-manage-head">
                <h4>模板管理</h4>
                <button type="button" className="inline-retry-button" onClick={() => runStep('template-refresh', refreshTemplates)}>重新加载</button>
              </div>
              {templates.length ? (
                <>
                  <label className="template-manager-select">
                    <span>选择已有模板</span>
                    <select value={selectedTemplateId} onChange={(event) => setSelectedTemplateId(event.target.value)}>
                      {templates.map((item) => (
                        <option key={item.template_id} value={item.template_id}>{item.template_name} | {item.version}</option>
                      ))}
                    </select>
                  </label>
                  {selectedTemplate ? (
                    <>
                      <div className="template-manage-meta">
                        <span>ID：{selectedTemplate.template_id}</span>
                        <span>创建时间：{selectedTemplate.created_at}</span>
                      </div>
                      <div className="form-row two">
                        <label><span>模板名称</span><input value={templateEditName} onChange={(event) => setTemplateEditName(event.target.value)} /></label>
                        <label><span>版本号</span><input value={templateEditVersion} onChange={(event) => setTemplateEditVersion(event.target.value)} /></label>
                      </div>
                      <label className="custom-requirement compact">
                        <span>模板说明</span>
                        <textarea value={templateEditDesc} onChange={(event) => setTemplateEditDesc(event.target.value)} />
                      </label>
                      <label className="custom-requirement compact template-script-editor">
                        <span>生成的脚本</span>
                        <textarea value={templateEditScript} onChange={(event) => setTemplateEditScript(event.target.value)} spellCheck={false} />
                      </label>
                      <div className="template-manage-actions">
                        <button
                          type="button"
                          className="secondary-button"
                          disabled={!templateEditName.trim() || busy === 'template-update'}
                          onClick={() => runStep('template-update', async () => {
                            await updateCustomTemplate(selectedTemplate.template_id, {
                              template_name: templateEditName.trim(),
                              template_desc: templateEditDesc,
                              version: templateEditVersion.trim() || 'v001',
                              generated_script: templateEditScript
                            });
                            await refreshTemplates();
                            setTaskNotice('模板已更新。');
                          })}
                        >
                          {busy === 'template-update' ? '保存中...' : '保存模板修改'}
                        </button>
                        <button
                          type="button"
                          className="danger-outline-button"
                          disabled={busy === 'template-delete'}
                          onClick={() => runStep('template-delete', async () => {
                            if (!window.confirm(`确认删除模板“${selectedTemplate.template_name}”？删除后不可用于后续大规模转换。`)) return;
                            await deleteCustomTemplate(selectedTemplate.template_id);
                            setTemplateRunResult(null);
                            await refreshTemplates();
                            setTaskNotice('模板已删除。');
                          })}
                        >
                          {busy === 'template-delete' ? '删除中...' : '删除模板'}
                        </button>
                      </div>
                    </>
                  ) : <p className="collapsed-hint">请选择要管理的模板。</p>}
                </>
              ) : <p className="collapsed-hint">暂无可管理模板，发布模板后会自动出现在这里。</p>}
            </div>
          </div>
        </section>
      </div>
    </section>
  );
}

interface DirectoryPreviewState {
  side: 'source' | 'output';
  path: string;
  url: string;
}

function DirectoryComparePanel({
  sourceFiles,
  outputFiles,
  preview,
  previewText,
  previewError,
  onFileClick
}: {
  sourceFiles: string[];
  outputFiles: string[];
  preview: DirectoryPreviewState | null;
  previewText: string;
  previewError: string;
  onFileClick: (side: 'source' | 'output', path: string) => void;
}) {
  return (
    <section className="standard-card custom-compare-card">
      <h3>转换前后目录对比</h3>
      <div className="custom-directory-compare">
        <DirectorySnapshot
          title="转换前"
          side="source"
          subtitle={sourceFiles.length ? `${sourceFiles.length} 个输入文件` : '等待小样本输入'}
          files={sourceFiles}
          emptyText="点击小样本转换测试后显示输入目录。"
          selectedPath={preview?.side === 'source' ? preview.path : ''}
          onFileClick={onFileClick}
        />
        <DirectorySnapshot
          title="转换后"
          side="output"
          subtitle={outputFiles.length ? `${outputFiles.length} 个输出文件` : '等待本地验证输出'}
          files={outputFiles}
          emptyText="完成脚本生成、安全检查和本地验证后显示输出目录。"
          selectedPath={preview?.side === 'output' ? preview.path : ''}
          onFileClick={onFileClick}
        />
      </div>
      <DirectoryFilePreview preview={preview} text={previewText} error={previewError} />
    </section>
  );
}

function DirectorySnapshot({
  title,
  side,
  subtitle,
  files,
  emptyText,
  selectedPath,
  onFileClick
}: {
  title: string;
  side: 'source' | 'output';
  subtitle: string;
  files: string[];
  emptyText: string;
  selectedPath: string;
  onFileClick: (side: 'source' | 'output', path: string) => void;
}) {
  const tree = buildDirectoryTree(files);
  return (
    <article className="custom-directory-panel">
      <div className="custom-directory-head">
        <strong>{title}</strong>
        <span>{subtitle}</span>
      </div>
      {tree.length ? (
        <div className="custom-directory-tree">
          {tree.map((node) => (
            <StaticTreeNode
              key={node.path}
              node={node}
              side={side}
              selectedPath={selectedPath}
              onFileClick={onFileClick}
            />
          ))}
        </div>
      ) : <p className="custom-directory-empty">{emptyText}</p>}
    </article>
  );
}

function StaticTreeNode({
  node,
  side,
  selectedPath,
  onFileClick
}: {
  node: TreeNode;
  side: 'source' | 'output';
  selectedPath: string;
  onFileClick: (side: 'source' | 'output', path: string) => void;
}) {
  const label = node.type === 'dir' ? 'DIR' : isTextPreviewFile(node.path) ? 'TXT' : isImageFile(node.path) ? 'IMG' : 'FILE';
  return (
    <div className="custom-static-tree-node">
      {node.type === 'dir' ? (
        <div className="custom-static-tree-row dir">
          <span>{label}</span>
          <strong title={node.path}>{node.name}</strong>
        </div>
      ) : (
        <button
          type="button"
          className={`custom-static-tree-row file clickable ${selectedPath === node.path ? 'selected' : ''}`}
          onClick={() => onFileClick(side, node.path)}
        >
          <span>{label}</span>
          <strong title={node.path}>{node.name}</strong>
        </button>
      )}
      {node.children.length ? (
        <div className="custom-static-tree-children">
          {node.children.map((child) => (
            <StaticTreeNode
              key={child.path}
              node={child}
              side={side}
              selectedPath={selectedPath}
              onFileClick={onFileClick}
            />
          ))}
        </div>
      ) : null}
    </div>
  );
}

function DirectoryFilePreview({ preview, text, error }: { preview: DirectoryPreviewState | null; text: string; error: string }) {
  if (!preview) {
    return <div className="custom-file-preview empty">点击左侧或右侧目录中的文件查看内容。</div>;
  }
  const title = `${preview.side === 'source' ? '转换前' : '转换后'} / ${preview.path}`;
  return (
    <div className="custom-file-preview">
      <div className="custom-file-preview-head">
        <strong>{title}</strong>
        <a href={preview.url} target="_blank" rel="noreferrer">新窗口打开</a>
      </div>
      {error ? <p className="custom-file-preview-error">{error}</p> : isImageFile(preview.path) ? (
        <img src={preview.url} alt={preview.path} />
      ) : isTextPreviewFile(preview.path) ? (
        <pre>{text || '加载中...'}</pre>
      ) : (
        <p className="custom-file-preview-empty">该文件类型不支持内嵌预览，可点击右上角打开。</p>
      )}
    </div>
  );
}

type FlowStepStatus = 'locked' | 'ready' | 'confirm' | 'done' | 'failed';

function FlowStepButton({
  index,
  title,
  description,
  status,
  statusText,
  disabled,
  actionText,
  onClick
}: {
  index: number;
  title: string;
  description: string;
  status: FlowStepStatus;
  statusText: string;
  disabled: boolean;
  actionText: string;
  onClick: () => void;
}) {
  return (
    <article className={`custom-step-card ${status}`}>
      <div className="custom-step-card-head">
        <span>{index}</span>
        <strong>{title}</strong>
        <em>{statusText}</em>
      </div>
      <p>{description}</p>
      <button type="button" disabled={disabled} onClick={onClick}>{actionText}</button>
    </article>
  );
}

function StatusLine({ label, done, failed }: { label: string; done: boolean; failed?: boolean }) {
  return <div className={`custom-status-line ${failed ? 'failed' : done ? 'done' : ''}`}><span>{done ? '✓' : failed ? '!' : '○'}</span>{label}</div>;
}

function EditablePreviewBlock({
  title,
  value,
  placeholder,
  onChange,
  code
}: {
  title: string;
  value: string;
  placeholder: string;
  onChange: (value: string) => void;
  code?: boolean;
}) {
  return (
    <article className="custom-preview-block editable">
      <strong>{title}</strong>
      <textarea
        className={code ? 'code' : ''}
        value={value}
        placeholder={placeholder}
        spellCheck={false}
        onChange={(event) => onChange(event.target.value)}
      />
    </article>
  );
}

function PreviewBlock({ title, value, code }: { title: string; value: unknown; code?: boolean }) {
  const text = typeof value === 'string' ? value : value ? JSON.stringify(value, null, 2) : '等待生成';
  return (
    <article className="custom-preview-block">
      <strong>{title}</strong>
      <pre className={code ? 'code' : ''}>{text}</pre>
    </article>
  );
}

function Badge({ tone, children }: { tone: string; children: React.ReactNode }) {
  return <span className={`badge ${tone}`}>{children}</span>;
}


function DataEnhancementPage() {
  const [pointMode, setPointMode] = useState<'manual' | 'coordinate' | 'batch'>('manual');
  const [pedestrianX, setPedestrianX] = useState('0.82');
  const [pedestrianY, setPedestrianY] = useState('0.64');
  const [pedestrianBatchDir, setPedestrianBatchDir] = useState('/data/datasets/traffic/images');
  const [viewBatchMode, setViewBatchMode] = useState(false);
  const [viewBatchDir, setViewBatchDir] = useState('/data/datasets/traffic/view_source');
  const pedestrianUploadRef = useRef<HTMLInputElement>(null);
  const viewUploadRef = useRef<HTMLInputElement>(null);
  const pedestrianExampleInputRef = useRef<HTMLInputElement>(null);
  const pedestrianExampleResultRef = useRef<HTMLInputElement>(null);
  const pedestrianExampleUploadRef = useRef<HTMLInputElement>(null);
  const viewExampleUploadRef = useRef<HTMLInputElement>(null);
  const [pedestrianInput, setPedestrianInput] = useState<{ path: string; url: string } | null>(null);
  const [pedestrianResult, setPedestrianResult] = useState<{ path: string; url: string } | null>(null);
  const [pedestrianExamples, setPedestrianExamples] = useState<Array<{
    id: string;
    label: string;
    input: { path: string; url: string; name: string } | null;
    result: { path: string; url: string; name: string } | null;
    x?: number | null;
    y?: number | null;
  }>>(() => Array.from({ length: 6 }, (_, index) => ({
    id: `ped-example-${index + 1}`,
    label: `示例 ${index + 1}`,
    input: null,
    result: null,
    x: null,
    y: null
  })));
  const [activePedestrianExample, setActivePedestrianExample] = useState('ped-example-1');
  const [pedestrianExampleUploadTarget, setPedestrianExampleUploadTarget] = useState<{ id: string; kind: 'input' | 'result' } | null>(null);
  const [viewExamples, setViewExamples] = useState<Array<{
    id: string;
    label: string;
    input: { path: string; url: string; name: string } | null;
    result: { path: string; url: string; name: string } | null;
  }>>(() => Array.from({ length: 7 }, (_, index) => ({
    id: `view-example-${index + 1}`,
    label: `示例 ${index + 1}`,
    input: null,
    result: null
  })));
  const [activeViewExample, setActiveViewExample] = useState('view-example-1');
  const [viewExampleUploadTarget, setViewExampleUploadTarget] = useState<{ id: string; kind: 'input' | 'result' } | null>(null);
  const [viewInput, setViewInput] = useState<{ path: string; url: string } | null>(null);
  const [viewResult, setViewResult] = useState<{ path: string; url: string } | null>(null);
  const [enhancementMessage, setEnhancementMessage] = useState('');
  const [enhancementBusy, setEnhancementBusy] = useState(false);
  const [pedestrianGenerating, setPedestrianGenerating] = useState(false);
  const [selectedAzimuth, setSelectedAzimuth] = useState('0');
  const [selectedElevation, setSelectedElevation] = useState('0');
  const [selectedDistance, setSelectedDistance] = useState('1.0');
  const azimuths = [
    ['0', 'front view'],
    ['45', 'front-right quarter view'],
    ['90', 'right side view'],
    ['135', 'back-right quarter view'],
    ['180', 'back view'],
    ['225', 'back-left quarter view'],
    ['270', 'left side view'],
    ['315', 'front-left quarter view']
  ];
  const elevations = [
    ['-30', 'low-angle shot', 'Camera below, looking up'],
    ['0', 'eye-level shot', 'Camera at object level'],
    ['30', 'elevated shot', 'Camera slightly above'],
    ['60', 'high-angle shot', 'Camera high, looking down']
  ];
  const distances = [
    ['0.6', 'close-up', 'Details, textures'],
    ['1.0', 'medium shot', 'Balanced, standard'],
    ['1.8', 'wide shot', 'Context, environment']
  ];
  const azimuthDescriptions: Record<string, string> = {
    '0': '从目标正前方观察，适合生成正面交通参与者或车辆外观。',
    '45': '从右前方斜向观察，兼顾正面和侧面结构。',
    '90': '从目标右侧观察，突出侧向轮廓和道路横向关系。',
    '135': '从右后方斜向观察，适合补充后向侧面视角。',
    '180': '从目标后方观察，适合生成背面或尾部视角。',
    '225': '从左后方斜向观察，补充左后侧交通场景。',
    '270': '从目标左侧观察，突出左侧轮廓和侧向关系。',
    '315': '从左前方斜向观察，兼顾正面和左侧结构。'
  };
  const elevationDescriptions: Record<string, string> = {
    '-30': '相机位于较低位置向上看，突出目标高度和近距离压迫感。',
    '0': '相机与目标基本等高，接近日常平视观察效果。',
    '30': '相机略高于目标向下看，适合展示目标与道路环境关系。',
    '60': '相机处于较高位置俯视，适合生成更强的全局场景视角。'
  };
  const distanceDescriptions: Record<string, string> = {
    '0.6': '近景拍摄，突出目标细节和纹理。',
    '1.0': '中景拍摄，目标与周边环境比例较均衡。',
    '1.8': '远景拍摄，保留更多道路、背景和上下文信息。'
  };
  const promptOptions = azimuths.flatMap(([azimuth, azimuthLabel]) =>
    elevations.flatMap(([elevation, elevationLabel]) =>
      distances.map(([distance, distanceLabel]) => ({
        key: `${azimuth}-${elevation}-${distance}`,
        prompt: `<sks> ${azimuthLabel} ${elevationLabel} ${distanceLabel}`,
        azimuth,
        elevation,
        distance,
        azimuthLabel,
        elevationLabel,
        distanceLabel
      }))
    )
  );
  const quickPrompts = [
    '<sks> front view eye-level shot medium shot',
    '<sks> right side view high-angle shot close-up',
    '<sks> back view low-angle shot wide shot',
    '<sks> front-left quarter view elevated shot medium shot'
  ];
  const viewExamplePrompt = '<sks> front view high-angle shot wide shot';
  const [manualViewPrompt, setManualViewPrompt] = useState('<sks> [azimuth] [elevation] [distance]');
  const [selectedPromptKeys, setSelectedPromptKeys] = useState<string[]>(promptOptions.slice(0, 4).map((item) => item.key));
  const selectedPrompts = promptOptions.filter((item) => selectedPromptKeys.includes(item.key));
  const pedestrianServiceX = Math.max(0, Math.min(1000, Math.round((Number(pedestrianX) || 0) * 1000)));
  const pedestrianServiceY = Math.max(0, Math.min(1000, Math.round((Number(pedestrianY) || 0) * 1000)));
  useEffect(() => {
    getEnhancementDemoAssets()
      .then((assets) => {
        setEnhancementMessage(`Demo 资产目录：${assets.demoRoot}`);
      })
      .catch((error) => setEnhancementMessage(error instanceof Error ? error.message : '数据扩展增强配置读取失败'));
    getPedestrianExamples()
      .then((payload) => {
        setPedestrianExamples(payload.examples);
        const firstExample = payload.examples[0];
        if (firstExample) {
          setActivePedestrianExample(firstExample.id);
          setPedestrianInput(firstExample.input);
          setPedestrianResult(firstExample.result);
          if (typeof firstExample.x === 'number') setPedestrianX(firstExample.x.toFixed(3));
          if (typeof firstExample.y === 'number') setPedestrianY(firstExample.y.toFixed(3));
        }
      })
      .catch((error) => setEnhancementMessage(error instanceof Error ? error.message : '示例配置读取失败'));
    getViewSynthesisExamples()
      .then((payload) => {
        setViewExamples(payload.examples);
        const firstExample = payload.examples[0];
        if (firstExample) {
          setActiveViewExample(firstExample.id);
          setViewInput(firstExample.input);
          setViewResult(firstExample.result);
        }
      })
      .catch((error) => setEnhancementMessage(error instanceof Error ? error.message : '视角合成示例读取失败'));
  }, []);
  const selectedElevationClass = selectedElevation === '-30' ? 'e-neg30' : `e-${selectedElevation}`;
  const selectedElevationInfo = elevations.find(([angle]) => angle === selectedElevation) ?? elevations[1];
  const currentPromptOption = promptOptions.find((item) => item.azimuth === selectedAzimuth && item.elevation === selectedElevation && item.distance === selectedDistance) ?? promptOptions[0];
  const addPromptCombination = () => {
    setSelectedPromptKeys((current) => current.includes(currentPromptOption.key) ? current : [...current, currentPromptOption.key]);
  };
  const removePromptCombination = (key: string) => {
    setSelectedPromptKeys((current) => current.filter((item) => item !== key));
  };
  const handleManualPointSelect = (x: number, y: number) => {
    if (pointMode !== 'manual') return;
    const nextX = x.toFixed(3);
    const nextY = y.toFixed(3);
    const numericX = Number(nextX);
    const numericY = Number(nextY);
    setPedestrianX(nextX);
    setPedestrianY(nextY);
    const nextExamples = pedestrianExamples.map((item) =>
      item.id === activePedestrianExample ? { ...item, x: numericX, y: numericY } : item
    );
    setPedestrianExamples(nextExamples);
    savePedestrianExamples(nextExamples).catch((error) => {
      setEnhancementMessage(error instanceof Error ? error.message : '点位坐标保存失败');
    });
    setEnhancementMessage(`已选择点位：X=${nextX}，Y=${nextY}`);
  };
  const handlePedestrianUpload = async (file: File | null) => {
    if (!file) return;
    setEnhancementBusy(true);
    try {
      const image = await uploadEnhancementImage(file);
      setPedestrianInput(image);
      setPedestrianResult(null);
      setEnhancementMessage(`已上传输入图像：${image.name}`);
    } catch (error) {
      setEnhancementMessage(error instanceof Error ? error.message : '上传失败');
    } finally {
      setEnhancementBusy(false);
    }
  };
  const handleViewUpload = async (file: File | null) => {
    if (!file) return;
    setEnhancementBusy(true);
    try {
      const image = await uploadEnhancementImage(file);
      setViewInput(image);
      setViewResult(null);
      setEnhancementMessage(`已上传视角合成输入图像：${image.name}`);
    } catch (error) {
      setEnhancementMessage(error instanceof Error ? error.message : '上传失败');
    } finally {
      setEnhancementBusy(false);
    }
  };
  const selectPedestrianExample = (exampleId: string) => {
    const example = pedestrianExamples.find((item) => item.id === exampleId);
    setActivePedestrianExample(exampleId);
    if (!example) return;
    setPedestrianInput(example.input);
    setPedestrianResult(example.result);
    if (typeof example.x === 'number') setPedestrianX(example.x.toFixed(3));
    if (typeof example.y === 'number') setPedestrianY(example.y.toFixed(3));
    setEnhancementMessage(`${example.label} 已切换到上方展示区。`);
  };
  const openPedestrianExampleUpload = (exampleId: string, kind: 'input' | 'result') => {
    setPedestrianExampleUploadTarget({ id: exampleId, kind });
    pedestrianExampleUploadRef.current?.click();
  };
  const handlePedestrianExampleUpload = async (file: File | null) => {
    if (!file || !pedestrianExampleUploadTarget) return;
    setEnhancementBusy(true);
    try {
      const image = await uploadEnhancementImage(file);
      const target = pedestrianExampleUploadTarget;
      const nextExamples = pedestrianExamples.map((item) => item.id === target.id ? { ...item, [target.kind]: image } : item);
      setPedestrianExamples(nextExamples);
      await savePedestrianExamples(nextExamples);
      setActivePedestrianExample(target.id);
      if (target.kind === 'input') setPedestrianInput(image);
      else setPedestrianResult(image);
      const example = nextExamples.find((item) => item.id === target.id);
      setEnhancementMessage(`已保存${example?.label ?? '示例'}${target.kind === 'input' ? '输入图像' : '生成结果'}：${image.name}`);
    } catch (error) {
      setEnhancementMessage(error instanceof Error ? error.message : '上传失败');
    } finally {
      setEnhancementBusy(false);
      setPedestrianExampleUploadTarget(null);
    }
  };
  const selectViewExample = (exampleId: string) => {
    const example = viewExamples.find((item) => item.id === exampleId);
    setActiveViewExample(exampleId);
    if (!example) return;
    setViewInput(example.input);
    setViewResult(example.result);
    setEnhancementMessage(`${example.label} 已切换到上方视角合成展示区。`);
  };
  const openViewExampleUpload = (exampleId: string, kind: 'input' | 'result') => {
    setViewExampleUploadTarget({ id: exampleId, kind });
    viewExampleUploadRef.current?.click();
  };
  const handleViewExampleUpload = async (file: File | null) => {
    if (!file || !viewExampleUploadTarget) return;
    setEnhancementBusy(true);
    try {
      const image = await uploadEnhancementImage(file);
      const target = viewExampleUploadTarget;
      const nextExamples = viewExamples.map((item) => item.id === target.id ? { ...item, [target.kind]: image } : item);
      setViewExamples(nextExamples);
      await saveViewSynthesisExamples(nextExamples);
      setActiveViewExample(target.id);
      if (target.kind === 'input') setViewInput(image);
      else setViewResult(image);
      const example = nextExamples.find((item) => item.id === target.id);
      setEnhancementMessage(`已保存视角合成${example?.label ?? '示例'}${target.kind === 'input' ? '输入图像' : '生成结果'}：${image.name}`);
    } catch (error) {
      setEnhancementMessage(error instanceof Error ? error.message : '上传失败');
    } finally {
      setEnhancementBusy(false);
      setViewExampleUploadTarget(null);
    }
  };
  const handlePedestrianGenerate = async () => {
    setEnhancementBusy(true);
    setPedestrianGenerating(true);
    setEnhancementMessage(`点位行人生成中，请稍候，服务坐标：[${pedestrianServiceX}, ${pedestrianServiceY}]。生成服务可能需要一段时间...`);
    try {
      const result = await runPedestrianEnhancement({
        mode: pointMode,
        inputPath: pedestrianInput?.path,
        x: Number(pedestrianX) || 0,
        y: Number(pedestrianY) || 0,
        batchDir: pointMode === 'batch' ? pedestrianBatchDir : undefined
      });
      setPedestrianInput(result.input);
      setPedestrianResult(result.result);
      setEnhancementMessage(`${result.message} 输出目录：${result.outputDir}`);
    } catch (error) {
      setEnhancementMessage(error instanceof Error ? error.message : '生成失败');
    } finally {
      setEnhancementBusy(false);
      setPedestrianGenerating(false);
    }
  };
  const handleViewSynthesisGenerate = async () => {
    setEnhancementBusy(true);
    try {
      const result = await runViewSynthesisEnhancement({
        inputPath: viewInput?.path,
        batchMode: viewBatchMode,
        batchDir: viewBatchMode ? viewBatchDir : undefined,
        prompts: [
          ...(manualViewPrompt.trim() ? [{ prompt: manualViewPrompt.trim() }] : []),
          ...selectedPrompts.map((item) => ({
            prompt: item.prompt,
            azimuth: item.azimuth,
            elevation: item.elevation,
            distance: item.distance
          }))
        ]
      });
      setViewInput(result.input);
      setViewResult(result.result);
      setEnhancementMessage(`${result.message} 输出目录：${result.outputDir}`);
    } catch (error) {
      setEnhancementMessage(error instanceof Error ? error.message : '视角合成失败');
    } finally {
      setEnhancementBusy(false);
    }
  };
  return (
    <section className="data-enhancement-page">
      <div>
        <div className="breadcrumb">数据治理　/　<strong>数据扩展增强</strong></div>
        <h2 className="page-title">数据扩展增强</h2>
        <p className="page-subtitle">通过智能生成域迁移和合成技术，扩展交通场景数据多样性，提升数据集丰富度与模型泛化能力。</p>
      </div>

      <div className="enhancement-feature-grid">
        <article className="enhancement-feature-card pedestrian">
          <div className="enhancement-feature-icon">♟</div>
          <div>
            <h3>点位行人生成</h3>
            <p>支持单图指定点位和目录批量生成；批量模式自动随机选取合理点位。</p>
          </div>
        </article>
        <article className="enhancement-feature-card view">
          <div className="enhancement-feature-icon">▣</div>
          <div>
            <h3>视角合成 <span className="planning-badge">规划中</span></h3>
            <p>按 96 组相机位姿多选生成，支持单图预览与目录批量合成。</p>
          </div>
        </article>
      </div>

      <input ref={pedestrianUploadRef} className="visually-hidden-file" type="file" accept="image/*" onChange={(event) => handlePedestrianUpload(event.target.files?.[0] ?? null)} />
      <input ref={viewUploadRef} className="visually-hidden-file" type="file" accept="image/*" onChange={(event) => handleViewUpload(event.target.files?.[0] ?? null)} />
      <input ref={pedestrianExampleUploadRef} className="visually-hidden-file" type="file" accept="image/*" onChange={(event) => handlePedestrianExampleUpload(event.target.files?.[0] ?? null)} />
      <input ref={viewExampleUploadRef} className="visually-hidden-file" type="file" accept="image/*" onChange={(event) => handleViewExampleUpload(event.target.files?.[0] ?? null)} />
      {enhancementMessage ? <div className="enhancement-runtime-status">{enhancementMessage}</div> : null}

      <div className="enhancement-workbench-grid single-column">
        <section className="enhancement-panel pedestrian-panel full-row">
          <div className="enhancement-panel-title">
            <h3>1. 点位行人生成</h3>
            <span>ⓘ 单图点位可手动指定；目录批量生成时点位随机选取</span>
          </div>
          <div className="pedestrian-wide-grid">
            <div>
              <h4>输入图像（点击添加点位）</h4>
              <RoadPreview variant="source" markerX={pedestrianX} markerY={pedestrianY} imageUrl={pedestrianInput?.url} onPointSelect={pointMode === 'manual' ? handleManualPointSelect : undefined} />
              <p className="enhancement-hint">单图模式下在图像中指定点位，系统将在点位位置生成行人。</p>
              <div className="coordinate-readout"><strong>当前点位</strong><span>X：{Number(pedestrianX).toFixed(3)}</span><span>Y：{Number(pedestrianY).toFixed(3)}</span><span>服务坐标：[{pedestrianServiceX}, {pedestrianServiceY}]</span></div>
            </div>
            <div>
              <h4>生成结果</h4>
              <div className="generation-result-preview">
                <RoadPreview variant="pedestrian" markerX={pedestrianX} markerY={pedestrianY} imageUrl={pedestrianResult?.url} />
                {pedestrianGenerating ? (
                  <div className="generation-waiting-mask">
                    <span className="generation-spinner" />
                    <strong>生成中，请稍候</strong>
                    <p>正在调用点位行人生成服务，服务坐标：[{pedestrianServiceX}, {pedestrianServiceY}]。</p>
                  </div>
                ) : null}
              </div>
              <p className="enhancement-hint">生成结果保持原始道路、背景和分辨率不变，仅在目标位置加入行人。</p>
            </div>
            <aside className="batch-config-card">
              <h4>生成配置</h4>
              <div className="segmented-control wide">
                <button type="button" className={pointMode === 'manual' ? 'active' : ''} onClick={() => setPointMode('manual')}>手动点位</button>
                <button type="button" className={pointMode === 'coordinate' ? 'active' : ''} onClick={() => setPointMode('coordinate')}>坐标输入</button>
                <button type="button" className={pointMode === 'batch' ? 'active' : ''} onClick={() => setPointMode('batch')}>目录批量</button>
              </div>
              <div className="mode-config-body">
                {pointMode === 'manual' ? (
                  <div className="mode-config-state">
                    <strong>手动点位</strong>
                    <p>上传单张图片后，在左侧图像中点击目标位置生成行人；点击后会自动回填相对坐标。</p>
                    <div className="enhancement-actions stacked">
                      <button type="button" onClick={() => pedestrianUploadRef.current?.click()} disabled={enhancementBusy}>⇧ 上传图片</button>
                      <button type="button" className="primary" onClick={handlePedestrianGenerate} disabled={enhancementBusy}>{pedestrianGenerating ? '生成中...' : '▶ 开始生成'}</button>
                    </div>
                  </div>
                ) : null}
                {pointMode === 'coordinate' ? (
                  <div className="mode-config-state">
                    <strong>坐标输入</strong>
                    <p>输入 0-1 范围内的相对坐标，按图片宽高定位生成点位。</p>
                    <div className="coordinate-row compact">
                      <label><span>X 相对坐标</span><input type="number" step="0.01" min="0" max="1" value={pedestrianX} onChange={(event) => setPedestrianX(event.target.value)} /></label>
                      <label><span>Y 相对坐标</span><input type="number" step="0.01" min="0" max="1" value={pedestrianY} onChange={(event) => setPedestrianY(event.target.value)} /></label>
                    </div>
                    <div className="enhancement-actions stacked">
                      <button type="button" onClick={() => pedestrianUploadRef.current?.click()} disabled={enhancementBusy}>⇧ 上传图片</button>
                      <button type="button" className="primary" onClick={handlePedestrianGenerate} disabled={enhancementBusy}>{pedestrianGenerating ? '生成中...' : '▶ 按坐标生成'}</button>
                    </div>
                  </div>
                ) : null}
                {pointMode === 'batch' ? (
                  <div className="mode-config-state">
                    <strong>目录批量</strong>
                    <p>选择图片目录后，系统会逐张随机选取道路可行区域点位并输出同名增强结果。</p>
                    <label className="directory-input"><span>批量图片目录</span><input value={pedestrianBatchDir} onChange={(event) => setPedestrianBatchDir(event.target.value)} /></label>
                    <div className="enhancement-actions stacked">
                      <button type="button">⌂ 选择目录</button>
                      <button type="button" className="primary" onClick={handlePedestrianGenerate} disabled={enhancementBusy}>{pedestrianGenerating ? '生成中...' : '▶ 批量生成'}</button>
                    </div>
                  </div>
                ) : null}
              </div>
            </aside>
          </div>
          <div className="enhancement-example-panel">
            <div className="enhancement-example-head">
              <h4>示例展示</h4>
              <span>共 6 个示例，点击一行后，上方输入图像和生成结果会同步切换。</span>
            </div>
            <div className="enhancement-example-list">
              {pedestrianExamples.map((example) => {
                const active = activePedestrianExample === example.id;
                return (
                  <article key={example.id} className={active ? 'active' : ''}>
                    <button type="button" className="example-row-button" onClick={() => selectPedestrianExample(example.id)}>
                      <span>{example.label}</span>
                      <em>{example.input ? '输入已上传' : '待上传输入'} / {example.result ? '结果已上传' : '待上传结果'}</em>
                      <b>{active ? '收起' : '展开'}</b>
                    </button>
                    {active ? (
                      <div className="example-row-detail">
                        <div>
                          <div className="example-card-title"><strong>输入图像</strong></div>
                          {example.input ? <img src={example.input.url} alt={`${example.label} 输入图像`} /> : <div className="example-placeholder">上传示例输入图像</div>}
                        </div>
                        <div>
                          <div className="example-card-title"><strong>生成结果</strong></div>
                          {example.result ? <img src={example.result.url} alt={`${example.label} 生成结果`} /> : <div className="example-placeholder">上传示例生成结果</div>}
                        </div>
                      </div>
                    ) : null}
                  </article>
                );
              })}
            </div>
          </div>
        </section>

        <section className="enhancement-panel view-panel full-row">
          <div className="enhancement-panel-title">
            <h3>2. 视角合成 <span className="planning-badge">规划中</span></h3>
            <span>ⓘ Prompt Format：&lt;sks&gt; [azimuth] [elevation] [distance]，支持多选位姿批量生成</span>
          </div>
          <div className="view-wide-grid">
            <div>
              <h4>输入图像</h4>
              <RoadPreview variant="source" imageUrl={viewInput?.url} showMarker={false} />
              <button type="button" className="light-action-button" onClick={() => viewUploadRef.current?.click()} disabled={enhancementBusy}>⇧ 上传图片</button>
              <label className="directory-input inline-check"><input type="checkbox" checked={viewBatchMode} onChange={(event) => setViewBatchMode(event.target.checked)} /> 启用目录批量生成</label>
              <label className="directory-input"><span>批量图片目录</span><input value={viewBatchDir} disabled={!viewBatchMode} onChange={(event) => setViewBatchDir(event.target.value)} /></label>
            </div>
            <div>
              <h4>主生成结果（与输入分辨率一致）</h4>
              <RoadPreview variant="view" imageUrl={viewResult?.url} />
              <p className="enhancement-hint">将按已选择的视角提示词生成多视角结果；目录模式下对目录内全部图片执行同一组提示词。</p>
            </div>
            <aside className="prompt-panel formal">
              <div className="prompt-panel-head"><h4>结构化提示词</h4><strong>{selectedPromptKeys.length} / 96 已选</strong></div>
              <label className="prompt-format editable"><span>Prompt Format</span><input value={manualViewPrompt} onChange={(event) => setManualViewPrompt(event.target.value)} /></label>
              <div className="quick-examples"><strong>Quick Examples</strong>{quickPrompts.map((prompt) => <button type="button" key={prompt} onClick={() => setManualViewPrompt(prompt)}>{prompt}</button>)}</div>
              <div className="pose-summary"><strong>96 Camera Positions</strong><span>4 Elevations × 8 Azimuths × 3 Distances = 96 Poses</span></div>
              <div className="prompt-actions"><button type="button" onClick={() => setSelectedPromptKeys(promptOptions.map((item) => item.key))}>全选 96</button><button type="button" onClick={() => setSelectedPromptKeys([])}>清空选择</button></div>
              <button type="button" className="primary view-synthesis-button" onClick={handleViewSynthesisGenerate} disabled={enhancementBusy}>▶ 开始视角合成</button>
            </aside>
          </div>

          <div className="enhancement-example-panel view-example-panel">
            <div className="enhancement-example-head">
              <h4>视角合成示例展示</h4>
              <span>共 7 个示例，点击一行后，上方输入图像和主生成结果会同步切换。</span>
            </div>
            <div className="enhancement-example-list">
              {viewExamples.map((example) => {
                const active = activeViewExample === example.id;
                return (
                  <article key={example.id} className={active ? 'active' : ''}>
                    <button type="button" className="example-row-button" onClick={() => selectViewExample(example.id)}>
                      <span>{example.label}</span>
                      <em>输入图像 / 生成结果</em>
                      <b>{active ? '收起' : '展开'}</b>
                    </button>
                    {active ? (
                      <div className="example-row-detail view-example-detail inline-prompt">
                        <div className="example-prompt-card"><div className="example-card-title"><strong>提示词</strong></div><code>{viewExamplePrompt}</code></div>
                        <div>
                          <div className="example-card-title"><strong>输入图像</strong></div>
                          {example.input ? <img src={example.input.url} alt={`${example.label} 视角输入图像`} /> : <div className="example-placeholder">上传示例输入图像</div>}
                        </div>
                        <div>
                          <div className="example-card-title"><strong>生成结果</strong></div>
                          {example.result ? <img src={example.result.url} alt={`${example.label} 视角生成结果`} /> : <div className="example-placeholder">上传示例生成结果</div>}
                        </div>
                      </div>
                    ) : null}
                  </article>
                );
              })}
            </div>
          </div>

          <div className="pose-reference-grid interactive">
            <article className="azimuth-card">
              <h4>Azimuths（水平旋转）</h4>
              <p className="pose-card-description">选择相机围绕目标的水平观察方向，用于控制前方、侧方、后方及斜向视角。</p>
              <div className="azimuth-compass design" style={{ ['--azimuth-angle' as string]: `${Number(selectedAzimuth)}deg` }}>
                <div className="diagram-cube azimuth-object"><span>OBJECT</span></div>
                <i className="azimuth-pointer" />
                {azimuths.map(([angle, label]) => (
                  <button type="button" key={angle} className={selectedAzimuth === angle ? 'active' : ''} onClick={() => setSelectedAzimuth(angle)}><strong>{angle}°</strong><span>{label}</span></button>
                ))}
              </div>
              <table className="pose-description-table"><thead><tr><th>角度</th><th>视角</th><th>说明</th></tr></thead><tbody>{azimuths.map(([angle, label]) => <tr key={angle} className={selectedAzimuth === angle ? 'active' : ''} onClick={() => setSelectedAzimuth(angle)}><td>{angle}°</td><td>{label}</td><td>{azimuthDescriptions[angle]}</td></tr>)}</tbody></table>
            </article>
            <article className="elevation-card"><h4>Elevations（垂直角度）</h4><p className="pose-card-description">选择相机相对目标的俯仰高度，用于控制低角度、平视、轻微俯视和高位俯视效果。</p><div className={`elevation-diagram design ${selectedElevationClass}`}><div className="elevation-labels">{elevations.slice().reverse().map(([angle, label]) => <button type="button" key={angle} className={selectedElevation === angle ? 'active' : ''} onClick={() => setSelectedElevation(angle)}><strong>{Number(angle) > 0 ? `+${angle}°` : `${angle}°`}</strong><span>{label}</span></button>)}</div><div className="elevation-guide-lines"><i /><i /><i /><i /></div><div className="elevation-arc"><i><span>{Number(selectedElevation) > 0 ? `+${selectedElevation}°` : `${selectedElevation}°`}</span></i></div><div className="elevation-camera"><span /></div><div className="elevation-ray" /><div className="elevation-current-label"><strong>{selectedElevationInfo[1]}</strong><span>{selectedElevationInfo[2]}</span></div><div className="diagram-cube elevation-object"><span>OBJECT</span></div></div><table className="pose-description-table"><thead><tr><th>角度</th><th>视角</th><th>说明</th></tr></thead><tbody>{elevations.map(([angle, label]) => <tr key={angle} className={selectedElevation === angle ? 'active' : ''} onClick={() => setSelectedElevation(angle)}><td>{angle}°</td><td>{label}</td><td>{elevationDescriptions[angle]}</td></tr>)}</tbody></table></article>
            <article className="distance-card"><h4>Distances（距离）</h4><p className="pose-card-description">选择相机与目标的拍摄距离，用于控制近景细节、标准中景和包含环境信息的远景。</p><div className="distance-diagram design"><div className="diagram-cube distance-object"><span>OBJECT</span></div><div className="distance-stage-line" />{distances.map(([factor, label]) => <button type="button" key={factor} className={`distance-node d-${factor.replace('.', '')} ${selectedDistance === factor ? 'active' : ''}`} onClick={() => setSelectedDistance(factor)}><i /><b>×{factor}</b><span>{label}</span></button>)}</div><table className="pose-description-table"><thead><tr><th>系数</th><th>距离</th><th>说明</th></tr></thead><tbody>{distances.map(([factor, label]) => <tr key={factor} className={selectedDistance === factor ? 'active' : ''} onClick={() => setSelectedDistance(factor)}><td>×{factor}</td><td>{label}</td><td>{distanceDescriptions[factor]}</td></tr>)}</tbody></table></article>
          </div>

          <div className="prompt-selection-section combination-builder compact">
            <div className="combination-head">
              <h4>当前视角提示词</h4>
              <span>在上方三张示意图中选择水平旋转、垂直角度和距离后，添加为批量生成提示词。</span>
            </div>
            <div className="composed-prompt-bar">
              <code>{currentPromptOption.prompt}</code>
              <button type="button" className="primary" onClick={addPromptCombination}>＋ 添加组合</button>
            </div>
            <div className="selected-prompt-list">
              <div className="selected-prompt-head"><strong>已选提示词</strong><span>{selectedPrompts.length} 个</span></div>
              {selectedPrompts.length ? selectedPrompts.map((item) => (
                <div key={item.key} className="selected-prompt-item">
                  <code>{item.prompt}</code>
                  <span>{item.azimuth}° / {item.elevation}° / ×{item.distance}</span>
                  <button type="button" onClick={() => removePromptCombination(item.key)}>删除</button>
                </div>
              )) : <p className="enhancement-hint">暂无已选提示词，请先在上方三张示意图中选择组合后添加。</p>}
            </div>
            <div className="batch-synthesis-actions">
              <button type="button" className="primary" onClick={handleViewSynthesisGenerate} disabled={enhancementBusy || !selectedPrompts.length}>▶ 多视角批量合成</button>
              <span>将按已选 {selectedPrompts.length} 个提示词批量生成视角结果。</span>
            </div>
          </div>

          <div className="view-gallery">
            <h4>生成结果预览（展示已选择的前 8 个提示词）</h4>
            <div className="view-result-grid eight">
              {selectedPrompts.slice(0, 8).map((item, index) => (
                <article key={item.key} className="active">
                  <RoadPreview variant={index % 2 ? 'source' : 'view'} compact />
                  <b>{index + 1}</b>
                  <strong>{item.azimuthLabel}</strong>
                  <span>{item.elevationLabel}　{item.distanceLabel}</span>
                </article>
              ))}
            </div>
          </div>
        </section>
      </div>
    </section>
  );
}


function RoadPreview({
  variant,
  markerX = '0.82',
  markerY = '0.64',
  compact = false,
  imageUrl,
  onPointSelect,
  showMarker = true
}: {
  variant: 'source' | 'pedestrian' | 'view';
  markerX?: string;
  markerY?: string;
  compact?: boolean;
  imageUrl?: string;
  onPointSelect?: (x: number, y: number) => void;
  showMarker?: boolean;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  const [imageBox, setImageBox] = useState<{ left: number; top: number; width: number; height: number } | null>(null);
  const markerValueX = Math.max(0, Math.min(1, Number(markerX) || 0));
  const markerValueY = Math.max(0, Math.min(1, Number(markerY) || 0));

  const updateImageBox = () => {
    const container = containerRef.current;
    const image = imageRef.current;
    if (!container || !imageUrl || !image || !image.naturalWidth || !image.naturalHeight) {
      setImageBox(null);
      return;
    }
    const rect = container.getBoundingClientRect();
    const containerRatio = rect.width / rect.height;
    const imageRatio = image.naturalWidth / image.naturalHeight;
    let width = rect.width;
    let height = rect.height;
    let left = 0;
    let top = 0;
    if (imageRatio > containerRatio) {
      height = rect.width / imageRatio;
      top = (rect.height - height) / 2;
    } else {
      width = rect.height * imageRatio;
      left = (rect.width - width) / 2;
    }
    setImageBox({ left, top, width, height });
  };

  useEffect(() => {
    updateImageBox();
    window.addEventListener('resize', updateImageBox);
    return () => window.removeEventListener('resize', updateImageBox);
  }, [imageUrl]);

  const markerStyle = imageBox
    ? { left: `${imageBox.left + markerValueX * imageBox.width}px`, top: `${imageBox.top + markerValueY * imageBox.height}px` }
    : { left: `${markerValueX * 100}%`, top: `${markerValueY * 100}%` };

  const handlePreviewClick = (event: MouseEvent<HTMLDivElement>) => {
    if (!onPointSelect) return;
    const rect = event.currentTarget.getBoundingClientRect();
    const box = imageBox ?? { left: 0, top: 0, width: rect.width, height: rect.height };
    const nextX = Math.max(0, Math.min(1, (event.clientX - rect.left - box.left) / box.width));
    const nextY = Math.max(0, Math.min(1, (event.clientY - rect.top - box.top) / box.height));
    onPointSelect(nextX, nextY);
  };
  return (
    <div ref={containerRef} className={`road-preview ${variant} ${compact ? 'compact' : ''} ${onPointSelect ? 'clickable' : ''}`} onClick={handlePreviewClick}>
      {imageUrl ? <img ref={imageRef} className="road-preview-image" src={imageUrl} alt="生成预览" onLoad={updateImageBox} /> : null}
      {!imageUrl ? (
        <>
          <div className="skyline"><i /><i /><i /><i /><i /></div>
          <div className="tree-line"><i /><i /><i /><i /><i /><i /><i /></div>
          <div className="road-surface"><span /><span /><span /><span /></div>
        </>
      ) : null}
      {showMarker && variant === 'source' ? <div className="target-marker" style={markerStyle}>⌖</div> : null}
      {!imageUrl && variant === 'pedestrian' ? <div className="synthetic-person" style={markerStyle}><i /><b /></div> : null}
    </div>
  );
}


function PublicDatasetSearchPage() {
  const filterFields: Array<{ key: keyof PublicDatasetFilters; label: string }> = [
    { key: 'businessCategory', label: '业务分类' },
    { key: 'primaryCategory', label: '数据类型' },
    { key: 'dataModal', label: '模态类型' },
    { key: 'taskTypes', label: '任务类型' },
    { key: 'trafficScenario', label: '交通场景' },
    { key: 'formats', label: '标注格式' },
    { key: 'commercialUse', label: '是否可商用' },
    { key: 'recommendation', label: '推荐等级' },
    { key: 'scaleLevel', label: '数据规模' }
  ];
  const [query, setQuery] = useState('');
  const [filters, setFilters] = useState<PublicDatasetFilters>({});
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [sort, setSort] = useState('recommendation');
  const [viewMode, setViewMode] = useState<'table' | 'card'>('table');
  const [stats, setStats] = useState<PublicDatasetStats | null>(null);
  const [items, setItems] = useState<PublicDatasetItem[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [selectedDataset, setSelectedDataset] = useState<PublicDatasetItem | null>(null);
  const [selectedDatasets, setSelectedDatasets] = useState<Record<string, PublicDatasetItem>>({});
  const [compareDatasets, setCompareDatasets] = useState<Record<string, PublicDatasetItem>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [importStatus, setImportStatus] = useState('');
  const importInputRef = useRef<HTMLInputElement | null>(null);

  const loadStats = () => {
    getPublicDatasetStats()
      .then(setStats)
      .catch((err) => setError(err instanceof Error ? err.message : String(err)));
  };

  const loadDatasets = (nextPage = page, overrides?: { q?: string; filters?: PublicDatasetFilters }) => {
    const effectiveQuery = overrides?.q ?? query;
    const effectiveFilters = overrides?.filters ?? filters;
    setLoading(true);
    setError('');
    searchPublicDatasets({ q: effectiveQuery, ...effectiveFilters, page: nextPage, pageSize, sort })
      .then((result) => {
        setItems(result.items);
        setTotal(result.total);
        setPage(result.page);
        setPageSize(result.pageSize);
        setTotalPages(result.totalPages);
        const nextSelected = result.items.find((item) => item.id === selectedDataset?.id) ?? result.items[0] ?? null;
        if (nextSelected) {
          return getPublicDataset(nextSelected.id).then(setSelectedDataset);
        }
        setSelectedDataset(null);
        return undefined;
      })
      .catch((err) => setError(err instanceof Error ? err.message : String(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadStats();
  }, []);

  useEffect(() => {
    loadDatasets(page);
  }, [page, pageSize, sort]);

  const applySearch = () => {
    if (page === 1) loadDatasets(1);
    else setPage(1);
  };

  const resetFilters = () => {
    setQuery('');
    setFilters({});
    setPage(1);
    loadDatasets(1, { q: '', filters: {} });
  };

  const downloadTemplate = () => {
    const link = document.createElement('a');
    link.href = publicDatasetTemplateUrl();
    link.download = 'public_dataset_template.csv';
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  const importTable = (file: File, input: HTMLInputElement) => {
    setImportStatus(`正在导入 ${file.name}...`);
    setError('');
    importPublicDatasets(file)
      .then((result) => {
        setImportStatus(`已导入 ${result.imported} 条数据集：${result.sourceFile}`);
        setStats(result.stats);
        setQuery('');
        setFilters({});
        setPage(1);
        loadDatasets(1, { q: '', filters: {} });
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : String(err));
        setImportStatus('');
      })
      .finally(() => {
        input.value = '';
      });
  };

  const updateFilter = (key: keyof PublicDatasetFilters, value: string) => {
    setFilters((current) => ({ ...current, [key]: value || undefined }));
  };

  const openDetail = (datasetId: string) => {
    getPublicDataset(datasetId)
      .then(setSelectedDataset)
      .catch((err) => setError(err instanceof Error ? err.message : String(err)));
  };

  const businessCards = ['运营', '养护', '管理', '建设'].map((label, index) => {
    const found = stats?.businessDistribution.find((item) => item.label === label);
    return {
      label: `${label}类`,
      value: found?.value ?? 0,
      note: `${found?.percentage ?? 0}%`,
      tone: ['green', 'orange', 'purple', 'cyan'][index],
      icon: ['▣', '⌁', '◆', '⌂'][index]
    };
  });
  const statCards = [
    { label: '数据集总数', value: stats?.total ?? total, note: '来自导入表格', tone: 'blue', icon: '◉' },
    ...businessCards
  ];
  const typeDistribution = stats?.dataTypeDistribution.slice(0, 5) ?? [];
  const typePercentageTotal = typeDistribution.reduce((sum, item) => sum + item.percentage, 0);
  const typeValueTotal = typeDistribution.reduce((sum, item) => sum + item.value, 0);
  const remainingTypePercentage = Math.max(0, Number((100 - typePercentageTotal).toFixed(1)));
  const remainingTypeValue = Math.max(0, (stats?.total ?? 0) - typeValueTotal);
  const donutDistribution = remainingTypePercentage > 0
    ? [...typeDistribution, { label: '其他', value: remainingTypeValue, percentage: remainingTypePercentage }]
    : typeDistribution;
  const ratingDistribution = stats?.recommendationDistribution ?? [];
  const ratingTotal = ratingDistribution.reduce((sum, item) => sum + item.value, 0);
  const ratingMax = Math.max(1, ...ratingDistribution.map((item) => item.value));
  const donutStops = buildDonutStops(donutDistribution);
  const pageButtons = buildPageButtons(page, totalPages);
  const selectedCount = Object.keys(selectedDatasets).length;
  const currentPageSelected = items.length > 0 && items.every((item) => Boolean(selectedDatasets[item.id]));

  const toggleDatasetSelection = (item: PublicDatasetItem, checked: boolean) => {
    setSelectedDatasets((current) => {
      const next = { ...current };
      if (checked) next[item.id] = item;
      else delete next[item.id];
      return next;
    });
  };

  const toggleCurrentPageSelection = (checked: boolean) => {
    setSelectedDatasets((current) => {
      const next = { ...current };
      items.forEach((item) => {
        if (checked) next[item.id] = item;
        else delete next[item.id];
      });
      return next;
    });
  };

  const addToCompare = (item: PublicDatasetItem) => {
    setCompareDatasets((current) => ({ ...current, [item.id]: item }));
  };

  const removeFromCompare = (datasetId: string) => {
    setCompareDatasets((current) => {
      const next = { ...current };
      delete next[datasetId];
      return next;
    });
  };

  const clearCompare = () => setCompareDatasets({});

  const downloadSelectedDatasets = () => {
    const selected = Object.values(selectedDatasets);
    if (!selected.length) return;
    downloadPublicDatasetCsv(selected, 'selected_public_datasets.csv');
  };

  const downloadAllDatasets = async () => {
    setImportStatus('正在导出全部数据集资产...');
    setError('');
    try {
      const firstPage = await searchPublicDatasets({ page: 1, pageSize: 100, sort });
      const allItems = [...firstPage.items];
      for (let nextPage = 2; nextPage <= firstPage.totalPages; nextPage += 1) {
        const result = await searchPublicDatasets({ page: nextPage, pageSize: 100, sort });
        allItems.push(...result.items);
      }
      downloadPublicDatasetCsv(allItems, 'all_public_datasets.csv');
      setImportStatus(`已导出 ${allItems.length} 条数据集资产。`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setImportStatus('');
    }
  };

  return (
    <section className="public-search-page">
      <div className="public-search-head">
        <div>
          <h2>数据集资产</h2>
          <p>检索交通行业公开数据资源，支持按业务分类、数据类型、任务类型、交通场景、标注格式和使用协议进行筛选与展示。</p>
        </div>
        <div className="public-head-actions">
          <button type="button" onClick={downloadSelectedDatasets} disabled={selectedCount === 0}>⇩ 下载选中{selectedCount ? `（${selectedCount}）` : ''}</button>
          <button type="button" onClick={downloadAllDatasets}>⇩ 下载全部</button>
          <button type="button" onClick={downloadTemplate}>⌂ 下载模板</button>
          <button type="button" className="primary" onClick={() => importInputRef.current?.click()}>▣ 表格导入</button>
          <input
            ref={importInputRef}
            type="file"
            accept=".xlsx,.csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv"
            hidden
            onChange={(event) => {
              const input = event.currentTarget;
              const file = input.files?.[0];
              if (file) importTable(file, input);
            }}
          />
        </div>
      </div>

      <section className="public-search-control-card">
        <div className="public-search-line">
          <div className="public-main-input"><span>⌕</span><input value={query} placeholder="搜索数据集名称、任务类型、交通场景、标注格式或关键词，如：BDD100K、轨迹预测、交通流量" onChange={(event) => setQuery(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter') applySearch(); }} /></div>
          <button type="button" onClick={applySearch} disabled={loading}>搜索</button>
        </div>
        <div className="public-hot-row"><strong>热门搜索：</strong>{(stats?.hotKeywords ?? []).map((item) => <button key={item} type="button" onClick={() => { setQuery(item); setPage(1); loadDatasets(1, { q: item }); }}>{item}</button>)}</div>
      </section>

      <section className="public-search-filter-card">
        <div className="public-filter-head"><span /> <button type="button">收起筛选⌃</button></div>
        <div className="public-filter-grid">
          {filterFields.map(({ key, label }) => (
            <label key={key}><span>{label}</span><select value={filters[key] ?? ''} onChange={(event) => updateFilter(key, event.target.value)}><option value="">全部</option>{(stats?.filterOptions[key] ?? []).map((option) => <option key={option} value={option}>{option}</option>)}</select></label>
          ))}
          <div className="public-filter-actions"><button type="button" onClick={resetFilters}>重置</button><button type="button" className="primary" onClick={applySearch} disabled={loading}>筛选</button></div>
        </div>
      </section>

      {importStatus ? <div className="success-banner">{importStatus}</div> : null}
      {error ? <div className="error-banner">公开数据集加载失败：{error}</div> : null}

      <PublicDatasetComparePanel
        datasets={Object.values(compareDatasets)}
        onRemove={removeFromCompare}
        onClear={clearCompare}
      />

      <section className="public-stats-grid">
        {statCards.map((card) => (
          <article key={card.label} className={`public-stat-card ${card.tone}`}>
            <div><strong>{card.label}</strong><em>{card.icon}</em></div>
            <p>{card.value}<span>个</span></p>
            <small>{card.note}</small>
          </article>
        ))}
        <article className="public-chart-card type-chart">
          <h3>数据类型分布</h3>
          <div className="donut-row"><div className="donut-chart" style={{ background: donutStops }} /><ul>{donutDistribution.map((item) => <li key={item.label} className={item.label === '其他' ? 'other' : undefined}><i /><span className="legend-label" title={item.label}>{item.label}</span> <span className="legend-value">{item.percentage}%（{item.value}）</span></li>)}</ul></div>
        </article>
        <article className="public-chart-card rating-chart">
          <h3>推荐等级分布</h3>
          {ratingDistribution.map((item) => (
            <div className={`public-rating-row ${recommendationTone(item.label)}`} key={item.label}>
              <span>{recommendationStars(item.label)}</span>
              <b><i style={{ width: `${Math.max(6, (item.value / ratingMax) * 100)}%` }} /></b>
              <em>{item.value}</em>
            </div>
          ))}
          <p className="rating-total">总计 {ratingTotal}</p>
        </article>
      </section>

      <section className="public-results-layout">
        <div className="public-results-card">
          <div className="public-results-toolbar"><strong>共找到 <span>{total}</span> 个数据集</strong><div><button type="button" className={viewMode === 'card' ? 'active' : ''} onClick={() => setViewMode('card')}>▦ 卡片视图</button><button type="button" className={viewMode === 'table' ? 'active' : ''} onClick={() => setViewMode('table')}>▦ 表格视图</button><label>排序：<select value={sort} onChange={(event) => setSort(event.target.value)}><option value="recommendation">推荐等级</option><option value="name">数据集名称</option><option value="businessCategory">业务分类</option><option value="year">发布年份（不明确最后）</option></select></label></div></div>
          {viewMode === 'table' ? (
            <table className="public-result-table"><thead><tr><th className="select-col"><input type="checkbox" checked={currentPageSelected} onChange={(event) => toggleCurrentPageSelection(event.currentTarget.checked)} aria-label="选择当前页数据集" /></th>{['数据集名称', '业务分类', '数据类型', '任务类型', '交通场景', '标注格式', '推荐等级', '操作'].map((h) => <th key={h}>{h}</th>)}</tr></thead><tbody>{items.map((item) => <tr key={item.id}><td className="select-col"><input type="checkbox" checked={Boolean(selectedDatasets[item.id])} onChange={(event) => toggleDatasetSelection(item, event.currentTarget.checked)} aria-label={`选择 ${item.name}`} /></td><td className="dataset-name-cell" title={item.name}><button type="button" className="dataset-name-button" onClick={() => openDetail(item.id)}>{item.name}</button></td><td title={item.businessCategory}>{item.businessCategory}</td><td title={item.primaryCategory}><span className="table-clamp compact">{item.primaryCategory}</span></td><td title={item.taskTypes}><span className="table-clamp compact">{item.taskTypes}</span></td><td title={item.trafficScenario}><span className="table-clamp compact">{item.trafficScenario}</span></td><td title={item.formats}><span className="table-clamp">{item.formats}</span></td><td className="star-cell">{item.stars}</td><td className="public-actions"><button type="button" onClick={() => openDetail(item.id)}>详情</button><button type="button" onClick={() => openDatasetLink(item)}>官网</button><button type="button" onClick={() => addToCompare(item)}>{compareDatasets[item.id] ? '已加入' : '对比'}</button></td></tr>)}</tbody></table>
          ) : (
            <div className="public-card-grid">
              {items.map((item) => (
                <article key={item.id} className="public-dataset-card" onClick={() => openDetail(item.id)}>
                  <div className="public-card-head"><label className="public-card-select" onClick={(event) => event.stopPropagation()}><input type="checkbox" checked={Boolean(selectedDatasets[item.id])} onChange={(event) => toggleDatasetSelection(item, event.currentTarget.checked)} aria-label={`选择 ${item.name}`} /></label><h4>{item.name}</h4><span className="star-cell">{item.stars}</span></div>
                  <div className="public-card-meta"><span>{item.businessCategory || '未分类'}</span><span>{item.trafficScenario || '场景待确认'}</span><span>{item.year || '年份不明确'}</span></div>
                  <p>{item.taskTypes || item.classificationReason || '暂无任务说明'}</p>
                  <dl><div><dt>数据类型</dt><dd>{item.primaryCategory || '未说明'}</dd></div><div><dt>标注格式</dt><dd>{item.formats || '未说明'}</dd></div><div><dt>规模</dt><dd>{item.scale || '未说明'}</dd></div></dl>
                  <div className="public-card-actions"><button type="button" onClick={(event) => { event.stopPropagation(); openDetail(item.id); }}>详情</button><button type="button" onClick={(event) => { event.stopPropagation(); openDatasetLink(item); }}>官网</button><button type="button" onClick={(event) => { event.stopPropagation(); addToCompare(item); }}>{compareDatasets[item.id] ? '已加入' : '对比'}</button></div>
                </article>
              ))}
            </div>
          )}
          <div className="public-pagination"><span>共 {total} 条</span><select value={pageSize} onChange={(event) => { setPageSize(Number(event.target.value)); setPage(1); }}><option value={10}>10条/页</option><option value={20}>20条/页</option><option value={50}>50条/页</option></select><button disabled={page <= 1} onClick={() => setPage((current) => Math.max(1, current - 1))}>‹</button>{pageButtons.map((item) => item === '...' ? <span key={`${item}-${page}`}>...</span> : <button key={item} className={item === page ? 'current' : ''} onClick={() => setPage(item as number)}>{item}</button>)}<button disabled={page >= totalPages} onClick={() => setPage((current) => Math.min(totalPages, current + 1))}>›</button><span>前往</span><input value={page} readOnly /><span>页</span></div>
        </div>
        <PublicDatasetDetailPanel dataset={selectedDataset} onCompare={addToCompare} isCompared={selectedDataset ? Boolean(compareDatasets[selectedDataset.id]) : false} />
      </section>
    </section>
  );
}

type PublicDatasetFilters = {
  businessCategory?: string;
  primaryCategory?: string;
  dataModal?: string;
  taskTypes?: string;
  trafficScenario?: string;
  formats?: string;
  commercialUse?: string;
  recommendation?: string;
  scaleLevel?: string;
};

function PublicDatasetComparePanel({
  datasets,
  onRemove,
  onClear
}: {
  datasets: PublicDatasetItem[];
  onRemove: (datasetId: string) => void;
  onClear: () => void;
}) {
  if (!datasets.length) return null;
  const fields: Array<{ label: string; getValue: (item: PublicDatasetItem) => string }> = [
    { label: '业务分类', getValue: (item) => item.businessCategory || '未说明' },
    { label: '数据类型', getValue: (item) => item.originalDataType || item.primaryCategory || '未说明' },
    { label: '任务类型', getValue: (item) => item.adaptableTasks || item.taskTypes || '未说明' },
    { label: '覆盖场景', getValue: (item) => item.coverageScenario || item.trafficScenario || '未说明' },
    { label: '标注格式', getValue: (item) => item.formats || '未说明' },
    { label: '数据规模', getValue: (item) => item.scale || '未说明' },
    { label: '推荐等级', getValue: (item) => item.recommendation || item.stars || '未说明' },
    { label: '是否可商用', getValue: (item) => item.commercialUse || '未明确' },
    { label: '使用限制', getValue: (item) => item.usageRestriction || item.riskNote || '未说明' }
  ];
  return (
    <section className="public-compare-panel">
      <div className="public-compare-head">
        <strong>数据集对比 <span>{datasets.length}</span></strong>
        <button type="button" onClick={onClear}>清空对比</button>
      </div>
      <div className="public-compare-table-wrap">
        <table className="public-compare-table">
          <thead>
            <tr>
              <th>对比项</th>
              {datasets.map((item) => (
                <th key={item.id}>
                  <div className="compare-title-cell">
                    <span>{item.name}</span>
                    <button type="button" onClick={() => onRemove(item.id)} aria-label={`移除 ${item.name}`}>×</button>
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {fields.map((field) => (
              <tr key={field.label}>
                <td>{field.label}</td>
                {datasets.map((item) => <td key={item.id}>{field.getValue(item)}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function PublicDatasetDetailPanel({ dataset, onCompare, isCompared }: { dataset: PublicDatasetItem | null; onCompare: (dataset: PublicDatasetItem) => void; isCompared: boolean }) {
  const [activeSection, setActiveSection] = useState('基础信息');

  useEffect(() => {
    if (dataset) {
      setActiveSection('基础信息');
    }
  }, [dataset?.id]);

  if (!dataset) {
    return <aside className="public-detail-panel empty"><h3>暂无数据</h3><p>选择左侧数据集后查看详情。</p></aside>;
  }
  const basicFields = [
    ['数据集名称', dataset.name],
    ['发布来源', dataset.source],
    ['发布时间', dataset.year],
    ['数据规模', dataset.scale],
    ['数据格式', dataset.formats],
    ['获取方式', dataset.accessMethod],
    ['是否免费', dataset.isFree],
    ['是否已下载', dataset.isDownloaded],
    ['推荐等级', dataset.stars],
    ['是否可商用', dataset.commercialUse],
    ['使用限制', dataset.usageRestriction || dataset.riskNote]
  ];
  const sections = [
    {
      title: '基础信息',
      content: <dl>{basicFields.map(([label, value]) => <div key={label}><dt>{label}：</dt><dd className={label === '推荐等级' ? 'star-cell' : ''}>{value || '未说明'}</dd></div>)}</dl>
    },
    {
      title: '数据类型',
      content: <DetailText value={dataset.originalDataType || dataset.primaryCategory || dataset.dataModal} />
    },
    {
      title: '数据特点',
      content: <DetailText value={dataset.dataFeatures || dataset.classificationReason || dataset.businessReason} />
    },
    {
      title: '覆盖场景',
      content: <DetailText value={dataset.coverageScenario || dataset.trafficScenario} />
    },
    {
      title: '可适配任务',
      content: <DetailText value={dataset.adaptableTasks || dataset.taskTypes} />
    }
  ];
  const currentSection = sections.find((section) => section.title === activeSection) || sections[0];
  return (
    <aside className="public-detail-panel">
      <button type="button" className="detail-close">×</button>
      <h3>{dataset.name}</h3>
      <nav aria-label="数据集详情分区">
        {sections.map((section) => (
          <button
            type="button"
            key={section.title}
            className={section.title === currentSection.title ? 'active' : ''}
            onClick={() => setActiveSection(section.title)}
          >
            {section.title}
          </button>
        ))}
      </nav>
      <div className="detail-section-list">
        <section className="detail-section active">
          <h4>{currentSection.title}</h4>
          {currentSection.content}
        </section>
      </div>
      <div className="detail-tags"><strong>标签：</strong>{dataset.tags.map((tag) => <span key={tag}>{tag}</span>)}</div>
      {dataset.remarks ? <p className="detail-desc"><strong>备注：</strong>{dataset.remarks}</p> : null}
      {dataset.fitProject ? <p className="detail-desc"><strong>适配项目：</strong>{dataset.fitProject}</p> : null}
      <div className="detail-actions"><button type="button" onClick={() => onCompare(dataset)}>{isCompared ? '已加入对比' : '加入对比'}</button><button type="button" onClick={() => openDatasetLink(dataset)}>查看官网 ↗</button></div>
    </aside>
  );
}

function DetailText({ value }: { value?: string }) {
  return <p className="detail-section-text">{value || '未说明'}</p>;
}


const PUBLIC_DATASET_EXPORT_COLUMNS: Array<{ label: string; getValue: (item: PublicDatasetItem) => string | number | undefined }> = [
  { label: 'ID', getValue: (item) => item.id },
  { label: '数据集名称', getValue: (item) => item.name },
  { label: '一级类别', getValue: (item) => item.primaryCategory },
  { label: '二级类别', getValue: (item) => item.secondaryCategory },
  { label: '数据模态', getValue: (item) => item.dataModal },
  { label: '数据类型', getValue: (item) => item.originalDataType },
  { label: '主要任务', getValue: (item) => item.taskTypes },
  { label: '典型场景', getValue: (item) => item.trafficScenario },
  { label: '覆盖场景', getValue: (item) => item.coverageScenario },
  { label: '推荐等级', getValue: (item) => item.recommendation },
  { label: '推荐等级分类', getValue: (item) => item.recommendationLevel },
  { label: '分类理由', getValue: (item) => item.classificationReason },
  { label: '数据特点', getValue: (item) => item.dataFeatures },
  { label: '使用/风险提示', getValue: (item) => item.riskNote },
  { label: '使用限制', getValue: (item) => item.usageRestriction },
  { label: '是否可商用', getValue: (item) => item.commercialUse },
  { label: '是否免费', getValue: (item) => item.isFree },
  { label: '是否已下载', getValue: (item) => item.isDownloaded },
  { label: '发布来源', getValue: (item) => item.source },
  { label: '发布年份', getValue: (item) => item.year },
  { label: '数据规模', getValue: (item) => item.scale },
  { label: '数据规模分类', getValue: (item) => item.scaleLevel },
  { label: '数据格式', getValue: (item) => item.formats },
  { label: '获取方式', getValue: (item) => item.accessMethod },
  { label: '可适配任务', getValue: (item) => item.adaptableTasks },
  { label: '业务分类', getValue: (item) => item.businessCategory },
  { label: '业务子类', getValue: (item) => item.businessSubcategory },
  { label: '业务分类理由', getValue: (item) => item.businessReason },
  { label: '适配项目', getValue: (item) => item.fitProject },
  { label: '备注', getValue: (item) => item.remarks },
  { label: '官网链接', getValue: (item) => item.links.find((link) => link.url)?.url ?? item.accessMethod.match(/https?:\/\/[^\s，,；;）)]+/)?.[0] },
  { label: '标签', getValue: (item) => item.tags.join('、') }
];

function csvCell(value: string | number | undefined) {
  const text = value === undefined || value === null ? '' : String(value);
  return `"${text.replace(/"/g, '""')}"`;
}

function downloadPublicDatasetCsv(items: PublicDatasetItem[], filename: string) {
  const rows = [
    PUBLIC_DATASET_EXPORT_COLUMNS.map((column) => csvCell(column.label)).join(','),
    ...items.map((item) => PUBLIC_DATASET_EXPORT_COLUMNS.map((column) => csvCell(column.getValue(item))).join(','))
  ];
  const blob = new Blob([`\ufeff${rows.join('\n')}`], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function buildPageButtons(page: number, totalPages: number): Array<number | '...'> {
  if (totalPages <= 7) return Array.from({ length: totalPages }, (_, index) => index + 1);
  const pages = new Set([1, 2, totalPages - 1, totalPages, page - 1, page, page + 1]);
  const sorted = Array.from(pages).filter((item) => item >= 1 && item <= totalPages).sort((a, b) => a - b);
  const result: Array<number | '...'> = [];
  sorted.forEach((item, index) => {
    if (index > 0 && item - sorted[index - 1] > 1) result.push('...');
    result.push(item);
  });
  return result;
}

function buildDonutStops(items: Array<{ percentage: number }>) {
  const colors = ['#0b74ff', '#28c4bd', '#ffae22', '#965ce8', '#5b8cff', '#e2e8f0'];
  let cursor = 0;
  const stops = items.map((item, index) => {
    const start = cursor;
    cursor += item.percentage;
    return `${colors[index % colors.length]} ${start}% ${cursor}%`;
  });
  return stops.length ? `conic-gradient(${stops.join(', ')})` : undefined;
}

function recommendationStars(label: string) {
  if (label.startsWith('高')) return '★★★★★';
  if (label.startsWith('中高')) return '★★★★☆';
  if (label.startsWith('中')) return '★★★☆☆';
  if (label.includes('谨慎')) return '★★☆☆☆';
  return '★☆☆☆☆';
}

function recommendationTone(label: string) {
  if (label.startsWith('高')) return 'rating-high';
  if (label.startsWith('中高')) return 'rating-mid-high';
  if (label.startsWith('中')) return 'rating-mid';
  if (label.includes('谨慎')) return 'rating-low';
  return 'rating-min';
}


function openDatasetLink(dataset: PublicDatasetItem) {
  const firstLink = dataset.links.find((link) => link.url)?.url;
  const fallback = dataset.accessMethod.match(/https?:\/\/[^\s，,；;）)]+/)?.[0];
  const url = firstLink ?? fallback;
  if (url) window.open(url, '_blank', 'noopener,noreferrer');
}

function StandardConversionPage({
  dataset,
  datasets,
  formats,
  onDatasetChange,
  onDatasetsRefresh
}: {
  dataset: IngestionDataset | null;
  datasets: IngestionDataset[];
  formats: FormatEntry[];
  onDatasetChange: (dataset: IngestionDataset | null) => void;
  onDatasetsRefresh: () => Promise<IngestionDataset[]>;
}) {
  const [confirmedRiskCodes, setConfirmedRiskCodes] = useState<string[]>([]);
  const [activeStandardStep, setActiveStandardStep] = useState(1);
  const [recognizing, setRecognizing] = useState(false);
  const [recognizedDataset, setRecognizedDataset] = useState<IngestionDataset | null>(dataset);
  const [sourceTreeOpen, setSourceTreeOpen] = useState(false);
  const [sourceExpandedDirCodes, setSourceExpandedDirCodes] = useState<string[]>([]);
  const [technicalOpen, setTechnicalOpen] = useState(false);
  const [targetFormat, setTargetFormat] = useState('COCO');
  const defaultOutputRoot = 'backend/workspace/conversions';
  const [customOutputDir, setCustomOutputDir] = useState(defaultOutputRoot);
  const [version, setVersion] = useState('v001');
  const [versionNote, setVersionNote] = useState('');
  const [generateReport, setGenerateReport] = useState(true);
  const [sourcePreviewFile, setSourcePreviewFile] = useState('');
  const [sourcePreviewText, setSourcePreviewText] = useState('');
  const [sourcePreviewLoading, setSourcePreviewLoading] = useState(false);
  const [sourcePreviewError, setSourcePreviewError] = useState('');
  const [resultPreviewFile, setResultPreviewFile] = useState('output/images/a.jpg');
  const [outputExpandedDirCodes, setOutputExpandedDirCodes] = useState<string[]>([]);
  const [resultPreviewText, setResultPreviewText] = useState('');
  const [resultPreviewLoading, setResultPreviewLoading] = useState(false);
  const [resultPreviewError, setResultPreviewError] = useState('');
  const [planning, setPlanning] = useState(false);
  const [planError, setPlanError] = useState('');
  const [plan, setPlan] = useState<ConversionPlan | null>(null);
  const [planRetryToken, setPlanRetryToken] = useState(0);
  const [converting, setConverting] = useState(false);
  const [convertError, setConvertError] = useState('');
  const [convertResult, setConvertResult] = useState<ExecutionResult | null>(null);
  const activeDataset = recognizedDataset ?? dataset;
  const datasetName = activeDataset?.name ?? 'coco_tt.zip';
  const sourceFormat = activeDataset?.detectedFormat ?? 'YOLO';
  const sourceFiles = activeDataset?.directoryTree?.filter((path) => /\.[^/\\.]+$/i.test(path)) ?? [];
  const sourceSampleFiles = sourceFiles.length ? sourceFiles : (activeDataset?.sampleFiles ?? []);
  const sourcePreviewPath = sourcePreviewFile || sourceSampleFiles[0] || '';
  const sourceDirectoryTree = useMemo(() => buildDirectoryTree(activeDataset?.directoryTree ?? []), [activeDataset?.directoryTree]);
  const sourceExpandedDirs = useMemo(() => new Set(sourceExpandedDirCodes), [sourceExpandedDirCodes]);
  const sourceImageFiles = sourceSampleFiles.filter((file) => isImageFile(file));
  const sourceTextFiles = sourceSampleFiles.filter((file) => isTextPreviewFile(file));
  const writableFormats = formats.filter((format) => format.supportsExport && format.datumaroExportName);
  const fallbackFormats = [
    { id: 'coco', label: 'COCO', group: 'Common', datumaroExportName: 'coco' },
    { id: 'yolo', label: 'YOLO', group: 'Common', datumaroExportName: 'yolo' },
    { id: 'pascal_voc', label: 'Pascal VOC', group: 'Common', datumaroExportName: 'pascal_voc' },
    { id: 'cvat', label: 'CVAT', group: 'Annotation Tools', datumaroExportName: 'cvat' },
    { id: 'kitti', label: 'KITTI', group: 'Autonomous Driving', datumaroExportName: 'kitti' },
    { id: 'labelme', label: 'LabelMe', group: 'Annotation Tools', datumaroExportName: 'labelme' }
  ];
  const targetFormats = (writableFormats.length ? writableFormats : fallbackFormats).map((format) => ({
    id: format.id,
    label: format.label,
    note: format.group,
    exportName: format.datumaroExportName ?? format.id
  }));
  const selectedTarget = targetFormats.find((format) => format.label === targetFormat || format.id === targetFormat) ?? targetFormats[0];
  const targetFormatSlug = selectedTarget?.exportName ?? 'coco';
  const outputFiles = convertResult?.outputStructure.files ?? [
    'output/images/a.jpg',
    'output/images/b.jpg',
    'output/annotations/instances_default.json',
    'output/convert_report.json',
    'output/convert_log.txt'
  ];
  const outputPath = convertResult?.outputPath ?? (customOutputDir || defaultOutputRoot);
  const selectedOutputPreview = convertResult?.outputStructure.previews?.[resultPreviewFile];
  const outputDirectoryTree = useMemo(() => buildDirectoryTree(convertResult?.outputStructure.files ?? []), [convertResult?.outputStructure.files]);
  const outputExpandedDirs = useMemo(() => new Set(outputExpandedDirCodes), [outputExpandedDirCodes]);
  const sourcePreviewUrl = activeDataset && sourcePreviewPath ? ingestionFileUrl(activeDataset.id, sourcePreviewPath) : '';
  const outputPreviewUrl = convertResult && resultPreviewFile ? conversionOutputFileUrl(convertResult.outputPath, resultPreviewFile) : '';
  const standardSteps = [
    { index: 1, title: '识别格式', description: '识别并确认源数据格式', sectionId: 'standard-step-identify' },
    { index: 2, title: '转换配置', description: '设置目标格式与转换参数', sectionId: 'standard-step-config' },
    { index: 3, title: '风险提示', description: '查看风险并确认执行条件', sectionId: 'standard-step-risk' },
    { index: 4, title: '执行转换', description: '执行转换并生成结果', sectionId: 'standard-step-execute' }
  ];
  useEffect(() => {
    setRecognizedDataset(dataset);
    setConvertResult(null);
    setPlan(null);
      setConfirmedRiskCodes([]);
      setSourcePreviewFile(dataset?.sampleFiles?.[0] ?? dataset?.directoryTree?.find((path) => /\.[^/\\.]+$/i.test(path)) ?? '');
      setSourceExpandedDirCodes(collectDirectoryPaths(dataset?.directoryTree ?? []).slice(0, 2));
      setCustomOutputDir(defaultOutputRoot);
      setActiveStandardStep(1);
  }, [dataset?.id]);

  useEffect(() => {
    setOutputExpandedDirCodes(collectDirectoryPaths(convertResult?.outputStructure.files ?? []).slice(0, 2));
  }, [convertResult?.outputPath]);

  useEffect(() => {
    let cancelled = false;
    setSourcePreviewText('');
    setSourcePreviewError('');
    if (!sourcePreviewUrl || !sourcePreviewPath || !isTextPreviewFile(sourcePreviewPath)) return;
    setSourcePreviewLoading(true);
    fetch(sourcePreviewUrl)
      .then((response) => {
        if (!response.ok) throw new Error(`文件读取失败：${response.status}`);
        return response.text();
      })
      .then((text) => {
        if (!cancelled) setSourcePreviewText(text.slice(0, 12000));
      })
      .catch((error) => {
        if (!cancelled) setSourcePreviewError(error instanceof Error ? error.message : String(error));
      })
      .finally(() => {
        if (!cancelled) setSourcePreviewLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [sourcePreviewUrl, sourcePreviewPath]);

  useEffect(() => {
    let cancelled = false;
    setResultPreviewText('');
    setResultPreviewError('');
    if (!outputPreviewUrl || !resultPreviewFile || !isTextPreviewFile(resultPreviewFile)) return;
    if (selectedOutputPreview !== undefined) {
      setResultPreviewText(selectedOutputPreview);
      return;
    }
    setResultPreviewLoading(true);
    fetch(outputPreviewUrl)
      .then((response) => {
        if (!response.ok) throw new Error(`文件读取失败：${response.status}`);
        return response.text();
      })
      .then((text) => {
        if (!cancelled) setResultPreviewText(text.slice(0, 12000));
      })
      .catch((error) => {
        if (!cancelled) setResultPreviewError(error instanceof Error ? error.message : String(error));
      })
      .finally(() => {
        if (!cancelled) setResultPreviewLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [outputPreviewUrl, resultPreviewFile, selectedOutputPreview]);

  useEffect(() => {
    if (!dataset && datasets.length) {
      onDatasetChange(datasets[0]);
    }
  }, [dataset, datasets, onDatasetChange]);

  useEffect(() => {
    if (!activeDataset || !selectedTarget) {
      setPlanning(false);
      return;
    }
    setPlanning(true);
    setPlanError('');
    getPlan({
      datasetId: activeDataset.id,
      sourceFormat: normalizeSourceFormat(sourceFormat),
      targetFormat: selectedTarget.id
    })
      .then((nextPlan) => {
        setPlan(nextPlan);
        setConfirmedRiskCodes([]);
      })
      .catch((error) => {
        setPlan(null);
        setPlanError(error instanceof Error ? error.message : String(error));
        setConfirmedRiskCodes([]);
      })
      .finally(() => setPlanning(false));
  }, [activeDataset?.id, sourceFormat, selectedTarget?.id, planRetryToken]);

  const handleRecognizeFormat = async () => {
    if (!activeDataset) {
      setConvertError('请先在数据接入中选择一个数据集。');
      return;
    }
    setRecognizing(true);
    setConvertError('');
    try {
      const response = await detectIngestionDataset(activeDataset.id);
      setRecognizedDataset(response.dataset);
      onDatasetChange(response.dataset);
      setActiveStandardStep(2);
    } catch (error) {
      setConvertError(error instanceof Error ? error.message : String(error));
    } finally {
      setRecognizing(false);
    }
  };
  const handleDatasetSelect = (datasetId: string) => {
    const nextDataset = datasets.find((item) => item.id === datasetId) ?? null;
    onDatasetChange(nextDataset);
  };
  const requiredConfirmationCodes = plan?.confirmations.map((item) => item.code) ?? [];
  const confirmedRiskSet = new Set(confirmedRiskCodes);
  const allRequiredRisksConfirmed = requiredConfirmationCodes.every((code) => confirmedRiskSet.has(code));
  const hasUnsupportedRisks = plan?.supportLevel === 'unsupported' || Boolean(plan?.riskItems.some((risk) => risk.severity === 'unsupported'));
  const canExecuteConversion = Boolean(activeDataset && plan) && allRequiredRisksConfirmed && !converting && !planning && !hasUnsupportedRisks;

  const toggleRiskConfirmation = (code: string, checked: boolean) => {
    setActiveStandardStep(3);
    setConfirmedRiskCodes((current) => {
      if (checked) return current.includes(code) ? current : [...current, code];
      return current.filter((item) => item !== code);
    });
  };

  const goToStandardStep = (stepIndex: number, sectionId: string) => {
    setActiveStandardStep(stepIndex);
    window.requestAnimationFrame(() => {
      document.getElementById(sectionId)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  };

  const toggleSourceDir = (path: string) => {
    setSourceExpandedDirCodes((current) => current.includes(path) ? current.filter((item) => item !== path) : [...current, path]);
  };

  const toggleOutputDir = (path: string) => {
    setOutputExpandedDirCodes((current) => current.includes(path) ? current.filter((item) => item !== path) : [...current, path]);
  };

  const handleConvert = async () => {
    if (!activeDataset || !selectedTarget) {
      setConvertError('请先在数据接入中选择一个已登记并识别的数据集。');
      return;
    }
    if (plan?.supportLevel === 'unsupported') {
      setConvertError(plan.feasibilityReason || '当前转换不可执行。');
      return;
    }
    if (!allRequiredRisksConfirmed) {
      setConvertError('请先勾选全部必需风险确认项。');
      return;
    }
    setConverting(true);
    setConvertError('');
    try {
      const result = await runConvert({
        datasetId: activeDataset.id,
        sourceFormat: normalizeSourceFormat(sourceFormat),
        targetFormat: selectedTarget.id,
        confirmedRisks: requiredConfirmationCodes,
        parameters: {
          saveMedia: true,
          outputDir: customOutputDir.trim() || undefined,
          version,
          versionNote,
          generateReport
        }
      });
      setConvertResult(result);
      setResultPreviewFile(result.outputStructure.files[0] ?? '');
      if (result.registeredDataset) {
        await onDatasetsRefresh();
      }
      setActiveStandardStep(4);
    } catch (error) {
      setConvertError(error instanceof Error ? error.message : String(error));
    } finally {
      setConverting(false);
    }
  };
  const handleViewReport = () => {
    if (!convertResult) {
      setConvertError('请先执行转换生成转换报告。');
      return;
    }
    const report = convertResult.outputStructure.files.find((file) => file.endsWith('convert_report.json'));
    if (!report) {
      setConvertError('当前转换结果中没有转换报告文件。');
      return;
    }
    setResultPreviewFile(report);
    setConvertError('');
  };

  const handleOpenOutputDir = async () => {
    const directoryToOpen = convertResult?.outputPath ?? outputPath;
    try {
      await openConversionOutputDir(directoryToOpen);
      setConvertError('');
    } catch (error) {
      setConvertError(error instanceof Error ? error.message : String(error));
    }
  };

  const handlePickOutputDir = async () => {
    try {
      const result = await pickLocalFolder();
      if (result.path) {
        setCustomOutputDir(result.path);
        setConvertResult(null);
        setResultPreviewFile('');
        setActiveStandardStep(2);
      }
      setConvertError('');
    } catch (error) {
      setConvertError(error instanceof Error ? `${error.message} 请手动填写服务器可访问的输出目录。` : '当前远端环境无法打开图形化文件夹选择器，请手动填写服务器可访问的输出目录。');
    }
  };
  return (
    <section className="standard-page">
      <div className="breadcrumb">数据处理　/　<strong>标准转换</strong></div>
      <h2 className="page-title">标准转换</h2>
      <p className="page-subtitle">基于 Datumaro 的标准数据集格式转换工作台，支持格式识别、风险提示与转换结果预览。</p>

      <div className="standard-steps">
        {standardSteps.map((step) => {
          const stepDone = activeStandardStep > step.index || (step.index === 4 && Boolean(convertResult));
          return (
            <button
              type="button"
              key={step.index}
              className={`standard-step ${activeStandardStep === step.index ? 'active' : ''} ${stepDone ? 'done' : ''}`}
              onClick={() => goToStandardStep(step.index, step.sectionId)}
            >
              <span>{stepDone ? '✓' : step.index}</span>
              <div><strong>{step.title}</strong><em>{step.description}</em></div>
              {step.index < standardSteps.length ? <b>→</b> : null}
            </button>
          );
        })}
      </div>

      <div className="standard-summary">
        <div><i className="ok">◎</i><span>识别格式：</span><strong className="green">{sourceFormat}</strong></div>
        <div><i>↗</i><span>目标格式：</span><strong className="blue">{selectedTarget?.label ?? targetFormat}</strong></div>
        <div><i className="warn">!</i><span>可行性：</span><strong className="orange">{planning ? '检查中' : (plan?.feasibilityLabel ?? '待检查')}</strong></div>
        <div><i className="purple">▣</i><span>输出版本：</span><strong className="violet">v001</strong></div>
      </div>

      <div className="standard-grid">
        <section id="standard-step-identify" className={`standard-card identify-card ${activeStandardStep === 1 ? 'step-active-card' : ''}`}>
          <h3>识别格式</h3>
          <div className="standard-identify-row">
            <label>
              <span>数据集名称</span>
              <select className="dataset-select" value={activeDataset?.id ?? ''} onChange={(event) => handleDatasetSelect(event.target.value)}>
                {datasets.length ? datasets.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name} | {item.detectedFormat ?? '待识别'} | {item.imageCount}图/{item.annotationCount}标注
                  </option>
                )) : <option value="">暂无已接入数据集</option>}
              </select>
            </label>
            <label><span>识别结果（只读）</span><input readOnly className="pill-input" value={sourceFormat} /></label>
            <button
              type="button"
              className="reidentify-button"
              disabled={recognizing}
              onClick={handleRecognizeFormat}
            >
              {recognizing ? '识别中...' : '识别格式'}
            </button>
          </div>
          <div className="standard-preview-block source-tree-panel">
            <h3>源数据目录预览</h3>
            <div className="preview-grid standard-preview-grid source-preview-layout">
              <div className="tree-panel source-preview-tree">
                {sourceDirectoryTree.length ? sourceDirectoryTree.map((node) => (
                  <TreeNodeView
                    key={node.path}
                    node={node}
                    selectedFile={sourcePreviewPath}
                    expandedDirs={sourceExpandedDirs}
                    onToggleDir={toggleSourceDir}
                    onSelectFile={setSourcePreviewFile}
                  />
                )) : <div className="tree-empty">当前数据集没有可预览目录</div>}
              </div>
              <div className="sample-panel">
                <div className="sample-title">{sourcePreviewPath || '内容预览'}</div>
                {sourcePreviewPath ? (
                  <div className="file-preview">
                    {isImageFile(sourcePreviewPath) ? (
                      <div className="image-preview">
                        <img src={sourcePreviewUrl} alt={sourcePreviewPath} />
                        <a href={sourcePreviewUrl} target="_blank" rel="noreferrer">打开原图</a>
                      </div>
                    ) : isTextPreviewFile(sourcePreviewPath) ? (
                      <pre>{sourcePreviewLoading ? '正在读取文件...' : sourcePreviewError || sourcePreviewText || '文件为空'}</pre>
                    ) : (
                      <div>
                        <span>{sourcePreviewPath.split('.').pop()?.toUpperCase() ?? 'FILE'}</span>
                        <strong title={sourcePreviewPath}>{sourcePreviewPath}</strong>
                        <a href={sourcePreviewUrl} target="_blank" rel="noreferrer">打开文件</a>
                      </div>
                    )}
                  </div>
                ) : <div className="file-preview empty">从左侧目录选择文件后显示预览</div>}
              </div>
            </div>
          </div>
        </section>

        <section id="standard-step-config" className={`standard-card config-card ${activeStandardStep === 2 ? 'step-active-card' : ''}`}>
          <h3>转换配置</h3>
          <div className="form-row source-output-row">
            <label><span>源格式（只读）</span><input readOnly value={sourceFormat} /></label>
            <label>
              <span>输出目录</span>
              <div className="input-with-icon">
                <input value={customOutputDir} onChange={(event) => setCustomOutputDir(event.target.value)} />
                <button type="button" title="选择输出文件夹" onClick={handlePickOutputDir}>📁</button>
              </div>
            </label>
          </div>
          <div className="target-format-field">
            <span>目标格式</span>
            <div className="format-picker-shell">
              <div className="format-picker">
                {targetFormats.map((format) => (
                  <button
                    key={format.id}
                    type="button"
                    className={selectedTarget?.id === format.id ? 'active' : ''}
                    onClick={() => {
                      setTargetFormat(format.id);
                      setActiveStandardStep(2);
                    }}
                  >
                    <span className={`format-icon format-icon-${format.id.replace(/[^a-z0-9_-]/gi, '-')}`}>{format.label.slice(0, 1)}</span>
                    <strong>{format.label}</strong>
                    <small>{format.note}</small>
                  </button>
                ))}
              </div>
            </div>
          </div>
          <div className="form-row two">
            <label><span>版本号</span><input value={version} onChange={(event) => setVersion(event.target.value)} /></label>
            <label><span>版本说明（可选）</span><input value={versionNote} onChange={(event) => setVersionNote(event.target.value)} placeholder="请输入版本说明" /></label>
          </div>
          <div className="check-row">
            <label><input type="checkbox" defaultChecked /> 保存媒体文件到输出目录</label>
            <label><input type="checkbox" defaultChecked /> 保留原始子集结构</label>
            <label>
              <input
                type="checkbox"
                checked={generateReport}
                onChange={(event) => setGenerateReport(event.target.checked)}
              /> 生成转换报告（JSON）
            </label>
          </div>
        </section>

        <section className="standard-card preview-output-card">
          <h3>转换结果预览</h3>
          <div className="preview-grid standard-preview-grid result-preview-layout">
            <div className="tree-panel result-preview-tree">
              {convertResult && outputDirectoryTree.length ? outputDirectoryTree.map((node) => (
                <TreeNodeView
                  key={node.path}
                  node={node}
                  selectedFile={resultPreviewFile}
                  expandedDirs={outputExpandedDirs}
                  onToggleDir={toggleOutputDir}
                  onSelectFile={setResultPreviewFile}
                />
              )) : <div className="tree-empty">执行转换后显示真实输出目录</div>}
            </div>
            <div className="sample-panel">
              <div className="sample-title">{convertResult ? (resultPreviewFile || '请选择输出文件') : '等待转换结果'}</div>
              {convertResult && resultPreviewFile ? (
                <div className="file-preview">
                  {isImageFile(resultPreviewFile) ? (
                    <div className="image-preview">
                      <img src={outputPreviewUrl} alt={resultPreviewFile} />
                      <a href={outputPreviewUrl} target="_blank" rel="noreferrer">打开原图</a>
                    </div>
                  ) : isTextPreviewFile(resultPreviewFile) ? (
                    <pre>{resultPreviewLoading ? '正在读取文件...' : resultPreviewError || resultPreviewText || '文件为空'}</pre>
                  ) : (
                    <div>
                      <span>{resultPreviewFile.split('.').pop()?.toUpperCase() ?? 'FILE'}</span>
                      <strong title={resultPreviewFile}>{resultPreviewFile}</strong>
                      <a href={outputPreviewUrl} target="_blank" rel="noreferrer">打开文件</a>
                    </div>
                  )}
                </div>
              ) : <div className="file-preview empty">执行转换后从左侧输出目录选择文件预览</div>}
            </div>
          </div>
        </section>

        <section className="standard-card command-card">
          <div className="card-title-row">
            <h3>命令详情</h3>
            <button className="mini-button" type="button" onClick={() => setTechnicalOpen((open) => !open)}>
              {technicalOpen ? '收起' : '展开'}
            </button>
          </div>
          {technicalOpen ? (
            <>
              <div className="technical-meta">
                <span>Datumaro runtime</span>
                <strong>convert</strong>
              </div>
              <pre>{`datum convert \\
  --input-format yolo \\
  --input-path ${activeDataset?.storedPath ?? '/data/uploads/coco_tt.zip'} \\
  --output-format ${targetFormatSlug} \\
  --output-dir ${outputPath} \\
  --save-media \\
  --keep-subset-structure${generateReport ? ' \\\\\n  --save-dataset-info' : ''}`}</pre>
            </>
          ) : (
            <p className="collapsed-hint">已折叠命令、输入输出路径和运行参数。</p>
          )}
        </section>

        <section id="standard-step-risk" className={`standard-card risk-card ${activeStandardStep === 3 ? 'step-active-card' : ''}`}>
          <h3>风险提示与风险确认</h3>
          {planning ? <p className="collapsed-hint">正在根据源格式、目标格式和运行时生成风险提示。</p> : null}
          {plan ? (
            <>
              <p className="risk-reason">{plan.feasibilityReason}</p>
              <div className="risk-list">
                {(plan.riskItems.length ? plan.riskItems : [{ code: 'no-risk', message: '后端未返回额外风险项。', severity: 'info' }]).map((risk) => (
                  <article key={risk.code} className={`risk-item ${risk.severity ?? 'warning'}`}>
                    <div>
                      <strong>{risk.title || risk.code}</strong>
                      <span>{risk.severity ?? 'warning'}</span>
                    </div>
                    <p>{risk.message}</p>
                    {risk.evidence ? <small>{risk.source ?? 'Datumaro'}：{risk.evidence}</small> : null}
                  </article>
                ))}
              </div>
              <div className="risk-confirm-list">
                {hasUnsupportedRisks ? (
                  <div className="risk-blocked">
                    存在不可执行风险，当前计划不能通过勾选确认继续转换。请更换目标格式或补齐源数据所需标注。
                  </div>
                ) : plan.confirmations.length ? plan.confirmations.map((confirmation) => (
                  <label className="risk-confirm" key={confirmation.code}>
                    <input
                      type="checkbox"
                      checked={confirmedRiskSet.has(confirmation.code)}
                      onChange={(e) => toggleRiskConfirmation(confirmation.code, e.target.checked)}
                    /> {confirmation.label}
                  </label>
                )) : (
                  <label className="risk-confirm muted">
                    <input type="checkbox" checked readOnly /> 当前计划没有必需确认项
                  </label>
                )}
              </div>
            </>
          ) : planError ? (
            <div className="risk-error-state">
              <p className="convert-error">{planError}</p>
              <button type="button" className="mini-button" onClick={() => setPlanRetryToken((token) => token + 1)}>
                重新检查风险
              </button>
            </div>
          ) : (
            <>
              <p className="risk-reason">{activeDataset ? '等待后端根据当前源格式和目标格式生成风险提示。' : '请先在数据接入中选择当前数据集。'}</p>
              <ul>
                <li>格式能读写不代表语义无损，执行前需要后端完成风险检查。</li>
              </ul>
              <label className="risk-confirm muted">
                <input type="checkbox" disabled /> 等待风险检查完成后确认
              </label>
            </>
          )}
        </section>

        <section id="standard-step-execute" className={`standard-card execute-card ${activeStandardStep === 4 ? 'step-active-card' : ''}`}>
          <h3>执行转换</h3>
          <button className="execute-button" disabled={!canExecuteConversion} onClick={handleConvert}>▷ {converting ? '转换中...' : '执行转换'}</button>
          <p>{convertResult ? `转换完成：${convertResult.statusSummary.itemsConverted} 个条目，${convertResult.statusSummary.warningCount} 个警告` : `转换结果将保存至： ${outputPath}/`}</p>
          {convertResult ? <p className="output-path">输出目录：{convertResult.outputPath}</p> : null}
          {convertError ? <p className="convert-error">{convertError}</p> : null}
          <div className="execute-links">
            <button type="button" onClick={handleViewReport}>▤ 查看转换报告</button>
            <button type="button" onClick={handleOpenOutputDir}>▣ {convertResult ? '打开结果目录' : '打开默认目录'}</button>
          </div>
        </section>
      </div>
    </section>
  );
}

function PaginationFooter({
  total,
  page,
  pageCount,
  onPrev,
  onNext
}: {
  total: number;
  page: number;
  pageCount: number;
  onPrev: () => void;
  onNext: () => void;
}) {
  return (
    <div className="table-footer">
      <span className="table-total">共 {total} 条</span>
      <button type="button" onClick={onPrev} disabled={page <= 1}>‹</button>
      <b>{page} / {pageCount}</b>
      <button type="button" onClick={onNext} disabled={page >= pageCount}>›</button>
    </div>
  );
}

interface TreeNode {
  name: string;
  path: string;
  type: 'dir' | 'file';
  children: TreeNode[];
}

function TreeNodeView({
  node,
  selectedFile,
  expandedDirs,
  onToggleDir,
  onSelectFile
}: {
  node: TreeNode;
  selectedFile: string | null;
  expandedDirs: Set<string>;
  onToggleDir: (path: string) => void;
  onSelectFile: (path: string) => void;
}) {
  const expanded = expandedDirs.has(node.path);
  if (node.type === 'dir') {
    return (
      <div>
        <button type="button" className="tree-item dir" onClick={() => onToggleDir(node.path)}>
          <span>{expanded ? '⌄' : '›'}</span>
          <strong title={node.path}>{node.name}</strong>
        </button>
        {expanded ? (
          <div className="tree-children">
            {node.children.map((child) => (
              <TreeNodeView
                key={child.path}
                node={child}
                selectedFile={selectedFile}
                expandedDirs={expandedDirs}
                onToggleDir={onToggleDir}
                onSelectFile={onSelectFile}
              />
            ))}
          </div>
        ) : null}
      </div>
    );
  }
  return (
    <button
      type="button"
      className={selectedFile === node.path ? 'tree-item file active' : 'tree-item file'}
      onClick={() => onSelectFile(node.path)}
    >
      <span>{isImageFile(node.path) ? 'IMG' : isTextPreviewFile(node.path) ? 'TXT' : 'FILE'}</span>
      <strong title={node.path}>{node.name}</strong>
    </button>
  );
}

function formatTone(format: string) {
  if (!format) return 'orange';
  if (/coco/i.test(format)) return 'purple';
  if (/voc/i.test(format)) return 'orange';
  if (/cvat|dota/i.test(format)) return 'cyan';
  return 'blue';
}

function statusTone(status: string) {
  if (/失败|不存在|无效/.test(status)) return 'red';
  if (/待|已上传|已登记/.test(status)) return 'orange';
  return 'green';
}

function formatDate(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString('zh-CN', { hour12: false });
}

function isImageFile(file: string) {
  return /\.(jpe?g|png|bmp|webp)$/i.test(file);
}

function isTextPreviewFile(file: string) {
  return /\.(txt|json|xml|yaml|yml|csv|md|log)$/i.test(file);
}

function ingestionFileUrl(datasetId: string, file: string) {
  const encodedPath = file.split('/').map((part) => encodeURIComponent(part)).join('/');
  return `/api/ingestion/datasets/${encodeURIComponent(datasetId)}/files/${encodedPath}`;
}

function conversionOutputFileUrl(outputPath: string, relativePath: string) {
  return `/api/conversion/output-file?outputPath=${encodeURIComponent(outputPath)}&relativePath=${encodeURIComponent(relativePath)}`;
}

function customOutputFileUrl(taskId: string, relativePath: string) {
  return `/api/custom-convert/tasks/${encodeURIComponent(taskId)}/output-file/${relativePath.split('/').map(encodeURIComponent).join('/')}`;
}

function normalizeSourceFormat(sourceFormat: string | null) {
  const normalized = (sourceFormat ?? '').toLowerCase();
  if (normalized.includes('yolo')) return 'yolo';
  if (normalized.includes('voc')) return 'pascal_voc';
  if (normalized.includes('coco')) return 'coco';
  if (normalized.includes('datumaro')) return 'datumaro';
  if (normalized.includes('kitti')) return 'kitti';
  if (normalized.includes('dota')) return 'dota';
  return normalized.replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '') || 'datumaro';
}

function buildDirectoryTree(paths: string[]): TreeNode[] {
  if (!paths.length) return [];
  const roots: TreeNode[] = [];
  const lookup = new Map<string, TreeNode>();
  for (const rawPath of paths) {
    const isExplicitDir = rawPath.endsWith('/');
    const parts = rawPath.split('/').filter(Boolean);
    let parentChildren = roots;
    let currentPath = '';
    parts.forEach((part, index) => {
      currentPath = currentPath ? `${currentPath}/${part}` : part;
      const isFile = index === parts.length - 1 && !isExplicitDir;
      let node = lookup.get(currentPath);
      if (!node) {
        node = { name: part, path: currentPath, type: isFile ? 'file' : 'dir', children: [] };
        lookup.set(currentPath, node);
        parentChildren.push(node);
      } else if (!isFile && node.type === 'file') {
        node.type = 'dir';
      }
      if (!isFile) parentChildren = node.children;
    });
  }
  sortTree(roots);
  return [{ name: '数据集根目录', path: '__root__', type: 'dir', children: roots }];
}

function sortTree(nodes: TreeNode[]) {
  nodes.sort((left, right) => {
    if (left.type !== right.type) return left.type === 'dir' ? -1 : 1;
    return left.name.localeCompare(right.name);
  });
  nodes.forEach((node) => sortTree(node.children));
}

function collectDirectoryPaths(paths: string[]) {
  const dirs = new Set<string>();
  if (paths.length) dirs.add('__root__');
  for (const rawPath of paths) {
    const isExplicitDir = rawPath.endsWith('/');
    const parts = rawPath.split('/').filter(Boolean);
    let currentPath = '';
    const directoryParts = isExplicitDir ? parts : parts.slice(0, -1);
    directoryParts.forEach((part) => {
      currentPath = currentPath ? `${currentPath}/${part}` : part;
      dirs.add(currentPath);
    });
  }
  return [...dirs];
}

function paginate<T>(items: T[], page: number, pageSize: number) {
  const pageCount = Math.max(1, Math.ceil(items.length / pageSize));
  const safePage = Math.min(Math.max(1, page), pageCount);
  const start = (safePage - 1) * pageSize;
  return {
    items: items.slice(start, start + pageSize),
    pageCount
  };
}
