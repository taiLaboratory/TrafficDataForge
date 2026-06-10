# Standard Conversion Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rework the standard conversion page to match the approved dashboard-style layout while making backend plan/task responses directly power the new UI summary panels.

**Architecture:** Extend the existing FastAPI Datumaro plan and task responses with display-oriented summary fields, then adapt the current `StandardConversionPageV2` workbench to consume those fields instead of hardcoded or inferred UI text. Keep the work scoped to the standard conversion flow and its tests.

**Tech Stack:** React 19, Vite, TypeScript, Vitest, FastAPI, Python unittest

---

## File Map

- Modify: `backend/main.py`
- Modify: `backend/test_backend.py`
- Modify: `src/services/platformService.ts`
- Modify: `src/App.tsx`
- Modify: `src/App.test.tsx`
- Modify: `src/styles.css`

### Task 1: Add failing backend tests for plan and task summary fields

**Files:**
- Modify: `backend/test_backend.py`
- Test: `backend/test_backend.py`

- [ ] **Step 1: Write the failing tests**

Add assertions that `/api/datumaro/conversion-plan` returns `feasibilityLabel`, `feasibilityReason`, `statusBadges`, and `bestPractices`, and that preview tasks include `taskType` and `statusSummary`.

- [ ] **Step 2: Run backend tests to verify they fail**

Run: `python -m unittest backend.test_backend.BackendApiTest.test_conversion_plan_marks_yolo_to_coco_supported backend.test_backend.BackendApiTest.test_upload_detect_writes_dataset_format_and_preview_returns_task`

Expected: FAIL on missing keys such as `feasibilityLabel`, `statusBadges`, or `statusSummary`.

- [ ] **Step 3: Implement minimal backend response fields**

Update `backend/main.py` so `build_conversion_plan(...)` returns the new display fields and preview/convert tasks include `taskType` and `statusSummary`.

- [ ] **Step 4: Run backend tests to verify they pass**

Run: `python -m unittest backend.test_backend.BackendApiTest.test_conversion_plan_marks_yolo_to_coco_supported backend.test_backend.BackendApiTest.test_upload_detect_writes_dataset_format_and_preview_returns_task`

Expected: PASS

### Task 2: Add richer backend plan/task summarization rules

**Files:**
- Modify: `backend/main.py`
- Modify: `backend/test_backend.py`
- Test: `backend/test_backend.py`

- [ ] **Step 1: Write the failing backend test for best practices and task summary semantics**

Add tests that high-risk conversions expose meaningful best-practice items and that task summaries contain status, output path, and image/annotation counts.

- [ ] **Step 2: Run the focused backend tests to verify they fail**

Run: `python -m unittest backend.test_backend.BackendApiTest.test_conversion_plan_marks_yolo_to_mot_not_recommended_and_requires_confirmation backend.test_backend.BackendApiTest.test_preview_allows_confirmed_high_risk_conversion`

Expected: FAIL because best-practice/task summary fields are missing or incomplete.

- [ ] **Step 3: Implement the minimal summarization helpers**

In `backend/main.py`, add small helper functions to:
- derive a human-readable feasibility label and reason
- build status badges from dataset/plan context
- build best-practice items from source/target/task type/risk combinations
- build task status summaries from task/output/quality data

- [ ] **Step 4: Run the focused backend tests to verify they pass**

Run: `python -m unittest backend.test_backend.BackendApiTest.test_conversion_plan_marks_yolo_to_mot_not_recommended_and_requires_confirmation backend.test_backend.BackendApiTest.test_preview_allows_confirmed_high_risk_conversion`

Expected: PASS

### Task 3: Add failing frontend tests for the redesigned standard conversion layout

**Files:**
- Modify: `src/App.test.tsx`
- Test: `src/App.test.tsx`

- [ ] **Step 1: Write the failing frontend tests**

Add assertions that the standard conversion page shows:
- five visual step cards
- a status summary strip sourced from plan data
- a right-column best-practice panel sourced from API data
- command preview and recommended params populated from backend strings/data

- [ ] **Step 2: Run the focused frontend test to verify it fails**

Run: `npm test -- --runInBand src/App.test.tsx`

Expected: FAIL on missing rendered text or missing data-driven panels.

- [ ] **Step 3: Extend frontend API types with new response fields**

Update `src/services/platformService.ts` to model:
- `ConversionPlan.feasibilityLabel`
- `ConversionPlan.feasibilityReason`
- `ConversionPlan.statusBadges`
- `ConversionPlan.bestPractices`
- `DatumaroTask.taskType`
- `DatumaroTask.statusSummary`

- [ ] **Step 4: Re-run the focused frontend test**

Run: `npm test -- --runInBand src/App.test.tsx`

Expected: still FAIL, but now on rendering rather than type/model gaps.

### Task 4: Rework the standard conversion page to consume backend-driven summary fields

**Files:**
- Modify: `src/App.tsx`
- Modify: `src/styles.css`
- Test: `src/App.test.tsx`

- [ ] **Step 1: Implement the minimal rendering changes in `src/App.tsx`**

Adjust `StandardConversionPageV2` and related helper components to:
- render the step row as card-style workflow items
- render status badges from `conversionPlan.statusBadges` when available
- render feasibility text from `conversionPlan.feasibilityLabel`
- render best-practice items from `conversionPlan.bestPractices`
- render command preview from backend command text consistently

- [ ] **Step 2: Update styles in `src/styles.css`**

Refine the existing workbench styles so the page reads closer to the approved screenshot:
- stronger card rhythm
- step-card layout
- tighter summary strip
- cleaner right-column code panels
- stable two-column layout with responsive fallback

- [ ] **Step 3: Run the focused frontend test to verify it passes**

Run: `npm test -- --runInBand src/App.test.tsx`

Expected: PASS

### Task 5: Verify integrated backend and frontend behavior

**Files:**
- Modify: `backend/main.py` if required
- Modify: `src/App.tsx` if required
- Test: `backend/test_backend.py`
- Test: `src/App.test.tsx`

- [ ] **Step 1: Run the full backend test suite**

Run: `python -m unittest backend.test_backend`

Expected: PASS

- [ ] **Step 2: Run the full frontend test suite**

Run: `npm test`

Expected: PASS

- [ ] **Step 3: Run the production build**

Run: `npm run build`

Expected: PASS

- [ ] **Step 4: Make only the smallest follow-up fixes required by verification**

If any of the three commands fail, patch only the failing contract/layout issues, then rerun the exact failing command before proceeding.
