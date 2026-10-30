# F1 Pit Strategy AI — Engineering & System Audit Status

## Current Status: STAGE 5 COMPLETE — SCIENTIFIC INTEGRITY, SEARCH COMPLETENESS & PRODUCTION HARDENING (100% TEST PASSING - 28/28 TESTS)
- **Application**: Formula 1 Pit Strategy AI Engine (Stage 5: Scientific Integrity, Search Completeness & Production Hardening)
- **Web Client URL**: `https://thef1-60090914147.development.catalystserverless.in/app/index.html`
- **AppSail API URL**: `https://f1-strategy-api-50047281216.development.catalystappsail.in/api`
- **Zoho Catalyst Project**: `theF1` (Org: `60090914147`, Project ID: `81667000000064002`)
- **Catalyst QuickML Endpoint**: `https://api.catalyst.zoho.in/quickml/v1/project/81667000000064002/endpoints/predict`
- **QuickML Secret Management (P0)**: Strictly configured via environment variable `QUICKML_ENDPOINT_KEY`. **Security Advisory**: The previously exposed key in repo history (`51ced9c04db345ac...`) must be immediately revoked and rotated in the Zoho Catalyst console. Zero credentials remain in source code, configuration templates, or API responses.
- **Audit Certification**: Stage 5 scientific upgrade fully executed and verified. The strategy engine features full combinatorial sequence search with coarse-to-fine 1-lap refinement, empirical 3-phase Safety Car deployment distribution, strictly causal pre-race historical backtesting without lookahead bias, bipartite pit stop matching with explicit unmatched penalties, normalized Levenshtein sequence similarity, transparent frontend fallbacks (`DEMO_PHYSICS_FALLBACK`), and 100% test pass rate across 28 automated tests.
- **Last Verified**: 2026-10-30

---

## 1. P0 — QuickML Credential Security & Revocation

- **Hardcoded Secret Elimination**: Completely purged the hardcoded default `51ced9c04db345ac...` from `services/model-api/app/api/models.py`, `catalyst_quickml_config.json`, and `client/src/pages/SettingsPage.tsx`.
- **Environment Variable Isolation**: The key is read exclusively from `os.getenv("QUICKML_ENDPOINT_KEY", "").strip()`.
- **Safe Fallback**: When the key is missing or unset, the API falls back cleanly to the local champion model without raising exceptions, printing secrets to logs, or failing unhandled.
- **Zero Log/Leak Surface**: Exception handlers do not print or return request headers or response payloads containing credential tokens.
- **Revocation Notice**: The exposed key has been documented for immediate revocation and regeneration in the Zoho Catalyst QuickML project console.

---

## 2. P1 — Strictly Causal Historical Driver Selection & Conditions

- **Pre-Race Selection Rule**: Driver selection in `scripts/generate_evaluation_summary.py` uses strictly pre-race starting grid pole position (`grid_position == 1`) extracted from `data/raw/fastf1/{season}_R{round:02d}/results.json`. Zero future lookahead into race finish, lap 1 performance, or race completion percentage.
- **Causal Race Exclusion**: If a selected pole-sitter has incomplete telemetry or retired with 0 pit stops, the race is explicitly recorded in `excluded_races` with the authentic physical reason rather than swapping drivers using post-race knowledge:
  - *2024 Round 3 (Australian GP)*: Pole-sitter Max Verstappen retired on lap 3 with a rear-right brake fire and recorded 0 pit stops. Correctly recorded in `excluded_races` (`"Selected driver (pole-sitter VER) retired on lap 3 with 0 pit stops recorded in telemetry"`).
  - *Total Available Races*: 30 (2024: 10, 2025: 20)
  - *Causally Evaluated Races*: 29
  - *Excluded Races*: 1
- **Authentic Session Conditions**: Extracted session `track_temp` (34.0°C) and `rainfall` (`DRY` / `WET`) directly from authentic session `weather.json` and passed into both the dynamic strategy optimizer and the counterfactual baseline simulations.

---

## 3. P2 — Redesigned Historical Strategy Backtest Metrics

Historical backtesting replaces naive boolean matches with scientifically defensible metrics across 29 authentic Grand Prix events:

| Metric | Measured Value | Denominator / Base | Definition & Scientific Criteria |
| :--- | :--- | :--- | :--- |
| **Exact Strategy Match Rate** | **24.1%** | **7 / 29 races** | Identical number of stops AND identical compound sequence. |
| **Partial Strategy Match Rate** | **62.1%** | **18 / 29 races** | Stop count difference $\le 1$ AND normalized Levenshtein sequence similarity $\ge 0.67$. Rejects matching 1 incidental compound. |
| **Stop Count Accuracy** | **55.2%** | **16 / 29 races** | Percentage of races where recommended stop count exactly matches observed stop count. |
| **Pit Window Matched MAE** | **8.76 laps** | Matched stops | Mean absolute error between actual pit stops and predicted pit stops across optimal bipartite pairs. |
| **Bipartite Penalized Pit MAE** | **12.95 laps** | All stops + penalty | Bipartite minimum-weight matching with explicit 15-lap penalty for each unmatched stop. |
| **Pit Window Hit Rate ($\pm 3$ laps)** | **24.5%** | **13 / 53 pit stops** | Percentage of actual pit stops where a model-recommended stop fell within $\pm 3$ laps. |
| **Simulated Improvement vs Fixed Baseline** | **+25.86s** (Median: **+10.09s**) | 29 races | Unclamped time saved vs identical-stop naive fixed-stint baseline under identical weather and track conditions. |
| **Simulated Delta vs Observed Actual Strategy** | **+50.88s** (Median: **+27.87s**) | 29 races | Simulated race time delta when evaluating the driver's authentic observed strategy under identical simulation conditions. |

---

## 4. P3 — Search Completeness & Valid Stint Constraints

- **Zero Truncation**: Removed the artificial `potential_sequences[:4]` restriction in `ml/src/f1_strategy/simulation/engine.py`. The optimizer evaluates every legal compound combination (all 26+ permutations).
- **Physical Stint Bounding**: Enforced valid stint length constraints from the tyre degradation model ($4 \le \text{stint} \le \min(\text{max\_usable\_life}, 0.40 \times N)$). Infeasible combinations are pruned before simulation.
- **Coarse-to-Fine Optimization**:
  - Coarse pass: 4-lap grid search across all legal sequences.
  - Fine pass: 1-lap local refinement ($\pm 1$ lap) around the optimal pit lap window.
- **Deduplicated Candidates**: Candidate plans are deduplicated by strategy identity (`cand_id`).
- **Metadata Reporting**: Every simulation response records `candidates_evaluated` (e.g. 24–36) and `search_resolution_laps: 1.0`.

---

## 5. P4 — Empirical Safety Car Deployment Distribution

- **3-Phase Empirical Lap Distribution $f_{\text{sc}}(l)$**:
  - Phase 1 (Laps 1–3): Opening lap chaos and collision peak ($f_{\text{sc}} \approx 0.083$ per lap).
  - Phase 2 (Laps 4–15): Settled early racing phase ($f_{\text{sc}} \approx 0.0045$ per lap).
  - Phase 3 (Laps 16 to $N-3$): Mid-race pit cycle and fatigue window ($f_{\text{sc}} \approx 0.0217$ per lap).
  - Final 3 laps: Race ending under green ($f_{\text{sc}} = 0.0$).
  - Bounded normalization: $\sum_{l=1}^N f_{\text{sc}}(l) = 1.0$.
- **Expected Value Discount**:
  $$\text{expected\_sc\_discount} = p_{\text{sc}} \times (T_{\text{pit,green}} - T_{\text{pit,sc}}) \times \sum_{p \in \text{pit\_laps}} \sum_{k=p-D+1}^p f_{\text{sc}}(k)$$
  Where $D$ is the Safety Car duration (default 4 laps).
- **Mathematical Bounds**:
  - $p_{\text{sc}} = 0.0 \implies \text{expected\_sc\_discount} = 0.0\text{s}$.
  - $0.0 < \text{expected\_sc\_discount} \le (T_{\text{pit,green}} - T_{\text{pit,sc}})$.

---

## 6. P5 & P6 — Generalization Integrity & Frontend Fallbacks

- **Root Cause Analysis of MAE vs Median AE**:
  - 2024 Validation: Median AE = **1.18s**, MAE = **5.64s** (28.18% laps on unseen circuits like China GP).
  - 2025 Held-Out Test: Median AE = **2.13s**, MAE = **6.36s** (53.01% laps on unseen circuits, 29.64% laps with rookie drivers).
  - High MAE is driven by positive residual outliers (+15s to +45s) from in/out pit deceleration, traffic, and wet/dry crossovers.
  - Missing metrics return `null` / `UNAVAILABLE`, never hardcoded numbers.
- **Frontend Fallback Transparency**:
  - When backend is unreachable, `fetchIngestionStatus` returns `total_events_recorded: 0, status: 'UNAVAILABLE', provenance: 'UNAVAILABLE'`.
  - Offline simulations in `simulateUndercut`, `simulateSafetyCar`, and `fetchDegradationCurve` are transparently tagged `DEMO_PHYSICS_FALLBACK` with `is_offline_fallback: true`.

---

## 7. P7 — Automated Scientific Regression Test Suite (28/28 Passing)

Executed via `python -m pytest tests/test_scientific_validation.py -v`:

1. `test_01`: Training mappings strictly fitted on 2021–2023 with zero test debutants.
2. `test_02`: AppSail cryptographic SHA-256 parity across all artifacts.
3. `test_03`: Fuel penalty consistency between batch training and single-row inference.
4. `test_04`: Driver, team, season, and regulation era reach the model.
5. `test_05`: Season 2026 regulation active aero encoding (`active_aero_2026 -> 2`).
6. `test_06`: `/api/predict/lap` structured response with all metadata.
7. `test_07`: QuickML fallback avoids dictionary arithmetic errors.
8. `test_08`: Frontend QuickML URL matches backend route.
9. `test_09`: Backtest matching compares compounds and stop counts.
10. `test_10`: Negative counterfactual savings remain negative (unclamped).
11. `test_11`: Failed simulations produce zero fabricated values.
12. `test_12`: Missing model mappings prevent false ML-ready status.
13. `test_13`: Stint lengths sum strictly to race distance.
14. `test_14`: Invalid stint counts or lap totals are rejected.
15. `test_15`: Dry race two-slick compound rule strictly enforced.
16. `test_16`: Blanket safety car discounting eliminated.
17. `test_17`: Live driver and team resolution for VER, HAM, and NOR.
18. `test_18`: Safety car probability is functional and affects rankings.
19. `test_19`: Safety car explicit window bounds strictly respected.
20. `test_20`: Historical backtest reconstructed from authentic telemetry with causal exclusions.
21. `test_21`: Model status endpoint readiness and non-fabricated metrics.
22. `test_22`: QuickML credential security with zero hardcoded keys.
23. `test_23`: Causal pre-race starting grid pole selection without lookahead.
24. `test_24`: Authentic weather and track temperature passed to optimizer.
25. `test_25`: Levenshtein sequence similarity rejects single coincidental compounds.
26. `test_26`: Pit stop bipartite matching penalizes unmatched stops (+15 laps).
27. `test_27`: Strategy search completeness with resolution and candidate metadata.
28. `test_28`: Empirical Safety Car deployment distribution and mathematical bounds.

---

## 8. P8 — Production Deployment Verification

Deployed via Zoho Catalyst CLI (`ks9875277@gmail.com`):
- **Web Client**: Deployed to `https://thef1-60090914147.development.catalystserverless.in/app/index.html` (HTTP 200).
- **AppSail Backend**: Deployed to `https://f1-strategy-api-50047281216.development.catalystappsail.in/api` (HTTP 200).
- **Live Verification**:
  - `/api/health`: 200 OK (`status: healthy`, `clean_samples_count: 53087`)
  - `/api/models/status`: 200 OK (`all_ready: True`, 2024 Val MAE: 5.6362s, MedAE: 1.1799s, 2025 Test MAE: 6.3574s, MedAE: 2.1305s)
  - `/api/ingestion/status`: 200 OK (`total_events_recorded: 176`)
  - `/api/evaluation/metrics`: 200 OK (`evaluated_races_count: 29`, Exact: 24.1%, Partial: 62.1%, Stop Count: 55.2%, Pit Window Hits: 24.5%)
  - `/api/strategy/simulate` (2026 Active Aero): 200 OK (`candidates_evaluated: 24`, `search_resolution_laps: 1.0`, optimal pit window: `[21, 24]`)
- **Package Footprint**: 1.15 MB (11 cryptographically verified artifacts, well within Catalyst 50MB and 512MB RAM bounds).
