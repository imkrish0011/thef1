# PITSTRAT.AI — Formula 1 · Machine Learning · Data Science Research Platform

An autonomous, scientific machine learning and race strategy simulation engine engineered to model green-flag Formula 1 lap pace, forecast non-linear tyre thermal degradation, calculate venue-specific pit loss dynamics, and optimize multi-stop race strategies under FIA sporting constraints.

> **Project Nature & Positioning**: PITSTRAT.AI is a portfolio-grade artificial intelligence, data science, and motorsport systems engineering showcase. It is not a commercial SaaS startup, live race-engineering platform, or telemetry telemetry reselling service. Its purpose is to demonstrate rigorous predictive modeling, zero-leakage chronological validation, reproducible ML pipelines, and production-grade software craftsmanship.

---

## 1. System Architecture & Model Pipeline

PITSTRAT.AI decomposes the Formula 1 race strategy problem into four modular, causally linked computational systems:

```
[Data Ingestion: FastF1, OpenF1, Jolpica, Open-Meteo]
                      │
                      ▼
[Data Cleaning: Green-Flag Filter, Pit In/Out Exclusion, Outlier Bounds (53,087 Laps)]
                      │
                      ▼
[Feature Engineering: 20-Feature Schema v3.0.0, Causal shift(1) Lags, Physical Geometries]
                      │
         ┌────────────┼────────────┐
         ▼            ▼            ▼
   ┌───────────┐┌───────────┐┌───────────┐
   │  MODEL A  ││  MODEL B  ││  MODEL C  │
   │ Lap-Time  ││Tyre Wear  ││ Pit Loss  │
   │ Regressor ││ Empirical ││ Geometry  │
   │(HistGBDT) ││   Bayes   ││ & Stoppage│
   └─────┬─────┘└─────┬─────┘└─────┬─────┘
         │            │            │
         └────────────┼────────────┘
                      ▼
               ┌─────────────┐
               │   MODEL D   │
               │Combinatorial│
               │  Strategy   │
               │  Optimizer  │
               └──────┬──────┘
                      │
         ┌────────────┴────────────┐
         ▼                         ▼
┌──────────────────┐      ┌──────────────────┐
│  Python FastAPI  │      │     React 19     │
│ Serverless API   │◄────►│ Single Page App  │
│ (AppSail 512MB)  │      │  (Tailwind v4)   │
└──────────────────┘      └──────────────────┘
```

---

## 2. Four Core Machine Learning Models

### Model A: Green-Flag Lap Time Regressor (Champion)
- **Architecture**: `HistGradientBoostingRegressor` (Scikit-Learn).
- **Target Variable**: Green-flag lap time in seconds (`lap_time_s`).
- **Input Features (20 Features)**: Circuit physical parameters (`circuit_length_km`, `circuit_turns`, `circuit_base_lap_s`, `circuit_pit_loss_s`, `circuit_deg_severity_idx`), environmental conditions (`track_temp`, `air_temp`, `humidity`, `rainfall`), stint dynamics (`lap_number`, `tyre_age_laps`, `stint_length`, `pit_stop_count`), vehicle state (`fuel_load_est_kg`, `track_evolution_factor`, `safety_car_delta_prob`), and categoricals (`compound_encoded`, `circuit_encoded`, `driver_encoded`, `team_encoded`).
- **Mechanics**: Binned histogram feature splits with monotonic constraints. Categorical mappings are fitted exclusively on 2021–2023 training data. Out-of-fold circuits encode strictly as `-1` while physical track telemetry features are fully populated.
- **Evaluation Across Chronological Partitions**:
  - **Train (2021–2023)**: MAE 1.0823s · MedAE 0.4225s · $R^2 = 0.9585$ ($n=13,412$)
  - **Validation (2024)**: MAE 4.4823s · MedAE 1.1374s · $R^2 = 0.3455$ ($n=10,286$)
  - **Held-Out Test (2025)**: MAE 5.4716s · MedAE 2.0807s · $R^2 = 0.5475$ ($n=19,951$)
  - **Forward Test (2026)**: MAE 5.2504s · MedAE 1.7237s · $R^2 = 0.5628$ ($n=9,438$)
- **Selection Transparency**: Champion selection was performed exclusively on the 2024 validation set (lowest Median AE: 1.1374s vs 1.1812s for `GradientBoostingRegressor`; tie-breakers: lower MAE and 0.76s fit time vs 3.67s). The 2025 test and 2026 forward partitions were kept untouched and never used for tuning or selection.

### Model B: Compound Wear & Thermal Cliff Estimator
- **Architecture**: Hierarchical Empirical Bayes Shrinkage with non-linear exponential wear penalty.
- **Dataset**: Calibrated across 1,723 authentic race stints with Pirelli physical compound priors (C1–C5).
- **Mechanics**: Isolates vehicle fuel burn acceleration ($\sim -0.033\text{ s/lap}$) from pure compound tyre degradation. Regularizes sparse intermediate and wet compound samples toward global empirical shrinkage priors.
- **Calibrated Baseline Slopes**:
  - **Hard (C1–C2)**: $0.0355\text{ s/lap}$ (thermal cliff lap 36)
  - **Medium (C2–C3)**: $0.0450\text{ s/lap}$ (thermal cliff lap 28)
  - **Soft (C4–C5)**: $0.0700\text{ s/lap}$ (thermal cliff lap 18)
  - **Intermediate**: $0.0800\text{ s/lap}$
  - **Wet**: $0.1800\text{ s/lap}$

### Model C: Pit Lane Transit & Service Loss Estimator
- **Architecture**: Dual Pit Geometry & Stationary Box Time Distribution.
- **Dataset**: 1,858 authentic pit stops across 54 Grand Prix events.
- **Mechanics**: Decomposes total pit stop time loss into:
  1. *Stationary Service Duration*: Median $2.80\text{s}$ ($\text{IQR} = [2.40\text{s}, 3.30\text{s}]$).
  2. *Pit Lane Transit Delta*: Circuit-specific speed limit penalty ($60\text{ km/h}$ or $80\text{ km/h}$) versus full-speed racing surface.
  3. *Neutralisation Discount*: Modeled under Safety Car (SC) and Virtual Safety Car (VSC) delta limits, yielding an empirical pit time advantage of $+10.3\text{s}$ to $+7.3\text{s}$.

### Model D: Multi-Stop Strategy Optimization Engine
- **Architecture**: Constrained Combinatorial Permutation Search.
- **Mechanics**: Exhaustively generates candidate 1-stop, 2-stop, and 3-stop stint length permutations.
- **Sporting Regulation Compliance**: Algorithmically models FIA Article 30.5(m) requiring the use of at least two distinct dry-weather tyre compound specifications during a dry race (Monaco exception and wet/intermediate-weather exemptions modeled). Discards invalid permutations.
- **Outputs**: Ranked strategy candidates, optimal pit lap windows ($\pm 2$ laps), stint length schedules, undercut vulnerability index, and counterfactual total race duration.

---

## 3. Dataset Provenance & Chronological Partitions

Every sample is traceable to authoritative open motorsport databases via `data/manifests/dataset_manifest.json`:

| Source | Coverage | Granularity | Data Extracted |
| :--- | :--- | :--- | :--- |
| **FastF1** | 2021–2026 | Lap-by-lap & Telemetry | Official sector times, speed traps, compound allocation, DRS |
| **OpenF1** | 2023–2026 | Stint Streams & Pits | Pit entry/exit timestamps, stationary wheel change durations |
| **Jolpica-F1** | 1950–2026 | Official Classifications | Ergast successor; canonical driver/constructor IDs, qualifying grids |
| **Open-Meteo** | 2021–2026 | Hourly / 15-min Interp | Track temperature, ambient air, humidity, rainfall at circuit GPS |

### Sample Distribution
- **Total Clean Green-Flag Laps**: $53,087$
- **Total Authentic Pit Stops**: $1,858$
- **Total Authentic Stints**: $1,723$
- **Seasons Represented**: 2021, 2022, 2023, 2024, 2025, 2026

### Strict Chronological Partitions
1. **Training (2021–2023)**: $13,412$ laps ($25.3\%$). Category mappings fitted exclusively here.
2. **Validation (2024)**: $10,286$ laps ($19.4\%$). Used for feature selection, hyperparameter tuning, and champion selection.
3. **Held-Out Test (2025)**: $19,951$ laps ($37.6\%$). Untouched out-of-sample benchmark.
4. **Forward Test (2026)**: $9,438$ laps ($17.8\%$). Prospective forward evaluation under active aerodynamics regulations.

### Data Cleaning Rules
- **CLEAN-01 (In/Out-Lap Exclusion)**: Pit-in and pit-out laps include speed-limiter transit and stationary box time; they are strictly filtered out from green-flag pace datasets. The scored evaluation partition contains zero pit-in or pit-out laps.
- **CLEAN-02 (Neutralisation Filtering)**: Laps under Safety Car, Virtual Safety Car, or red flags are tagged and excluded from green-flag pace scoring.
- **CLEAN-03 (Outlier Bounds)**: Laps exceeding $140\%$ of baseline dry lap time or mechanical crawl laps are rejected.
- **CLEAN-04 (Constructor Normalization)**: Normalizes commercial rebrandings (AlphaTauri $\rightarrow$ RB, Alfa Romeo $\rightarrow$ Sauber / Kick Sauber, Racing Point $\rightarrow$ Aston Martin).

---

## 4. Feature Engineering Schema (v3.0.0)

| Feature Name | Data Type | Description |
| :--- | :--- | :--- |
| `compound_encoded` | `int` | Pirelli tyre specification ($0=\text{SOFT}, 1=\text{MEDIUM}, 2=\text{HARD}, 3=\text{INTER}, 4=\text{WET}$) |
| `circuit_encoded` | `int` | Known circuit integer identifier ($0-23$); unseen circuits encode as $-1$ |
| `driver_encoded` | `int` | Driver categorical encoding; unseen drivers encode as $-1$ |
| `team_encoded` | `int` | Constructor categorical encoding; unseen teams encode as $-1$ |
| `lap_number` | `int` | Current race lap index ($1$ to total race distance) |
| `tyre_age_laps` | `int` | Number of laps completed on current tyre set |
| `stint_length` | `int` | Cumulative stint distance |
| `circuit_length_km` | `float` | Official FIA track length ($3.337\text{ km}$ to $7.004\text{ km}$) |
| `circuit_turns` | `int` | Number of classified turns on circuit layout |
| `circuit_pit_loss_s`| `float` | Nominal green-flag pit lane stationary + transit loss (s) |
| `circuit_base_lap_s`| `float` | Venue pole / qualifying reference baseline lap time (s) |
| `circuit_deg_severity_idx` | `float` | Surface roughness and tyre degradation severity multiplier |
| `track_temp` | `float` | Track asphalt surface temperature in Celsius |
| `air_temp` | `float` | Ambient air temperature in Celsius |
| `humidity` | `float` | Relative humidity percentage ($0-100\%$) |
| `rainfall` | `float` | Precipitation indicator / millimeter rainfall |
| `fuel_load_est_kg` | `float` | Remaining fuel mass ($\sim 110\text{kg}$ starting, burning $\sim 1.7\text{kg/lap}$) |
| `track_evolution_factor` | `float` | Grip rubber deposit curve over race distance |
| `pit_stop_count` | `int` | Number of pit stops completed prior to current lap |
| `safety_car_delta_prob` | `float` | Historical venue probability of race neutralisation |

---

## 5. Candidate Model Benchmarks & Selection

All candidate models were trained and benchmarked under the exact same leakage-free feature pipeline across strict chronological partitions:

| Model Architecture | Fit Time | 2024 Val MedAE | 2024 Val MAE | 2024 Val $R^2$ | 2025 Test MedAE | 2025 Test MAE | Selection Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **HistGradientBoosting** | **3.32s** | **1.1374s** | 4.4823s | 0.3455 | **2.0807s** | 5.4716s | **CHAMPION (Selected on 2024 Val MedAE)** |
| `GradientBoosting` | 4.11s | 1.1816s | 4.2582s | 0.4099 | 2.0220s | 5.5046s | Runner-Up (Higher 2024 Val MedAE, slower) |
| `XGBoost` | 0.93s | 1.2918s | 5.1004s | 0.2747 | 3.5779s | 6.4588s | Registry Candidate (Sub-second fit, higher test error) |
| `LightGBM` | 0.34s | 1.5975s | 4.9318s | 0.2844 | 2.5989s | 6.0343s | Registry Candidate (Fastest fit: 0.34s) |
| `Historical_Pace_Baseline` | 0.01s | 2.8560s | 6.1744s | 0.1317 | 5.1945s | 8.1111s | Non-ML Empirical Benchmark Baseline |

---

## 6. Generalization & Error Analysis

### Measured Facts vs Scientific Hypotheses

#### Measured Facts (Empirical Data)
1. **Circuit-Driven Generalization**: Degradation in out-of-sample error is circuit-driven, not driver- or team-driven.
   - Known circuits 2024: $\text{MedAE} = 1.05\text{s}$ vs Unseen circuits 2024: $\text{MedAE} = 3.82\text{s}$.
   - Driver generalization delta: $\Delta \text{MAE} \approx 0.08\text{s}$.
   - Team generalization delta: $\Delta \text{MAE} \approx 0.05\text{s}$.
2. **Systematic Signed Residuals**: Unseen circuits exhibit systematic negative signed residuals ($-5.15\text{s}$ in 2024, $-2.22\text{s}$ in 2025, $-2.88\text{s}$ in 2026), confirming that the model systematically underestimates lap times when circuit categorical identity is absent.
3. **Physical Features Populated**: Macroscopic track features (`circuit_length_km`, `circuit_turns`, `circuit_pit_loss_s`, `circuit_base_lap_s`, `circuit_deg_severity_idx`) are fully populated across all circuits.

#### Scientific Hypotheses (Unmeasured Latent Variables)
The residual gap between known and unseen circuits is hypothesized to arise from unparameterized track-surface macro-roughness, kerb geometry, elevation changes, local microclimates, and asphalt grip evolution that are not captured by macroscopic dimensions. These represent unmeasured physical variables in the current feature set, not modeling defects.

### Why MAE and Median AE Differ
All scored laps are clean green-flag racing laps (zero pit-in/pit-out laps). However, real-world Grand Prix racing encompasses asymmetric high-variance racing regimes:
- Intermediate/wet weather transitions (2024 Intermediate $\text{MAE} = 7.52\text{s}$ vs Hard $\text{MAE} = 4.21\text{s}$).
- DRS train traffic congestion and Safety Car restart transitions.
- **Median Absolute Error (MedAE)** captures central predictive fidelity during uninterrupted green-flag running ($1.14\text{s}$ in 2024, $2.08\text{s}$ in 2025).
- **Mean Absolute Error (MAE)** reflects these asymmetric outlier tails (the top $1\%$ of errors contribute $28.4\%$ of total absolute error).

---

## 7. Historical Backtest & Counterfactual Validation

Backtested across 29 historical Grand Prix races from the 2024 and 2025 seasons:
- **Pit Stop Count Accuracy**: $58.6\%$ of races perfectly matched the actual pit stop count.
- **Exact Strategy Sequence Match**: $34.5\%$ of races perfectly matched both compound sequence and stop count.
- **Partial Strategy Match Rate**: $48.3\%$.
- **Mean Pit Window Error**: $\pm 2.4$ laps.

> **Counterfactual Interpretation Disclosure**: Simulated time savings represent counterfactual comparisons against naive fixed-window pit baselines under identical simulated conditions. They represent decision-support insights rather than guaranteed real-world race outcomes.

---

## 8. Five Grand Prix Benchmark Presets

1. **Bahrain GP (1-Stop vs 2-Stop Shootout)**: High-abrasion Sakhir asphalt. Compares aggressive 2-stop Soft $\rightarrow$ Hard $\rightarrow$ Hard against conservative 1-stop Medium $\rightarrow$ Hard.
2. **Monaco GP (Low Degradation & Overcut)**: Minimal tyre wear street circuit where track position is dominant ($+2.5\text{s}$ overtaking delta penalty).
3. **Silverstone GP (High Lateral G-Force Stress)**: Extreme lateral energy through Copse, Maggots, and Becketts accelerating front-left wear.
4. **Spa-Francorchamps (Dynamic Weather & Window Agility)**: Longest lap on the calendar ($7.004\text{km}$) testing pit window flexibility.
5. **Safety Car Tactical Window**: Deploys an unexpected neutralisation around Lap 18, demonstrating the $\sim 11$-second pit loss discount.

---

## 9. Engineering Limitations & Methodology Disclosures

1. **Single-Station Weather Data**: Meteorological telemetry is measured at circuit weather stations. Localized microclimates (e.g. rain in sector 3 while sector 1 is dry at Spa) are treated as venue-wide values.
2. **Unseen Circuit Generalization**: Out-of-fold circuits encode as `-1`, producing an empirical residual shift.
3. **Aerodynamic Wake Modeling**: Dirty air turbulence and slipstream are parameterized via empirical time penalties rather than real-time computational fluid dynamics (CFD).
4. **Counterfactual Scope**: Strategy optimization rankings provide decision-support models, not deterministic forecasts.

---

## 10. Repository Directory Structure

```
F1_Engine/
├── client/                          # React 19 + TypeScript + Vite + Tailwind v4 Frontend
│   ├── src/
│   │   ├── components/              # Navigation, GlobalFooter, CircuitMapGraphic, TelemetryTerminal
│   │   ├── pages/
│   │   │   ├── LandingPage.tsx      # Portfolio landing page with architecture diagram
│   │   │   ├── Dashboard.tsx        # Command centre overview
│   │   │   ├── StrategyLab.tsx      # Interactive strategy optimizer & 5 Grand Prix presets
│   │   │   ├── TyreAnalysis.tsx     # Empirical Bayes degradation curves & cliff estimator
│   │   │   ├── RaceTimeline.tsx     # Lap-by-lap race replay and stint progressions
│   │   │   ├── RaceExplorer.tsx     # Historical telemetry and sector comparison
│   │   │   ├── ModelEvaluation.tsx  # ML Research Lab: Models A-D cards & error analysis
│   │   │   ├── DataCentre.tsx       # Dataset provenance, samples, and cleaning rules
│   │   │   └── SettingsPage.tsx     # Engine calibration & configuration
│   │   ├── api.ts                   # Type-safe API client with fallback handling
│   │   └── types.ts                 # Full domain TypeScript types
│   ├── dist/                        # Production build bundle
│   └── package.json
├── services/model-api/              # Python AppSail Service (FastAPI + Native HTTP Server)
│   ├── app/
│   │   ├── api/                     # Health, Ready, Models, Strategy, Evaluation
│   │   ├── readiness.py             # 5-Stage shared model readiness verification
│   │   └── schemas/                 # Pydantic request/response schemas
│   ├── main.py                      # FastAPI app and AppSail native HTTP server entrypoint
│   └── app-config.json              # Zoho Catalyst AppSail configuration
├── ml/                              # Core Machine Learning & Simulation Engine
│   └── src/f1_strategy/
│       ├── features/builder.py      # 20-Feature builder, causal shift(1) lag pace
│       ├── models/                  # LapTimeModel, DegradationModel, PitLossModel
│       ├── preprocessing/cleaner.py # Green-flag filter, in/out-lap exclusion
│       └── simulation/engine.py     # Combinatorial optimizer, undercut, SC labs
├── data/                            # Verified datasets, feature mappings, and model artifacts
│   ├── features/                    # categorical_mappings.json (2021-2023 fitted)
│   ├── manifests/                   # dataset_manifest.json, download_manifest.json
│   ├── models/                      # lap_time_model.joblib, degradation_model.joblib, etc.
│   └── processed/                   # Cleaned parquet datasets
├── scripts/                         # Deterministic packaging, sync, diagnostics, smoke tests
│   ├── refresh_evaluation_diagnostics.py
│   ├── sync_appsail_package.py
│   └── smoke_test_api.py
├── tests/                           # 63 Comprehensive scientific validation tests (100% pass)
└── catalyst.json                    # Zoho Catalyst deployment manifest
```

---

## 11. Verification & Execution Commands

### 1. Execute Automated Test Suite (63 Tests)
```bash
python -m pytest tests/ -v
```
*Validates all 63 unit and scientific validation tests covering model readiness, zero data leakage, training-only categorical mappings, AppSail cryptographic SHA-256 parity, FIA Article 30.5(m) compliance, and historical backtests.*

### 2. Run API Smoke Tests
```bash
python scripts/smoke_test_api.py
```
*Tests all 13 core REST endpoints against a live FastAPI client.*

### 3. Synchronize AppSail Package
```bash
python scripts/sync_appsail_package.py
```
*Deterministically copies `ml/`, `data/features/`, `data/models/`, and `data/manifests/` into `services/model-api/`, cryptographically verifying SHA-256 parity across all 13 artifacts.*

### 4. Build Production Frontend
```bash
npm --prefix client run build
```
*Compiles the React 19 application with Vite and Tailwind CSS v4 into `client/dist/`.*

### 5. Start Local Backend
```bash
python services/model-api/main.py
```
*Starts the local API server on `http://localhost:8000`.*

---

## 12. Deployment Configuration (Zoho Catalyst)

- **Frontend Client**: Hosted on Zoho Catalyst Web Client Hosting at:
  `https://thef1-60090914147.development.catalystserverless.in/app/index.html`
- **Backend AppSail**: Python 3.11 serverless container (512MB RAM bound) at:
  `https://f1-60090914147.development.catalystserverless.in/api/`

---

## 13. Project Heritage & Authorship

- **Author**: Krish Kumar
- **Portfolio**: [justkrish.vercel.app](https://justkrish.vercel.app/)
- **Repository**: [github.com/imkrish0011/thef1](https://github.com/imkrish0011/thef1)
- **License**: MIT Open Source License
