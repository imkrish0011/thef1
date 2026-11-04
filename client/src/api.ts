import {
  Circuit,
  Driver,
  SimulateResponse,
  StrategyAlternative,
  ModelInfo,
  IngestionStatus,
  DataQuality,
  DegradationPoint,
  LapTiming,
  CustomStrategyRequest,
  CustomStrategyResponse
} from './types';

// Dynamic API Base URL with live Zoho Catalyst AppSail backend support and environment variable override
export const APPSAIL_API_URL = (import.meta.env.VITE_APPSAIL_API_URL as string) || 'https://f1-strategy-api-50047281216.development.catalystappsail.in/api';

export function isBackendConfigured(): boolean {
  if (typeof window !== 'undefined') {
    // 1. Explicit user override in LocalStorage
    const custom = localStorage.getItem('f1_api_base_url');
    if (custom && custom.trim().length > 0) return true;

    // 2. Explicit environment variable override
    const envUrl = import.meta.env.VITE_APPSAIL_API_URL;
    if (envUrl && typeof envUrl === 'string' && envUrl.trim().length > 0) return true;

    // 3. Local development server
    if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
      return true;
    }

    // 4. Live Zoho Catalyst deployment
    if (window.location.hostname.includes('catalystserverless.in')) {
      return Boolean(APPSAIL_API_URL && APPSAIL_API_URL.trim().length > 0);
    }
  }
  return false;
}

export function getApiBase(): string {
  if (typeof window !== 'undefined') {
    const custom = localStorage.getItem('f1_api_base_url');
    if (custom) return custom.replace(/\/+$/, '');

    const envUrl = import.meta.env.VITE_APPSAIL_API_URL;
    if (envUrl && typeof envUrl === 'string' && envUrl.trim()) {
      return envUrl.trim().replace(/\/+$/, '');
    }

    // In local development, use Vite proxy
    if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
      return '/api';
    }

    // When deployed on Zoho Catalyst Web Client Hosting
    if (window.location.hostname.includes('catalystserverless.in')) {
      return APPSAIL_API_URL;
    }
  }
  return APPSAIL_API_URL;
}

export function setApiBase(url: string) {
  if (typeof window !== 'undefined') {
    if (!url || url.trim() === '' || url.trim() === '/api') {
      localStorage.removeItem('f1_api_base_url');
    } else {
      localStorage.setItem('f1_api_base_url', url.trim().replace(/\/+$/, ''));
    }
  }
}

export function fetchWithTimeout(url: string, options: RequestInit = {}, timeoutMs: number = 4000): Promise<Response> {
  const controller = new AbortController();
  const tid = setTimeout(() => controller.abort(), timeoutMs);
  return fetch(url, { ...options, signal: options.signal || controller.signal })
    .finally(() => clearTimeout(tid));
}

export interface BackendStatus {
  reachable: boolean;
  ready: boolean;
  modelLoaded: boolean;
  allArtifactsLoaded?: boolean;
  source: 'LIVE_APPSAIL_ML' | 'BACKEND_WITHOUT_MODEL' | 'UNREACHABLE';
  detail?: string;
  loadedModels?: string[];
}

export async function checkBackendStatus(): Promise<BackendStatus> {
  const base = getApiBase();
  let healthResponse: Response;

  // 1. Probe reachability via /health with 3s timeout
  try {
    healthResponse = await fetchWithTimeout(`${base}/health`, {}, 3000);
  } catch {
    return {
      reachable: false,
      ready: false,
      modelLoaded: false,
      allArtifactsLoaded: false,
      source: 'UNREACHABLE',
      detail: 'Network connection failed: backend endpoint is unreachable.'
    };
  }

  if (!healthResponse.ok) {
    return {
      reachable: false,
      ready: false,
      modelLoaded: false,
      allArtifactsLoaded: false,
      source: 'UNREACHABLE',
      detail: `Health endpoint returned non-200 HTTP status: ${healthResponse.status}`
    };
  }

  // 2. Probe granular ML artifact readiness via /models/status
  try {
    const modelsResponse = await fetchWithTimeout(`${base}/models/status`, {}, 3000);
    if (modelsResponse.ok) {
      const data = await modelsResponse.json();
      const models = Array.isArray(data?.models) ? data.models : [];
      const lapModel = models.find((m: any) => m?.id === 'model_a_lap_time' || m?.id === 'model_a');
      const degModel = models.find((m: any) => m?.id === 'model_b_degradation' || m?.id === 'model_b');
      const pitModel = models.find((m: any) => m?.id === 'model_c_pit_loss' || m?.id === 'model_c');

      const lapReady = lapModel?.status === 'ready';
      const degReady = degModel?.status === 'ready';
      const pitReady = pitModel?.status === 'ready';
      const allArtifactsLoaded = Boolean(data?.all_ready === true && lapReady && degReady && pitReady);

      const loadedList: string[] = [];
      if (lapReady) loadedList.push('Model A (Lap Time)');
      if (degReady) loadedList.push('Model B (Degradation)');
      if (pitReady) loadedList.push('Model C (Pit Loss)');

      return {
        reachable: true,
        ready: allArtifactsLoaded,
        modelLoaded: Boolean(lapReady),
        allArtifactsLoaded,
        source: allArtifactsLoaded ? 'LIVE_APPSAIL_ML' : 'BACKEND_WITHOUT_MODEL',
        loadedModels: loadedList,
        detail: allArtifactsLoaded
          ? 'Backend is reachable and all ML artifacts are verified loaded.'
          : `Backend is reachable, but model artifacts are incomplete: ${loadedList.length}/3 ready.`
      };
    }
  } catch {
    // Fall through to /ready if /models/status fails
  }

  // 3. Fallback readiness check via /ready
  try {
    const readyResponse = await fetchWithTimeout(`${base}/ready`, {}, 3000);
    if (readyResponse.ok) {
      const data = await readyResponse.json();
      const ready = data?.status === 'ready';
      return {
        reachable: true,
        ready,
        modelLoaded: ready,
        allArtifactsLoaded: ready,
        source: ready ? 'LIVE_APPSAIL_ML' : 'BACKEND_WITHOUT_MODEL',
        detail: ready
          ? 'Backend reported ready status.'
          : 'Backend health check succeeded, but readiness check reported unready.'
      };
    }
  } catch {
    // Both model-status checks failed
  }

  return {
    reachable: true,
    ready: false,
    modelLoaded: false,
    allArtifactsLoaded: false,
    source: 'BACKEND_WITHOUT_MODEL',
    detail: 'Backend server is reachable, but model readiness could not be verified.'
  };
}

export async function checkBackendHealth(): Promise<boolean> {
  const status = await checkBackendStatus();
  return status.ready;
}


// ---------------------------------------------------------------------------
// Static Fallback Database (Matches Backend CIRCUIT_DATABASE Exactly)
// ---------------------------------------------------------------------------
const FALLBACK_CIRCUITS: Circuit[] = [
  { id: 'bahrain', name: 'Bahrain International Circuit', location: 'Sakhir', country: 'Bahrain', total_laps: 57, pit_loss_green: 24.2, pit_loss_sc: 14.5, base_laptime: 95.5, overtake_difficulty: 'medium', degradation_severity: 'high', latitude: 26.0325, longitude: 50.5106 },
  { id: 'jeddah', name: 'Jeddah Corniche Circuit', location: 'Jeddah', country: 'Saudi Arabia', total_laps: 50, pit_loss_green: 21.5, pit_loss_sc: 13.0, base_laptime: 92.5, overtake_difficulty: 'medium', degradation_severity: 'medium', latitude: 21.6319, longitude: 39.1044 },
  { id: 'melbourne', name: 'Albert Park Circuit', location: 'Melbourne', country: 'Australia', total_laps: 58, pit_loss_green: 21.0, pit_loss_sc: 12.5, base_laptime: 81.0, overtake_difficulty: 'hard', degradation_severity: 'medium', latitude: -37.8497, longitude: 144.968 },
  { id: 'suzuka', name: 'Suzuka International Racing Course', location: 'Suzuka', country: 'Japan', total_laps: 53, pit_loss_green: 23.0, pit_loss_sc: 14.0, base_laptime: 94.0, overtake_difficulty: 'hard', degradation_severity: 'high', latitude: 34.8431, longitude: 136.541 },
  { id: 'shanghai', name: 'Shanghai International Circuit', location: 'Shanghai', country: 'China', total_laps: 56, pit_loss_green: 22.8, pit_loss_sc: 13.8, base_laptime: 96.0, overtake_difficulty: 'medium', degradation_severity: 'high', latitude: 31.3389, longitude: 121.22 },
  { id: 'miami', name: 'Miami International Autodrome', location: 'Miami', country: 'USA', total_laps: 57, pit_loss_green: 22.5, pit_loss_sc: 13.5, base_laptime: 91.0, overtake_difficulty: 'medium', degradation_severity: 'medium', latitude: 25.9581, longitude: -80.2389 },
  { id: 'imola', name: 'Autodromo Enzo e Dino Ferrari', location: 'Imola', country: 'Italy', total_laps: 63, pit_loss_green: 26.5, pit_loss_sc: 16.0, base_laptime: 80.0, overtake_difficulty: 'hard', degradation_severity: 'medium', latitude: 44.3439, longitude: 11.7167 },
  { id: 'monaco', name: 'Circuit de Monaco', location: 'Monte Carlo', country: 'Monaco', total_laps: 78, pit_loss_green: 22.0, pit_loss_sc: 13.5, base_laptime: 74.0, overtake_difficulty: 'impossible', degradation_severity: 'very_low', latitude: 43.7347, longitude: 7.4206 },
  { id: 'montreal', name: 'Circuit Gilles Villeneuve', location: 'Montreal', country: 'Canada', total_laps: 70, pit_loss_green: 20.5, pit_loss_sc: 12.0, base_laptime: 75.0, overtake_difficulty: 'easy', degradation_severity: 'medium', latitude: 45.5, longitude: -73.5228 },
  { id: 'catalunya', name: 'Circuit de Barcelona-Catalunya', location: 'Montmeló', country: 'Spain', total_laps: 66, pit_loss_green: 23.5, pit_loss_sc: 14.5, base_laptime: 81.5, overtake_difficulty: 'medium', degradation_severity: 'high', latitude: 41.57, longitude: 2.2611 },
  { id: 'spielberg', name: 'Red Bull Ring', location: 'Spielberg', country: 'Austria', total_laps: 71, pit_loss_green: 21.0, pit_loss_sc: 12.5, base_laptime: 68.0, overtake_difficulty: 'easy', degradation_severity: 'medium', latitude: 47.2197, longitude: 14.7647 },
  { id: 'silverstone', name: 'Silverstone Circuit', location: 'Silverstone', country: 'UK', total_laps: 52, pit_loss_green: 21.8, pit_loss_sc: 13.0, base_laptime: 90.0, overtake_difficulty: 'medium', degradation_severity: 'high', latitude: 52.0786, longitude: -1.0169 },
  { id: 'hungaroring', name: 'Hungaroring', location: 'Mogyoród', country: 'Hungary', total_laps: 70, pit_loss_green: 22.5, pit_loss_sc: 13.5, base_laptime: 81.0, overtake_difficulty: 'hard', degradation_severity: 'high', latitude: 47.5789, longitude: 19.2486 },
  { id: 'spa', name: 'Circuit de Spa-Francorchamps', location: 'Stavelot', country: 'Belgium', total_laps: 44, pit_loss_green: 23.5, pit_loss_sc: 14.0, base_laptime: 107.0, overtake_difficulty: 'easy', degradation_severity: 'medium', latitude: 50.4372, longitude: 5.9714 },
  { id: 'zandvoort', name: 'Circuit Zandvoort', location: 'Zandvoort', country: 'Netherlands', total_laps: 72, pit_loss_green: 22.0, pit_loss_sc: 13.0, base_laptime: 73.0, overtake_difficulty: 'hard', degradation_severity: 'high', latitude: 52.3888, longitude: 4.5409 },
  { id: 'monza', name: 'Autodromo Nazionale Monza', location: 'Monza', country: 'Italy', total_laps: 53, pit_loss_green: 24.5, pit_loss_sc: 14.5, base_laptime: 82.5, overtake_difficulty: 'easy', degradation_severity: 'low', latitude: 45.6156, longitude: 9.2811 },
  { id: 'baku', name: 'Baku City Circuit', location: 'Baku', country: 'Azerbaijan', total_laps: 51, pit_loss_green: 23.0, pit_loss_sc: 14.0, base_laptime: 104.5, overtake_difficulty: 'easy', degradation_severity: 'low', latitude: 40.3725, longitude: 49.8533 },
  { id: 'singapore', name: 'Marina Bay Street Circuit', location: 'Singapore', country: 'Singapore', total_laps: 62, pit_loss_green: 28.0, pit_loss_sc: 18.0, base_laptime: 98.0, overtake_difficulty: 'hard', degradation_severity: 'medium', latitude: 1.2914, longitude: 103.864 },
  { id: 'austin', name: 'Circuit of the Americas', location: 'Austin', country: 'USA', total_laps: 56, pit_loss_green: 22.5, pit_loss_sc: 13.5, base_laptime: 97.0, overtake_difficulty: 'medium', degradation_severity: 'high', latitude: 30.1328, longitude: -97.6411 },
  { id: 'interlagos', name: 'Autódromo José Carlos Pace', location: 'São Paulo', country: 'Brazil', total_laps: 71, pit_loss_green: 22.0, pit_loss_sc: 13.0, base_laptime: 73.5, overtake_difficulty: 'easy', degradation_severity: 'high', latitude: -23.7036, longitude: -46.6997 },
  { id: 'yas_marina', name: 'Yas Marina Circuit', location: 'Abu Dhabi', country: 'UAE', total_laps: 58, pit_loss_green: 23.0, pit_loss_sc: 14.0, base_laptime: 88.0, overtake_difficulty: 'medium', degradation_severity: 'medium', latitude: 24.4672, longitude: 54.6031 }
];

const FALLBACK_DRIVERS: Driver[] = [
  { code: 'VER', number: '1', name: 'Max Verstappen', team: 'Red Bull Racing' },
  { code: 'PER', number: '11', name: 'Sergio Perez', team: 'Red Bull Racing' },
  { code: 'NOR', number: '4', name: 'Lando Norris', team: 'McLaren' },
  { code: 'PIA', number: '81', name: 'Oscar Piastri', team: 'McLaren' },
  { code: 'LEC', number: '16', name: 'Charles Leclerc', team: 'Ferrari' },
  { code: 'SAI', number: '55', name: 'Carlos Sainz', team: 'Ferrari' },
  { code: 'HAM', number: '44', name: 'Lewis Hamilton', team: 'Mercedes' },
  { code: 'RUS', number: '63', name: 'George Russell', team: 'Mercedes' },
  { code: 'ALO', number: '14', name: 'Fernando Alonso', team: 'Aston Martin' },
  { code: 'STR', number: '18', name: 'Lance Stroll', team: 'Aston Martin' },
  { code: 'TSU', number: '22', name: 'Yuki Tsunoda', team: 'RB' },
  { code: 'RIC', number: '3', name: 'Daniel Ricciardo', team: 'RB' },
  { code: 'HUL', number: '27', name: 'Nico Hülkenberg', team: 'Haas' },
  { code: 'MAG', number: '20', name: 'Kevin Magnussen', team: 'Haas' },
  { code: 'ALB', number: '23', name: 'Alexander Albon', team: 'Williams' },
  { code: 'COL', number: '43', name: 'Franco Colapinto', team: 'Williams' },
  { code: 'GAS', number: '10', name: 'Pierre Gasly', team: 'Alpine' },
  { code: 'OCO', number: '31', name: 'Esteban Ocon', team: 'Alpine' },
  { code: 'BOT', number: '77', name: 'Valtteri Bottas', team: 'Kick Sauber' },
  { code: 'ZHO', number: '24', name: 'Guanyu Zhou', team: 'Kick Sauber' }
];

export async function fetchCircuits(): Promise<Circuit[]> {
  if (!isBackendConfigured()) return FALLBACK_CIRCUITS;
  try {
    const res = await fetchWithTimeout(`${getApiBase()}/circuits`, {}, 4000);
    if (res.ok) {
      const data = await res.json();
      if (Array.isArray(data) && data.length > 0) {
        return data.map((c: any) => ({
          id: c.id || 'bahrain',
          name: c.name || 'Grand Prix Circuit',
          location: c.location || 'Circuit Location',
          country: c.country || 'Global',
          total_laps: Number(c.total_laps || 57),
          pit_loss_green: Number(c.pit_loss_green ?? c.pit_loss_green_s ?? 24.2),
          pit_loss_sc: Number(c.pit_loss_sc ?? c.pit_loss_sc_s ?? 14.5),
          base_laptime: Number(c.base_laptime ?? c.base_lap_s ?? 95.5),
          overtake_difficulty: c.overtake_difficulty || 'medium',
          degradation_severity: c.degradation_severity || 'high',
          latitude: Number(c.latitude || 0),
          longitude: Number(c.longitude || 0),
        }));
      }
    }
    return FALLBACK_CIRCUITS;
  } catch (err) {
    return FALLBACK_CIRCUITS;
  }
}

export async function fetchDrivers(): Promise<Driver[]> {
  if (!isBackendConfigured()) return FALLBACK_DRIVERS;
  try {
    const res = await fetchWithTimeout(`${getApiBase()}/drivers`, {}, 4000);
    if (res.ok) return await res.json();
    return FALLBACK_DRIVERS;
  } catch (err) {
    return FALLBACK_DRIVERS;
  }
}

export async function fetchModelsStatus(): Promise<{ models: ModelInfo[]; all_ready: boolean; provenance?: string }> {
  const fallback = {
    models: [
      { id: 'model_a', name: 'Model A: Lap-Time Predictor', type: 'HistGradientBoosting (Champion)', status: 'UNAVAILABLE', version: '2.2.0', metrics: null },
      { id: 'model_b', name: 'Model B: Compound Degradation', type: 'Empirical Bayes Hierarchical Shrinkage', status: 'UNAVAILABLE', version: '2.2.0', metrics: null },
      { id: 'model_c', name: 'Model C: Pit-Stop Loss', type: 'Transit & Stationary Distribution', status: 'UNAVAILABLE', version: '2.2.0', metrics: null },
      { id: 'model_d', name: 'Model D: Strategy Optimizer', type: 'Dynamic Multi-Stop Simulation Engine', status: 'UNAVAILABLE', version: '2.2.0', metrics: null }
    ],
    all_ready: false,
    provenance: 'UNAVAILABLE'
  };

  if (!isBackendConfigured()) return fallback;
  try {
    const res = await fetch(`${getApiBase()}/models/status`);
    if (res.ok) {
      const data = await res.json();
      data.provenance = data.provenance || (data.all_ready ? 'LIVE_APPSAIL_ML' : 'PARTIAL_OR_UNAVAILABLE');
      return data;
    }
    return fallback;
  } catch (err) {
    return fallback;
  }
}


export async function fetchDegradationCurve(
  compound: string,
  circuitId: string,
  trackTemp: number = 33.0
): Promise<DegradationPoint[]> {
  if (isBackendConfigured()) {
    try {
      const res = await fetch(`${getApiBase()}/models/degradation-curve?compound=${compound}&circuit_id=${circuitId}&track_temp=${trackTemp}`);
      if (res.ok) {
        const data = await res.json();
        const isOfflineFallback = typeof data.is_offline_fallback === 'boolean'
          ? data.is_offline_fallback
          : Boolean(
              data.is_ml === false ||
              data.prediction_source === 'PHYSICS_FALLBACK' ||
              data.provenance === 'PHYSICS_FALLBACK' ||
              data.provenance === 'DEMO_PHYSICS_FALLBACK'
            );
        return (data.data_points || []).map((p: any) => ({
          ...p,
          provenance: p.provenance || data.provenance || (isOfflineFallback ? 'DEMO_PHYSICS_FALLBACK' : 'LIVE_APPSAIL_ML'),
          is_offline_fallback: typeof p.is_offline_fallback === 'boolean'
            ? p.is_offline_fallback
            : isOfflineFallback
        }));
      }
    } catch (err) {
      // Fallback
    }
  }

  const points: DegradationPoint[] = [];
  const basePace = compound === 'SOFT' ? -0.85 : compound === 'MEDIUM' ? 0.0 : 0.75;
  const rate = compound === 'SOFT' ? 0.090 : compound === 'MEDIUM' ? 0.055 : 0.030;
  for (let i = 1; i <= 35; i++) {
    const wear = i * rate;
    points.push({
      tyre_age: i,
      pace_delta_s: parseFloat((basePace + wear).toFixed(3)),
      wear_loss_s: parseFloat(wear.toFixed(3)),
      grip_percentage: Math.max(55, parseFloat((100 - wear * 14).toFixed(1))),
      is_cliff: i > (compound === 'SOFT' ? 18 : 28),
      provenance: 'DEMO_PHYSICS_FALLBACK',
      is_offline_fallback: true
    });
  }
  return points;
}

export async function simulateStrategy(params: {
  circuit_id: string;
  total_laps?: number;
  driver: string;
  team?: string;
  season?: number;
  reg_era?: string;
  start_compound: string;
  available_compounds?: string[];
  weather: string;
  track_temp: number;
  sc_probability: number;
  traffic_penalty: number;
  sc_start_lap?: number;
  sc_end_lap?: number;
  sc_duration_laps?: number;
  sc_type?: string;
}): Promise<SimulateResponse> {
  if (isBackendConfigured()) {
    try {
      const res = await fetchWithTimeout(`${getApiBase()}/strategy/simulate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params)
      }, 5000);
      if (res.ok) {
        const data = await res.json();
        const isOfflineFallback = typeof data.is_offline_fallback === 'boolean'
          ? data.is_offline_fallback
          : Boolean(
              data.is_ml_prediction === false ||
              data.prediction_source === 'PHYSICS_FALLBACK' ||
              data.provenance === 'PHYSICS_FALLBACK' ||
              data.provenance === 'DEMO_PHYSICS_FALLBACK'
            );
        const prov = data.provenance || data.data_provenance || (isOfflineFallback ? 'LOCAL_PHYSICS_FALLBACK' : 'UNAVAILABLE');
        const enrichedStrategies = Array.isArray(data.strategies)
          ? data.strategies.map((s: any) => ({
              ...s,
              is_offline_fallback: typeof s.is_offline_fallback === 'boolean' ? s.is_offline_fallback : isOfflineFallback,
              is_ml_powered: typeof s.is_ml_powered === 'boolean' ? s.is_ml_powered : !isOfflineFallback,
              data_provenance: s.data_provenance || prov,
              provenance: s.provenance || prov
            }))
          : data.strategies;
        return {
          ...data,
          strategies: enrichedStrategies,
          is_offline_fallback: isOfflineFallback,
          data_provenance: prov,
          provenance: prov
        };
      }
    } catch (err) {
      // Graceful fallback to client-side physics simulation engine
    }
  }

  return {
    circuit_id: params.circuit_id,
    circuit_name: params.circuit_id,
    total_laps: params.total_laps || 0,
    driver: params.driver,
    weather: params.weather,
    track_temp: params.track_temp,
    strategies: [],
    optimal_pit_window: [0, 0],
    recommended_strategy_id: '',
    is_offline_fallback: true,
    provenance: 'UNAVAILABLE',
    data_provenance: 'UNAVAILABLE',
    fallback_reason: 'Backend strategy simulation is unavailable; no replacement strategy was generated.'
  };
}

export async function evaluateCustomStrategy(req: CustomStrategyRequest): Promise<CustomStrategyResponse> {
  if (isBackendConfigured()) {
    try {
      const res = await fetchWithTimeout(`${getApiBase()}/strategy/evaluate-custom`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(req)
      }, 5000);
      if (res.ok) {
        const data = await res.json();
        return { ...data, data_provenance: data.data_provenance || data.provenance || 'UNAVAILABLE' };
      }
    } catch {
      // Fall through to client physical fallback
    }
  }

  return {
    circuit_id: req.circuit_id,
    driver: req.driver || 'VER',
    total_laps: req.total_laps || 0,
    is_fia_compliant: false,
    fia_validation_message: 'UNAVAILABLE: backend custom strategy evaluation could not be reached.',
    total_time_s: 0,
    formatted_total_time: 'UNAVAILABLE',
    fuel_corrected_pace_avg: 0,
    stops: 0,
    stints: [],
    is_ml_prediction: false,
    provenance: 'UNAVAILABLE',
    data_provenance: 'UNAVAILABLE',
    calculation_status: 'UNAVAILABLE'
  };
}

export async function fetchEvaluationMetrics(): Promise<any> {
  if (isBackendConfigured()) {
    try {
      const res = await fetch(`${getApiBase()}/evaluation/metrics`);
      if (res.ok) return await res.json();
    } catch (err) {
      // Fallback
    }
  }

  return {
    status: 'UNAVAILABLE',
    validation_strategy: 'Strict Event-Grouped Chronological Split (Train: 2021-2023, Val: 2024, Test: 2025 Held-Out, Forward: 2026)',
    future_data_leakage_prevented: null,
    target_leakage_audit: 'UNAVAILABLE',
    metric_definitions: {
      relative_lap_accuracy_pct: 'Defined as (1.0 - MAE / Session Mean Lap Time) * 100%. Represents regression fidelity within typical lap window, NOT binary classification precision.',
      median_absolute_error_s: 'Robust central error metric reported alongside MAE. Pit-in/pit-out laps are excluded by the cleaner.'
    },
    lap_time_prediction: null,
    tyre_degradation_model: null,
    pit_loss_accuracy: null,
    strategy_backtest_alignment: null,
    generalization_analysis: null,
    mae_vs_median_investigation: '',
    model_selection: null,
    performance_by_compound: [],
    performance_by_circuit: []
  };
}

export async function fetchResiduals(): Promise<any[]> {
  if (isBackendConfigured()) {
    try {
      const res = await fetch(`${getApiBase()}/evaluation/residuals`);
      if (res.ok) return await res.json();
    } catch (err) {
      // Fallback
    }
  }

  return [];
}

export async function fetchBacktestResults(): Promise<any[]> {
  if (isBackendConfigured()) {
    try {
      const res = await fetch(`${getApiBase()}/evaluation/backtest`);
      if (res.ok) return await res.json();
    } catch (err) {
      // Fallback
    }
  }

  return [];
}

export async function fetchModelBenchmark(): Promise<any> {
  if (isBackendConfigured()) {
    try {
      const res = await fetch(`${getApiBase()}/evaluation/benchmark`);
      if (res.ok) return await res.json();
    } catch (err) {
      // Fallback
    }
  }

  return { status: 'UNAVAILABLE' };
}

export async function simulateUndercut(params: {
  circuit_id: string;
  current_lap: number;
  gap_to_target_s: number;
  current_compound: string;
  new_compound: string;
  target_compound: string;
  target_tyre_age: number;
  track_temp: number;
}): Promise<any> {
  if (isBackendConfigured()) {
    try {
      const res = await fetchWithTimeout(`${getApiBase()}/strategy/undercut`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params)
      }, 5000);
      if (res.ok) {
        const data = await res.json();
        const isOfflineFallback = typeof data.is_offline_fallback === 'boolean'
          ? data.is_offline_fallback
          : Boolean(data.provenance === 'PHYSICS_FALLBACK' || data.provenance === 'DEMO_PHYSICS_FALLBACK');
        return {
          ...data,
          is_offline_fallback: isOfflineFallback,
          provenance: data.provenance || (isOfflineFallback ? 'DEMO_PHYSICS_FALLBACK' : 'LIVE_APPSAIL_ML')
        };
      }
    } catch (err) {
      // Local fallback
    }
  }

  const paceAdvantage = parseFloat((0.055 * params.target_tyre_age - 0.25).toFixed(3));
  const netDelta = parseFloat((paceAdvantage - params.gap_to_target_s).toFixed(2));
  const success = netDelta > 0.0;
  return {
    circuit_id: params.circuit_id,
    current_lap: params.current_lap,
    gap_to_target_s: params.gap_to_target_s,
    fresh_tyre_pace_advantage_s: paceAdvantage,
    net_undercut_delta_s: netDelta,
    undercut_successful: success,
    confidence_pct: Math.round(Math.min(95, Math.max(20, 50 + netDelta * 25))),
    recommendation: success ? 'BOX THIS LAP TO UNDERCUT' : 'STAY OUT - GAP TOO LARGE FOR UNDERCUT',
    is_offline_fallback: true,
    provenance: 'DEMO_PHYSICS_FALLBACK'
  };
}

export async function simulateSafetyCar(params: {
  circuit_id: string;
  sc_lap: number;
  sc_duration_laps: number;
  scheduled_pit_lap: number;
  sc_type?: string;
}): Promise<any> {
  if (isBackendConfigured()) {
    try {
      const res = await fetchWithTimeout(`${getApiBase()}/strategy/safety-car`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params)
      }, 5000);
      if (res.ok) {
        const data = await res.json();
        const isOfflineFallback = typeof data.is_offline_fallback === 'boolean'
          ? data.is_offline_fallback
          : Boolean(data.provenance === 'PHYSICS_FALLBACK' || data.provenance === 'DEMO_PHYSICS_FALLBACK');
        return {
          ...data,
          is_offline_fallback: isOfflineFallback,
          provenance: data.provenance || (isOfflineFallback ? 'DEMO_PHYSICS_FALLBACK' : 'LIVE_APPSAIL_ML')
        };
      }
    } catch (err) {
      // Local fallback
    }
  }

  const circ = FALLBACK_CIRCUITS.find(c => c.id === params.circuit_id) || FALLBACK_CIRCUITS[0];
  const timeSaved = parseFloat((circ.pit_loss_green - circ.pit_loss_sc).toFixed(1));
  const lapsToScheduled = params.scheduled_pit_lap - params.sc_lap;
  const recommendBox = lapsToScheduled <= 14;

  return {
    circuit_id: params.circuit_id,
    sc_lap: params.sc_lap,
    scheduled_pit_lap: params.scheduled_pit_lap,
    pit_window_time_savings_s: timeSaved,
    laps_ahead_of_schedule: lapsToScheduled,
    recommendation: recommendBox ? 'BOX NOW UNDER SAFETY CAR' : 'STAY OUT - TOO EARLY IN STINT',
    action: recommendBox ? 'BOX' : 'STAY_OUT',
    explanation: recommendBox
      ? `Cheap pit stop under SC saves ~${timeSaved}s compared to full-speed green flag stop. Pitting now eliminates second stop exposure.`
      : `Pitting on lap ${params.sc_lap} leaves ${circ.total_laps - params.sc_lap} laps remaining, exceeding maximum usable tyre life.`,
    is_offline_fallback: true,
    provenance: 'DEMO_PHYSICS_FALLBACK'
  };
}

export async function fetchIngestionStatus(): Promise<IngestionStatus> {
  if (isBackendConfigured()) {
    try {
      const res = await fetch(`${getApiBase()}/ingestion/status`);
      if (res.ok) return await res.json();
    } catch (err) {
      // Fallback
    }
  }

  return {
    total_events_recorded: 0,
    successful_events: 0,
    failed_events: 0,
    sources: {
      fastf1: { status: 'UNAVAILABLE', events_count: 0 },
      jolpica: { status: 'UNAVAILABLE', events_count: 0 },
      openf1: { status: 'UNAVAILABLE', events_count: 0 },
      openmeteo: { status: 'UNAVAILABLE', events_count: 0 }
    }
  };
}

export async function fetchDataQuality(): Promise<DataQuality> {
  const unavailable: DataQuality = {
    status: 'UNAVAILABLE',
    manifest_verified: false,
    provenance: 'UNAVAILABLE',
    detail: 'Data quality manifest could not be verified.'
  };

  if (!isBackendConfigured()) return unavailable;

  try {
    const res = await fetch(`${getApiBase()}/data/quality`);
    if (!res.ok) return { ...unavailable, detail: `Quality endpoint returned HTTP ${res.status}.` };
    const data = await res.json();
    if (!data || typeof data !== 'object') return unavailable;
    return data as DataQuality;
  } catch {
    return unavailable;
  }
}

export async function triggerDataIngestion(season: number = 2024, roundNum: number = 1): Promise<any> {
  if (isBackendConfigured()) {
    try {
      const res = await fetch(`${getApiBase()}/ingestion/trigger?season=${season}&round_number=${roundNum}`, {
        method: 'POST'
      });
      if (res.ok) return await res.json();
      return {
        status: 'error',
        message: `Ingestion failed: server returned status ${res.status}.`,
        provenance: 'UNAVAILABLE'
      };
    } catch (err: any) {
      return {
        status: 'error',
        message: `Ingestion unreachable: ${err.message || 'Network error'}.`,
        provenance: 'UNAVAILABLE'
      };
    }
  }
  return {
    status: 'error',
    message: 'Backend service offline. Ingestion is unavailable.',
    provenance: 'UNAVAILABLE'
  };
}

export interface RaceEvent {
  season: number;
  round: number;
  event_key?: string;
  circuit_id?: string;
  circuit_name?: string;
  country?: string;
  laps_recorded?: number;
  is_ready?: boolean;
  provenance?: string;
  data_provenance?: string;
}

export async function fetchEvents(season?: number): Promise<RaceEvent[]> {
  if (isBackendConfigured()) {
    try {
      const url = season ? `${getApiBase()}/events?season=${season}` : `${getApiBase()}/events`;
      const res = await fetch(url);
      if (res.ok) return await res.json();
    } catch (err) {
      // Fallback
    }
  }
  return [];
}

export async function fetchEventLaps(season: number, roundNum: number, driver?: string): Promise<LapTiming[]> {
  if (isBackendConfigured()) {
    try {
      const url = driver
        ? `${getApiBase()}/events/${season}/${roundNum}/laps?driver=${driver}`
        : `${getApiBase()}/events/${season}/${roundNum}/laps`;
      const res = await fetch(url);
      if (res.ok) return await res.json();
    } catch (err) {
      // Fallback to clearly labelled demo data
    }
  }

  return [];
}

export async function testQuickMLPrediction(inputData?: any): Promise<any> {
  if (isBackendConfigured()) {
    try {
      const res = await fetchWithTimeout(`${getApiBase()}/predict/quickml`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(inputData || {
          driver: 'VER',
          team: 'Red Bull',
          compound: 'MEDIUM',
          tyre_life: 15,
          lap_number: 22,
          track_status: '1',
          clean_pace_rolling: 92.4,
          reg_era: 'ground_effect_18in'
        })
      }, 5000);
      if (res.ok) {
        const data = await res.json();
        data.provenance = data.source === 'zoho_catalyst_quickml' ? 'ZOHO_CATALYST_QUICKML' : (data.source || (data.is_ml_prediction ? 'LIVE_APPSAIL_ML' : 'LOCAL_PHYSICS_FALLBACK'));
        return data;
      }
    } catch {
      // Fallback
    }
  }

  // Explicitly labelled offline fallback response
  return {
    source: 'offline_fallback',
    endpoint: 'https://api.catalyst.zoho.in/quickml/v1/project/81667000000064002/endpoints/predict',
    project_id: '81667000000064002',
    predicted_lap_time_s: null,
    driver: inputData?.driver || 'VER',
    team: inputData?.team || 'Red Bull',
    compound: inputData?.compound || 'MEDIUM',
    confidence: 'UNAVAILABLE',
    status: 'UNAVAILABLE',
    provenance: 'UNAVAILABLE',
    latency_ms: 0,
    notes: 'QuickML cloud endpoint is offline or token expired. No fake prediction generated.'
  };
}
