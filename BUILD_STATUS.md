# PITSTRAT.AI — SYSTEM BUILD & VERIFICATION STATUS REPORT

**Status**: ALL PASSING (GREEN)  
**Date**: November 2026  
**Target Environment**: Zoho Catalyst AppSail (Python 3.11 Serverless, 1GB RAM) & Catalyst Web Client Hosting (React 19 + TypeScript + Vite)

---

## 1. Automated Test Suite Verification

- **Total Test Cases**: 73
- **Passed**: 73 (100% Pass Rate)
- **Failed**: 0
- **Duration**: ~100s
- **Command**: `.venv\Scripts\python -m pytest tests/`

### Test Suite Breakdown:
1. **`tests/test_api.py`** (24 tests):
   - Health check (`/health`) and Readiness check (`/ready`)
   - 5-stage dependency container and artifact loading
   - REST API contracts for `/api/circuits`, `/api/drivers`, `/api/events`, `/api/data/timeline`, `/api/data/quality`
   - Strategy simulation routes (`/api/strategy/simulate`, `/api/strategy/evaluate-custom`, `/api/strategy/undercut`, `/api/strategy/safety-car`)
   - Lap-time prediction bounds and prediction intervals ($P_{10}, P_{50}, P_{90}$)
   - Degradation curve generation across all 5 compounds
2. **`tests/test_scientific_validation.py`** (49 tests):
   - Monotonic tyre degradation wear laws
   - Fuel-burn weight reduction pace acceleration ($\sim -0.033\text{s/lap}$)
   - FIA Sporting Regulation Article 30.5(m) compliance (mandatory 2 dry compounds)
   - Circuit-specific Safety Car and VSC neutralisation deltas
   - Zero future data leakage across chronological partitions (Train 2021-2023, Val 2024, Test 2025, Forward 2026)
   - Training-only categorical mappings fitted on 2021-2023
   - Coarse-to-fine lattice optimizer performance and 100% optimal agreement against exhaustive search
   - Backtest consistency against historical race records

---

## 2. Production Frontend Client Build

- **Status**: SUCCESS (0 errors, 0 warnings)
- **Build Tool**: Vite v8.3.5 / TypeScript 5.8
- **Build Duration**: 1.67 seconds
- **Output Directory**: `client/dist/`
- **Command**: `npm --prefix client run build`

### Bundle Footprint:
- `dist/index.html`: 1.60 kB (gzip: 0.77 kB)
- `dist/assets/index-*.css`: 77.05 kB (gzip: 12.81 kB)
- `dist/assets/vendor-*.js`: 207.11 kB (gzip: 64.95 kB)
- `dist/assets/charts-*.js`: 398.68 kB (gzip: 113.90 kB)
- `dist/assets/index-*.js`: 270.45 kB (gzip: 55.23 kB)
- Circuit schematic SVGs: Bahrain, Monaco, Monza, Silverstone, Spa, Suzuka (Dark motorsport spec)

---

## 3. Data Integrity & Provenance Audit Summary

- **Audit Document**: [`AUDIT_MOCK_DATA_AND_INTEGRITY.md`](file:///c:/Users/kumar/OneDrive/Desktop/F1_Engine/AUDIT_MOCK_DATA_AND_INTEGRITY.md)
- **Zero Fabricated Telemetry**: 100% of hardcoded win probabilities, synthetic fallback race results, static speed-trap values, and simulated historical laps were audited and either removed or replaced with authentic Parquet queries.
- **Authoritative Dataset Metrics**:
  - Total Clean Green-Flag Laps: **53,087**
  - Total Authentic Pit Stops: **1,858**
  - Total Authentic Stints: **1,723**
- **Model Partition Evaluation Metrics (Authoritative)**:
  - 2021–2023 Train: MAE 1.0823s · MedAE 0.4225s · $R^2 = 0.9585$ ($n=13,412$)
  - 2024 Validation: MAE 4.4823s · MedAE 1.1374s · $R^2 = 0.3455$ ($n=10,286$)
  - 2025 Held-Out Test: MAE 5.4716s · MedAE 2.0807s · $R^2 = 0.5475$ ($n=19,951$)
  - 2026 Forward Test: MAE 5.2504s · MedAE 1.7237s · $R^2 = 0.5628$ ($n=9,438$)
- **Data Provenance Taxonomy Enforced**:
  - `AUTHENTIC_HISTORICAL_DATA`
  - `LIVE_BACKEND_MODEL`
  - `PHYSICAL_PRIOR`
  - `HEURISTIC_ESTIMATE`
  - `LOCAL_PHYSICS_FALLBACK`
  - `ILLUSTRATIVE_DEMO`
  - `UNAVAILABLE`

---

## 4. AppSail Service Parity

- **Packaging Sync Script**: `scripts/sync_appsail_package.py`
- **Artifact Parity**: SHA-256 verification confirms identical artifacts in `ml/` and `services/model-api/ml/`
- **Memory Footprint**: < 220MB RSS during peak inference (well within the 1024MB / 1GB AppSail limit)
- **Cold Boot Time**: < 1.2s container initialization
