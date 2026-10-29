# F1 Pit Strategy AI - Data Dictionary

This document details the schema, data types, physical units, provenance sources, and missing value strategies for all historical and engineered features in the F1 Pit Strategy AI pipeline.

## 1. Raw & Ingested Session Data

| Field Name | Type | Units | Source | Description | Missing Value Handling |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `season` | `Integer` | Year | FastF1 / Jolpica | FIA Formula 1 Championship season (e.g. 2023, 2024). | Mandatory; record dropped if missing. |
| `round` | `Integer` | Ordinal | FastF1 / Jolpica | Round number within the championship calendar (1..24). | Mandatory; matched with official schedule. |
| `event_name` | `String` | Text | FastF1 | Official Grand Prix name (e.g., "Bahrain Grand Prix"). | Imputed from round number lookup. |
| `driver` | `String` | FIA Code | FastF1 | 3-letter uppercase driver code (e.g., "VER", "HAM", "NOR"). | Mandatory; uppercase trimmed. |
| `driver_number`| `String` | Number | FastF1 | Permanent racing driver number. | Imputed from driver code lookup. |
| `team` | `String` | Text | FastF1 | Constructor team name (e.g., "Red Bull Racing", "Ferrari"). | Inferred from driver season roster. |
| `lap_number` | `Integer` | Count | FastF1 | Official race lap counter starting at 1. | Mandatory; non-numeric dropped. |
| `lap_time_s` | `Float` | Seconds | FastF1 | Total duration of the completed lap. | Missing on in-complete laps or retirements; marked NaN. |
| `stint` | `Integer` | Count | FastF1 / OpenF1 | Monotonically increasing stint counter per driver (starts at 1). | Forward filled; incremented on pit stops. |
| `compound` | `String` | Category | FastF1 / Pirelli | Tyre compound: SOFT, MEDIUM, HARD, INTERMEDIATE, WET. | Normalized to standard names; marked UNKNOWN if unrecorded. |
| `tyre_life` | `Integer` | Laps | FastF1 | Total laps completed on the physical tyre set. | Derived from stint cumulative laps + starting tyre age. |
| `fresh_tyre` | `Boolean` | Flag | FastF1 | Indicates whether the tyre was brand new (scrubbed vs fresh). | Imputed as False if missing. |
| `track_status`| `String` | FIA Code | FastF1 | 1=Clear, 2=Yellow, 4=SC, 5=Red, 6=VSC, 7=VSC Ending. | Defaulted to "1" (Clear) if absent. |
| `is_accurate` | `Boolean` | Flag | FastF1 | FastF1 quality verification flag (uninterrupted timing line). | False if timing loop anomaly. |
| `pit_in_s` | `Float` | Seconds | FastF1 / OpenF1 | Timestamp when car crosses pit entry timing beam. | Null for normal racing laps. |
| `pit_out_s` | `Float` | Seconds | FastF1 / OpenF1 | Timestamp when car crosses pit exit timing beam. | Null for normal racing laps. |
| `sector1_s` | `Float` | Seconds | FastF1 | Micro-sector 1 duration in seconds. | Null if lap aborted or in-lap. |
| `sector2_s` | `Float` | Seconds | FastF1 | Micro-sector 2 duration in seconds. | Null if lap aborted. |
| `sector3_s` | `Float` | Seconds | FastF1 | Micro-sector 3 duration in seconds. | Null if pit-in lap. |

## 2. Weather & Environmental Data

| Field Name | Type | Units | Source | Description | Missing Value Handling |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `air_temp` | `Float` | °C | FastF1 / Open-Meteo | Ambient air temperature at circuit. | Linear interpolation across nearest session timestamps. |
| `track_temp`| `Float` | °C | FastF1 | Track surface temperature measured by infrared sensors. | Linear interpolation; estimated from air temp if unavailable. |
| `humidity` | `Float` | % | FastF1 / Open-Meteo | Relative humidity percentage (0-100%). | Median filled per session. |
| `pressure` | `Float` | mbar / hPa | FastF1 / Open-Meteo | Atmospheric air pressure. | Constant barometric baseline per circuit elevation. |
| `rainfall` | `Boolean` | Flag | FastF1 / Open-Meteo | Active precipitation detected on circuit. | False if missing. |
| `wind_speed`| `Float` | m/s | FastF1 / Open-Meteo | Wind velocity at meteorological station. | Interpolated across nearest recorded timestamps. |

## 3. Engineered Strategy & Modeling Features

| Field Name | Type | Units | Target | Description | Handling Rule |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `is_clean_green_lap` | `Boolean` | Flag | Model A, B | Laps under green flag conditions, accurate timing, non-pit. | Filter mask for pace and degradation regressions. |
| `clean_pace_rolling` | `Float` | Seconds | Model A | 3-lap rolling median pace under green flag conditions. | Backfilled and forward filled within stint. |
| `tyre_degradation_delta`| `Float` | Seconds/Lap | Model B | Pace delta relative to initial clean laps of the current stint. | Derived as `lap_time_s - base_stint_pace`. |
| `pit_stationary_loss_s`| `Float` | Seconds | Model C | Stationary tyre service duration (wheels on/off). | Empirical distribution centered around 2.8s. |
| `pit_lane_loss_s` | `Float` | Seconds | Model C | Total time lost traveling through pit-lane vs track speed. | Circuit-specific geometry benchmark adjusted for SC/VSC. |
| `remaining_race_laps` | `Integer` | Laps | Model D | Laps remaining until the chequered flag. | `total_circuit_laps - current_lap`. |
| `fuel_effect_s_per_lap`| `Float` | Seconds | Model A, D | Pace gain per lap as fuel burn decreases vehicle mass (~0.05-0.08 s/lap). | Track fuel burn sensitivity parameter. |
| `undercut_potential_s` | `Float` | Seconds | Model D | Projected net time delta against rival driver on older tyres. | Evaluated via simulated out-lap delta + compound delta. |
