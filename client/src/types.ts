// Core TypeScript types for F1 Pit Strategy AI

export type DataProvenance =
  | 'AUTHENTIC_HISTORICAL_DATA'
  | 'LIVE_ML_MODEL'
  | 'LIVE_BACKEND_MODEL'
  | 'EMPIRICAL_MODEL'
  | 'HEURISTIC_SIMULATION'
  | 'MIXED'
  | 'PHYSICAL_PRIOR'
  | 'HEURISTIC_ESTIMATE'
  | 'LOCAL_PHYSICS_FALLBACK'
  | 'ILLUSTRATIVE_DEMO'
  | 'UNAVAILABLE';

export type CalculationProvenance =
  | 'LIVE_ML_MODEL'
  | 'EMPIRICAL_MODEL'
  | 'HEURISTIC_SIMULATION'
  | 'ILLUSTRATIVE_DEMO'
  | 'MIXED'
  | 'UNAVAILABLE'
  | string;

export interface Circuit {
  id: string;
  name: string;
  location: string;
  country: string;
  total_laps: number;
  pit_loss_green: number;
  pit_loss_sc: number;
  base_laptime: number;
  overtake_difficulty: string;
  degradation_severity: string;
  latitude: number;
  longitude: number;
}

export interface Driver {
  code: string;
  number: string;
  name: string;
  team: string;
}

export interface StintPlan {
  compound: string;
  laps: number;
  start_lap: number;
  end_lap: number;
  tyre_age_start: number;
}

export interface StrategyAlternative {
  id: string;
  name: string;
  rank: number;
  is_recommended: boolean;
  stops: number;
  stints: StintPlan[];
  pit_laps: number[];
  total_time_s: number;
  formatted_total_time: string;
  time_delta_to_leader_s: number;
  fuel_corrected_pace_avg: number;
  pit_window_optimal: [number, number];
  risk_level: 'Low' | 'Medium' | 'High' | 'Very High';
  explanation: string;
  is_ml_powered?: boolean;
  is_offline_fallback?: boolean;
  model_provenance?: string;
  model_version?: string;
  fallback_reason?: string | null;
  prediction_source?: string;
  components_provenance?: Record<string, string>;
  clean_total_time_s?: number;
  expected_sc_discount_s?: number;
  sc_scenario_time_s?: number;
  sc_type?: string;
  candidates_evaluated?: number;
  search_resolution_laps?: number;
  search_method?: string;
  coarse_grid_step_laps?: number;
  local_refinement_step_laps?: number;
  local_refinement_radius_laps?: number;
  is_exhaustive?: boolean;
  search_runtime_ms?: number;
  data_provenance?: DataProvenance;
  uncertainty_delta_s?: number;
  provenance?: CalculationProvenance;
  lap_records?: Array<Record<string, any>>;
}

export interface SimulateResponse {
  circuit_id: string;
  circuit_name: string;
  total_laps: number;
  driver: string;
  team?: string;
  season?: number;
  reg_era?: string;
  weather: string;
  track_temp: number;
  sc_probability?: number;
  sc_type?: string;
  sc_model?: string;
  sc_model_provenance?: string;
  strategies: StrategyAlternative[];
  optimal_pit_window: [number, number];
  recommended_strategy_id: string;
  candidates_evaluated?: number;
  search_resolution_laps?: number;
  search_method?: string;
  coarse_grid_step_laps?: number;
  local_refinement_step_laps?: number;
  local_refinement_radius_laps?: number;
  is_exhaustive?: boolean;
  search_runtime_ms?: number;
  is_ml_prediction?: boolean;
  is_offline_fallback?: boolean;
  model_provenance?: string;
  model_version?: string;
  fallback_reason?: string | null;
  prediction_source?: string;
  provenance?: string;
  data_provenance?: DataProvenance;
  components_provenance?: Record<string, string>;
  weather_source?: string;
  is_weather_imputed?: boolean;
  weather_confidence?: number;
  calibration_status?: string;
  calibration_sample_count?: number;
}

export interface DegradationPoint {
  tyre_age: number;
  pace_delta_s: number;
  wear_loss_s: number;
  grip_percentage: number;
  is_cliff: boolean;
  provenance?: string;
  data_provenance?: DataProvenance;
  is_offline_fallback?: boolean;
}

export interface ModelInfo {
  id: string;
  name: string;
  type: string;
  status: string;
  version: string;
  metrics: Record<string, any> | null;
}

export interface IngestionStatus {
  total_events_recorded: number;
  successful_events: number;
  failed_events: number;
  sources: Record<string, { status: string; events_count?: number }>;
  last_updated?: string;
  connectivity?: Record<string, { status: string; last_successful_connection?: string; last_failed_connection?: string; error?: string }>;
}

export interface DataQuality {
  status: 'HEALTHY' | 'DEGRADED' | 'UNAVAILABLE' | string;
  manifest_verified: boolean;
  manifest_version?: string;
  sample_counts?: {
    total_clean_green_laps?: number;
    total_authentic_pit_stops?: number;
    total_tyre_stints?: number;
    seasons_covered?: number[];
  };
  chronological_partitions?: Record<string, {
    purpose?: string;
    seasons?: number[];
    laps?: number;
    percentage?: number;
    [key: string]: unknown;
  }>;
  provenance?: string;
  detail?: string;
  audit_status?: string;
  excluded_record_counts?: Record<string, number | null | undefined>;
  actual_counts?: Record<string, unknown>;
  checksum_verification?: Record<string, unknown>;
  model_compatibility?: { compatible: boolean; reasons?: string[] };
  failure_reasons?: string[];
  verification_timestamp?: string;
}

export interface LapTiming {
  lap_number: number;
  driver: string;
  lap_time_s: number | null;
  stint: number;
  compound: string;
  tyre_life: number | null;
  track_status: string;
  is_pit_in_lap: boolean;
  is_pit_out_lap: boolean;
  is_safety_car?: boolean;
  is_vsc?: boolean;
  provenance?: string;
  data_provenance?: DataProvenance;
}

export interface CustomStintInput {
  compound: string;
  laps: number;
  tyre_age_start?: number;
}

export interface CustomStrategyRequest {
  circuit_id: string;
  driver?: string;
  team?: string;
  season?: number;
  weather?: string;
  track_temp?: number;
  total_laps?: number;
  custom_stints: CustomStintInput[];
  traffic_penalty?: number;
}

export interface CustomStrategyResponse {
  circuit_id: string;
  driver: string;
  total_laps: number;
  is_fia_compliant: boolean;
  fia_validation_message: string;
  total_time_s: number;
  formatted_total_time: string;
  fuel_corrected_pace_avg: number;
  stops: number;
  stints: Array<{
    stint_num: number;
    compound: string;
    laps: number;
    start_lap: number;
    end_lap: number;
  }>;
  is_ml_prediction: boolean;
  provenance: string;
  data_provenance?: DataProvenance;
  components_provenance?: Record<string, CalculationProvenance>;
  lap_records?: Array<Record<string, any>>;
  calculation_status?: string;
}
