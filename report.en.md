# Research on High-Quality Traffic Data Asset Construction and Evaluation for Future Transportation

## TrafficDataForge Traffic Data Platform Interim Technical Report

| Item | Content |
| --- | --- |
| Report Type | Interim technical report |
| Platform Name | TrafficDataForge Traffic Data Platform |
| Report Date | 2026-06 |
| Report Scope | Project background, current progress, technical architecture, key technologies, capability planning, current boundaries, and future work |

| Construction Goal<br>Build high-quality traffic data asset capabilities that are ingestible, convertible, evaluable, enhanceable, and traceable. | Current Phase<br>A demonstrable traffic data governance MVP has been built, covering asset search, ingestion, conversion, evaluation, and enhancement foundations. | Construction Focus<br>Use DataEval quality evaluation as the core and move data governance from feature demonstration toward a feedback loop. |
| --- | --- | --- |

Generated: 2026-06

## 1. Project Background: Why This Project Matters

As intelligent transportation applications continue to evolve, traffic data is no longer only input material for model training. It has become a foundational resource for traffic perception, event recognition, operation analysis, risk warning, and traffic large model training. Future transportation systems require high-quality data assets that are manageable, evaluable, reusable, and continuously maintainable, rather than scattered data files.

The core contradiction in current traffic data construction is that traffic scenario data is increasingly important, while the data itself remains scattered, heterogeneous, opaque in quality, and difficult to reuse.

Traffic data sources are complex. They include public datasets, highway scenarios, urban roads, roadside perception, vehicle-mounted views, UAV views, construction scenes, traffic events, and trajectory or flow data. At the same time, these datasets differ greatly in directory organization, annotation formats, field standards, and quality levels. Before they can be used for model training, algorithm evaluation, or business validation, they often require manual inspection, format conversion, quality judgment, and sample supplementation.

Traditional workflows mainly rely on manual experience and isolated scripts, leading to the following issues:

| Problem | Concrete Symptom | Impact |
| --- | --- | --- |
| Scattered data sources | Public, self-built, and partner datasets are stored separately | Data is hard to find, manage, and reuse |
| Heterogeneous formats | COCO, YOLO, VOC, CVAT, LabelMe, custom JSON/CSV, and other formats coexist | High adaptation cost before model training |
| Quality is hard to quantify | No unified entry point to judge completeness, standardization, accuracy, or trainability | Whether and how data can be used depends heavily on manual judgment |
| Conversion process is hard to control | Conversion scripts are written ad hoc and results lack verification | Samples, annotations, or class mappings may be lost or corrupted |
| Long-tail samples are insufficient | Scenarios such as highway pedestrians, emergency-lane personnel, and risk events are rare | Model recognition capability for low-frequency high-risk scenarios is limited |
| Assets are hard to accumulate | Ingestion, conversion, evaluation, and enhancement results lack unified records | Processing history is hard to trace, review, and optimize |

Therefore, the project is not simply about building a data platform interface. It focuses on building a high-quality traffic data asset construction and evaluation capability, transforming traffic data from scattered files and temporary scripts into assets that can be ingested, converted, evaluated, governed, enhanced, and traced.

## 2. Project Positioning: What TrafficDataForge Solves

TrafficDataForge is positioned as a high-quality data asset construction and quality evaluation workbench for the transportation industry.

It is not a single dataset upload tool or a single format conversion tool. Instead, it provides a continuous workflow around the full lifecycle of traffic data assets, from data resource research, ingestion, format conversion, quality evaluation, issue identification, and data enhancement to asset accumulation.

The core goal can be summarized as:

> From the moment each traffic dataset enters the platform, it can be identified, converted, evaluated, governed, enhanced, and traced, eventually becoming a high-quality traffic data asset for model training, algorithm evaluation, and business applications.

The platform focuses on the following questions:

| Question | Platform Approach |
| --- | --- |
| Where does the data come from? | Build a public traffic data asset repository that supports open-source data research, classification, filtering, and import |
| How is data ingested? | Support archive upload, local path registration, format recognition, directory-tree parsing, and sample preview |
| How does data become trainable? | Use standard and custom conversion paths to adapt mainstream and non-standard formats |
| How good is the data? | Use the DataEval quality evaluation system to output scores, risks, issues, and governance advice fields |
| How are data gaps filled? | Use pedestrian generation service adaptation and planned multi-view synthesis capabilities to supplement long-tail samples |
| How are processing results accumulated? | Register ingestion, conversion, evaluation, and enhancement results as traceable data assets |

The table above describes the target capability form. The current project has completed a demonstrable MVP and core foundation workflows, while some capabilities remain under construction or planning. DataEval currently supports score, risk level, sub-indicators, and quality report display. Issue sample localization and systematic governance recommendations still need to be improved. Pedestrian generation service adaptation and demo capability are available, while multi-view synthesis remains planned and pending real service integration. The complete writeback loop between the main platform asset repository and quality evaluation results also remains future work.

## 3. Overall Technical Route

The project follows this route for high-quality traffic data asset construction and evaluation:

> Open-source data research / -> Data ingestion and registration / -> Data structure parsing and sample preview / -> Standard conversion / Custom conversion / -> Data quality evaluation / -> Issue identification and governance advice / -> Data enhancement / -> Re-evaluation / -> High-quality traffic data asset accumulation

The key is not to simply connect features, but to build a quality-evaluation-centered feedback loop.

The main roles are:

- Data ingestion solves how data enters the platform.
- Standard conversion solves unification of mainstream formats.
- Custom conversion solves adaptation of non-standard formats.
- Quality evaluation solves quantification of data quality and identification of quality gaps.
- Data enhancement solves long-tail sample and view coverage gaps.
- Asset accumulation solves traceability and result reuse.

The intended final structure is:

> Data resource pool -> Data asset repository -> Quality evaluation system -> Data governance loop -> High-quality traffic data assets

The current platform has completed the core MVP workflow and basic capability integration, but has not yet formed a full end-to-end closed loop. Automatic quality result writeback, issue sample localization, governance advice, post-enhancement re-evaluation, and version lineage tracking are still key follow-up tasks.

## 4. Current Progress

TrafficDataForge has completed a platform prototype and a demonstrable traffic data governance MVP. It currently includes public data asset search, dataset ingestion, directory parsing, Datumaro-based standard format conversion, DeepSeek-assisted custom conversion, DataEval quality evaluation page integration, operator management display, and pedestrian generation service adaptation.

### 4.1 Public Traffic Data Asset Research and Management

The platform has organized a public traffic dataset resource pool covering traffic operation, maintenance, management, and construction scenarios. It supports dataset search, filtering, statistics, and detail viewing.

The current asset repository contains 225 datasets. They can be managed and analyzed by business category, traffic scenario, task type, and recommendation level.

| Capability | Current Status | Fulfillment |
| --- | --- | --- |
| Data asset search | Supports keyword, business category, data type, task type, and traffic scenario filtering | Fulfilled |
| Asset statistics | Supports statistics by business category, traffic scenario, task type, and recommendation level | Fulfilled |
| Dataset details | Displays source, scale, format, applicable tasks, and acquisition method | Fulfilled |
| Asset import | Supports public dataset list import and maintenance | Fulfilled |
| License and usage restriction maintenance | Some fields exist, but continuous maintenance is insufficient | Partially fulfilled |

This capability answers what data exists, where it is, and what tasks it fits. Follow-up work should improve license, download status, update status, and availability maintenance so that the public asset repository evolves from a static list into a sustainable data resource pool.

### 4.2 Dataset Ingestion and Structure Parsing

The platform supports archive upload, local path registration, and dataset ingestion task management. It can perform format recognition, directory-tree parsing, sample preview, and basic statistics on ingested data.

Current ingestion capabilities include archive upload, local path registration, automatic format recognition, directory-tree display, image/annotation/class statistics, sample file preview, and ingestion task record generation.

| Capability | Current Status | Fulfillment |
| --- | --- | --- |
| Archive upload | Supported | Fulfilled |
| Local path registration | Supported | Fulfilled |
| Format recognition | Basic format recognition supported | Fulfilled |
| Directory-tree parsing | Supported | Fulfilled |
| Sample preview | Supported | Fulfilled |
| Ingestion task records | Supported | Fulfilled |
| Post-ingestion quality profiling | No systematic mechanism yet | Not fulfilled |
| Automatic Manifest generation after ingestion | DataEval can read Manifest files, but the main platform has not completed a general automatic Manifest generation workflow | Not fully implemented |

The main platform already supports ingestion and format recognition, while DataEval supports Manifest-based evaluation. The next step is to connect automatic Manifest generation after ingestion, so CSV, JSON, YOLO, COCO, and custom directory datasets can enter the unified quality evaluation workflow more smoothly.

### 4.3 Standard Format Conversion

For common format inconsistency in traffic object detection and image annotation datasets, the platform has built standard conversion capability based on Datumaro. It supports recognition and conversion of formats such as COCO, YOLO, Pascal VOC, CVAT, LabelMe, and Datumaro.

The standard conversion process includes selecting an ingested dataset, recognizing the source format, selecting a target format, generating conversion configuration, reviewing risk prompts, executing conversion, and viewing output directories and results.

| Capability | Current Status | Fulfillment |
| --- | --- | --- |
| Datumaro integration | Integrated and usable for standard format conversion | Fulfilled |
| Standard format catalog | Contains capability descriptions for COCO, YOLO, VOC, CVAT, LabelMe, Datumaro, and other formats | Fulfilled |
| Runtime capability detection | Supported | Fulfilled |
| Conversion plan generation | Supported | Fulfilled |
| Conversion execution | Supported | Fulfilled |
| Output viewing | Supports output directory and file structure viewing | Fulfilled |
| Quality comparison before and after conversion | No systematic mechanism yet | Not fulfilled |
| Versioned conversion result registration | Basic output records exist, but unified version management is insufficient | Partially fulfilled |

Standard conversion is limited to Datumaro-based standard format conversion. DeepSeek, security checks, small-sample execution, and output validation belong to the custom conversion path.

### 4.4 Custom Conversion

In addition to standard formats, real projects often contain non-standard structures such as custom JSON, CSV, special directory organization, inconsistent field names, and irregular annotation structures. The platform therefore provides DeepSeek-assisted custom conversion capability.

The current workflow includes dataset selection, small-sample directory and field extraction, DeepSeek-generated conversion plan, DeepSeek-generated Python conversion script, AST static security check, small-sample conversion execution, output structure validation, template publishing, and template reuse.

| Capability | Current Status | Fulfillment |
| --- | --- | --- |
| DeepSeek configuration | Supported, but depends on credentials and external service configuration | Partially fulfilled |
| Sample parsing | Supports directory structure, candidate annotation files, and field structure parsing | Fulfilled |
| Conversion plan generation | DeepSeek-based plan generation supported | Fulfilled |
| Python script generation | DeepSeek-based script generation supported | Fulfilled |
| AST static security check | Supports checks for dangerous imports and system commands | Fulfilled |
| Small-sample execution | Supported | Fulfilled |
| Output validation | Basic output structure validation supported | Basically fulfilled |
| Template publishing | Supported | Fulfilled |
| Template listing, update, deletion, and running | Supported | Fulfilled |
| Template adaptability check | Adaptability judgment before reuse is still incomplete | Partially fulfilled |
| Production-grade strong sandbox | Current execution is local plus static checks, not a production-grade sandbox | Not fulfilled |

The key point is that the platform does not directly trust model-generated scripts. It adds security checks, small-sample execution, and output validation after generation, forming a controlled script generation and verification workflow. For production use, script isolation, resource limits, task queues, and rollback mechanisms still need to be strengthened.

### 4.5 Data Quality Evaluation

Data quality evaluation is the core capability that distinguishes the project from ordinary data management platforms.

The platform has built a DataEval-based quality evaluation service covering dataset management, automated evaluation, evaluation results, and operator management. It currently includes 3 evaluation dimensions, 17 indicators, and 30 connected detection operators.

| Evaluation System | Current Progress | Fulfillment |
| --- | --- | --- |
| Evaluation dimensions | 3 categories: documentation indicators, data quality indicators, and model application indicators | Fulfilled |
| Evaluation indicators | 17 indicators aligned with high-quality dataset evaluation specifications | Fulfilled |
| Detection operators | 30 operators registered and runnable in the codebase | Fulfilled |
| Evaluation results | Supports total score, risk level, sub-indicators, historical results, and high-quality candidate status | Fulfilled |
| Result management | Supports historical evaluation result query for multiple datasets | Fulfilled |
| Issue sample localization | Complete issue sample list not yet available | Not fulfilled |
| Governance recommendation generation | Systematic capability not yet formed | Not fulfilled |
| Writeback to main platform asset repository | Latest state can be displayed inside DataEval, but full writeback to the main asset repository is not complete | Partially implemented |

The platform has initially achieved quantifiable data quality, identifiable quality gaps, and traceable evaluation results. DataEval's current main path targets Manifest + CSV structured data. Automatic Manifest mapping for JSON, YOLO, COCO, and custom directories remains future work.

### 4.6 Operator Management

The platform supports operator registration, operator list display, indicator coverage display, and traffic extension indicator display. It can show coverage across 3 dimensions, 17 indicators, and 30 connected operators.

| Capability | Current Status | Fulfillment |
| --- | --- | --- |
| Operator registration | Supports 30 detection operators | Fulfilled |
| Operator list display | Supported | Fulfilled |
| Indicator coverage display | Supports 3 dimensions and 17 indicators | Fulfilled |
| Traffic extension indicator display | Planned and partially displayed | Partially fulfilled |
| Operator configuration entry | Basic display and entry exist | Partially fulfilled |
| Online operator development | Not fully supported | Not fulfilled |
| Operator version management | Complete mechanism not yet formed | Not fulfilled |
| Operator release, rollback, and canary management | Complete lifecycle management not yet formed | Not fulfilled |

Current operator management is closer to operator list, indicator coverage, and registration display. It should not be described as a complete operator lifecycle management platform yet.

### 4.7 Data Enhancement

To address long-tail traffic samples and insufficient view coverage, the platform has built a data enhancement entry point. It currently adapts a point-based pedestrian generation service and reserves capabilities for multi-view synthesis, batch enhancement tasks, and enhancement result management.

| Capability | Current Status | Fulfillment |
| --- | --- | --- |
| Image upload | Supported | Fulfilled |
| Point selection | Supports coordinate selection and point configuration | Fulfilled |
| Point-based pedestrian generation | Frontend interaction and generation API exist, but depend on external service environment variables | Partially fulfilled |
| Demo result fallback | Demo results are returned when no real service is configured | Fulfilled for demo |
| Enhancement result saving | Basic saving capability exists | Partially fulfilled |
| Multi-view synthesis | Mainly demo/placeholder, not a real model capability yet | Not fulfilled |
| Batch enhancement tasks | Batch directory input exists conceptually in the frontend, but a complete task system is not formed | Partially fulfilled |
| Enhancement result assetization | Not fully connected | Not fulfilled |
| Quality evaluation of enhancement results | Not yet formed | Not fulfilled |

Follow-up work should connect quality evaluation results with enhancement recommendations. For example, when evaluation identifies insufficient pedestrian samples, single-view coverage, or inadequate scenario coverage, the platform can recommend pedestrian generation or multi-view synthesis and form an "evaluation -> enhancement -> re-evaluation" loop.

## 5. Current Technical Architecture

The current project uses a frontend/backend separated architecture with multiple cooperating services and a local workspace for artifacts. It consists of a frontend workbench, main backend service, DataEval quality evaluation service, Datumaro standard conversion capability, DeepSeek custom conversion capability, and data enhancement service adapter layer.

### 5.1 Architecture Layers

| Layer | Current Components | Responsibility |
| --- | --- | --- |
| Presentation layer | React + Vite + TypeScript | Page navigation, data display, form interaction, result preview, and DataEval page integration |
| Main business service layer | FastAPI main backend | Handles ingestion, standard conversion, custom conversion, public assets, and data enhancement |
| Standard conversion layer | Datumaro + conversion plan wrapper | Provides format catalog, runtime capability checks, conversion plans, trial runs, formal conversion, and output viewing |
| Custom conversion layer | DeepSeek + sample parsing + security checks + local execution | Generates conversion plans and scripts for non-standard formats and validates templates with small samples |
| Quality evaluation layer | DataEval FastAPI + operator system + SQLite | Executes Manifest-based profiling, quality operators, score aggregation, and report persistence |
| Data enhancement layer | Enhancement API proxy + external generation service | Provides image upload, point configuration, pedestrian generation, result saving, and example management |
| Workspace and storage layer | `backend/workspace`, `dataEval/runtime`, SQLite | Stores ingested data, conversion artifacts, custom tasks, enhancement results, and evaluation reports |

### 5.2 Main API Structure

The main backend uses `/api` as the main entry point.

| Route Prefix | Module | Main Capabilities |
| --- | --- | --- |
| `/api/ingestion` | Dataset ingestion | Summary, dataset list, task list, upload, local registration, format detection, file access |
| `/api/conversion` | Standard conversion | Format catalog, format detection, conversion plan, preview execution, formal conversion, output file access |
| `/api/custom-convert` | Custom conversion | DeepSeek configuration, task creation, sample parsing, plan generation, script generation, security check, execution validation, template management |
| `/api/public-datasets` | Public data assets | Asset search, statistics, template download, spreadsheet import, asset details |
| `/api/enhancement` | Data enhancement | Demo assets, image upload, point-based pedestrian generation, view synthesis placeholder, example management, file access |

DataEval is an independent quality evaluation service.

| Route | Capability |
| --- | --- |
| `/api/platform` | Returns aggregated DataEval platform data, including datasets, reports, tasks, and operators |
| `/api/datasets` | Returns evaluation dataset list |
| `/api/datasets/{id}/manifest` | Returns the dataset Manifest |
| `/api/datasets/{id}/scan-profile` | Returns the data scan profile |
| `/api/evaluations` | Starts evaluation by Manifest path |
| `/api/reports`, `/api/reports/latest` | Returns historical reports and latest report |
| `/api/operators` | Returns currently registered quality evaluation operators |

### 5.3 Current Architecture Boundaries

- DataEval supports Manifest-based evaluation. The current profiler mainly targets CSV structured data. Automatic Manifest mapping for JSON, YOLO, COCO, and custom directories still needs enhancement.
- DataEval can save evaluation reports, tasks, and latest quality states internally, but the main platform asset repository and DataEval report state are not yet fully connected through writeback.
- Custom conversion has static security checks and local small-sample execution, but production environments require stricter isolation sandboxes and task queues.
- Multi-view synthesis is currently a reserved page and interface capability. Stable real generation service integration is future work.

## 6. Key Technical Route and Method Design

TrafficDataForge is not only a collection of upload, conversion, and evaluation pages. It designs an executable, extensible, and feedback-oriented data asset construction method for problems such as heterogeneous traffic data, invisible quality, uncontrolled conversion, weak traceability, and insufficient samples.

### 6.1 Unified Description Model for Traffic Data Assets

Traffic datasets include images, videos, annotation files, trajectory data, event data, traffic flow data, OD data, spatiotemporal tables, and enhanced samples. Different datasets vary in directory structures, annotation fields, class systems, temporal-spatial attributes, and task goals. Without a unified description model, ingestion, conversion, evaluation, and reuse are hard to automate.

The platform abstracts traffic datasets from file collections into data asset objects, describing source, structure, labels, quality requirements, application scenarios, and processing history.

| Description Category | Key Content | Purpose |
| --- | --- | --- |
| Basic metadata | Dataset name, source, version, business category, traffic scenario, task type | Identifies source and business ownership |
| File structure | Data paths, file list, directory structure, sample count, media type | Supports ingestion scanning and directory parsing |
| Schema information | Field name, type, required field, ID field, time field, spatial field | Supports structural validation and quality evaluation |
| Label system | Label field, class set, class mapping, class count, class distribution | Supports annotation checking and class analysis |
| Quality constraints | Minimum samples, class balance requirements, duplicate thresholds, field completeness requirements | Supports differentiated evaluation rules |
| Application description | Applicable task, usage restriction, license, target scenarios | Supports usability judgment |
| Processing information | Ingestion task, conversion task, enhancement task, evaluation report, output version | Supports traceability and reuse |

### 6.2 Manifest-Driven Data Ingestion and Evaluation

The platform uses Manifest as the core entry point for quality evaluation. A Manifest is a structured inventory after a dataset enters the platform. It describes files, fields, labels, documentation, quality expectations, and application constraints.

Compared with directly scanning raw directories, Manifest-driven evaluation has three advantages:

1. It unifies heterogeneous data entry. Datasets from CSV, JSON, YOLO, COCO, or custom directories can be mapped into a unified Manifest structure before evaluation.
2. It supports configurable quality rules. Fields such as `minimum_samples`, `label_keywords`, `risk_terms`, `near_duplicate_threshold`, and `minimum_class_balance_ratio` allow differentiated thresholds.
3. It supports re-evaluation and quality traceability. DataEval can already save multiple tasks and reports, while Manifest versions, dataset versions, operator versions, and re-evaluation comparison remain future enhancements.

The Manifest-driven route is:

> Raw dataset -> Ingestion parsing -> Manifest generation -> Data scan profile -> Quality operator execution -> Score and report generation -> Asset status writeback

In this route, Manifest evaluation, scan profiling, and score report generation already have MVP capability on the DataEval side. Automatic Manifest generation by the main platform and asset status writeback remain future work.

### 6.3 Dual-Path Standard and Custom Conversion

Traffic data format conversion cannot rely on a single method. The platform uses a dual path of standard conversion and custom conversion.

Standard conversion targets mainstream formats such as COCO, YOLO, Pascal VOC, CVAT, LabelMe, and Datumaro. It is based on Datumaro and wraps the low-level conversion tool into a configurable and verifiable workflow:

> Source format recognition -> Target format selection -> Conversion capability check -> Risk prompt -> Conversion execution -> Output structure check -> Conversion result registration

Key validation items include sample count consistency, annotation count consistency, class set consistency, class mapping correctness, output structure validity, and output readability.

Custom conversion handles non-standard directory structures, custom JSON/CSV files, inconsistent field names, and irregular annotations. Its core is a controlled "generate -> check -> small-sample execution -> output validation -> template accumulation" workflow:

> Sample extraction -> Field structure analysis -> DeepSeek plan generation -> DeepSeek Python script generation -> AST static security check -> Small-sample execution -> Output validation -> Template publishing -> Template reuse

The fixed script entry point is:

```python
convert(input_dir, output_dir, config)
```

This allows the backend to execute scripts consistently, measure time, record logs, collect output summaries, and reduce uncertainty.

### 6.4 Controlled Large-Model Script Generation

DeepSeek is positioned as an assistant for conversion plan and script generation, not a replacement for engineering judgment. The platform reduces risk through sample parsing, plan confirmation, fixed script entry, static security checks, small-sample execution, output validation, and template accumulation.

This changes model usage from direct code execution into controlled generation plus controlled verification.

### 6.5 DataEval Quality Evaluation Operator System

DataEval currently contains 3 evaluation dimensions, 17 indicators, and 30 detection operators. After reading a Manifest, the evaluation service generates a scan profile, feeds the Manifest and profile into operators, and outputs total score, risk level, sub-indicators, operator results, and reports.

| Dimension | Indicator Count | Operator Count | Description |
| --- | ---: | ---: | --- |
| Documentation indicators | 4 | 4 | Evaluates whether dataset documentation fully describes data, construction process, and usage |
| Data quality indicators | 8 | 16 | Evaluates format, security, structure, authenticity, consistency, and cleanliness |
| Model application indicators | 5 | 10 | Evaluates support for model training, evaluation, and application scenarios |

Implemented persistence capabilities include dataset registration, evaluation task records, historical report storage, latest report reading, operator registry list, total score, risk level, and high-quality candidate status display.

Capabilities still needed include issue sample lists, systematic governance recommendations, main platform asset status writeback, Manifest/dataset/operator version tracing, and re-evaluation comparison.

### 6.6 Data Enhancement Technical Route

Data enhancement targets long-tail traffic samples, insufficient view coverage, and rare risk scenarios. The current platform focuses on point-based pedestrian generation, supporting image upload, point selection, coordinate mode, batch directory entry, and result saving.

The follow-up enhancement route is:

> Quality evaluation identifies gaps -> Identify the sample shortage type -> Recommend enhancement method -> Pedestrian generation / planned multi-view synthesis -> Generate enhanced samples -> Flow back to data assets -> Re-evaluate quality

Multi-view synthesis is currently a planned and reserved capability. It should not be described as a fully productionized implementation.

## 7. Overall Capability Planning and Current Fulfillment

### 7.1 Current Fulfillment Overview

| Capability Area | Current Fulfillment | Note |
| --- | --- | --- |
| Public data asset management | Fulfilled | 225 public traffic data assets are available for search, filtering, statistics, and import |
| Dataset ingestion and parsing | Fulfilled | Archive upload, local path registration, format recognition, directory tree, and sample preview are supported |
| Standard format conversion | Fulfilled | Datumaro-based conversion plan, execution, and output viewing are available |
| Custom conversion | Basically fulfilled | DeepSeek-assisted plan/script generation, AST checks, small-sample execution, validation, and templates are available |
| DataEval quality evaluation | Fulfilled at MVP level | 3 dimensions, 17 indicators, and 30 operators are connected |
| Operator management | Partially fulfilled | Operator list and coverage display are available; full lifecycle management is not |
| Data enhancement | Partially fulfilled | Pedestrian generation service adaptation is available; multi-view synthesis and batch enhancement are planned |
| Asset writeback loop | Not fully fulfilled | Quality result writeback and version traceability remain future work |

### 7.2 Current Overall Judgment

The current project has reached a demonstrable MVP stage. It can show the core platform flow of traffic data discovery, ingestion, conversion, quality evaluation, and enhancement. However, it should still be described as a platform prototype and capability foundation rather than a fully production-ready traffic data governance platform.

## 8. Platform Value

TrafficDataForge provides value in five directions:

1. It upgrades traffic data from files into assets by adding metadata, tasks, reports, and processing records.
2. It moves quality judgment from manual assessment to automated scoring and operator-based evaluation.
3. It turns one-off conversion scripts into reusable conversion capabilities through standard conversion and custom template accumulation.
4. It connects sample shortage detection with enhancement planning, allowing data enhancement to be driven by evaluation results.
5. It lays the foundation for traceable quality loops across ingestion, conversion, evaluation, enhancement, and re-evaluation.

## 9. Current Gaps and Issues

Current gaps include:

- Data assets are still largely managed as a list. Quality status needs to be more strongly assetized.
- Quality evaluation is still closer to result display. Issue governance and remediation workflow are incomplete.
- Manifest-driven capability remains an evaluation-side MVP. Automatic generation by the main platform still needs to be completed.
- Ingestion, conversion, enhancement, and quality evaluation are not yet fully connected.
- Data enhancement is not yet fully driven by evaluation results.
- Data versioning and asset lineage tracking are still incomplete.
- Platform engineering capabilities such as task queues, stable long-running jobs, sandboxing, and deployment operations need improvement.

## 10. Future Construction Plan

### 10.1 From Data List to High-Quality Data Asset Repository

The next step is to enrich asset metadata, quality status, update status, license information, application scenarios, processing records, and evaluation reports so each dataset has a visible asset state.

### 10.2 From Format Conversion Tool to Trusted Data Processing Pipeline

Standard and custom conversion should be expanded into a trusted pipeline with task queues, progress tracking, log management, pre/post quality comparison, output versioning, and rollback.

### 10.3 From Quality Score Display to Quality Evaluation Feedback Loop

The platform should connect evaluation findings with issue lists, governance recommendations, remediation actions, re-evaluation, and asset status update.

### 10.4 From General Data Inspection to Traffic-Specific Evaluation

Traffic-specific indicators should be added on top of the current 3 categories and 17 indicators, such as road coverage, trajectory temporal order, speed/flow reasonableness, event semantic consistency, and model task suitability.

### 10.5 From Single-Point Enhancement to Evaluation-Driven Data Supplementation

Pedestrian generation, multi-view synthesis, and batch enhancement should be triggered by evaluation-identified quality gaps, especially for low-frequency high-risk traffic scenarios.

### 10.6 From Research Prototype to Stable Platform Capability

The platform should improve task management, multi-service status coordination, long-running task stability, custom script isolation, workspace/result archiving, and deployment stability.

## 11. Expected Outcomes

| Outcome Type | Expected Content |
| --- | --- |
| Data quality evaluation indicator system | A system covering completeness, standardization, accuracy, consistency, and extendable traffic-specific indicators |
| Data quality evaluation toolchain | Data scanning, quality scoring, issue fields, governance advice fields, and report generation; systematic issue lists and governance loops still need improvement |
| Standardized conversion tools | Recognition, validation, and conversion for COCO, YOLO, VOC, LabelMe, CVAT, and other mainstream formats |
| Data enhancement methods | Point-based pedestrian generation service adaptation and demo capability are available; multi-view synthesis remains a planned/demo placeholder |
| Data asset construction and evaluation platform | A platform prototype integrating ingestion, conversion, evaluation, enhancement, and asset accumulation |
| Typical business scenario validation | Data processing and evaluation validation around highway risk events, traffic object detection, and similar scenarios |

## 12. Summary

TrafficDataForge addresses key data asset construction needs for future intelligent transportation applications. It focuses on heterogeneous data formats, difficult quality evaluation, insufficient view coverage, weak asset accumulation, and limited reuse capability.

At the current stage, the platform has formed a demonstrable traffic data governance MVP with public data asset search, dataset ingestion, directory parsing, Datumaro-based standard conversion, DeepSeek-assisted custom conversion, DataEval quality evaluation page integration, operator management display, and pedestrian generation service adaptation.

Technically, the platform is not a simple feature assembly. It forms key routes around unified data asset description, Manifest-driven evaluation access, dual standard/custom conversion, controlled large-model script generation, quality evaluation operators, traffic-specific evaluation, quality feedback loops, and lightweight asset lineage.

To become truly production-ready, the platform still needs automatic Manifest generation in the main platform, non-CSV data profiling, quality result writeback, issue governance, conversion quality comparison, evaluation-driven enhancement, version lineage, and stable task execution.

The next stage should move from feature integration to closed-loop integration, making data quality visible, issues locatable, governance verifiable, enhancement feedback-driven, and assets traceable.

## Appendix A. Local Installation, Startup, and Demo Guide

### A.1 Environment Preparation

The project contains three main components:

| Component | Description |
| --- | --- |
| Main backend | FastAPI service for ingestion, public assets, standard conversion, custom conversion, and enhancement APIs |
| DataEval | Independent quality evaluation service for dataset management, automated evaluation, results, and operator management |
| Frontend workbench | React + Vite frontend integrating all platform functions |

Recommended local environment:

| Environment | Recommendation |
| --- | --- |
| Python | Python 3.10 or above |
| Node.js / npm | Required for frontend dependency installation and startup |
| Datumaro | Installed through backend dependencies or provided by the runtime environment |
| DeepSeek configuration | Optional; required for custom conversion generation |
| Pedestrian generation service | Optional; real enhancement results depend on external service configuration |

### A.2 Install Dependencies

Install main backend dependencies from the project root:

```powershell
cd <project-root>
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
```

Install DataEval:

```powershell
cd <project-root>\dataEval
python -m pip install -e .
cd ..
```

Install frontend dependencies:

```powershell
cd <project-root>\frontend
npm install
cd ..
```

### A.3 Start Services

Start the main backend:

```powershell
cd <project-root>
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Start DataEval:

```powershell
cd <project-root>\dataEval
python -m uvicorn dataeval.api.app:app --host 127.0.0.1 --port 8010
```

Start the frontend:

```powershell
cd <project-root>\frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open:

```text
http://127.0.0.1:5173/
```

### A.4 Optional Service Configuration

DeepSeek configuration:

```powershell
$env:DEEPSEEK_API_KEY="<your-api-key>"
$env:DEEPSEEK_BASE_URL="<your-service-url>"
```

Pedestrian generation service configuration:

```powershell
$env:PEDESTRIAN_SERVICE_BASE_URL="http://your-service-host:port"
$env:PEDESTRIAN_SERVICE_TIMEOUT_SECONDS="300"
```

Set these environment variables before starting the main backend. If you change the pedestrian generation service configuration, restart the main backend for the changes to take effect.

The external pedestrian generation service contract is `POST /predict`.

Request body:

```json
{
  "image_base64": "base64-encoded image",
  "pos": [500, 600]
}
```

Response body:

```json
{
  "result": "base64-encoded result image"
}
```

### A.5 LAN Access

For LAN access, change the host of the three services from `127.0.0.1` to `0.0.0.0`, then access:

```text
http://<server-ip>:5173/
```

If the frontend proxy still points to `127.0.0.1`, other machines may not be able to reach the backend through the frontend. For LAN demos, check the `/api` and `/dataeval-api` proxy targets in `frontend/vite.config.ts`.

### A.6 Notes

1. Do not expose real credentials in reports or screenshots.
2. Standard conversion capability should be described with clear scenario boundaries.
3. DataEval's current main path is Manifest + CSV.
4. Custom conversion is still a controlled verification-stage capability.
5. Multi-view synthesis is a reserved future capability.
6. DeepSeek and pedestrian generation service environment variables must be set before starting the main backend. If you change the pedestrian generation service configuration, restart the main backend for the changes to take effect.
7. Confirm that the main backend, DataEval, and frontend are all running before a demo.

## Appendix B. Connected Quality Evaluation Operators

The DataEval quality evaluation system is based on 3 evaluation dimensions, 17 indicators, and 30 connected operators. The automated evaluation main path is Manifest + CSV.

| Evaluation Dimension | Indicator Count | Connected Operator Count | Description |
| --- | --- | --- | --- |
| Documentation indicators | 4 | 4 | Evaluates whether dataset documentation fully describes data, construction process, and usage |
| Data quality indicators | 8 | 16 | Evaluates data quality in format, security, structure, authenticity, consistency, and cleanliness |
| Model application indicators | 5 | 10 | Evaluates support for model training, evaluation, and application scenarios |

## Appendix C. Traffic Extension Indicator Planning

Traffic extension indicators are used to enhance scenario interpretability and future operator development on top of the 3-category, 17-indicator foundation. They are currently in planning or partial rule design.

| Dimension | Indicator | Example Operator | Current Status |
| --- | --- | --- | --- |
| Traffic operation credibility | Road segment and area coverage completeness | Target road coverage operator, area balance operator | Planned |
| Traffic operation credibility | Physical reasonableness of speed and flow | Speed range rule operator, non-negative flow and capacity constraint operator | Rule design |
| Traffic operation credibility | Time continuity and peak/off-peak coverage | Sampling interval continuity operator, peak/off-peak coverage operator | Planned |
| Traffic spatiotemporal consistency | Trajectory temporal order consistency | Trajectory time reversal check operator | Rule design |
| Traffic spatiotemporal consistency | Spatial coordinate and road network matching reasonableness | Coordinate validity operator, road network matching distance proxy operator | Partial rule design / planned |
| Traffic spatiotemporal consistency | OD and trip logic consistency | Trip speed back-calculation consistency operator | Planned |
| Event safety semantic quality | Event type and severity standardization | Event type dictionary matching operator, severity consistency operator | Partial rule design / planned |
| Event safety semantic quality | Event spatiotemporal traceability | Event key field completeness operator | Rule design |
| Traffic model application suitability | Prediction label availability | Prediction label window completeness operator | Planned |
| Traffic model application suitability | Train/evaluation split risk | Temporal split leakage risk operator | Planned |

## Appendix D. Multi-View Parameter Configuration

Multi-view parameters describe future view synthesis and multi-view enhancement parameter systems. The current platform already has page and parameter designs, but real multi-view synthesis model capability is still planned.

### D.1 Azimuths

| Angle | View | Description |
| --- | --- | --- |
| 0 deg | front view | Observes the target from the front |
| 45 deg | front-right quarter view | Observes from the front-right side |
| 90 deg | right side view | Observes the target from the right side |
| 135 deg | back-right quarter view | Observes from the back-right side |
| 180 deg | back view | Observes from the rear |
| 225 deg | back-left quarter view | Observes from the back-left side |
| 270 deg | left side view | Observes from the left side |
| 315 deg | front-left quarter view | Observes from the front-left side |

### D.2 Elevations

| Angle | View | Description |
| --- | --- | --- |
| -30 deg | low-angle shot | Camera is lower than the target and looks upward |
| 0 deg | eye-level shot | Camera is roughly level with the target |
| 30 deg | elevated shot | Camera is slightly above the target and looks downward |
| 60 deg | high-angle shot | Camera is high and provides a stronger global scene view |

### D.3 Distances

| Factor | Distance | Description |
| --- | --- | --- |
| x0.6 | close-up | Highlights target details and texture |
| x1.0 | medium shot | Balances the target and surrounding environment |
| x1.8 | wide shot | Preserves more road, background, and context |

## Appendix E. Standard Conversion Target Format Catalog

The project has built Datumaro-based standard conversion capability. Actual conversion quality still depends on input data type, annotation type, and runtime capability.

| Initial | Target Format | Type / Domain |
| --- | --- | --- |
| A | Arrow | Tabular & Columnar |
| C | CIFAR | Classification |
| C | Cityscapes | Autonomous Driving |
| C | COCO | Common |
| C | CVAT | Annotation Tools |
| D | Datumaro | Datumaro Native |
| D | Datumaro Binary | Datumaro Native |
| D | DOTA | Remote Sensing |
| I | Image zip | Raw Media |
| I | ImageNet | Classification |
| K | KITTI | Autonomous Driving |
| K | KITTI Raw 3D | Autonomous Driving |
| L | LabelMe | Annotation Tools |
| L | LFW | Faces & People |
| M | Market-1501 | Re-Identification |
| M | MNIST | Classification |
| M | MOT | Video & Tracking |
| M | MOTS | Video & Tracking |
| M | MVTec AD | Industrial |
| O | Open Images | Common |
| P | Pascal VOC | Common |
| S | Segment Anything | Segmentation |
| T | Tabular | Tabular & Columnar |
| V | Vgg Face2 CSV | Faces & People |
| W | WIDER Face | Faces & People |
| Y | YOLO | Common |
| Y | YOLO-Ultralytics | Common |

## Appendix F. References

- Datumaro GitHub repository: https://github.com/open-edge-platform/datumaro
- Datumaro documentation: https://open-edge-platform.github.io/datumaro/
- FastAPI documentation: https://fastapi.tiangolo.com/
- Vite documentation: https://vite.dev/
- Data enhancement: https://github.com/QwenLM/Qwen-Image
- Multi-view synthesis: https://huggingface.co/Fonedo/Qwen-Image-Edit-2511-Multiple-Angles-LoRA
- Standard: YD/T 6486-2025, General Requirements for Dataset Quality Evaluation Methods for Artificial Intelligence
- Standard: Quality Evaluation Specification for High-Quality Datasets
