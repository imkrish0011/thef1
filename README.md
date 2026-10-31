# Formula 1 Pit Strategy AI Engine

An autonomous, production-oriented machine learning and simulation platform for Formula 1 race strategy optimization, dynamic pit window calculation, tyre degradation forecasting, and tactical undercut/overcut simulation.

Built with **React 19 + TypeScript + Vite + Tailwind CSS + Recharts**, backed by **Python 3.11/3.14 + FastAPI + Scikit-Learn (HistGradientBoostingRegressor)**, integrated with **FastF1, OpenF1, Jolpica-F1, Open-Meteo**, and engineered for **Zoho Catalyst (Web Client Hosting & AppSail)**.

---

## Key Capabilities

1. **Model A (Lap-Time Prediction — HistGradientBoosting Champion)**:
   - Green-flag lap pace predictor incorporating vehicle fuel burn weight loss (~1.75 kg/lap, ~0.033 s/kg penalty), compound deltas, technical regulation era, track temperature, and circuit characteristics.
   - Strictly causal feature engineering (`shift(1)` on prior laps; zero future or target leakage). Categorical mappings are fit exclusively on training data (2021–2023).
   - Validated across strict event-grouped chronological splits:
     - Train (2021–2023): $\text{MAE} = 1.0823\text{s}$, $\text{Median AE} = 0.4225\text{s}$, $R^2 = 0.9585$ (13,412 clean laps)
     - Validation (2024): $\text{MAE} = 4.4823\text{s}$, $\text{Median AE} = 1.1374\text{s}$, $R^2 = 0.3455$ (10,286 clean laps)
     - Held-Out Test (2025): $\text{MAE} = 5.4716\text{s}$, $\text{Median AE} = 2.0807\text{s}$, $R^2 = 0.5475$ (19,951 clean laps)
     - Forward Test (2026): $\text{MAE} = 5.2504\text{s}$, $\text{Median AE} = 1.7237\text{s}$, $R^2 = 0.5628$ (9,438 clean laps)
   - Champion selection is decided exclusively on the 2024 validation partition (lowest median absolute error: 1.1374s vs 1.1812s; tie-breaks: lower MAE, then fit time 0.76s vs 3.67s). The 2025 held-out test and 2026 forward test scores are untouched out-of-sample evaluations and are never used for selection or hyperparameter tuning.

2. **Model B (Non-Linear Tyre Degradation Dynamics)**:
   - Empirical Bayes hierarchical shrinkage model calibrated on 1,723 authentic race stints with Pirelli physical priors.
   - Isolates pure compound degradation from driver tyre-management factors and track temperature sensitivity.
   - Distinct compound hierarchy: Hard (0.0355 s/lap) < Medium (0.0450 s/lap) < Soft (0.0700 s/lap) < Intermediate (0.0850 s/lap) < Wet (0.1100 s/lap).

3. **Model C (Empirical Pit-Stop Loss Dynamics)**:
   - Calibrated from 1,858 authentic pit stops across 54 Grand Prix.
   - Distinguishes circuit-specific transit loss (e.g. Silverstone 26.29s vs Albert Park 16.34s) from stationary service benchmark (2.80s).
   - Models Safety Car (SC) and Virtual Safety Car (VSC) pit advantages (+10.3s to +7.3s advantage).

4. **Model D (Race Strategy Optimizer & Tactical Labs)**:
   - Combinatorial race simulator dynamically evaluating 1-stop, 2-stop, and 3-stop candidate plans.
   - Models the FIA Art. 30.5(m) two-compound rule (Monaco excepted; wet/intermediate-tyre exemptions apply) and discards invalid simulated strategies. This is an independent simulation of the rule, not an FIA compliance certification.
   - **Undercut & Overcut Tactical Simulator**: Evaluates out-lap tyre warmup, degraded tyre delta, and overtake probability.
   - **Safety Car Scenario Lab**: Real-time evaluation of opportunistic pit stops under sudden race neutralization.

5. **Motorsport Analytics Frontend**:
   - 8 Dedicated Command-Centre Views: **Dashboard**, **Strategy Lab**, **Tyre Analysis**, **Race Timeline**, **Race Explorer**, **Model Evaluation**, **Data Centre**, **Settings**.
   - Near-black motorsport dark mode (`#0B0E14`), high-contrast typography, and restrained racing-red accents (`#E10600`).
   - Honest offline indicators (`[OFFLINE / DEMO MODE]` vs `LIVE APPSAIL ML`) with complete model provenance displayed on every prediction.

---

## Repository Structure

```
F1_Engine/
├── client/                          # React + TypeScript + Vite Frontend
│   ├── src/
│   │   ├── components/Navigation.tsx
│   │   ├── pages/Dashboard.tsx
│   │   ├── pages/StrategyLab.tsx
│   │   ├── pages/TyreAnalysis.tsx
│   │   ├── pages/RaceTimeline.tsx
│   │   ├── pages/RaceExplorer.tsx
│   │   ├── pages/ModelEvaluation.tsx
│   │   ├── pages/DataCentre.tsx
│   │   ├── pages/SettingsPage.tsx
│   │   ├── api.ts
│   │   └── types.ts
│   ├── dist/                        # Production build bundle
│   └── package.json
├── services/model-api/              # Python AppSail Service
│   ├── app/
│   │   ├── api/                     # Health, Data, Models, Strategy, Evaluation, Ingestion
│   │   └── schemas/                 # Pydantic request/response schemas
│   ├── main.py                      # FastAPI & Native HTTP server entrypoint
│   └── app-config.json              # Zoho Catalyst AppSail config
├── ml/                              # Core Machine Learning & Simulation
│   └── src/f1_strategy/
│       ├── features/builder.py      # Strictly causal feature generation & schema validator
│       ├── ingestion/               # FastF1, OpenF1, Jolpica, Open-Meteo
│       ├── models/                  # Registry, LapTime, Degradation, PitLoss models
│       ├── preprocessing/cleaner.py # Green lap filter, deduplication
│       └── simulation/engine.py     # Strategy optimizer, Undercut, SC labs
├── data/                            # Raw, processed, and model artifacts
├── scripts/                         # Packaging, training, sync, and smoke tests
├── tests/                           # 63 Comprehensive scientific validation tests across 47 criteria (100% pass)
└── catalyst.json                    # Zoho Catalyst deployment manifest
```

---

## Verification & Execution Commands

### 1. Run Automated Test Suite
```bash
python -m pytest tests/ -v
```
*Executes all 63 unit and scientific validation tests across 47 scientific criteria spanning: champion registry, feature parity, training-only mappings, QuickML secret protection, causal historical backtest with pole-sitter selection, Levenshtein sequence similarity, bipartite pit stop matching, search completeness with coarse-to-fine lattice optimality benchmark, empirical Safety Car prior and VSC distinction, weather coverage telemetry tracking, live driver/team context, active aero 2026, season-aware constructor mapping, fair optimizer benchmarks, row-aligned generalization error breakdown, undercut pace delta extraction, debug endpoint exposure prevention (Criterion 46), API-level VSC neutralization propagation (Criterion 47), and API routes.*

### 2. Run API Smoke Tests
```bash
python scripts/smoke_test_api.py
```
*Validates 13 core endpoints against a live FastAPI test client.*

### 3. Sync AppSail Package
```bash
python scripts/sync_appsail_package.py
```
*Deterministically copies `ml/`, `data/features/`, `data/models/`, and `data/manifests/` into `services/model-api/`, cryptographically verifying SHA-256 checksum matches across all 12 deployment artifacts (~1.22 MB package footprint).*

### 4. Rebuild Frontend
```bash
npm --prefix client run build
```
*Builds production assets to `client/dist/` with relative subpath routing (`base: './'`).*

### 5. Start Local Backend
```bash
python services/model-api/main.py
```
*Starts FastAPI / AppSail engine on port 8000.*

---

## Deployment to Zoho Catalyst

1. **Frontend (Web Client Hosting)**:
   - Hosted at: `https://thef1-60090914147.development.catalystserverless.in/app/index.html`
   - Deploy using Catalyst CLI:
     ```bash
     catalyst deploy --only client
     ```

2. **Backend (AppSail)**:
   - Service name: `f1-strategy-api` (Python 3.11, 512 MB).
   - URL: `https://f1-strategy-api-50047281216.development.catalystappsail.in/api`
   - Deploy using Catalyst CLI:
     ```bash
     catalyst deploy --only appsail
     ```
