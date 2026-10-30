# Formula 1 Pit Strategy AI Engine

An autonomous, production-oriented machine learning and simulation platform for Formula 1 race strategy optimization, dynamic pit window calculation, tyre degradation forecasting, and tactical undercut/overcut simulation.

Built with **React 19 + TypeScript + Vite + Tailwind CSS + Recharts**, backed by **Python 3.11/3.14 + FastAPI + Scikit-Learn / GradientBoosting**, integrated with **FastF1, OpenF1, Jolpica-F1, Open-Meteo**, and engineered for **Zoho Catalyst (Web Client Hosting & AppSail)**.

---

## Key Capabilities

1. **Model A (Lap-Time Prediction)**:
   - Green-flag lap pace predictor incorporating vehicle fuel burn weight loss (~1.8kg/lap, ~0.035s gain/lap), compound deltas, technical regulation era, and track temperature.
   - Strictly causal feature engineering (`shift(1)` on prior laps; zero future or target leakage).
   - Validated on 19,724 held-out future laps across 2024–2026: $\text{MAE} = 3.822\text{s}$, $\text{RMSE} = 8.892\text{s}$, $R^2 = 0.597$ (63.3% error reduction vs 10.413s dummy baseline).

2. **Model B (Non-Linear Tyre Degradation Dynamics)**:
   - Stint-normalized physics-bounded Ridge regression model isolating tyre wear from circuit baselines.
   - Distinct compound hierarchy: Hard (0.030s/lap) < Medium (0.055s/lap) < Soft (0.090s/lap) < Inter (0.100s/lap) < Wet (0.140s/lap).
   - Non-linear thermal cliff and 95% Bayesian credible intervals.

3. **Model C (Pit-Stop Loss Dynamics)**:
   - Distinguishes stationary service time (calibrated crew tyre swap median: 2.80s) from circuit pit-lane transit delta (21.5s).
   - Models Safety Car (SC) and Virtual Safety Car (VSC) pit advantages (+8.5s to +10.2s advantage).

4. **Model D (Race Strategy Optimizer & Tactical Labs)**:
   - Combinatorial race simulator evaluating 1-stop, dynamic 2-stop, and 3-stop candidate plans.
   - Enforces FIA Sporting Regulations (minimum 2 distinct slick compounds in dry races).
   - **Undercut & Overcut Tactical Simulator**: Evaluates out-lap tyre warmup, degraded tyre delta, and overtake probability.
   - **Safety Car Scenario Lab**: Real-time evaluation of opportunistic pit stops under sudden race neutralization.

5. **Motorsport Analytics Frontend**:
   - 8 Dedicated Command-Centre Views: **Dashboard**, **Strategy Lab**, **Tyre Analysis**, **Race Timeline**, **Race Explorer**, **Model Evaluation**, **Data Centre**, **Settings**.
   - Near-black motorsport dark mode (`#0B0E14`), high-contrast typography, and restrained racing-red accents (`#E10600`).
   - Configured with `base: './'` for clean Zoho Catalyst subpath deployment (`/app/`).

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
│   ├── public/                      # Static assets & client-package.json
│   ├── client-dist.zip              # Web Client deployment package
│   └── package.json
├── services/model-api/              # Python FastAPI Backend
│   ├── app/
│   │   ├── api/                     # Health, Data, Models, Strategy, Evaluation, Ingestion
│   │   └── schemas/                 # Pydantic request/response schemas
│   ├── main.py                      # FastAPI entrypoint
│   └── app-config.json              # Zoho Catalyst AppSail config
├── ml/                              # Core Machine Learning & Simulation
│   └── src/f1_strategy/
│       ├── features/builder.py      # Strictly causal feature generation
│       ├── ingestion/               # FastF1, OpenF1, Jolpica, Open-Meteo
│       ├── models/                  # LapTime, Degradation, PitLoss models
│       ├── preprocessing/cleaner.py # Green lap filter, deduplication
│       └── simulation/engine.py     # Strategy optimizer, Undercut, SC labs
├── data/                            # Raw, processed, and model artifacts
├── scripts/                         # Training, preprocessing, and smoke tests
├── tests/                           # 16 Unit and integration tests (100% pass)
└── catalyst.json                    # Zoho Catalyst deployment manifest
```

---

## Verification & Execution Commands

### 1. Run Automated Test Suite
```bash
python -m pytest -v tests
```
*Executes all 16 tests spanning data cleaning, feature transformation, leakage prevention, models, strategy optimizer, undercut simulator, and REST API endpoints.*

### 2. Run API Smoke Tests
```bash
python scripts/smoke_test_api.py
```
*Validates 11 core endpoints against a real FastAPI test instance.*

### 3. Rebuild Frontend
```bash
npm --prefix client run build
```
*Builds production assets to `client/dist/` with relative subpath routing (`base: './'`).*

### 4. Start Local Backend
```bash
python services/model-api/main.py
```
*Starts FastAPI server on port 8000.*

---

## Deployment to Zoho Catalyst

1. **Frontend (Web Client Hosting)**:
   - In Zoho Catalyst Console, navigate to **Hosting** ➔ **Web Client Hosting**.
   - Click **Update** and upload `C:\Users\kumar\OneDrive\Desktop\F1_Engine\client-dist.zip`.
   - Access the live app at: `https://thef1-60090914147.development.catalystserverless.in/app/`

2. **Backend (AppSail)**:
   - In Zoho Catalyst Console, navigate to **Cloud Scale** ➔ **AppSail**.
   - Create or update application `f1-strategy-api` (Python 3.11, 512 MB).
   - Upload `services/model-api/model-api-deploy.zip`.
