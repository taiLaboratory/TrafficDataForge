import { useEffect, useRef, useState } from 'react';
import type { IngestionDataset } from './api';

type QualityPageProps = {
  dataset?: IngestionDataset | null;
  datasets?: IngestionDataset[];
  onDatasetChange?: (dataset: IngestionDataset | null) => void;
};

type DataEvalPage = 'datasets' | 'evaluation' | 'results' | 'operators';

type DataEvalNativeApp = {
  switchPage?: (page: DataEvalPage) => void;
  loadPlatform?: (options?: Record<string, unknown>) => Promise<unknown>;
};

type PlatformHealth = {
  datasetCount: number;
  operatorCount: number;
  reportCount: number;
};

const DATAEVAL_NATIVE_ASSET_BASE = '/dataeval-native';
const DATAEVAL_PAGE_TITLES: Record<DataEvalPage, string> = {
  datasets: '数据集管理',
  evaluation: '自动化评估',
  results: '评估结果',
  operators: '算子管理'
};

function DataEvalNativeModule({ page }: { page: DataEvalPage }) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const appRef = useRef<DataEvalNativeApp | null>(null);
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading');
  const [error, setError] = useState('');

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;

    let cancelled = false;
    const shadow = host.shadowRoot ?? host.attachShadow({ mode: 'open' });
    shadow.innerHTML = '<div class="dataeval-native-loading">正在加载 dataEval 最新模块...</div>';

    async function mountLatestDataEval() {
      try {
        const [html, css, script] = await Promise.all([
          fetchAsset(`${DATAEVAL_NATIVE_ASSET_BASE}/index.html`),
          fetchAsset(`${DATAEVAL_NATIVE_ASSET_BASE}/styles.css`),
          fetchAsset(`${DATAEVAL_NATIVE_ASSET_BASE}/app.js`)
        ]);

        if (cancelled) return;

        const platformHealth = await fetchDataEvalPlatformHealth();
        if (platformHealth.operatorCount <= 0) {
          throw new Error('dataEval API 已连接，但未返回任何算子，请检查 8010 服务和 dataEval 数据库。');
        }

        const parser = new DOMParser();
        const documentFragment = parser.parseFromString(html, 'text/html');
        const workspace = documentFragment.querySelector('.workspace');
        const modal = documentFragment.querySelector('#operator-modal');
        if (!workspace || !modal) {
          throw new Error('dataEval 最新页面结构不完整，缺少 workspace 或 operator-modal。');
        }

        window.localStorage.setItem('dataeval.currentPage', page);
        shadow.innerHTML = `
          <style>
            :host {
              display: block;
              min-height: calc(100vh - 104px);
              color: #0f2942;
            }
            ${css}
            .workspace {
              min-height: calc(100vh - 104px);
              padding: 18px;
              background: linear-gradient(180deg, #e9f6ff 0%, #f7fbff 48%, #eef8ff 100%);
            }
            .page {
              display: none;
            }
            .page.active {
              display: block;
            }
          </style>
          ${workspace.outerHTML}
          ${modal.outerHTML}
        `;

        const patchedScript = patchDataEvalScript(script);
        const runner = new Function('rootDocument', 'hostWindow', `
          const document = hostWindow.document;
          const shadowRoot = rootDocument;
          const window = hostWindow;
          const fetch = hostWindow.fetch.bind(hostWindow);
          const localStorage = hostWindow.localStorage;
          const Event = hostWindow.Event;
          const CustomEvent = hostWindow.CustomEvent;
          const setTimeout = hostWindow.setTimeout.bind(hostWindow);
          const clearTimeout = hostWindow.clearTimeout.bind(hostWindow);
          ${patchedScript}
          return { switchPage, loadPlatform };
        `);
        appRef.current = runner(shadow, window) as DataEvalNativeApp;
        await appRef.current?.loadPlatform?.({ preserveManifestPath: true });
        appRef.current?.switchPage?.(page);
        assertDataEvalRendered(shadow, platformHealth, page);
        setStatus('ready');
      } catch (err) {
        if (cancelled) return;
        setStatus('error');
        setError(err instanceof Error ? err.message : String(err));
        shadow.innerHTML = '';
      }
    }

    void mountLatestDataEval();

    return () => {
      cancelled = true;
      appRef.current = null;
    };
  }, []);

  useEffect(() => {
    window.localStorage.setItem('dataeval.currentPage', page);
    appRef.current?.switchPage?.(page);
  }, [page, status]);

  return (
    <section className="dataeval-native-page">
      <div className="breadcrumb">数据质量评估　/　<strong>{DATAEVAL_PAGE_TITLES[page]}</strong></div>
      {status === 'error' ? (
        <div className="error-banner">dataEval 最新模块加载失败：{error}</div>
      ) : null}
      <div className="dataeval-shadow-host" ref={hostRef} />
    </section>
  );
}

async function fetchDataEvalPlatformHealth(): Promise<PlatformHealth> {
  const response = await fetch('/dataeval-api/platform', { cache: 'no-store' });
  if (!response.ok) {
    throw new Error(`dataEval API 代理不可用：/dataeval-api/platform ${response.status}`);
  }
  const payload = await response.json();
  return {
    datasetCount: Array.isArray(payload.datasets) ? payload.datasets.length : 0,
    operatorCount: Array.isArray(payload.operators) ? payload.operators.length : 0,
    reportCount: Array.isArray(payload.reports) ? payload.reports.length : 0
  };
}

function assertDataEvalRendered(root: ShadowRoot, health: PlatformHealth, page: DataEvalPage) {
  const activePage = root.querySelector(`#page-${page}.active`);
  if (!activePage) {
    throw new Error(`dataEval 渲染失败：${page} 页面没有激活。`);
  }
  if (page === 'datasets' && health.datasetCount > 0 && root.querySelectorAll('[data-dataset-id]').length === 0) {
    throw new Error(`dataEval 渲染失败：API 返回 ${health.datasetCount} 个数据集，但页面列表为空。`);
  }
  if (page === 'operators' && health.operatorCount > 0 && root.querySelectorAll('.operator-card-row').length === 0) {
    throw new Error(`dataEval 渲染失败：API 返回 ${health.operatorCount} 个算子，但页面列表为空。`);
  }
}

async function fetchAsset(path: string) {
  const cacheBust = `v=${Date.now()}`;
  const assetPath = path.includes('?') ? `${path}&${cacheBust}` : `${path}?${cacheBust}`;
  const response = await fetch(assetPath, { cache: 'no-store' });
  if (!response.ok) {
    throw new Error(`${path} ${response.status}`);
  }
  return response.text();
}

function patchDataEvalScript(script: string) {
  return script
    .replace('const apiBasePath = `${window.location.origin}/api`;', 'const apiBasePath = window.location.port === "8010" ? `${window.location.origin}/api` : `${window.location.origin}/dataeval-api`;')
    .replace(
      'const reportFallbackPaths = ["../reports/ft-aed-real-report.json", "../reports/latest-report.json"];',
      'const reportFallbackPaths = ["/dataeval/reports/xuancheng-trip-report.json", "/dataeval/reports/guangzhou-traffic-speed-report.json", "/dataeval/reports/ft-aed-real-report.json", "/dataeval/reports/latest-report.json"];'
    )
    .replaceAll('document.querySelectorAll', 'shadowRoot.querySelectorAll')
    .replaceAll('document.querySelector', 'shadowRoot.querySelector')
    .replaceAll('document.body.addEventListener', 'shadowRoot.addEventListener')
    .replaceAll('document.addEventListener', 'shadowRoot.addEventListener')
    .replaceAll('document.body.classList', 'hostWindow.document.body.classList');
}

export function QualityDatasetManagementPage(_props: QualityPageProps) {
  return <DataEvalNativeModule page="datasets" />;
}

export function QualityEvaluationPage(_props: QualityPageProps) {
  return <DataEvalNativeModule page="evaluation" />;
}

export function QualityResultsPage() {
  return <DataEvalNativeModule page="results" />;
}

export function QualityOperatorManagementPage() {
  return <DataEvalNativeModule page="operators" />;
}
