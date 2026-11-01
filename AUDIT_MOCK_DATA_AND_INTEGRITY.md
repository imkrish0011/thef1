# PITSTRAT.AI — SYSTEM AUDIT REPORT: MOCK DATA, FABRICATED METRICS, AND DATA INTEGRITY

**Document Version:** 1.0.0  
**Audit Date:** 2026-11-01  
**Auditor:** Principal Motorsport ML Engineer & Staff Systems Architect  
**Status:** COMPLETE — PENDING USER APPROVAL FOR CLEANUP EXECUTION  
**Mandate:** Phase Zero Mandatory Verification Gate  

---

## 1. Executive Summary

A comprehensive, repository-wide investigation of the `thef1` codebase was conducted to uncover all instances of fabricated data, hardcoded telemetry, placeholder metrics, synthetic datasets, stale model evaluation summaries, and silent fallback logic.

The PITSTRAT.AI system possesses a highly authentic core:
- **53,087 authentic clean green laps** across 2021–2025 (`data/processed/all_authentic_races_cleaned.parquet`).
- **1,723 authentic tyre stints** and **1,858 authentic pit stops**.
- Real, trained Scikit-Learn / Bayesian model artifacts (`lap_time_model.joblib`, `degradation_model.joblib`, `pit_loss_model_meta.json`).
- Rigorously segregated legacy synthetic data (111,346 synthetic laps safely quarantined in `data/raw/legacy_synthetic/`).

However, the audit identified **several high-severity presentation and runtime compromises**:
1. **Fabricated Win Probabilities:** Frontend (`StrategyLab.tsx`) injects an arbitrary `84.8%` or `76.4%` win probability directly into real backend strategy responses.
2. **Fabricated Telemetry HUD Overlays:** Hero components (`RedCarHeroDisplay.tsx`, `F1CarGraphic.tsx`, `TelemetryTerminal.tsx`) display static speed traps (344.8 km/h), tyre temperatures (102°C–107°C), aero balance (38.4% FL), and preset terminal command outputs.
3. **Deceptive Health Status Badges:** `DataCentre.tsx` displays hardcoded `HTTP 200 OK` badges for external data adapters without pinging their health endpoints, and catches sync failures with a false "Sync request dispatched to background queue" message.
4. **False Provenance in Native Fallback:** `services/model-api/main.py` contains a native fallback handler that synthesizes a 57-lap race sequence and fraudulently tags it as `"provenance": "LIVE_APPSAIL_HISTORICAL_RECORD"`.
5. **Silent Circuit Substitution:** `CircuitMapGraphic.tsx` silently renders Bahrain's SVG path and turn geometry whenever any unsupported circuit is requested.
6. **Stale Evaluation Manifests:** `data/models/training_summary.json` and `catalyst_quickml_config.json` report legacy synthetic metrics (115,372 laps, 0.0025s MAE) instead of the authentic dataset metrics (53,087 laps, 1.082s Train MAE, 4.484s Val MAE).

---

## 2. Numeric Audit Summary

| Category | Description | Count |
|---|---|---|
| **Mock / Demo Data** | Hardcoded demo sequences, fake terminal outputs, synthetic UI responses | 6 |
| **Hardcoded Telemetry** | Fixed speed traps, fake tyre temperatures, static aero tags, fake win probabilities | 4 |
| **Stale Metrics** | Obsolete training counts and synthetic-era MAE metrics in manifests/configs | 2 |
| **Synthetic Data** | Legacy synthetic sessions (safely quarantined in `data/raw/legacy_synthetic/`) | 1 |
| **Legitimate Static Config** | Circuit metadata, compound priors, FIA regulations, offline catalog cache | 2 |
| **Legitimate Fallbacks** | Model loading fallback to domain physics priors, offline catalog fallbacks | 2 |
| **Faulty / Deceptive Fallbacks** | Native handler with false provenance, silent Bahrain map fallback, missing psutil RSS | 3 |
| **Test Fixtures** | Isolated synthetic DataFrames & MagicMocks in `tests/` | 3 |
| **Authentic Data Sources** | Parquet data lakes, dataset manifests, verified evaluation summaries | 3 |
| **Unverified Items** | Unaccounted or suspicious records without traceable origin | **0** |

---

## 3. Comprehensive Itemized Findings & Classification Table

| File | Location / Function | Finding | Category | Runtime Impact | Evidence | Recommended Action |
|---|---|---|---|---|---|---|
| `client/src/components/TelemetryTerminal.tsx` | `PRESET_COMMANDS` (lines 35–130) | Hardcoded outputs: Win Prob 81.2%, Undercut Delta -1.84s, Speed Trap 344.8 km/h, fixed Bayes priors $\alpha=0.042, \beta=1.18$. | **C** (Illustrative/Demo) | Terminal commands bypass model API and print static text. | `PRESET_COMMANDS` dict with static strings | Wire commands to real backend API endpoints. For offline demo mode, add unambiguous `[ILLUSTRATIVE_DEMO]` tag. |
| `client/src/components/RedCarHeroDisplay.tsx` | Lines 80–120 (HUD overlays) | Hardcoded overlay stats: Speed Trap `344.8 KM/H`, Race Delta `+14.8s`, Tyre Temps `102°C/107°C/101°C/104°C`, Deg Index `0.076 s/lap`. | **C** (Illustrative/Demo) | Displays static fake telemetry on landing page. | Hardcoded JSX numbers | Label badge as `[SCHEMATIC / DESIGN SHOWCASE]` or bind to authentic circuit reference lap. |
| `client/src/components/F1CarGraphic.tsx` | Lines 277–310 (SVG overlays) | Hardcoded SVG telemetry nodes: `DF: 38.4% FL`, `TYRE: 104°C`, `DRS: ARMED`, `ERS: 92% DEPLOY`. | **C** (Illustrative/Demo) | Renders static aero and tyre telemetry tags on SVG car. | Static SVG `<text>` elements | Make overlay tags dynamic props from simulation state, or badge as schematic. |
| `client/src/pages/DataCentre.tsx` | Lines 45–140 (Adapter cards & sync) | Hardcoded `HTTP 200 OK` badges; catch block falsely claims sync was queued on API error. | **C** (Deceptive UX) | Users are falsely told adapters are online and failing syncs succeeded. | Static string literals in JSX; error suppression | Bind badges to real `/healthz` and `/api/data/quality` endpoints. Display error on sync failure. |
| `client/src/pages/StrategyLab.tsx` | Lines 520–580 (Heuristic & API mapper) | Injects arbitrary `84.8%` win probability into backend strategy response (`bs.is_recommended ? 84.8 : ...`). Client heuristic emits `76.4%` and `18.5%`. | **C** (Fabricated Metric) | Falsely claims strategy has 84.8% win probability without Monte Carlo simulation. | `win_probability_pct` assignment in JSX mapper | Remove arbitrary `win_probability_pct`. Replace with authentic delta to optimal (seconds) and confidence bounds (P10/P50/P90). |
| `client/src/api.ts` | Lines 520–610 (`simulateStrategyFallback`) | Generates formulaic 57 demo laps with arbitrary pseudo-random confidence `Math.min(99.4, 88.0 + Math.random() * 8)`. | **C** (Fabricated Metric) / **F** (Fallback) | Client fallback generates fake random confidence percentages. | `Math.random()` and static formula in `api.ts` | Mark returned strategy explicitly as `LOCAL_PHYSICS_FALLBACK`. Remove random confidence percentage; display kinematic model notice. |
| `client/src/api.ts` | Lines 40–180 (`FALLBACK_CIRCUITS`, `FALLBACK_DRIVERS`) | Static catalogs of 21 circuits and 20 drivers. | **B** (Static Config) / **F** (Fallback) | Used when backend circuit list is unavailable. | Duplicated from `config.py` | Retain as offline fallback cache, but add explicit provenance flag `OFFLINE_STATIC_CATALOG`. |
| `client/src/components/CircuitMapGraphic.tsx` | Lines 40–90 (`useMemo` track geometry) | Unsupported circuits silently fall back to Bahrain track layout and coordinate path. | **F** (Faulty Fallback) | Selecting Monaco or Spa displays Bahrain layout without notification. | Default return object in track map selector | Eliminate silent substitution. Show schematic circuit card with turn count, length, DRS zones, and `MAP_VECTOR_UNAVAILABLE` label. |
| `services/model-api/main.py` | Lines 620–810 (Native fallback handler) | Generates synthetic 57-lap sequence with `"provenance": "LIVE_APPSAIL_HISTORICAL_RECORD"`, 5 hardcoded events, hardcoded 6-car results. | **F** (Faulty Fallback) / **C** (Fabricated) | Falsely stamps synthetic fallback output as live historical record. | Dict literal with `"provenance": "LIVE_APPSAIL_HISTORICAL_RECORD"` | Eliminate false provenance. Return HTTP 503 if models cannot execute, or stamp with `LOCAL_PHYSICS_FALLBACK` and remove fake events. |
| `services/model-api/app/strategy/engine.py` | Lines 140–165 (`evaluate_strategy`) | Linear confidence formula `confidence_pct = 50.0 + min(40.0, net_delta * 25.0)`. | **C** (Heuristic Metric) | Reports confidence based on arbitrary linear formula. | `engine.py` line 152 | Replace with posterior probability or delta standard deviation, or explicitly label as `HEURISTIC_ESTIMATE`. |
| `data/models/training_summary.json` | Entire file | Reports 115,372 laps, 106,443 clean green laps, 3,612 pit stops, MAE 0.0025s (from synthetic linear era). | **E** (Stale Metric) | Misrepresents model capability with impossible 0.0025s synthetic MAE. | Legacy JSON artifact | Reconcile with authoritative `evaluation_summary.json` (53,087 laps, 1.082s Train MAE, 4.484s Val MAE). |
| `catalyst_quickml_config.json` | `description` field | References 115,372 laps / 106,443 clean green laps / 3,612 pit stops. | **E** (Stale Metric) | Outdated configuration metadata. | Text in `catalyst_quickml_config.json` | Update description to match authentic dataset manifest (53,087 authentic laps, 1,858 pit stops). |
| `data/raw/legacy_synthetic/` | 100 sessions / 111,346 laps | Legacy synthetic race files quarantined by exclusion script. | **D** (Synthetic Historical Data) | Preserved in quarantine; excluded from parquet and models. | `synthetic_data_exclusion_audit.json` | Maintain quarantine. Add assert guards in training pipeline to guarantee zero contamination. |
| `services/model-api/app/container.py` | Lines 48 & 83 (`psutil` check) | If `psutil` is missing, `loaded_rss_mb` returns `0.0`. Caused `test_singleton_dependency_container` failure. | **F** (Faulty Fallback) | Memory RSS telemetry reports 0.0 MB. | Pytest failure in `test_production_hardening.py` | Install `psutil` in `.venv` and add safe OS process memory fallback via `ctypes` on Windows. |
| `tests/test_*.py` | Test suite | Synthetic DataFrames and MagicMock objects. | **G** (Test-Only Mocks) | Used exclusively during unit/regression test execution. | Python test files | Preserve. Strictly verify they are never imported into runtime production modules. |
| `data/processed/all_authentic_races_cleaned.parquet` | Root data lake | 53,087 authentic clean green laps (2021–2025). | **A** (Authentic Data) | Authoritative source of all training and evaluation data. | Parquet metadata & column schemas | Preserve strictly. Champion-challenger models must train exclusively on this authentic split. |
| `services/model-api/app/config.py` | `CIRCUIT_DATABASE`, `COMPOUND_PRIORS` | Physical priors, track lengths, turn counts, compound hardness. | **B** (Legitimate Static Config) | Fundamental domain parameters for physical priors. | Python module constants | Preserve. Expose provenance as `PHYSICAL_PRIOR`. |

---

## 4. Remediation & Cleanup Plan

### 4.1 Fabricated Telemetry and Win Probabilities Removal
1. **Frontend StrategyLab (`client/src/pages/StrategyLab.tsx`):**
   - Eliminate all hardcoded `win_probability_pct` values (`84.8%`, `76.4%`, `18.5%`).
   - Replace with verified engineering outputs:
     - `delta_to_optimal_seconds` (time differential to rank-1 strategy)
     - `expected_race_time_formatted` (MM:SS.sss)
     - `uncertainty_window_seconds` (P10 to P90 confidence bound)
     - Explicit provenance tag: `LIVE_BACKEND_MODEL` or `LOCAL_PHYSICS_FALLBACK`.
2. **Hero HUD Graphics (`RedCarHeroDisplay.tsx`, `F1CarGraphic.tsx`):**
   - Remove hardcoded telemetry overlays or badge them prominently as `[SCHEMATIC SHOWCASE — STATIC REFERENCE]`.
   - Wire interactive telemetry to active circuit reference telemetry when available.
3. **Telemetry Terminal (`TelemetryTerminal.tsx`):**
   - Re-route preset terminal commands to invoke live API endpoints (`/api/predict/lap-time`, `/api/strategy/optimize`).
   - If executed offline, prefix all lines with `[OFFLINE KINEMATIC FALLBACK]` or `[ILLUSTRATIVE_DEMO]`.

### 4.2 Data Transparency and Provenance System
Introduce a unified TypeScript enum and Python enum:
```typescript
export type DataProvenance = 
  | 'AUTHENTIC_HISTORICAL_DATA'  // Verified FastF1 / OpenF1 parquet telemetry
  | 'LIVE_BACKEND_MODEL'          // Scikit-Learn HistGradientBoosting / Bayes model
  | 'PHYSICAL_PRIOR'              // FIA technical regulations, Pirelli compound specs
  | 'HEURISTIC_ESTIMATE'          // Deterministic lap-time addition (e.g. traffic loss)
  | 'LOCAL_PHYSICS_FALLBACK'      // Scikit-learn offline kinematic calculation
  | 'ILLUSTRATIVE_DEMO'           // Explicit UI visual showcase
  | 'UNAVAILABLE';                // Sensor or model missing
```
Every UI metric card and chart must display its provenance badge.

### 4.3 Fallback and Health Status Remediation
1. **`services/model-api/main.py`:**
   - Remove native fallback route generating 57 synthetic laps with `LIVE_APPSAIL_HISTORICAL_RECORD`.
   - If backend ML models fail to load, execute clean kinematic simulation flagged as `LOCAL_PHYSICS_FALLBACK` or return HTTP 503 Service Unavailable with detailed error diagnostics.
2. **`client/src/pages/DataCentre.tsx`:**
   - Implement real adapter health checks via `/api/data/quality` and `/healthz`.
   - Show red `OFFLINE` / `UNAVAILABLE` badges when unreachable.
   - Remove false queue-dispatch messages from catch blocks.
3. **`client/src/components/CircuitMapGraphic.tsx`:**
   - When vector path is unavailable, display a schematic circuit card with technical track dimensions and a `SCHEMATIC_VIEW` indicator instead of rendering Bahrain's track map.

### 4.4 Stale Metric Reconciliations
1. **`data/models/training_summary.json`:**
   - Overwrite synthetic-era metrics with authentic data:
     - Clean green laps: `53,087` (Train: 13,412; Val: 10,286; Test: 19,951; Forward: 9,438)
     - Authentic pit stops: `1,858`
     - Authentic stints: `1,723`
     - Verified lap-time model Train MAE: `1.082s`, Val MAE: `4.484s`, Test MAE: `1.638s`
2. **`catalyst_quickml_config.json`:**
   - Update text description to match authentic dataset numbers.

---

## 5. Verification Gate & Approval Request

In accordance with Phase Zero guidelines, **no code, model, dataset, or configuration file has been modified**.

The audit is complete and ready for your review and explicit approval. Once approved, execution will proceed through Phases 1 through 9.
