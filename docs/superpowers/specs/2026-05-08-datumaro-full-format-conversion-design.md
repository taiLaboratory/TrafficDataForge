# Datumaro Full-Format Conversion Workbench Design

## Background

This repository currently contains design artifacts only. There is no usable frontend or backend implementation yet. The requested product direction is a conversion workbench for dataset and annotation conversion that covers the full Datumaro format catalog, including image, video, point cloud, medical volume, and other supported media families.

The first delivery scope is limited to the end-to-end conversion chain:

1. `detect`
2. `plan`
3. `preview`
4. `convert`

Other Datumaro capabilities such as `stats`, `validate`, `filter`, `merge`, and `transform` are intentionally excluded from the first implementation phase.

## Product Goal

Build a user-facing dataset conversion workbench for other users, with these core properties:

1. All Datumaro formats from the official format catalog are represented in the product.
2. The frontend always shows the full format list.
3. Source-target compatibility is controlled by a backend capability matrix, which dynamically disables incompatible targets.
4. The system uses a static format catalog as the product truth source, with runtime checks used only for execution validation and graceful degradation.
5. Preview is a real sampled conversion, not a dry-run command simulation.

## Scope

### In Scope

1. Backend support for `detect`, `plan`, `preview`, and `convert`
2. Static full-format catalog based on Datumaro documentation
3. Capability engine for compatibility, risk, and parameter generation
4. Real sampled preview conversion
5. Frontend workbench for full conversion flow
6. Support for all supported media families represented by Datumaro, including 2D, video, 3D, point cloud, medical volume, re-identification, and other dataset types documented in the official catalog

### Out of Scope

1. Dataset validation workflows
2. Dataset merge/filter/transform workflows
3. Multi-user job queueing and distributed execution
4. Authentication, billing, or tenant isolation
5. Custom non-Datumaro conversion plugins in the first phase

## Recommended Implementation Strategy

Use a hybrid layered model:

1. Static format catalog as the product truth source
2. Capability engine for semantic compatibility and risk evaluation
3. Runtime execution checks for environment-specific availability
4. Conversion orchestrator for actual Datumaro execution

This avoids product behavior drifting with environment state while still surfacing real execution failures or missing dependencies.

## Architecture

The system should be split into four main layers.

### 1. Format Catalog

A maintained registry of all Datumaro formats. This layer is authoritative for product behavior and powers both frontend display and backend planning.

Each entry should include:

- `id`
- `label`
- `group`
- `datumaro_import_name`
- `datumaro_export_name`
- `supports_import`
- `supports_export`
- `media_types`
- `annotation_types`
- `task_families`
- `required_structure`
- `preview_strategy`
- `parameter_schema`
- `risk_profiles`
- `runtime_requirements`
- `notes`

Example format groups:

- general annotation
- object detection
- segmentation
- tracking
- classification
- pose
- re-identification
- 3d / point cloud
- medical / volume
- dataset utility / archive style

### 2. Capability Engine

This layer evaluates whether a detected source dataset can be converted into a requested target format and what the user needs to know before execution.

It should compute:

- compatibility
- support level
- loss risks
- required confirmations
- recommended parameters
- best practices
- command preview inputs

The capability engine should use the static format catalog plus detected dataset facts. It should not depend on runtime shell output for product semantics.

### 3. Runtime Validation Layer

This layer checks whether the current server environment can actually execute the planned conversion.

It should validate:

- Datumaro installation status
- Datumaro version
- Python environment availability
- missing optional dependencies
- format-specific runtime blockers

Its output should degrade execution status, not redefine the catalog.

### 4. Conversion Orchestrator

This layer owns the actual conversion pipeline:

1. inspect dataset
2. build conversion plan
3. run sampled preview conversion
4. run full conversion
5. collect output metadata and logs

It should be the only layer allowed to build and execute Datumaro commands.

## Backend Domain Model

The backend contract should revolve around these stable objects.

### `FormatCatalogEntry`

Represents one Datumaro format in the product catalog.

Fields:

- `id`
- `name`
- `group`
- `datumaro_import_name`
- `datumaro_export_name`
- `supports_import`
- `supports_export`
- `media_types`
- `annotation_types`
- `task_families`
- `preview_strategy`
- `parameter_schema`
- `risk_profiles`
- `runtime_requirements`

### `DatasetInspection`

Represents source dataset detection and structure inspection.

Fields:

- `dataset_id`
- `root_path`
- `detected_format_candidates`
- `primary_format`
- `media_summary`
- `annotation_summary`
- `structure_summary`
- `sample_files`
- `inspection_warnings`

### `ConversionCapability`

Represents a specific source-target compatibility result.

Fields:

- `source_format`
- `target_format`
- `is_supported`
- `support_level`
- `disabled_reason`
- `loss_risks`
- `required_confirmations`
- `recommended_parameters`

### `ConversionPlan`

Represents the full user-visible plan for one selected conversion.

Fields:

- `source_format`
- `target_format`
- `task_family`
- `support_level`
- `feasibility_label`
- `feasibility_reason`
- `status_badges`
- `risk_items`
- `confirmations`
- `recommended_options`
- `parameter_schema`
- `command_preview`
- `best_practices`
- `preview_strategy`

### `PreviewJob`

Represents a real sampled conversion.

Fields:

- `job_id`
- `mode`
- `sample_selection`
- `command_preview`
- `output_path`
- `output_structure`
- `output_preview`
- `quality_report`
- `status_summary`
- `logs`

### `ConvertJob`

Represents a full conversion job.

Fields:

- `job_id`
- `mode`
- `command_preview`
- `output_path`
- `output_structure`
- `quality_report`
- `status_summary`
- `logs`

### `RuntimeCheck`

Represents environment validation state.

Fields:

- `datumaro_installed`
- `datumaro_version`
- `python_env`
- `missing_dependencies`
- `degraded_formats`

## Backend API Contract

The first implementation should provide five endpoints.

### `GET /api/conversion/formats`

Purpose:
Return the full format catalog and frontend-facing metadata needed to render all formats and their static characteristics.

Response includes:

- full format list
- grouping metadata
- labels
- media and annotation capabilities
- parameter schema metadata
- optional runtime degradation notes

### `POST /api/conversion/detect`

Purpose:
Inspect a dataset and detect the most likely source format and structural facts.

Input:

- dataset path or uploaded dataset id

Response:

- `DatasetInspection`

### `POST /api/conversion/plan`

Purpose:
Build a conversion plan for one source-target pair.

Input:

- `dataset_id`
- `source_format` as optional manual override
- `target_format`
- optional user parameters

Response:

- `ConversionPlan`

### `POST /api/conversion/preview`

Purpose:
Run a real sampled conversion and return previewable outputs.

Input:

- `dataset_id`
- `source_format`
- `target_format`
- `confirmed_risks`
- preview parameters

Response:

- `PreviewJob`

### `POST /api/conversion/convert`

Purpose:
Run the full conversion.

Input:

- `dataset_id`
- `source_format`
- `target_format`
- `confirmed_risks`
- convert parameters

Response:

- `ConvertJob`

## Capability Matrix Rules

The capability matrix should not be encoded as a giant format-pair table. It should be derived from layered rules.

### Layer 1. Base Format Eligibility

Check:

- whether the source format supports import
- whether the target format supports export
- whether the format is represented in the product catalog

### Layer 2. Semantic Compatibility

Check overlap between the inspected dataset and the target format across:

- media type
- annotation type
- task family
- structural requirements

Examples:

- image detection to image segmentation-only target is incompatible
- tracking dataset to pure image classification target is incompatible
- volumetric medical dataset to 2D-only target is incompatible

### Layer 3. Information Loss Risk

Assess whether conversion is possible but lossy.

Examples:

- polygons or masks converted to bbox-only formats
- video sequence tracking converted to frame-only detection
- multi-attribute labels converted to simpler label-only formats
- 3D attributes or structured metadata dropped during 2D export

### Layer 4. Runtime Executability

Check execution blockers:

- Datumaro missing
- version mismatch
- missing plugin or dependency
- required path or auxiliary files absent

## Support Level Model

The support level should be one of exactly four values:

### `supported`

Conversion is semantically compatible and expected to preserve the important dataset meaning.

### `warning`

Conversion is allowed but includes explainable loss, approximation, or a structural caveat.

### `not_recommended`

Conversion can technically run but has severe loss or a high probability of producing misleading results. Explicit confirmation is required.

### `unsupported`

Conversion is blocked by semantic incompatibility, missing format capability, or current runtime unavailability.

## Preview Strategy

Preview must perform a real sampled conversion, not only a command simulation.

Preview sampling must preserve the structure needed to make the result meaningful for the dataset family.

### Sampling rules by family

- image datasets: stratified sample across labels and subsets when possible
- video datasets: sample by clip and preserve sequence context
- tracking datasets: sample continuous frame windows, not isolated frames
- point cloud or 3D datasets: sample a small number of representative assets and linked labels
- medical volume datasets: sample a small number of valid paired instances
- re-identification or identity-based datasets: preserve identity grouping and split semantics

Preview output should be written to a real preview directory and then re-inspected to build:

- output structure
- sample outputs
- basic counts
- warning notes

## Frontend Workbench Design

The frontend should be one generic workbench, not one page per format.

### Main layout

1. Left column: dataset context
2. Center column: source-target selection
3. Right column: plan, parameters, risks, command preview
4. Bottom area: preview or conversion results

### Left column content

- dataset path or dataset id
- detected primary format
- alternative format candidates
- media summary
- annotation summary
- structure summary
- sample file preview

### Center column content

- source format selector with detected default
- target format selector with the full catalog visible
- group filters or search
- dynamic disabled states based on capability matrix
- visible support-level badges

### Right column content

Driven entirely by `ConversionPlan`:

- feasibility label
- feasibility reason
- risk items
- confirmations
- recommended options
- parameter fields
- command preview
- best practices

### Result area

For preview:

- preview output path
- preview output structure
- sample converted files
- quality report
- execution log summary

For convert:

- output path
- output structure
- quality report
- status summary
- execution log summary

## Frontend Interaction Rules

1. All formats remain visible in the selector.
2. `unsupported` formats are disabled.
3. `warning` formats remain selectable and show explicit warnings.
4. `not_recommended` formats require strong confirmation before preview or convert.
5. The frontend must not invent command text, risk logic, or format semantics on its own.
6. The backend is the only source of truth for compatibility, risk, parameter schema, and command preview.

## Error Handling

### Detect errors

- invalid path
- unreadable dataset
- ambiguous structure
- unsupported source structure

### Plan errors

- source-target incompatibility
- missing required auxiliary files
- runtime degradation or missing dependencies

### Preview errors

- sampling failure
- Datumaro execution failure
- invalid output structure
- preview artifacts not readable

### Convert errors

- command execution failure
- partial output generation
- insufficient disk space
- path permission failure

Errors should always return both:

1. user-facing summary text
2. structured machine-readable error codes and details

## Testing Strategy

### Backend

Test these areas:

1. full format catalog loading
2. capability evaluation per media family
3. support level decisions
4. runtime degradation handling
5. plan generation with parameter schemas and command preview
6. real preview sampling behavior
7. convert result summarization

### Frontend

Test these areas:

1. full format list rendering
2. dynamic disabled states from capability matrix
3. plan-driven parameter rendering
4. warning and not-recommended confirmation flows
5. preview result presentation
6. convert result presentation

### Integration

Test representative families, not only common 2D cases:

1. image detection
2. instance or semantic segmentation
3. keypoints or pose
4. video tracking
5. re-identification
6. point cloud or 3D
7. medical volume

## Delivery Sequence

Recommended build order:

1. create the static format catalog and schema
2. implement capability engine and support-level logic
3. implement `detect`
4. implement `plan`
5. implement real sampled `preview`
6. implement full `convert`
7. build frontend workbench on top of the stable backend contracts
8. add representative integration tests across media families

## Acceptance Criteria

The first release is acceptable when:

1. the system exposes the full Datumaro format catalog in the UI
2. incompatible target formats are dynamically disabled by backend-driven capability logic
3. `plan` returns stable conversion guidance, not frontend-inferred behavior
4. `preview` performs a real sampled conversion and returns usable output evidence
5. `convert` performs a full conversion and reports real output structure and status
6. the implementation can support future public users without format-specific UI branching
