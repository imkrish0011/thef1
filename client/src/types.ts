// Core TypeScript types for F1 Pit Strategy AI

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
  model_provenance?: string;
  clean_total_time_s?: number;
  expected_sc_discount_s?: number;
  sc_scenario_time_s?: number;
  sc_type?: string;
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
  is_offline_fallback?: boolean;
  provenance?: string;
}

export interface DegradationPoint {
  tyre_age: number;
  pace_delta_s: number;
  wear_loss_s: number;
  grip_percentage: number;
  is_cliff: boolean;
  provenance?: string;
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
}
