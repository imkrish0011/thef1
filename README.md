# Formula 1 Pit Strategy AI (PitStrat AI)

An autonomous, production-oriented machine learning and simulation platform for Formula 1 race strategy optimization, dynamic pit window calculation, and tyre degradation analysis.

Built with **React + TypeScript + Vite + Tailwind CSS + Recharts**, backed by **Python 3.11 + FastAPI + Scikit-Learn / GradientBoosting**, integrated with **FastF1, OpenF1, Jolpica-F1, Open-Meteo**, and engineered for **Zoho Catalyst (AppSail & Functions)**.

---

## Key Features

1. **Model A (Lap-Time Prediction)**:
   - Green-flag lap pace predictor incorporating vehicle fuel burn weight loss (~1.8kg/lap, ~0.035s gain/lap), compound deltas, and track temperature.
   - Chronologically validated across seasons (Train: 2023, Test: 2024) to guarantee zero future-data leakage.

2. **Model B (Tyre Degradation Dynamics)**:
   - Non-linear thermal cliff and compound wear models for Soft, Medium, Hard, Intermediate, and Wet tyres.
   - Temperature sensitivity coefficient (+1.5% wear per °C above 30°C track surface).

3. **Model C (Pit-Stop Loss Dynamics)**:
   - Distinguishes stationary service time (crew tyre swap benchmark ~2.8s) from circuit pit-lane transit delta.
   - Simulates Safety Car (SC) and Virtual Safety Car (VSC) pit advantages (~10–12s cheaper pit stops).

4. **Model D (Race Strategy Optimizer)**:
   - Standalone combinatorial race simulator evaluating 1-stop, 2-stop, and 3-stop candidate plans.
   - Strictly enforces FIA Sporting Regulations (minimum 2 distinct slick compounds in dry races).
   - Generates ranked strategy comparisons, optimal pit windows, and strategic explanations.

5. **Motorsport Analytics Frontend**:
   - 8 Dedicated Views: **Dashboard**, **Strategy Lab**, **Tyre Analysis**, **Race Timeline**, **Race Explorer**, **Model Evaluation**, **Data Centre**, **Settings**.
   - Near-black motorsport dark mode (`#0B0E14`), high-contrast typography, and restrained racing-red accents (`#E10600`).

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
│   ├── dist/                        # Production build
│   └── package.json
├── services/model-api/              # Python FastAPI Backend
│   ├── app/
│   │   ├── api/                     # Health, Data, Models, Strategy, Ingestion
│   │   └── schemas/                 # Pydantic request/response schemas
│   ├── main.py
│   └── app-config.json              # Zoho Catalyst AppSail config
├── ml/                              # Core Machine Learning & Simulation
│   └── src/f1_strategy/
│       ├── ingestion/               # FastF1, OpenF1, Jolpica, Open-Meteo, Manifest
│       ├── preprocessing/           # Data cleaning & parquet synthesis
│       ├── features/                # Feature engineering & leakage prevention
│       ├── models/                  # Models A, B, C
│       ├── simulation/              # Model D Strategy Simulator
│       └── config.py                # Circuit benchmarks & FIA rules
├── functions/strategy-calculator/   # Zoho Catalyst Serverless Function
├── data/
│   ├── raw/fastf1/                  # Historical race sessions (~8,000 laps)
│   ├── processed/                   # Cleaned parquet datasets
│   ├── models/                      # Serialized .joblib artifacts & metadata
│   └── manifests/                   # Download manifests & data dictionary
├── scripts/
│   ├── download_data.py             # Data ingestion runner
│   ├── preprocess_data.py           # Preprocessing & cleaning runner
│   ├── train_models.py              # ML model training runner
│   └── smoke_test_api.py            # End-to-end API test
├── tests/                           # Automated pytest suite (11/11 passed)
├── docs/                            # Data dictionary & Catalyst deployment
├── catalyst.json                    # Zoho Catalyst root configuration
├── requirements.txt                 # Python dependencies
├── BUILD_STATUS.md                  # Autonomous build trajectory
└── MY_SETUP_REQUIRED.md             # Precise user checklist
```

---

## Quick Start (Local Run)

### 1. Start the FastAPI Backend
In your project terminal:
```powershell
.venv\Scripts\python -m uvicorn services.model-api.main:app --host 0.0.0.0 --port 8000 --reload
```
API Documentation will be live at: `http://localhost:8000/docs`

### 2. Start the React Frontend
In a second terminal:
```powershell
cd client
npm run dev
```
Open your browser at: `http://localhost:5173`

---

## Running Verification & Tests

- **Run Python Automated Test Suite**:
  ```powershell
  .venv\Scripts\pytest -v tests
  ```
- **Run End-to-End API Smoke Tests**:
  ```powershell
  .venv\Scripts\python scripts/smoke_test_api.py
  ```
- **Build Frontend Production Bundle**:
  ```powershell
  cd client
  npm run build
  ```

---

## Zoho Catalyst Cloud Deployment

The repository includes pre-configured manifests for **Zoho Catalyst AppSail** and **Catalyst Functions**:
1. Login with CLI: `catalyst login`
2. Link project: `catalyst link`
3. Deploy AppSail: `catalyst deploy --only appsail`

See `docs/ZOHO_CATALYST_DEPLOYMENT.md` and `MY_SETUP_REQUIRED.md` for complete details.
