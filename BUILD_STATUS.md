# PITSTRAT.AI — SYSTEM BUILD & VERIFICATION STATUS REPORT

**Status**: DEVELOPMENT READY — HARDENING CHECKS PASS
**Date**: 2026-11-02
**Target Environment**: Zoho Catalyst AppSail (Python 3.11 Serverless, 1GB RAM) & Catalyst Web Client Hosting (React 19 + TypeScript + Vite)

---

## 1. Automated Test Suite Verification

- **Total Test Cases**: 78
- **Passed**: 78 (100% Pass Rate)
- **Failed**: 0
- **Duration**: 289.26 seconds
- **Command**: `python -m pytest -q`

### Test Suite Breakdown:
1. **API and model tests**:
   - Health check (`/health`) and Readiness check (`/ready`)
   - 5-stage dependency container and artifact loading
   - REST API contracts for `/api/circuits`, `/api/drivers`, `/api/events`, `/api/data/timeline`, `/api/data/quality`
   - Strategy simulation routes (`/api/strategy/simulate`, `/api/strategy/evaluate-custom`, `/api/strategy/undercut`, `/api/strategy/safety-car`)
   - Lap-time prediction bounds and prediction intervals ($P_{10}, P_{50}, P_{90}$)
   - Degradation curve generation across all 5 compounds
2. **Scientific and hardening tests**:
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
- **Build Tool**: Vite v8.3.5 / TypeScript 7.0.2
- **Build Duration**: 3.75 seconds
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
- **Integrity status**: Backend data-quality verification returns `HEALTHY` only after manifest, exclusion audit, dataset counts, checksums, and model compatibility checks pass. Historical event/lap endpoints return `UNAVAILABLE` rather than synthetic records.
- **Authoritative Dataset Metrics**:
  - Total Clean Green-Flag Laps: **53,087**
  - Total Authentic Pit Stops: **1,858**
  - Total Authentic Stints: **1,723**
- **Model Partition Evaluation Metrics (Authoritative)**:
  - 2021–2023 Train: MAE 1.0823s · MedAE 0.4225s · $R^2 = 0.9585$ ($n=13,412$)
   - Current v2.3.0 / 2024 Validation: MAE 4.4493s · MedAE 1.0935s · $R^2 = 0.3345$ ($n=10,286$)
   - Current v2.3.0 / 2025 Held-Out Test: MAE 5.5181s · MedAE 1.7416s · $R^2 = 0.5371$ ($n=19,951$)
   - Current v2.3.0 / 2026 Forward Test: MAE 4.8840s · MedAE 1.5597s · $R^2 = 0.6097$ ($n=9,438$)
- **Prediction intervals**: `data/models/lap_time_calibration.json` contains empirical residual P10/P50/P90 quantiles. Assessment coverage is recorded on the 2025 partition; the artifact explicitly notes that a dedicated calibration partition was not available.
- **Data Provenance Taxonomy Enforced**:
  - `AUTHENTIC_HISTORICAL_DATA`
   - `LIVE_ML_MODEL`
   - `EMPIRICAL_MODEL`
   - `HEURISTIC_SIMULATION`
   - `MIXED`
  - `PHYSICAL_PRIOR`
  - `HEURISTIC_ESTIMATE`
  - `LOCAL_PHYSICS_FALLBACK`
  - `ILLUSTRATIVE_DEMO`
  - `UNAVAILABLE`

---

## 4. AppSail Service Parity

- **Packaging Sync Script**: `scripts/sync_appsail_package.py`
- **Artifact Parity**: SHA-256 verification confirms identical artifacts in `ml/` and `services/model-api/ml/`
- **Calibration artifact**: SHA-256 verified and packaged with AppSail model artifacts
- **Memory Footprint**: < 220MB RSS during peak inference (well within the 1024MB / 1GB AppSail limit)
- **Cold Boot Time**: < 1.2s container initialization

## 5. Final Hardening Limitations

- The current v2.3.0 deployed HistGradientBoosting artifact is not automatically replaced by the fresh benchmark winner. The current-feature benchmark selected `GradientBoosting` on 2024 validation MedAE (1.0312s vs 1.0935s), so champion selection requires an explicit review before changing production artifacts.
- Residual interval assessment on the 2025 held-out partition currently covers **68.904%** inside the nominal 80% P10–P90 interval. The result is exposed honestly; it is not described as an 80%-coverage interval.
- A dedicated calibration partition was not available in the existing train/validation/test protocol; the artifact records that 2024 was also used for champion selection.
- Live Zoho Catalyst deployment was not independently contacted from this workspace. Local AppSail packaging and parity were verified only.
