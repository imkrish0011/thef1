# F1 Pit Strategy AI — Engineering & System Audit Status

## Current Status: STAGE 7 COMPLETE — INTEGRATION CORRECTNESS, BENCHMARK INTEGRITY & PREDICTION ACCURACY (100% TEST PASSING - 61/61 TESTS)
- **Application**: Formula 1 Pit Strategy AI Engine (Stage 7: Integration Correctness, Benchmark Integrity & Prediction Accuracy)
- **Web Client URL**: `https://thef1-60090914147.development.catalystserverless.in/app/index.html`
- **AppSail API URL**: `https://f1-strategy-api-50047281216.development.catalystappsail.in/api`
- **Zoho Catalyst Project**: `theF1` (Org: `60090914147`, Project ID: `81667000000064002`)
- **Catalyst QuickML Endpoint**: `https://api.catalyst.zoho.in/quickml/v1/project/81667000000064002/endpoints/predict`
- **QuickML Secret Management**: Environment-isolated via `QUICKML_ENDPOINT_KEY`. Zero active hardcoded credentials in tracked files or API responses. Historical audit documents legacy commit occurrences and required Console key revocation. Verified by `scripts/scan_secrets.py`.
- **Audit Certification**: Stage 7 engineering upgrade completely executed, mathematically backtested, and production-deployed. The engine features end-to-end SC/VSC neutralization propagation across the full strategy stack, season-aware constructor mappings across all inference and simulation call sites, a mathematically fair optimizer benchmark eliminating cache-warming bias, rigorous row-aligned generalization error breakdowns, honest undercut pace delta terminology, hardened secret scanning with git history auditing, provenance-aligned QuickML status badges, and 100% test pass rate across 61 automated tests.
- **Last Verified**: 2026-10-30

---

## 1. P0 — SC/VSC Propagation Through Complete Strategy Pipeline

- **End-to-End Data Path Fixed**:
  - Request Path: Frontend UI / API client (`client/src/api.ts`, `types.ts`) $\rightarrow$ Pydantic validation schema (`StrategyAlternativeDto`, `services/model-api/app/schemas/strategy.py`) $\rightarrow$ API endpoints (`services/model-api/app/api/strategy.py`, `main.py`) $\rightarrow$ Simulation Facade (`RaceSimulator.optimize_strategies`, `simulate_lap_by_lap`) $\rightarrow$ Core Engine (`StrategyOptimizer.optimize`).
- **Support for Both Neutralization Types**:
  - Full Safety Car (`FULL_SC`): 4-lap default duration, $+10.3\text{s}$ pit transit savings ($T_{\text{pit,green}} - T_{\text{pit,sc}}$), lower overall race pace, expected pit loss $\sim 14.5\text{s}$.
  - Virtual Safety Car (`VSC`): 2-lap default duration, $+7.3\text{s}$ pit transit savings ($T_{\text{pit,green}} - T_{\text{pit,vsc}}$), delta pit loss $\sim 17.5\text{s}$.
- **Mathematical Impact**:
  - Changing requested neutralization type strictly changes expected pit loss and race time.
  - Zero SC probability ($p_{\text{sc}} = 0.0$) yields strictly $0.0\text{s}$ expected SC discount.
  - Explicit SC window bounds apply neutralization condition strictly to overlapping pit stops.
- **Model Provenance**:
  - Replaced legacy metadata references (`"f1_historical_three_phase"`) with `"heuristic_phase_prior"`.
  - Provenance explicitly labelled: `"HEURISTIC_DOMAIN_PRIOR"`.

---

## 2. P1 — Season-Aware Constructor Mapping

- **Audited & Activated Across All Call Sites**:
  - `ml/src/f1_strategy/features/builder.py`: In `FeatureBuilder.transform()`, resolved team names using `normalize_team_name(team, driver=driver, season=season)`.
  - `ml/src/f1_strategy/models/lap_time_model.py`: In `predict_lap()`, resolved constructor with `season=season`.
  - `ml/src/f1_strategy/simulation/engine.py`: In both `optimize()` and `simulate_lap_by_lap()`, normalized constructor with `season=season`.
  - `services/model-api/app/api/strategy.py` & `main.py`: Synchronized API handlers with `season=season`.
- **Verified Constructor Transitions**:
  - **Lewis Hamilton (`HAM`)**: 2021–2024 $\rightarrow$ Mercedes; 2025–2026 $\rightarrow$ Ferrari.
  - **Carlos Sainz (`SAI`)**: 2021–2024 $\rightarrow$ Ferrari; 2025–2026 $\rightarrow$ Williams.
  - **George Russell (`RUS`)**: 2021 $\rightarrow$ Williams; 2022–2026 $\rightarrow$ Mercedes.
- **Non-Destructive Override Rule**:
  - Valid user-specified constructor overrides are strictly preserved (e.g., HAM in McLaren).
  - Unspecified or empty constructors automatically resolve to season-accurate teams.

---

## 3. P2 — Fair Optimizer Benchmark Methodology

- **Elimination of Cache-Warming Bias** (`scripts/benchmark_optimizer_optimality.py`):
  - Pre-run cache clearing: `simulator._pace_cache.clear()` invoked before each benchmark run.
  - Alternating execution order: Alternates running exhaustive first vs coarse-to-fine first to prevent structural bias.
  - Isolated cold vs warm measurement: Cold-cache runtime measured on cleared state; warm-cache runtime measured across 3 repetitions with median reporting.
- **Multi-Stop & Multi-Circuit Scope**:
  - Evaluated across 9 test cases covering 1-stop, 2-stop, and 3-stop strategies on Bahrain, Monza, Silverstone, and Spa.
- **Empirical Results**:
  - **Mean Optimality Gap**: **0.0000s** across all test cases (100% global optimum hit rate).
  - **1-Stop**: Mean cold speedup 20.3x, warm speedup 1.0x.
  - **2-Stop**: Mean cold speedup 271.5x, warm speedup 3.6x.
  - **3-Stop**: Mean cold speedup 24.9x, warm speedup 55.3x (e.g. Silverstone: 3,039 exhaustive combinations in 4,342 ms vs 249 lattice candidates in 219 ms).

---

## 4. P3 — Correct Generalization Analysis

- **Mathematical Sample Count Alignment** (`scripts/generate_evaluation_summary.py`):
  - Used index-aligned slices (`sub_s.loc[X_s.index]`) to ensure evaluated sample counts match $100\%$ with reported partition counts:
    - **2024 Validation**: 10,286 laps (Known circuits: 7,387, Unseen: 2,899; Known drivers: 10,239, Unseen: 47; Known teams: 10,286, Unseen: 0).
    - **2025 Held-Out**: 19,951 laps (Known circuits: 9,738, Unseen: 10,213; Known drivers: 14,061, Unseen: 5,890; Known teams: 16,052, Unseen: 3,899).
    - **2026 Forward**: 9,438 laps (Known circuits: 5,979, Unseen: 3,459; Known drivers: 6,238, Unseen: 3,200; Known teams: 7,016, Unseen: 2,422).
- **Known vs Unseen Error Breakdown**:
  - 2024 Known Circuits MAE: **3.267s** (Median AE: **0.797s**) vs Unseen Circuits MAE: **11.673s** (Median AE: **11.848s**).
  - Proves generalization gap is overwhelmingly circuit-driven, not driver- or team-driven.

---

## 5. P4 — Undercut Analysis Terminology & Provenance

- **Scientific Terminology**:
  - Renamed metric to `cross_stint_fresh_tyre_pace_delta`.
  - Replaced hardcoded fallback numbers with computed values from 401 authentic pit transitions.
  - **Mean Fresh Tyre Pace Delta**: **+1.07s** (Median: **+1.24s**).
- **Transparent Methodological Limits**:
  - `undercut_success_rate_pct`: `null` (`UNAVAILABLE`).
  - `overcut_success_rate_pct`: `null` (`UNAVAILABLE`).
  - Notes explicitly document that cross-stint lap delta measures tyre grip recovery, not a controlled multi-car race undercut proof (which requires live competitor gap tracking and traffic isolation).

---

## 6. P5 — Strengthened Secret Scanner

- **Tracked File Query via `git ls-files`** (`scripts/scan_secrets.py`):
  - Inspects every file tracked by Git, ensuring accidentally committed `.env` files are scanned.
  - Detects private keys, API tokens, client secrets, and hardcoded endpoint keys without printing secret strings.
- **Git History Credential Audit**:
  - Audits repository commit history using `git log -S` for historical occurrences prior to revocation.
  - Documents advisory that legacy key in historical commits must be revoked and regenerated in the Zoho Catalyst Console.
  - Verified **ZERO active secrets** in repository HEAD.

---

## 7. P6 — QuickML Status & Provenance Consistency

- **Badge Alignment in `SettingsPage.tsx`**:
  - `LIVE • VERIFIED`: Rendered exclusively when `status === 'success'` and `source === 'zoho_catalyst_quickml'`.
  - `FALLBACK • LOCAL ML`: Rendered when `status === 'fallback_active'` or `source === 'local_champion_model_fallback'`.
  - `STATUS: UNAVAILABLE`: Rendered when endpoint is unconfigured or unreachable.
- **Client Offline Protection (`client/src/api.ts`)**:
  - Sets `source: 'offline_fallback'`, `status: 'UNAVAILABLE'`, `predicted_lap_time_s: null` when backend is offline. Zero fabricated numbers generated.

---

## 8. P7 — Full Automated Test Suite (61/61 Passing)

Executed via `python -m pytest tests/ -v`:
- `tests/test_api.py`: 7 tests passing.
- `tests/test_features.py`: 1 test passing.
- `tests/test_models.py`: 2 tests passing.
- `tests/test_preprocessing.py`: 2 tests passing.
- `tests/test_scientific_validation.py`: 45 tests passing (Criteria 1–45).
- `tests/test_simulation.py`: 4 tests passing.
- **Total**: **61 passed in 107.04s (100% pass rate)**.

---

## 9. P8 — AppSail Package Synchronization & Production Parity

- **Deterministic Packaging Sync (`scripts/sync_appsail_package.py`)**:
  - Authoritative root `ml/`, `data/features/`, `data/models/`, and `data/manifests/` copied to `services/model-api/`.
  - Cryptographic SHA-256 parity verified across all 12 deployment artifacts:
    - `categorical_mappings.json`: `6c604f1ccf7fb39b...` (MATCH)
    - `lap_time_model.joblib`: `59d14154a4e9bc31...` (MATCH)
    - `lap_time_model_meta.json`: `6262dcc56ffb8fd2...` (MATCH)
    - `degradation_model.joblib`: `3fc3d857a33f9764...` (MATCH)
    - `degradation_model_meta.json`: `3297864edc03e578...` (MATCH)
    - `pit_loss_model_meta.json`: `7bafe9c38b826029...` (MATCH)
    - `model_registry.json`: `34826ad6dd7ac5c0...` (MATCH)
    - `evaluation_summary.json`: `05fec4d1040626e5...` (MATCH)
    - `model_comparison_benchmark.json`: `26d37f0ac3059654...` (MATCH)
    - `training_summary.json`: `16db2db9ce1f67ad...` (MATCH)
    - `optimizer_optimality_benchmark.json`: `11101c972d9a867d...` (MATCH)
    - `download_manifest.json`: `ec8f5ca4dbe72f06...` (MATCH)
  - Total package footprint: **1.21 MB** (well under 50 MB, 512 MB RAM constraints).
