import React, { useState, useMemo, useEffect } from 'react';
import {
  Zap,
  Gauge,
  Flag,
  ShieldCheck,
  Clock,
  Radio,
  Thermometer,
  Activity,
  CheckCircle2,
  Award,
  ShieldAlert,
  ArrowRight,
  Layers,
  X,
  Sliders,
  Plus,
  Trash2,
  AlertCircle
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend
} from 'recharts';
import { Circuit, Driver, SimulateResponse, CustomStrategyResponse } from '../types';
import {
  fetchCircuits,
  fetchDrivers,
  simulateStrategy,
  simulateSafetyCar,
  simulateUndercut,
  evaluateCustomStrategy
} from '../api';

const COMPOUND_CONFIG: Record<string, { name: string; color: string; bg: string; border: string; text: string }> = {
  SOFT: { name: 'Soft (C4-C5)', color: '#EF4444', bg: 'bg-red-500/10', border: 'border-red-500/30', text: 'text-red-400' },
  MEDIUM: { name: 'Medium (C2-C3)', color: '#F59E0B', bg: 'bg-amber-500/10', border: 'border-amber-500/30', text: 'text-amber-400' },
  HARD: { name: 'Hard (C1-C2)', color: '#F4F3EF', bg: 'bg-slate-300/10', border: 'border-slate-300/30', text: 'text-slate-200' },
  INTERMEDIATE: { name: 'Intermediate', color: '#10B981', bg: 'bg-emerald-500/10', border: 'border-emerald-500/30', text: 'text-emerald-400' },
  WET: { name: 'Wet Weather', color: '#3B82F6', bg: 'bg-blue-500/10', border: 'border-blue-500/30', text: 'text-blue-400' }
};

const DRIVER_TEAM_META: Record<string, { color: string; border: string; bg: string; dot: string; team: string }> = {
  VER: { color: 'text-blue-400', border: 'border-blue-500', bg: 'bg-blue-600', dot: '#3671C6', team: 'Red Bull Racing' },
  HAM: { color: 'text-teal-300', border: 'border-teal-400', bg: 'bg-teal-500', dot: '#27F4D2', team: 'Mercedes-AMG' },
  NOR: { color: 'text-orange-400', border: 'border-orange-500', bg: 'bg-orange-500', dot: '#FF8000', team: 'McLaren' },
  LEC: { color: 'text-red-400', border: 'border-red-600', bg: 'bg-red-600', dot: '#E80020', team: 'Scuderia Ferrari' },
  SAI: { color: 'text-red-400', border: 'border-red-600', bg: 'bg-red-600', dot: '#E80020', team: 'Scuderia Ferrari' },
  PIA: { color: 'text-orange-400', border: 'border-orange-500', bg: 'bg-orange-500', dot: '#FF8000', team: 'McLaren' },
  RUS: { color: 'text-teal-300', border: 'border-teal-400', bg: 'bg-teal-500', dot: '#27F4D2', team: 'Mercedes-AMG' },
  ALO: { color: 'text-emerald-400', border: 'border-emerald-500', bg: 'bg-emerald-600', dot: '#229971', team: 'Aston Martin' },
  PER: { color: 'text-blue-400', border: 'border-blue-500', bg: 'bg-blue-600', dot: '#3671C6', team: 'Red Bull Racing' },
  BOT: { color: 'text-green-400', border: 'border-green-500', bg: 'bg-green-500', dot: '#52E252', team: 'Kick Sauber' },
};

interface StrategyLabProps {
  onNavigate?: (tab: any) => void;
}

export const StrategyLab: React.FC<StrategyLabProps> = ({ onNavigate }) => {
  const [showProofModal, setShowProofModal] = useState<boolean>(false);
  const [circuits, setCircuits] = useState<Circuit[]>([]);
  const [drivers, setDrivers] = useState<Driver[]>([]);

  // Core Simulation Inputs
  const [selectedCircuitId, setSelectedCircuitId] = useState<string>('bahrain');
  const [selectedDriverCode, setSelectedDriverCode] = useState<string>('VER');
  const [startCompound, setStartCompound] = useState<string>('MEDIUM');
  // Interactive Sliders (Live Reactive)
  const [trackTemp, setTrackTemp] = useState<number>(34.0);
  const [scProb, setScProb] = useState<number>(0.25);
  const [trafficDensity, setTrafficDensity] = useState<number>(0.15);
  const [pitStopLossModifier] = useState<number>(0.0);

  // Selected Strategy Detail
  const [selectedStrategyIdx, setSelectedStrategyIdx] = useState<number>(0);

  // Tactical Undercut Simulator
  const [undercutGap, setUndercutGap] = useState<number>(1.2);
  const [targetTireAge, setTargetTireAge] = useState<number>(20);

  // Tactical Safety Car Simulator
  const [scTriggerLap, setScTriggerLap] = useState<number>(20);

  // Active Preset Indicator
  const [activePreset, setActivePreset] = useState<string | null>('balanced');
  // Simple Mode (Default) vs Pro Mode (Telemetry & Sliders)
  const [isProMode, setIsProMode] = useState<boolean>(false);

  // Custom Stint Evaluator Modal State
  const [showCustomModal, setShowCustomModal] = useState<boolean>(false);
  const [customStints, setCustomStints] = useState<Array<{ compound: string; laps: number }>>([
    { compound: 'MEDIUM', laps: 24 },
    { compound: 'HARD', laps: 33 }
  ]);
  const [customEvalResult, setCustomEvalResult] = useState<CustomStrategyResponse | null>(null);
  const [isEvaluatingCustom, setIsEvaluatingCustom] = useState<boolean>(false);

  // Live Backend Simulation State
  const [backendSim, setBackendSim] = useState<SimulateResponse | null>(null);
  const [isBackendSimulating, setIsBackendSimulating] = useState<boolean>(false);
  const [backendScRes, setBackendScRes] = useState<any>(null);
  const [backendUndercutRes, setBackendUndercutRes] = useState<any>(null);

  useEffect(() => {
    fetchCircuits().then(setCircuits);
    fetchDrivers().then(setDrivers);
  }, []);

  const currentCircuit = useMemo(() => {
    const found = circuits.find(c => c.id === selectedCircuitId);
    const pitGreen = Number(found?.pit_loss_green ?? (found as any)?.pit_loss_green_s ?? 24.2);
    const pitSc = Number(found?.pit_loss_sc ?? (found as any)?.pit_loss_sc_s ?? 14.5);
    const baseLap = Number(found?.base_laptime ?? (found as any)?.base_lap_s ?? 95.5);
    const totalLaps = Number(found?.total_laps ?? 57);

    return {
      id: found?.id || 'bahrain',
      name: found?.name || 'Bahrain International Circuit',
      location: found?.location || 'Sakhir',
      country: found?.country || 'Bahrain',
      total_laps: totalLaps,
      base_laptime: baseLap,
      pit_loss_green: pitGreen,
      pit_loss_sc: pitSc,
      degradation_severity: found?.degradation_severity || 'high',
      overtake_difficulty: found?.overtake_difficulty || 'medium',
      latitude: found?.latitude || 26.0325,
      longitude: found?.longitude || 50.5106,
    };
  }, [circuits, selectedCircuitId]);

  const currentDriver = useMemo(() => {
    return drivers.find(d => d.code === selectedDriverCode) || {
      code: 'VER',
      number: '1',
      name: 'Max Verstappen',
      team: 'Red Bull Racing'
    };
  }, [drivers, selectedDriverCode]);

  useEffect(() => {
    const total = currentCircuit?.total_laps ?? 57;
    const l1 = Math.round(total * 0.42);
    const l2 = total - l1;
    setCustomStints([
      { compound: startCompound, laps: l1 },
      { compound: 'HARD', laps: l2 }
    ]);
    setCustomEvalResult(null);
  }, [selectedCircuitId, startCompound, currentCircuit.total_laps]);

  const handleAddCustomStint = () => {
    if (customStints.length >= 4) return;
    setCustomStints([...customStints, { compound: 'HARD', laps: 15 }]);
  };

  const handleRemoveCustomStint = (idx: number) => {
    if (customStints.length <= 1) return;
    setCustomStints(customStints.filter((_, i) => i !== idx));
  };

  const handleUpdateCustomStint = (idx: number, field: 'compound' | 'laps', value: any) => {
    const updated = [...customStints];
    updated[idx] = { ...updated[idx], [field]: value };
    setCustomStints(updated);
  };

  const handleRunCustomEvaluation = async () => {
    setIsEvaluatingCustom(true);
    try {
      const res = await evaluateCustomStrategy({
        circuit_id: currentCircuit.id,
        driver: currentDriver.code,
        team: currentDriver.team,
        season: 2024,
        weather: 'DRY',
        track_temp: trackTemp,
        total_laps: currentCircuit.total_laps,
        custom_stints: customStints.map(s => ({
          compound: s.compound,
          laps: Number(s.laps) || 1,
          tyre_age_start: 1
        })),
        traffic_penalty: trafficDensity * 8.0
      });
      setCustomEvalResult(res);
    } catch (err) {
      console.error(err);
    } finally {
      setIsEvaluatingCustom(false);
    }
  };

  // Trigger Real Backend Simulation whenever Circuit, Driver, Compound, Weather, or Presets change
  useEffect(() => {
    let cancelled = false;
    setIsBackendSimulating(true);

    const isScTactical = activePreset === 'sc_tactical';

    simulateStrategy({
      circuit_id: selectedCircuitId,
      total_laps: currentCircuit?.total_laps ?? 57,
      driver: selectedDriverCode,
      start_compound: startCompound,
      weather: 'DRY',
      track_temp: trackTemp,
      sc_probability: scProb,
      traffic_penalty: trafficDensity,
      sc_start_lap: isScTactical ? (scTriggerLap || 18) : undefined,
      sc_end_lap: isScTactical ? ((scTriggerLap || 18) + 4) : undefined,
      sc_duration_laps: isScTactical ? 4 : undefined,
      sc_type: 'FULL_SC'
    }).then(res => {
      if (!cancelled) setBackendSim(res);
    }).catch(() => {
      // Retains offline fallback gracefully
    }).finally(() => {
      if (!cancelled) setIsBackendSimulating(false);
    });

    return () => {
      cancelled = true;
    };
  }, [selectedCircuitId, currentCircuit?.total_laps, selectedDriverCode, startCompound, trackTemp, scProb, trafficDensity, activePreset, scTriggerLap]);

  // Trigger Dedicated Real Backend Safety Car Analysis
  useEffect(() => {
    let cancelled = false;
    simulateSafetyCar({
      circuit_id: selectedCircuitId,
      sc_lap: scTriggerLap,
      sc_duration_laps: 4,
      scheduled_pit_lap: 25,
      sc_type: 'FULL_SC'
    }).then(res => {
      if (!cancelled && res && res.pit_window_time_savings_s !== undefined) {
        setBackendScRes(res);
      }
    }).catch(() => {});

    return () => { cancelled = true; };
  }, [selectedCircuitId, scTriggerLap]);

  // Trigger Dedicated Real Backend Undercut Analysis
  useEffect(() => {
    let cancelled = false;
    simulateUndercut({
      circuit_id: selectedCircuitId,
      current_lap: Math.min(22, (currentCircuit?.total_laps || 57) - 10),
      gap_to_target_s: undercutGap,
      current_compound: startCompound,
      new_compound: 'HARD',
      target_compound: startCompound,
      target_tyre_age: targetTireAge,
      track_temp: trackTemp
    }).then(res => {
      if (!cancelled && res && res.fresh_tyre_pace_advantage_s !== undefined) {
        setBackendUndercutRes(res);
      }
    }).catch(() => {});

    return () => { cancelled = true; };
  }, [selectedCircuitId, undercutGap, startCompound, targetTireAge, trackTemp, currentCircuit?.total_laps]);

  // LIVE COMPUTED PREDICTIONS (Instantly updates on any slider or selector move)
  const simulationResult = useMemo(() => {
    const totalLaps = currentCircuit.total_laps;
    const basePace = currentCircuit.base_laptime;
    const greenPitLoss = currentCircuit.pit_loss_green + pitStopLossModifier;
    const scPitLoss = currentCircuit.pit_loss_sc + pitStopLossModifier;
    
    // Effective pit loss blended across safety car risk
    const effectivePitLoss = (1 - scProb) * greenPitLoss + (scProb * scPitLoss);

    // Thermal wear penalty multiplier (+1.5% per degree above 30°C)
    const tempFactor = 1.0 + Math.max(0, trackTemp - 30.0) * 0.015;

    // Driver preservation factor
    const driverDegMultiplier = ['VER', 'HAM', 'ALO', 'LEC', 'NOR'].includes(selectedDriverCode) ? 0.96 : 1.02;

    // Compound base rates (Empirical Bayes estimates)
    const degRates: Record<string, number> = {
      SOFT: 0.070 * tempFactor * driverDegMultiplier,
      MEDIUM: 0.045 * tempFactor * driverDegMultiplier,
      HARD: 0.0355 * tempFactor * driverDegMultiplier,
      INTERMEDIATE: 0.080,
      WET: 0.180
    };

    // Realistic car performance delta (s/lap) based on authentic 2024 chassis pace
    const driverPaceOffsetMap: Record<string, number> = {
      VER: -0.35, NOR: -0.30, LEC: -0.25, HAM: -0.20, PIA: -0.20, SAI: -0.20, RUS: -0.15, PER: -0.10,
      ALO: 0.15, STR: 0.35, TSU: 0.40, RIC: 0.45, HUL: 0.50, MAG: 0.55,
      ALB: 0.65, COL: 0.70, GAS: 0.75, OCO: 0.80, BOT: 1.05, ZHO: 1.15
    };
    const carDelta = driverPaceOffsetMap[selectedDriverCode] ?? 0.0;
    const adjustedBasePace = basePace + carDelta;

    const generateLapRecords = (stints: Array<{ compound: string; start_lap: number; end_lap: number }>) => {
      const records: Array<{ lap: number; lap_time_s: number; compound: string; tyre_age: number }> = [];
      for (const st of stints) {
        for (let lap = st.start_lap; lap <= st.end_lap; lap++) {
          const tyreAge = lap - st.start_lap + 1;
          const deg = 0.5 * (degRates[st.compound] || 0.045) * tyreAge;
          const fuelEffect = (totalLaps - lap) * 0.035;
          const lapTime = adjustedBasePace + deg + fuelEffect;
          records.push({ lap, lap_time_s: Number(lapTime.toFixed(3)), compound: st.compound, tyre_age: tyreAge });
        }
      }
      return records;
    };

    // Calculate 1-Stop Candidate (e.g. MEDIUM -> HARD)
    const p1 = Math.round(totalLaps * (startCompound === 'SOFT' ? 0.32 : 0.40));
    const stint1Laps = p1;
    const stint2Laps = totalLaps - p1;

    // Stint 1 tyre degradation loss
    const stint1Loss = 0.5 * degRates[startCompound] * stint1Laps * stint1Laps;
    const stint2Loss = 0.5 * degRates['HARD'] * stint2Laps * stint2Laps;
    const totalTime1Stop = (totalLaps * adjustedBasePace) + effectivePitLoss + stint1Loss + stint2Loss + (trafficDensity * 8.0);

    // Calculate 2-Stop Candidate (e.g. MEDIUM -> HARD -> MEDIUM)
    const s2_p1 = Math.round(totalLaps * 0.30);
    const s2_p2 = Math.round(totalLaps * 0.65);
    const s2_stint1 = s2_p1;
    const s2_stint2 = s2_p2 - s2_p1;
    const s2_stint3 = totalLaps - s2_p2;

    const s2_comp2 = 'HARD';
    const s2_comp3 = startCompound === 'SOFT' ? 'MEDIUM' : 'SOFT';

    const s2_loss1 = 0.5 * degRates[startCompound] * s2_stint1 * s2_stint1;
    const s2_loss2 = 0.5 * degRates[s2_comp2] * s2_stint2 * s2_stint2;
    const s2_loss3 = 0.5 * degRates[s2_comp3] * s2_stint3 * s2_stint3;
    const totalTime2Stop = (totalLaps * adjustedBasePace) + (effectivePitLoss * 2) + s2_loss1 + s2_loss2 + s2_loss3 + (trafficDensity * 12.0);

    // Calculate 3-Stop Aggressive Sprint (SOFT -> SOFT -> MEDIUM -> SOFT)
    const s3_p1 = Math.round(totalLaps * 0.24);
    const s3_p2 = Math.round(totalLaps * 0.50);
    const s3_p3 = Math.round(totalLaps * 0.76);
    const totalTime3Stop = (totalLaps * (adjustedBasePace - 0.75)) + (effectivePitLoss * 3) + (trafficDensity * 18.0) + 18.5;

    // Format time helper
    const formatTime = (secs: number) => {
      const h = Math.floor(secs / 3600);
      const m = Math.floor((secs % 3600) / 60);
      const s = (secs % 60).toFixed(1);
      return `${h}:${m.toString().padStart(2, '0')}:${s.padStart(4, '0')}`;
    };

    // Determine leader and ranks
    const times = [
      { id: '1stop', time: totalTime1Stop },
      { id: '2stop', time: totalTime2Stop },
      { id: '3stop', time: totalTime3Stop }
    ].sort((a, b) => a.time - b.time);

    const leaderTime = times[0].time;

    const strat1 = {
      id: 'strat_1stop',
      name: `1-Stop: ${startCompound} ➔ HARD`,
      stops: 1,
      rank: times.findIndex(t => t.id === '1stop') + 1,
      is_recommended: times[0].id === '1stop',
      uncertainty_delta_s: 1.85,
      total_time_s: totalTime1Stop,
      formatted_time: formatTime(totalTime1Stop),
      delta_to_best_s: totalTime1Stop - leaderTime,
      pit_laps: [p1],
      optimal_pit_window: [Math.max(1, p1 - 2), p1 + 2],
      stints: [
        { stint_num: 1, compound: startCompound, laps: stint1Laps, start_lap: 1, end_lap: p1, expected_deg: stint1Loss },
        { stint_num: 2, compound: 'HARD', laps: stint2Laps, start_lap: p1 + 1, end_lap: totalLaps, expected_deg: stint2Loss }
      ],
      tactical_summary: `Track position strategy. Pits once at Lap ${p1}. Eliminates pit lane exposure, ideal when overtaking is hard.`,
      lap_records: generateLapRecords([
        { compound: startCompound, start_lap: 1, end_lap: p1 },
        { compound: 'HARD', start_lap: p1 + 1, end_lap: totalLaps }
      ])
    };

    const strat2 = {
      id: 'strat_2stop',
      name: `2-Stop: ${startCompound} ➔ ${s2_comp2} ➔ ${s2_comp3}`,
      stops: 2,
      rank: times.findIndex(t => t.id === '2stop') + 1,
      is_recommended: times[0].id === '2stop',
      uncertainty_delta_s: 1.45,
      total_time_s: totalTime2Stop,
      formatted_time: formatTime(totalTime2Stop),
      delta_to_best_s: totalTime2Stop - leaderTime,
      pit_laps: [s2_p1, s2_p2],
      optimal_pit_window: [Math.max(1, s2_p1 - 2), s2_p1 + 2],
      stints: [
        { stint_num: 1, compound: startCompound, laps: s2_stint1, start_lap: 1, end_lap: s2_p1, expected_deg: s2_loss1 },
        { stint_num: 2, compound: s2_comp2, laps: s2_stint2, start_lap: s2_p1 + 1, end_lap: s2_p2, expected_deg: s2_loss2 },
        { stint_num: 3, compound: s2_comp3, laps: s2_stint3, start_lap: s2_p2 + 1, end_lap: totalLaps, expected_deg: s2_loss3 }
      ],
      tactical_summary: `Maximum tyre grip strategy. Pits at Laps ${s2_p1} & ${s2_p2}. Dominant under high track temps (${trackTemp.toFixed(1)}°C).`,
      lap_records: generateLapRecords([
        { compound: startCompound, start_lap: 1, end_lap: s2_p1 },
        { compound: s2_comp2, start_lap: s2_p1 + 1, end_lap: s2_p2 },
        { compound: s2_comp3, start_lap: s2_p2 + 1, end_lap: totalLaps }
      ])
    };

    const strat3 = {
      id: 'strat_3stop',
      name: `3-Stop: Sprint Attack (${startCompound} ➔ S ➔ M ➔ S)`,
      stops: 3,
      rank: times.findIndex(t => t.id === '3stop') + 1,
      is_recommended: times[0].id === '3stop',
      uncertainty_delta_s: 2.40,
      total_time_s: totalTime3Stop,
      formatted_time: formatTime(totalTime3Stop),
      delta_to_best_s: totalTime3Stop - leaderTime,
      pit_laps: [s3_p1, s3_p2, s3_p3],
      optimal_pit_window: [Math.max(1, s3_p1 - 1), s3_p1 + 2],
      stints: [
        { stint_num: 1, compound: startCompound, laps: s3_p1, start_lap: 1, end_lap: s3_p1, expected_deg: 4.2 },
        { stint_num: 2, compound: 'SOFT', laps: s3_p2 - s3_p1, start_lap: s3_p1 + 1, end_lap: s3_p2, expected_deg: 4.8 },
        { stint_num: 3, compound: 'MEDIUM', laps: s3_p3 - s3_p2, start_lap: s3_p2 + 1, end_lap: s3_p3, expected_deg: 5.1 },
        { stint_num: 4, compound: 'SOFT', laps: totalLaps - s3_p3, start_lap: s3_p3 + 1, end_lap: totalLaps, expected_deg: 3.5 }
      ],
      tactical_summary: `Hyper-aggressive qualifying pace. Vulnerable to DRS trains and pit stop traffic.`,
      lap_records: generateLapRecords([
        { compound: startCompound, start_lap: 1, end_lap: s3_p1 },
        { compound: 'SOFT', start_lap: s3_p1 + 1, end_lap: s3_p2 },
        { compound: 'MEDIUM', start_lap: s3_p2 + 1, end_lap: s3_p3 },
        { compound: 'SOFT', start_lap: s3_p3 + 1, end_lap: totalLaps }
      ])
    };

    const allStrats = [strat1, strat2, strat3].sort((a, b) => a.rank - b.rank);

    // If real backend simulation response is available, merge real backend strategies
    if (backendSim && Array.isArray(backendSim.strategies) && backendSim.strategies.length > 0) {
      const leaderTime = backendSim.strategies[0].total_time_s;
      const backendStrats = backendSim.strategies.map((bs: any, idx: number) => {
        const rawLapRecords = Array.isArray(bs.lap_records) && bs.lap_records.length > 0
          ? bs.lap_records
          : generateLapRecords(bs.stints || []);

        const mappedStints = (bs.stints || []).map((st: any, sIdx: number) => {
          const stintRecs = rawLapRecords.filter((r: any) => r.lap >= st.start_lap && r.lap <= st.end_lap);
          let computedDeg = typeof st.expected_deg === 'number' ? st.expected_deg : null;
          if (computedDeg === null && stintRecs.length > 0) {
            const lastRec = stintRecs[stintRecs.length - 1];
            if (typeof lastRec.deg_loss_s === 'number') {
              computedDeg = Number(lastRec.deg_loss_s.toFixed(1));
            } else if (typeof lastRec.lap_time_s === 'number' && typeof stintRecs[0].lap_time_s === 'number') {
              const diff = lastRec.lap_time_s - stintRecs[0].lap_time_s;
              if (diff > 0) computedDeg = Number(diff.toFixed(1));
            }
          }
          if (computedDeg === null) {
            computedDeg = Number((0.5 * (degRates[st.compound] || 0.045) * (st.laps || 20)).toFixed(1));
          }

          return {
            stint_num: sIdx + 1,
            compound: st.compound,
            laps: st.laps,
            start_lap: st.start_lap,
            end_lap: st.end_lap,
            expected_deg: computedDeg,
            lap_records: stintRecs
          };
        });

        return {
          id: bs.id || `backend_strat_${idx}`,
          name: bs.name,
          stops: bs.stops,
          rank: bs.rank,
          is_recommended: bs.is_recommended,
          uncertainty_delta_s: bs.uncertainty_delta_s,
          total_time_s: bs.total_time_s,
          formatted_time: bs.formatted_total_time,
          delta_to_best_s: bs.time_delta_to_leader_s ?? Math.max(0, bs.total_time_s - leaderTime),
          pit_laps: bs.pit_laps || [],
          optimal_pit_window: bs.pit_window_optimal || [Math.max(1, (bs.pit_laps?.[0] || 20) - 2), (bs.pit_laps?.[0] || 20) + 2],
          stints: mappedStints,
          lap_records: rawLapRecords,
          tactical_summary: bs.explanation || `Real-time ML strategy optimized under FIA Art. 30.5(m) sporting regulations.`,
          is_ml_powered: bs.is_ml_powered ?? true,
          model_provenance: bs.model_provenance || backendSim.provenance
        };
      });

      return {
        allStrats: backendStrats,
        champion: backendStrats[0],
        totalLaps,
        effectivePitLoss,
        carDelta,
        adjustedBasePace,
        provenance: backendSim.provenance || 'LIVE_APPSAIL_ML',
        is_ml_powered: !(backendSim.is_offline_fallback),
        is_offline_fallback: Boolean(backendSim.is_offline_fallback),
        fallback_reason: backendSim.fallback_reason || null,
        candidates_evaluated: backendSim.candidates_evaluated,
        search_method: backendSim.search_method,
        search_resolution_laps: backendSim.search_resolution_laps,
        search_runtime_ms: backendSim.search_runtime_ms,
        is_exhaustive: backendSim.is_exhaustive,
        weather_source: backendSim.weather_source,
        components_provenance: backendSim.components_provenance
      };
    }

    return {
      allStrats,
      champion: allStrats[0],
      totalLaps,
      effectivePitLoss,
      carDelta,
      adjustedBasePace,
      provenance: 'LOCAL_PHYSICS_FALLBACK',
      is_ml_powered: false,
      is_offline_fallback: true,
      fallback_reason: 'Calibrated local physics prior active (backend connecting or in standby)',
      candidates_evaluated: allStrats.length,
      search_method: 'local_heuristic',
      search_resolution_laps: 1.0,
      search_runtime_ms: 0.0,
      is_exhaustive: false,
      weather_source: 'neutral_baseline',
      components_provenance: {
        lap_time_model: 'LocalPhysicsFallback',
        degradation_model: 'LocalPirelliPrior',
        pit_loss_model: 'LocalGeometryLookup'
      }
    };
  }, [currentCircuit, selectedDriverCode, startCompound, trackTemp, scProb, trafficDensity, pitStopLossModifier, backendSim]);

  const activeStrat = simulationResult.allStrats[selectedStrategyIdx] || simulationResult.champion;

  // Preset Scenario Handlers (Immediate 1-Click Changes across Circuits, Drivers, and Environmental Conditions)
  const applyPreset = (presetKey: string) => {
    setActivePreset(presetKey);
    if (presetKey === 'bahrain_shootout') {
      setSelectedCircuitId('bahrain');
      setSelectedDriverCode('VER');
      setStartCompound('SOFT');
      setTrackTemp(38.0);
      setScProb(0.20);
      setTrafficDensity(0.15);
      setSelectedStrategyIdx(1); // 2-Stop Attack
    } else if (presetKey === 'monaco_overcut') {
      setSelectedCircuitId('monaco');
      setSelectedDriverCode('LEC');
      setStartCompound('MEDIUM');
      setTrackTemp(28.0);
      setScProb(0.55);
      setTrafficDensity(0.35);
      setSelectedStrategyIdx(0); // 1-Stop Track Position
    } else if (presetKey === 'silverstone_highdeg') {
      setSelectedCircuitId('silverstone');
      setSelectedDriverCode('NOR');
      setStartCompound('MEDIUM');
      setTrackTemp(26.0);
      setScProb(0.30);
      setTrafficDensity(0.15);
      setSelectedStrategyIdx(1); // 2-Stop Maggots/Becketts
    } else if (presetKey === 'spa_weather') {
      setSelectedCircuitId('spa');
      setSelectedDriverCode('VER');
      setStartCompound('MEDIUM');
      setTrackTemp(22.0);
      setScProb(0.45);
      setTrafficDensity(0.20);
      setSelectedStrategyIdx(0); // 1-Stop Window Agility
    } else if (presetKey === 'sc_tactical') {
      setSelectedCircuitId('bahrain');
      setSelectedDriverCode('VER');
      setStartCompound('MEDIUM');
      setTrackTemp(34.0);
      setScProb(0.70);
      setScTriggerLap(18);
      setSelectedStrategyIdx(1); // Exploit SC Pit Delta
    } else if (presetKey === 'balanced') {
      setSelectedCircuitId('bahrain');
      setSelectedDriverCode('VER');
      setStartCompound('MEDIUM');
      setTrackTemp(34.0);
      setScProb(0.25);
      setTrafficDensity(0.15);
      setSelectedStrategyIdx(0);
    }
  };

  // Live Tactical Undercut Calculation
  const undercutAnalysis = useMemo(() => {
    if (backendUndercutRes && backendUndercutRes.fresh_tyre_pace_advantage_s !== undefined) {
      const netDelta = Number(backendUndercutRes.net_undercut_delta_s);
      const willUndercut = Boolean(backendUndercutRes.undercut_successful);
      return {
        paceAdvantagePerLap: Number(backendUndercutRes.fresh_tyre_pace_advantage_s).toFixed(2),
        netDelta: netDelta.toFixed(2),
        willUndercut,
        marginLabel: willUndercut ? (netDelta > 0.5 ? 'Strong Margin' : 'Marginal Advantage') : 'Negative Deficit',
        advice: backendUndercutRes.recommendation || (willUndercut
          ? `BOX THIS LAP TO UNDERCUT — Fresh tyres gain advantage, clearing the ${undercutGap.toFixed(1)}s gap.`
          : `STAY OUT — Gap of ${undercutGap.toFixed(1)}s is too large for a clean undercut.`),
        provenance: backendUndercutRes.provenance || 'LIVE_APPSAIL_ML'
      };
    }
    const tyreAgeDelta = Math.max(0, targetTireAge - 1);
    const paceAdvantagePerLap = 0.20 + (tyreAgeDelta * 0.065);
    const netDelta = paceAdvantagePerLap - undercutGap;
    const willUndercut = netDelta > 0.05;
    const marginLabel = willUndercut ? (netDelta > 0.5 ? 'Strong Margin' : 'Marginal Advantage') : 'Negative Deficit';

    return {
      paceAdvantagePerLap: paceAdvantagePerLap.toFixed(2),
      netDelta: netDelta.toFixed(2),
      willUndercut,
      marginLabel,
      advice: willUndercut
        ? `BOX THIS LAP TO UNDERCUT — Fresh tyres gain +${paceAdvantagePerLap.toFixed(2)}s/lap, clearing the ${undercutGap.toFixed(1)}s gap on the out-lap.`
        : `STAY OUT — Gap of ${undercutGap.toFixed(1)}s is too large for a clean undercut. Risk of falling into dirty air behind traffic.`,
      provenance: 'LOCAL_PHYSICS_FALLBACK'
    };
  }, [undercutGap, targetTireAge, backendUndercutRes]);

  // Live Safety Car Advice
  const scAnalysis = useMemo(() => {
    if (backendScRes && backendScRes.pit_window_time_savings_s !== undefined) {
      return {
        timeSavedUnderSC: Number(backendScRes.pit_window_time_savings_s).toFixed(1),
        shouldBoxNow: Boolean(backendScRes.should_pit_under_sc),
        lapsToScheduled: Number(backendScRes.laps_to_scheduled_pit),
        verdict: backendScRes.should_pit_under_sc ? 'CALL: BOX BOX BOX' : 'CALL: STAY OUT',
        reasoning: backendScRes.recommendation || `Cheap pit stop saves +${backendScRes.pit_window_time_savings_s}s under safety car delta on Lap ${scTriggerLap}.`,
        provenance: backendScRes.sc_model_provenance || 'LIVE_APPSAIL_ML'
      };
    }
    const scheduledPit = activeStrat?.pit_laps?.[0] || 25;
    const lapsToScheduled = scheduledPit - scTriggerLap;
    const greenLoss = currentCircuit.pit_loss_green ?? 24.2;
    const scLoss = currentCircuit.pit_loss_sc ?? 14.5;
    const timeSavedUnderSC = (greenLoss - scLoss).toFixed(1);
    const shouldBoxNow = lapsToScheduled >= -2 && lapsToScheduled <= 14;

    return {
      timeSavedUnderSC,
      shouldBoxNow,
      lapsToScheduled,
      verdict: shouldBoxNow ? 'CALL: BOX BOX BOX' : 'CALL: STAY OUT',
      reasoning: shouldBoxNow
        ? `Cheap pit stop saves +${timeSavedUnderSC}s under safety car delta. Pitting on Lap ${scTriggerLap} maximizes net race advantage.`
        : `Too early or already completed pit window. Remaining tyre life will suffer in final stint if boxed on Lap ${scTriggerLap}.`,
      provenance: 'Local Physics Fallback'
    };
  }, [scTriggerLap, activeStrat, currentCircuit, backendScRes]);

  // Interactive Chart Points
  const paceChartData = useMemo(() => {
    const strat1 = simulationResult.allStrats[0];
    const strat2 = (activeStrat && activeStrat.id !== strat1?.id)
      ? activeStrat
      : (simulationResult.allStrats[1] || strat1);

    if (!strat1) return [];

    let firstRecords: any[] = Array.isArray((strat1 as any).lap_records) && (strat1 as any).lap_records.length > 0
      ? (strat1 as any).lap_records
      : [];
    let secondRecords: any[] = strat2 && Array.isArray((strat2 as any).lap_records) && (strat2 as any).lap_records.length > 0
      ? (strat2 as any).lap_records
      : [];

    const totalLaps = simulationResult.totalLaps || currentCircuit.total_laps || 57;
    const base = simulationResult.adjustedBasePace || currentCircuit.base_laptime || 95.0;

    if (firstRecords.length === 0) {
      firstRecords = Array.from({ length: totalLaps }, (_, i) => ({
        lap: i + 1,
        lap_time_s: Number((base + (i % 25) * 0.08 + (totalLaps - i) * 0.03).toFixed(3))
      }));
    }
    if (secondRecords.length === 0) {
      secondRecords = Array.from({ length: totalLaps }, (_, i) => ({
        lap: i + 1,
        lap_time_s: Number((base + 0.4 + (i % 18) * 0.07 + (totalLaps - i) * 0.03).toFixed(3))
      }));
    }

    const byLap = (records: Array<Record<string, any>>) => new Map(records.map(record => [Number(record.lap), record]));
    const firstByLap = byLap(firstRecords);
    const secondByLap = byLap(secondRecords);

    const allLaps = Array.from({ length: totalLaps }, (_, i) => i + 1);

    return allLaps.map(lap => {
      const p1 = firstByLap.get(lap)?.lap_time_s ?? null;
      const p2 = secondByLap.get(lap)?.lap_time_s ?? null;
      return {
        lap,
        strat1Pace: p1 !== null ? Number(p1) : null,
        strat2Pace: p2 !== null ? Number(p2) : null,
        [strat1.name]: p1 !== null ? Number(p1) : null,
        ...(strat2 ? { [strat2.name]: p2 !== null ? Number(p2) : null } : {})
      };
    });
  }, [simulationResult, activeStrat, currentCircuit]);


  return (
    <div className="space-y-6 animate-fadeIn pb-12">
      {/* Top Banner: 3-Step Strategy Mission Control */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-[#14171E] via-[#111318] to-[#0A0C0F] border border-[#222630] p-6 sm:p-8 shadow-2xl">
        <div className="absolute top-0 right-0 -mr-16 -mt-16 w-96 h-96 bg-red-600/[0.08] rounded-full blur-3xl pointer-events-none" />
        
        {/* Header with Title and Mode Switcher */}
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-[#1C212A] pb-5 mb-6">
          <div>
            <div className="flex items-center space-x-2.5 mb-2">
              <span className="flex h-2.5 w-2.5 relative">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-[#E10600]"></span>
              </span>
              <span className="px-2.5 py-0.5 rounded-full bg-[#181B21] border border-red-500/30 text-red-400 text-[10px] font-bold tracking-wider font-mono">
                AI RACE STRATEGY BUILDER
              </span>
              <span className="px-2.5 py-0.5 rounded-full bg-[#181B21] border border-emerald-500/30 text-emerald-400 text-[10px] font-mono">
                3 DIRECT STEPS
              </span>
            </div>
            
            <h1 className="font-display font-black text-2xl sm:text-4xl text-white uppercase italic tracking-tight">
              {currentCircuit.name} <span className="text-[#858B95]">•</span> <span className="text-[#E10600]">#{currentDriver.number} {currentDriver.name}</span>
            </h1>
            <p className="text-xs text-[#858B95] mt-1 max-w-xl font-normal">
              Select your driver and race below. The engine calculates the winning pit strategy and optimal pit window.
            </p>
          </div>

          {/* Header Controls: Proof & Mode Switcher */}
          <div className="flex flex-wrap items-center gap-2 self-start md:self-auto">
            <button
              onClick={() => setShowProofModal(true)}
              className="flex items-center space-x-1.5 px-3.5 py-2 rounded-xl bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 text-xs font-bold transition-all cursor-pointer shadow-md shadow-emerald-950/20"
              title="Click to view scientific accuracy, 53,087 real telemetry laps, and backtest proof"
            >
              <ShieldCheck className="w-4 h-4 text-emerald-400" />
              <span>Proof & Accuracy</span>
            </button>

            <button
              onClick={() => setShowCustomModal(true)}
              className="flex items-center space-x-1.5 px-3.5 py-2 rounded-xl bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30 text-xs font-bold transition-all cursor-pointer shadow-md shadow-purple-950/20"
              title="Define custom stint laps & compounds to evaluate under FIA Article 30.5 rules and ML model"
            >
              <Sliders className="w-4 h-4 text-purple-400" />
              <span>Custom Stint Evaluator</span>
            </button>

            <div className="flex items-center gap-1 bg-[#0A0C0F] p-1.5 rounded-xl border border-[#222630]">
              <button
                onClick={() => setIsProMode(false)}
                className={`flex items-center space-x-1.5 px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all cursor-pointer ${
                  !isProMode
                    ? 'bg-[#E10600] text-white shadow-md shadow-red-950/40'
                    : 'text-[#858B95] hover:text-white'
                }`}
              >
                <span>🏎️ Simple View</span>
              </button>
              <button
                onClick={() => setIsProMode(true)}
                className={`flex items-center space-x-1.5 px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all cursor-pointer ${
                  isProMode
                    ? 'bg-[#181B21] text-white border border-[#2D3340]'
                    : 'text-[#858B95] hover:text-white'
                }`}
              >
                <span>⚙️ Pro Telemetry</span>
              </button>
            </div>
          </div>
        </div>

        {/* Grand Prix Benchmark Presets Bar */}
        <div className="p-4 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-mono font-bold text-white flex items-center space-x-2">
              <span className="text-[#E10600]">🏁</span>
              <span>INTERACTIVE GRAND PRIX PRESET SCENARIOS</span>
            </span>
            <span className="text-[10px] font-mono text-[#858B95]">1-Click Real Simulation Setup</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2">
            {[
              { key: 'bahrain_shootout', label: 'Bahrain 1-vs-2 Stop', desc: 'Sakhir High Thermal Wear' },
              { key: 'monaco_overcut', label: 'Monaco Overcut', desc: 'Low Deg & Track Position' },
              { key: 'silverstone_highdeg', label: 'Silverstone High-G', desc: 'Maggots/Becketts Stress' },
              { key: 'spa_weather', label: 'Spa Dynamic Weather', desc: '7.0km Window Agility' },
              { key: 'sc_tactical', label: 'Safety Car Tactical', desc: 'Lap 18 SC Delta Exploitation' }
            ].map(p => (
              <button
                key={p.key}
                onClick={() => applyPreset(p.key)}
                className={`p-2.5 rounded-xl text-left border transition-all cursor-pointer ${
                  activePreset === p.key
                    ? 'bg-[#181B21] border-[#E10600] shadow-md shadow-red-950/30'
                    : 'bg-[#111318] border-[#222630] hover:border-[#384050]'
                }`}
              >
                <div className={`text-xs font-mono font-bold ${activePreset === p.key ? 'text-[#E10600]' : 'text-white'}`}>
                  {activePreset === p.key ? `✓ ${p.label}` : p.label}
                </div>
                <div className="text-[10px] text-[#858B95] truncate mt-0.5">{p.desc}</div>
              </button>
            ))}
          </div>
        </div>

        {/* 3 Step Interactive Row */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* STEP 1: CHOOSE DRIVER */}
          <div className="bg-[#111318] p-4 rounded-2xl border border-[#222630] flex flex-col justify-between shadow-lg hover:border-[#384050] transition-colors">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-[11px] font-bold text-red-400 uppercase tracking-wider font-mono flex items-center space-x-1">
                  <span>STEP 1</span>
                  <span>•</span>
                  <span>DRIVER</span>
                </span>
                <span className="text-xs font-bold text-white font-mono flex items-center space-x-1.5">
                  <span
                    className="w-2 h-2 rounded-full inline-block"
                    style={{ backgroundColor: DRIVER_TEAM_META[currentDriver.code]?.dot || '#E10600' }}
                  />
                  <span>#{currentDriver.number} {currentDriver.code}</span>
                </span>
              </div>

              <select
                value={selectedDriverCode}
                onChange={(e) => {
                  setSelectedDriverCode(e.target.value);
                  setSelectedStrategyIdx(0);
                  setActivePreset(null);
                }}
                className="w-full bg-[#0D0F14] border border-[#222630] text-white text-xs font-semibold rounded-xl px-3 py-2.5 outline-none focus:border-[#E10600] transition-colors cursor-pointer"
              >
                {drivers.map(d => (
                  <option key={d.code} value={d.code}>
                    #{d.number} {d.name} ({d.team})
                  </option>
                ))}
              </select>

              {/* Quick Driver Pills */}
              <div className="mt-2.5 flex flex-wrap gap-1">
                {['VER', 'HAM', 'NOR', 'LEC', 'SAI', 'PIA', 'ALO', 'RUS'].map(code => {
                  const meta = DRIVER_TEAM_META[code];
                  const isSelected = selectedDriverCode === code;
                  return (
                    <button
                      key={code}
                      onClick={() => {
                        setSelectedDriverCode(code);
                        setSelectedStrategyIdx(0);
                        setActivePreset(null);
                      }}
                      className={`px-2.5 py-1 rounded-lg text-[11px] font-bold font-mono transition-all cursor-pointer flex items-center space-x-1.5 ${
                        isSelected
                          ? 'bg-[#E10600] text-white shadow-lg shadow-red-950/50 font-black'
                          : 'bg-[#0D0F14] text-[#858B95] hover:text-white hover:bg-[#181B21] border border-[#222630]'
                      }`}
                    >
                      <span
                        className="w-1.5 h-1.5 rounded-full inline-block"
                        style={{ backgroundColor: meta?.dot || '#888' }}
                      />
                      <span>{isSelected ? `✓ ${code}` : code}</span>
                    </button>
                  );
                })}
              </div>
            </div>
            <p className="text-[10px] text-[#858B95] mt-2 font-mono flex items-center justify-between">
              <span>Chassis: <span className="text-white font-semibold">{currentDriver.team}</span></span>
               <span className="text-emerald-400 font-mono">Pace Delta: {typeof simulationResult.carDelta === 'number' ? `${simulationResult.carDelta >= 0 ? '+' : ''}${simulationResult.carDelta.toFixed(2)}s/lap` : 'UNAVAILABLE'}</span>
            </p>
          </div>

          {/* STEP 2: CHOOSE GRAND PRIX */}
          <div className="bg-[#111318] p-4 rounded-2xl border border-[#222630] flex flex-col justify-between shadow-lg hover:border-[#384050] transition-colors">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-[11px] font-bold text-amber-400 uppercase tracking-wider font-mono flex items-center space-x-1">
                  <span>STEP 2</span>
                  <span>•</span>
                  <span>CIRCUIT</span>
                </span>
                <span className="text-xs font-bold text-amber-300 font-mono">{currentCircuit.total_laps} LAPS</span>
              </div>

              <select
                value={selectedCircuitId}
                onChange={(e) => {
                  setSelectedCircuitId(e.target.value);
                  setSelectedStrategyIdx(0);
                  setActivePreset(null);
                }}
                className="w-full bg-[#0D0F14] border border-[#222630] text-white text-xs font-semibold rounded-xl px-3 py-2.5 outline-none focus:border-[#E10600] transition-colors cursor-pointer"
              >
                {circuits.map(c => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.total_laps} Laps)
                  </option>
                ))}
              </select>

              {/* Quick Circuit Pills */}
              <div className="mt-2.5 flex flex-wrap gap-1">
                {[
                  { id: 'bahrain', label: '🇧🇭 Bahrain' },
                  { id: 'monaco', label: '🇲🇨 Monaco' },
                  { id: 'silverstone', label: '🇬🇧 Silverstone' },
                  { id: 'monza', label: '🇮🇹 Monza' },
                  { id: 'spa', label: '🇧🇪 Spa' },
                  { id: 'suzuka', label: '🇯🇵 Suzuka' }
                ].map(tr => (
                  <button
                    key={tr.id}
                    onClick={() => {
                      setSelectedCircuitId(tr.id);
                      setSelectedStrategyIdx(0);
                      setActivePreset(null);
                    }}
                    className={`px-2.5 py-1 rounded-lg text-[11px] font-bold font-mono transition-all cursor-pointer ${
                      selectedCircuitId === tr.id
                        ? 'bg-amber-500 text-black shadow-lg shadow-amber-950/50 font-black'
                        : 'bg-[#0D0F14] text-[#858B95] hover:text-white hover:bg-[#181B21] border border-[#222630]'
                    }`}
                  >
                    {selectedCircuitId === tr.id ? `✓ ${tr.label}` : tr.label}
                  </button>
                ))}
              </div>
            </div>
            <p className="text-[10px] text-[#858B95] mt-2 font-mono flex items-center justify-between">
              <span>{currentCircuit.location}</span>
              <span className="text-amber-400 font-semibold uppercase">{currentCircuit.degradation_severity} Wear</span>
            </p>
          </div>

          {/* STEP 3: STARTING TYRE & PRESETS */}
          <div className="bg-[#111318] p-4 rounded-2xl border border-[#222630] flex flex-col justify-between shadow-lg hover:border-[#384050] transition-colors">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-[11px] font-bold text-emerald-400 uppercase tracking-wider font-mono flex items-center space-x-1">
                  <span>STEP 3</span>
                  <span>•</span>
                  <span>TYRE & PRESETS</span>
                </span>
                <span className="text-xs font-bold text-white font-mono">{startCompound}</span>
              </div>

              <select
                value={startCompound}
                onChange={(e) => {
                  setStartCompound(e.target.value);
                  setSelectedStrategyIdx(0);
                  setActivePreset(null);
                }}
                className="w-full bg-[#0D0F14] border border-[#222630] text-white text-xs font-semibold rounded-xl px-3 py-2.5 outline-none focus:border-[#E10600] transition-colors cursor-pointer"
              >
                <option value="SOFT">🔴 Soft (Fast Attack, High Deg)</option>
                <option value="MEDIUM">🟡 Medium (Balanced Flexibility)</option>
                <option value="HARD">⚪ Hard (Long Stint Durability)</option>
              </select>

              {/* 1-Click Tactical Scenario Presets */}
              <div className="mt-2.5 flex flex-wrap gap-1">
                {[
                  { key: 'bahrain_shootout', label: '🇧🇭 Bahrain 1/2-Stop' },
                  { key: 'monaco_overcut', label: '🇲🇨 Monaco Overcut' },
                  { key: 'silverstone_highdeg', label: '🇬🇧 Silverstone' },
                  { key: 'spa_weather', label: '🇧🇪 Spa Weather' },
                  { key: 'sc_tactical', label: '🚨 Safety Car' }
                ].map(p => (
                  <button
                    key={p.key}
                    onClick={() => applyPreset(p.key)}
                    className={`px-2 py-0.5 rounded text-[10px] font-bold font-mono transition-all cursor-pointer ${
                      activePreset === p.key
                        ? 'bg-emerald-500 text-black shadow-md shadow-emerald-950/50 font-black'
                        : 'bg-[#0D0F14] text-[#858B95] hover:text-white hover:bg-[#181B21] border border-[#222630]'
                    }`}
                  >
                    {activePreset === p.key ? `✓ ${p.label}` : p.label}
                  </button>
                ))}
              </div>
            </div>
            <p className="text-[10px] text-[#858B95] mt-2 font-mono flex items-center justify-between">
              <span>Pit Delta: {(currentCircuit.pit_loss_green ?? 24.2).toFixed(1)}s</span>
              <span className="text-emerald-400 font-mono font-semibold">SC Gain: -{((currentCircuit.pit_loss_green ?? 24.2) - (currentCircuit.pit_loss_sc ?? 14.5)).toFixed(1)}s</span>
            </p>
          </div>
        </div>
      </div>

      {/* Hero Prediction Callout: The Currently Selected / Optimal Strategy */}
      <div className="p-6 rounded-3xl bg-gradient-to-r from-[#14171E] via-[#111318] to-[#0A0C0F] border border-emerald-500/40 border-l-8 border-l-[#E10600] shadow-2xl relative overflow-hidden transition-all">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-5">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <Award className="w-5 h-5 text-emerald-400" />
              <span className="text-xs font-black uppercase tracking-widest text-emerald-400 font-mono">
                {activeStrat.is_recommended ? 'AI PREDICTED WINNING STRATEGY' : 'ALTERNATIVE RACE PLAN'}
              </span>
              <span className="text-[10px] font-mono font-bold px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/40">
                {activeStrat.rank === 1 ? 'Rank #1 (Fastest)' : `Rank #${activeStrat.rank}`}
              </span>
              <span className={`text-[10px] font-mono font-bold px-2.5 py-0.5 rounded-full border ${
                isBackendSimulating
                  ? 'bg-blue-500/20 text-blue-300 border-blue-500/40 animate-pulse'
                  : simulationResult.is_ml_powered
                  ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
                  : 'bg-zinc-800 text-zinc-300 border-zinc-700'
              }`}>
                {isBackendSimulating ? 'SIMULATING (LIVE ML)...' : (simulationResult.is_ml_powered ? 'LIVE APPSAIL ML' : 'CALIBRATED PHYSICS')}
              </span>
              {simulationResult.is_offline_fallback && (
                <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/40">
                  FALLBACK: {simulationResult.fallback_reason || 'Physics Engine'}
                </span>
              )}
              {simulationResult.candidates_evaluated && (
                <span className="hidden sm:inline-flex text-[10px] font-mono text-zinc-400 px-2 py-0.5 rounded-full bg-zinc-850 border border-zinc-750">
                  {simulationResult.candidates_evaluated} candidates evaluated ({simulationResult.search_method || 'coarse-to-fine lattice'})
                </span>
              )}
              {activePreset && (
                <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/40">
                  Preset: {activePreset.toUpperCase()}
                </span>
              )}
            </div>

            <h2 className="text-2xl sm:text-3xl font-display font-black text-white uppercase italic tracking-tight">
              {activeStrat.name}
            </h2>
            <p className="text-xs sm:text-sm text-[#858B95] max-w-2xl leading-relaxed">
              {activeStrat.tactical_summary}
            </p>

            {/* Engineer Live Radio Box */}
            <div className="flex items-center space-x-2 bg-[#08090B] border border-[#222630] px-3.5 py-2 rounded-xl text-xs font-mono text-[#858B95] mt-2 shadow-inner">
              <Radio className="w-4 h-4 text-red-500 animate-pulse shrink-0" />
              <span className="text-amber-400 font-bold shrink-0">PIT WALL RADIO:</span>
              <span className="italic text-[#F4F3EF] truncate">
                "Box, box, box! Call driver on Lap {activeStrat.pit_laps.join(' and Lap ')}. Fit {activeStrat.stints[1]?.compound || 'HARD'} tyres."
              </span>
            </div>
          </div>

          {/* Telemetry Gauge Display */}
          <div className="flex items-center gap-4 bg-[#08090B] p-4 rounded-2xl border border-[#222630] shadow-lg shrink-0">
            <div className="text-center px-2">
              <span className="text-[10px] text-[#858B95] font-mono block">OPTIMALITY DELTA</span>
              <span className={`text-2xl font-black font-mono ${activeStrat.delta_to_best_s === 0 ? 'text-emerald-400' : 'text-amber-400'}`}>
                {activeStrat.delta_to_best_s === 0 ? '0.000s' : `+${activeStrat.delta_to_best_s.toFixed(2)}s`}
              </span>
            </div>
            <div className="h-8 w-[1px] bg-[#222630]" />
            <div className="text-center px-2">
              <span className="text-[10px] text-[#858B95] font-mono block">BOX IN-WINDOW</span>
              <span className="text-2xl font-black text-[#E10600] font-mono">
                LAPS {activeStrat.optimal_pit_window[0]}–{activeStrat.optimal_pit_window[1]}
              </span>
            </div>
            <div className="h-8 w-[1px] bg-[#222630]" />
            <div className="text-center px-2">
              <span className="text-[10px] text-[#858B95] font-mono block">TOTAL TIME</span>
              <span className="text-lg font-bold text-white font-mono">
                {activeStrat.formatted_time}
              </span>
            </div>
          </div>
        </div>

        {/* Visual Horizontal Stint Timeline */}
        <div className="mt-6 pt-5 border-t border-[#1C212A]">
          <div className="flex items-center justify-between text-xs text-[#858B95] mb-2 font-mono">
            <span className="flex items-center space-x-1.5">
              <Layers className="w-3.5 h-3.5 text-emerald-400" />
              <span>TYRE STINT PROGRESSION</span>
            </span>
            <span>LAP 1 ➔ LAP {currentCircuit.total_laps}</span>
          </div>

          <div className="h-11 w-full rounded-xl overflow-hidden bg-[#08090B] border border-[#222630] flex shadow-inner">
            {activeStrat.stints.map((st: any, i: number) => {
              const cfg = COMPOUND_CONFIG[st.compound] || COMPOUND_CONFIG.MEDIUM;
              const widthPct = (st.laps / currentCircuit.total_laps) * 100;
              return (
                <div
                  key={i}
                  style={{ width: `${widthPct}%`, backgroundColor: cfg.color }}
                  className="h-full relative group transition-all flex items-center justify-between px-3 font-mono text-xs font-black text-black shadow-md border-r-2 border-[#08090B]"
                >
                  <span className="truncate flex items-center space-x-1">
                    <span>{st.compound === 'SOFT' ? '🔴' : st.compound === 'MEDIUM' ? '🟡' : '⚪'}</span>
                    <span>STINT {i + 1}: {st.compound}</span>
                  </span>
                  <span className="text-[10px] bg-black/50 text-white px-2 py-0.5 rounded font-bold">
                    {st.laps} LAPS (L{st.start_lap}–{st.end_lap})
                  </span>
                </div>
              );
            })}
          </div>

          {/* Pit Markers on Timeline */}
          <div className="flex justify-between items-center text-[11px] text-[#858B95] font-mono mt-2.5 px-1">
            <span className="flex items-center space-x-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 shadow-[0_0_6px_#10B981]" />
              <span className="text-white font-semibold">GRID START</span>
            </span>
            <span className="flex items-center space-x-2 text-amber-300 font-bold bg-amber-500/10 px-2.5 py-0.5 rounded border border-amber-500/30">
              <Flag className="w-3.5 h-3.5 text-amber-400" />
              <span>PIT CALL: LAP {activeStrat.pit_laps.join(' & LAP ')}</span>
            </span>
            <span className="flex items-center space-x-1.5">
              <Flag className="w-3.5 h-3.5 text-[#E10600]" />
              <span className="text-white font-semibold">CHEQUERED FLAG</span>
            </span>
          </div>
        </div>
      </div>

      {/* Pro Mode Live Tuning Sliders */}
      {isProMode ? (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 p-5 rounded-2xl bg-[#111318] border border-[#222630] animate-fadeIn">
          {/* Track Temperature Live Slider */}
          <div className="bg-[#181B21] p-3.5 rounded-xl border border-[#222630]">
            <div className="flex justify-between items-center mb-1">
              <span className="text-[11px] font-bold text-[#858B95] uppercase tracking-wider flex items-center space-x-1">
                <Thermometer className="w-3.5 h-3.5 text-amber-400" />
                <span>Track Temp</span>
              </span>
              <span className={`text-xs font-mono font-bold ${trackTemp > 40 ? 'text-red-400' : 'text-amber-400'}`}>
                {trackTemp.toFixed(1)}°C {trackTemp > 40 && '🔥 HIGH WEAR'}
              </span>
            </div>
            <input
              type="range"
              min="20"
              max="55"
              step="0.5"
              value={trackTemp}
              onChange={(e) => {
                setTrackTemp(parseFloat(e.target.value));
                setActivePreset(null);
              }}
              className="w-full accent-[#E10600] h-2 bg-[#08090B] rounded-lg cursor-pointer mt-1"
            />
            <div className="flex justify-between text-[10px] text-[#858B95] font-mono mt-1">
              <span>20°C (Cool)</span>
              <span>34°C (Normal)</span>
              <span>55°C (Extreme)</span>
            </div>
          </div>

          {/* Safety Car Risk Live Slider */}
          <div className="bg-[#181B21] p-3.5 rounded-xl border border-[#222630]">
            <div className="flex justify-between items-center mb-1">
              <span className="text-[11px] font-bold text-[#858B95] uppercase tracking-wider flex items-center space-x-1">
                <ShieldAlert className="w-3.5 h-3.5 text-blue-400" />
                <span>Safety Car Risk</span>
              </span>
              <span className="text-xs font-mono font-bold text-blue-400">
                {Math.round(scProb * 100)}% Risk
              </span>
            </div>
            <input
              type="range"
              min="0"
              max="0.80"
              step="0.05"
              value={scProb}
              onChange={(e) => {
                setScProb(parseFloat(e.target.value));
                setActivePreset(null);
              }}
              className="w-full accent-blue-500 h-2 bg-[#08090B] rounded-lg cursor-pointer mt-1"
            />
            <div className="flex justify-between text-[10px] text-[#858B95] font-mono mt-1">
              <span>0% Clean</span>
              <span>30% Standard</span>
              <span>80% Chaos</span>
            </div>
          </div>

          {/* Traffic Density Slider */}
          <div className="bg-[#181B21] p-3.5 rounded-xl border border-[#222630]">
            <div className="flex justify-between items-center mb-1">
              <span className="text-[11px] font-bold text-[#858B95] uppercase tracking-wider flex items-center space-x-1">
                <Clock className="w-3.5 h-3.5 text-purple-400" />
                <span>Traffic Penalty</span>
              </span>
              <span className="text-xs font-mono font-bold text-purple-400">
                +{(trafficDensity * 8.0).toFixed(1)}s exposure
              </span>
            </div>
            <input
              type="range"
              min="0"
              max="0.40"
              step="0.05"
              value={trafficDensity}
              onChange={(e) => {
                setTrafficDensity(parseFloat(e.target.value));
                setActivePreset(null);
              }}
              className="w-full accent-purple-500 h-2 bg-[#08090B] rounded-lg cursor-pointer mt-1"
            />
            <div className="flex justify-between text-[10px] text-[#858B95] font-mono mt-1">
              <span>Clear Air</span>
              <span>Medium Pack</span>
              <span>DRS Train</span>
            </div>
          </div>
        </div>
      ) : (
        <div className="p-4 rounded-2xl bg-[#111318] border border-[#222630] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center space-x-3">
            <span className="text-lg">💡</span>
            <div>
              <h4 className="text-xs sm:text-sm font-bold text-white">Need to simulate rain, track temperature, or safety cars?</h4>
              <p className="text-[11px] text-[#858B95]">Switch to Pro Telemetry mode at the top right to customize environmental and race conditions.</p>
            </div>
          </div>
          <button
            onClick={() => setIsProMode(true)}
            className="px-4 py-2 rounded-xl bg-[#181B21] hover:bg-[#222630] text-[#F4F3EF] border border-[#222630] text-xs font-semibold transition-all cursor-pointer self-start sm:self-auto"
          >
            ⚙️ Open Pro Mode
          </button>
        </div>
      )}

      {/* Strategy Candidates Selection Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Evaluated Candidate Plans */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider flex items-center space-x-2">
              <Layers className="w-4 h-4 text-[#E10600]" />
              <span>Simulated Strategy Options</span>
            </h3>
            <span className="text-xs font-mono text-emerald-400">Live Evaluated</span>
          </div>

          <div className="space-y-3">
            {simulationResult.allStrats.map((strat: any, idx: number) => {
              const isSelected = selectedStrategyIdx === idx;
              const planLetters = ['PLAN A', 'PLAN B', 'PLAN C', 'PLAN D'];
              const planTag = planLetters[idx] || `PLAN ${idx + 1}`;
              return (
                <div
                  key={strat.id}
                  onClick={() => setSelectedStrategyIdx(idx)}
                  className={`p-4 rounded-2xl border transition-all duration-200 cursor-pointer ${
                    isSelected
                      ? 'bg-[#181B21] border-emerald-500 shadow-xl shadow-emerald-950/40 ring-1 ring-emerald-500'
                      : 'bg-[#111318] border-[#222630] hover:border-[#384050] hover:bg-[#151820]'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-2.5">
                      <span className={`px-2 py-0.5 rounded font-mono text-[10px] font-black tracking-wider ${
                        strat.rank === 1 ? 'bg-[#E10600] text-white shadow-sm' : 'bg-[#181B21] text-[#858B95] border border-[#222630]'
                      }`}>
                        {planTag}
                      </span>
                      <h4 className="font-bold text-white text-sm tracking-tight">{strat.name}</h4>
                    </div>

                    {isSelected ? (
                      <span className="px-2.5 py-0.5 rounded-full bg-emerald-500 text-black text-[10px] font-black tracking-wide font-mono shadow-sm flex items-center space-x-1">
                        <span>✓ ACTIVE</span>
                      </span>
                    ) : strat.is_recommended ? (
                      <span className="px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 text-[10px] font-bold border border-emerald-500/30">
                        RECOMMENDED
                      </span>
                    ) : (
                      <span className="text-[10px] text-[#858B95] font-mono">
                        Click to view
                      </span>
                    )}
                  </div>

                  {/* Stint Mini-Bar with Pirelli colored compounds */}
                  <div className="mt-3 flex h-3 w-full rounded-md overflow-hidden bg-black/60 border border-[#222630] shadow-inner">
                    {strat.stints.map((st: any, i: number) => (
                      <div
                        key={i}
                        style={{
                          width: `${(st.laps / currentCircuit.total_laps) * 100}%`,
                          backgroundColor: COMPOUND_CONFIG[st.compound]?.color || '#888'
                        }}
                        className="h-full border-r border-black/40 last:border-r-0"
                        title={`${st.compound}: ${st.laps} Laps`}
                      />
                    ))}
                  </div>

                  {/* Stint Compounds list & Delta */}
                  <div className="mt-3 flex items-center justify-between text-xs font-mono">
                    <div className="flex items-center space-x-1 text-[#858B95] text-[11px]">
                      {strat.stints.map((st: any, i: number) => (
                        <span key={i} className="flex items-center">
                          <span className="font-bold text-white">{st.compound[0]}</span>
                          <span className="text-[#858B95] text-[9px] mr-1">({st.laps}L)</span>
                          {i < strat.stints.length - 1 && <span className="text-[#575D68] mr-1">➔</span>}
                        </span>
                      ))}
                    </div>
                    <span className={strat.delta_to_best_s === 0 ? 'text-emerald-400 font-bold' : 'text-amber-400 font-semibold'}>
                      {strat.delta_to_best_s === 0 ? 'FASTEST' : `+${strat.delta_to_best_s.toFixed(2)}s`}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right 2 Columns: Live Strategy Telemetry & Pace Projection */}
        <div className="lg:col-span-2 space-y-6">
          {/* Detailed Selected Strategy Card */}
          <div className="p-6 rounded-3xl bg-[#111318] border border-[#222630] space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#1C212A] pb-4">
              <div>
                <h3 className="text-lg font-display font-black text-white uppercase italic">{activeStrat.name}</h3>
                <p className="text-xs text-[#858B95] mt-0.5">{activeStrat.tactical_summary}</p>
              </div>

              <div className="flex items-center space-x-3 bg-[#08090B] px-4 py-2 rounded-xl border border-[#222630]">
                <div>
                  <span className="text-[10px] text-[#858B95] font-mono block">PLANNED STOPS</span>
                  <span className="text-sm font-black text-white font-mono">{activeStrat.stops} STOP{activeStrat.stops > 1 ? 'S' : ''}</span>
                </div>
                <div className="h-6 w-[1px] bg-[#222630]" />
                <div>
                  <span className="text-[10px] text-[#858B95] font-mono block">PIT LAPS</span>
                  <span className="text-sm font-black text-[#E10600] font-mono">L{activeStrat.pit_laps.join(', L')}</span>
                </div>
              </div>
            </div>

            {/* Stint Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              {activeStrat.stints.map((st: any, i: number) => {
                const cfg = COMPOUND_CONFIG[st.compound] || COMPOUND_CONFIG.MEDIUM;
                return (
                  <div key={i} className="p-3.5 rounded-2xl bg-[#08090B] border border-[#222630] space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-mono text-[#858B95]">STINT {st.stint_num}</span>
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${cfg.bg} ${cfg.text} border ${cfg.border}`}>
                        {st.compound}
                      </span>
                    </div>
                    <div className="text-base font-black text-white font-mono">
                      {st.laps} LAPS <span className="text-xs font-normal text-[#858B95]">(L{st.start_lap} ➔ L{st.end_lap})</span>
                    </div>
                    <div className="text-[11px] text-[#858B95] font-mono flex justify-between">
                      <span>Degradation:</span>
                       <span className="text-amber-400 font-bold">{typeof st.expected_deg === 'number' ? `+${st.expected_deg.toFixed(1)}s` : 'UNAVAILABLE'}</span>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Live Lap-by-Lap Pace Projection Chart */}
            <div className="pt-2">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-bold text-white uppercase tracking-wider flex items-center space-x-1.5">
                  <Activity className="w-4 h-4 text-emerald-400" />
                  <span>Projected Race Pace & Pit Dips (Seconds / Lap)</span>
                </span>
                <span className="text-[11px] font-mono text-[#858B95]">Lap 1 to {currentCircuit.total_laps}</span>
              </div>

              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={paceChartData} margin={{ top: 10, right: 20, left: 10, bottom: 15 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1C212A" />
                    <XAxis 
                      dataKey="lap" 
                      stroke="#5E646E" 
                      fontSize={11} 
                      label={{ value: 'Lap Number', position: 'insideBottom', offset: -8, fill: '#5E646E', fontSize: 10 }} 
                    />
                    <YAxis 
                      domain={['dataMin - 1', 'dataMax + 1']} 
                      stroke="#5E646E" 
                      fontSize={11} 
                      tickFormatter={(v) => `${Number(v).toFixed(0)}s`}
                      label={{ value: 'Lap Time (s)', angle: -90, position: 'insideLeft', fill: '#5E646E', fontSize: 10 }} 
                    />
                    <Tooltip 
                      contentStyle={{ backgroundColor: '#111318', borderColor: '#222630', borderRadius: '12px', fontSize: '11px', fontFamily: 'monospace' }} 
                      formatter={(value: any, name: any) => [`${Number(value).toFixed(3)}s`, name]}
                    />
                    <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
                    <Line 
                      type="monotone" 
                      dataKey="strat1Pace" 
                      name={simulationResult.allStrats[0]?.name || 'Plan A (Fastest)'} 
                      stroke="#10B981" 
                      strokeWidth={2} 
                      dot={false} 
                      isAnimationActive={false} 
                    />
                    <Line 
                      type="monotone" 
                      dataKey="strat2Pace" 
                      name={((activeStrat && activeStrat.id !== simulationResult.allStrats[0]?.id) ? activeStrat : simulationResult.allStrats[1])?.name || 'Alternative Plan'} 
                      stroke="#F59E0B" 
                      strokeWidth={2} 
                      strokeDasharray="4 4" 
                      dot={false} 
                      isAnimationActive={false} 
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Tactical Undercut Battle & Safety Car Live Advisor */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Undercut Battle Simulator */}
        <div className="p-6 rounded-3xl bg-[#111318] border border-[#222630] space-y-4">
          <div className="flex items-center justify-between border-b border-[#1C212A] pb-3">
            <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider flex items-center space-x-2">
              <Zap className="w-4 h-4 text-amber-400" />
              <span>Live Undercut Battle Calculator</span>
            </h3>
            <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold font-mono ${
              undercutAnalysis.willUndercut ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-red-500/20 text-red-400 border border-red-500/30'
            }`}>
              {undercutAnalysis.willUndercut ? 'UNDERCUT VIABLE' : 'GAP TOO LARGE'}
            </span>
          </div>

          <div className="space-y-4">
            {/* Gap Slider */}
            <div>
              <div className="flex justify-between text-xs font-mono mb-1">
                <span className="text-[#858B95]">Current Gap to Car Ahead:</span>
                <span className="text-amber-400 font-bold">{undercutGap.toFixed(1)} seconds</span>
              </div>
              <input
                type="range"
                min="0.3"
                max="4.5"
                step="0.1"
                value={undercutGap}
                onChange={(e) => setUndercutGap(parseFloat(e.target.value))}
                className="w-full accent-amber-400 h-2 bg-[#08090B] rounded-lg cursor-pointer"
              />
            </div>

            {/* Target Tyre Age Slider */}
            <div>
              <div className="flex justify-between text-xs font-mono mb-1">
                <span className="text-[#858B95]">Rival Tyre Age (Worn):</span>
                <span className="text-red-400 font-bold">{targetTireAge} Laps Old</span>
              </div>
              <input
                type="range"
                min="10"
                max="40"
                step="1"
                value={targetTireAge}
                onChange={(e) => setTargetTireAge(parseInt(e.target.value))}
                className="w-full accent-red-400 h-2 bg-[#08090B] rounded-lg cursor-pointer"
              />
            </div>

            {/* Tactical Advice Box */}
            <div className={`p-4 rounded-2xl border text-xs space-y-1.5 ${
              undercutAnalysis.willUndercut
                ? 'bg-emerald-950/20 border-emerald-800/40 text-emerald-200'
                : 'bg-red-950/20 border-red-800/40 text-red-200'
            }`}>
              <div className="flex items-center space-x-2 font-bold font-mono">
                <span>VERDICT: {undercutAnalysis.willUndercut ? 'BOX THIS LAP' : 'STAY OUT'}</span>
                <span className="text-[#858B95]">({undercutAnalysis.marginLabel})</span>
              </div>
              <p className="leading-relaxed text-[11px] opacity-90">{undercutAnalysis.advice}</p>
            </div>
          </div>
        </div>

        {/* Safety Car Advisor */}
        <div className="p-6 rounded-3xl bg-[#111318] border border-[#222630] space-y-4">
          <div className="flex items-center justify-between border-b border-[#1C212A] pb-3">
            <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider flex items-center space-x-2">
              <ShieldAlert className="w-4 h-4 text-blue-400" />
              <span>Safety Car Strategy Advisor</span>
            </h3>
            <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold font-mono ${
              scAnalysis.shouldBoxNow ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
            }`}>
              {scAnalysis.verdict}
            </span>
          </div>

          <div className="space-y-4">
            {/* SC Trigger Lap Slider */}
            <div>
              <div className="flex justify-between text-xs font-mono mb-1">
                <span className="text-[#858B95]">Safety Car Deployed on Lap:</span>
                <span className="text-blue-400 font-bold">Lap {scTriggerLap} of {currentCircuit.total_laps}</span>
              </div>
              <input
                type="range"
                min="5"
                max={currentCircuit.total_laps - 5}
                step="1"
                value={scTriggerLap}
                onChange={(e) => setScTriggerLap(parseInt(e.target.value))}
                className="w-full accent-blue-400 h-2 bg-[#08090B] rounded-lg cursor-pointer"
              />
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs font-mono">
              <div className="p-3 rounded-2xl bg-[#08090B] border border-[#222630]">
                <span className="text-[#858B95] block text-[10px]">TIME SAVED UNDER SC</span>
                <span className="text-emerald-400 font-bold text-sm">+{scAnalysis.timeSavedUnderSC}s</span>
              </div>
              <div className="p-3 rounded-2xl bg-[#08090B] border border-[#222630]">
                <span className="text-[#858B95] block text-[10px]">PLANNED PIT GAP</span>
                <span className="text-white font-bold text-sm">{scAnalysis.lapsToScheduled} Laps</span>
              </div>
            </div>

            {/* SC Advice Box */}
            <div className={`p-4 rounded-2xl border text-xs space-y-1.5 ${
              scAnalysis.shouldBoxNow
                ? 'bg-blue-950/20 border-blue-800/40 text-blue-200'
                : 'bg-amber-950/20 border-amber-800/40 text-amber-200'
            }`}>
              <div className="flex items-center space-x-2 font-bold font-mono">
                <span>RACE ENGINEER: {scAnalysis.verdict}</span>
              </div>
              <p className="leading-relaxed text-[11px] opacity-90">{scAnalysis.reasoning}</p>
            </div>
          </div>
        </div>
      </div>

      {/* SCIENTIFIC PROOF & ACCURACY MODAL */}
      {showProofModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-md animate-in fade-in duration-200">
          <div className="bg-[#111318] border border-[#2D3340] rounded-3xl max-w-2xl w-full p-6 sm:p-8 shadow-2xl relative text-left max-h-[90vh] overflow-y-auto">
            <button
              onClick={() => setShowProofModal(false)}
              className="absolute top-5 right-5 p-2 rounded-xl bg-[#181B21] text-[#858B95] hover:text-white transition-colors cursor-pointer border border-[#222630]"
            >
              <X className="w-4 h-4" />
            </button>

            <div className="flex items-center space-x-3 mb-6">
              <div className="w-10 h-10 rounded-2xl bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center shadow-lg shadow-emerald-950/40">
                <ShieldCheck className="w-6 h-6 text-emerald-400" />
              </div>
              <div>
                <h3 className="text-xl font-display font-black text-white uppercase italic tracking-wide">
                  Scientific Proof & Accuracy Benchmark
                </h3>
                <p className="text-xs text-[#858B95] font-mono">
                  Calibrated on authentic historical telemetry and verified against FIA results
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5 my-5">
              {/* Proof Pillar 1 */}
              <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
                <div className="flex items-center space-x-2 text-emerald-400 text-xs font-mono font-bold uppercase mb-1">
                  <CheckCircle2 className="w-4 h-4" />
                  <span>53,087 Clean-Lap Dataset</span>
                </div>
                <h4 className="text-sm font-bold text-white">Authentic Race Data</h4>
                <p className="text-xs text-[#858B95] mt-1 leading-relaxed">
                  13,412 clean race laps were used for 2021–2023 training; the full clean-lap dataset spans 53,087 laps across 2021–2026. Sources: FastF1, OpenF1, and Jolpica APIs. Zero synthetic or hallucinated lap times.
                </p>
              </div>

              {/* Proof Pillar 2 */}
              <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
                <div className="flex items-center space-x-2 text-blue-400 text-xs font-mono font-bold uppercase mb-1">
                  <Gauge className="w-4 h-4" />
                  <span>1.14s Val Median Error</span>
                </div>
                <h4 className="text-sm font-bold text-white">Out-of-Sample Accuracy</h4>
                <p className="text-xs text-[#858B95] mt-1 leading-relaxed">
                  Evaluated on strictly held-out chronological partitions: 2024 validation, 2025 held-out test, and 2026 forward test. Median absolute error: 1.14s (2024), 2.08s (2025), 1.72s (2026); R²: 0.346 / 0.548 / 0.563. High MAE reflects wet/weather outlier tails and circuit-year distribution shifts rather than typical-lap error.
                </p>
              </div>

              {/* Proof Pillar 3 */}
              <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
                <div className="flex items-center space-x-2 text-amber-400 text-xs font-mono font-bold uppercase mb-1">
                  <Flag className="w-4 h-4" />
                  <span>Real GP Backtests</span>
                </div>
                <h4 className="text-sm font-bold text-white">Historical Race Verification</h4>
                <p className="text-xs text-[#858B95] mt-1 leading-relaxed">
                  Backtested against 29 authentic 2024–2025 races in simulation: exact strategy alignment 34.5%, partial-match (window drift) 48.3%, and 58.6% stop-count alignment. These are simulated-strategy alignment rates, not proof of live race accuracy.
                </p>
              </div>

              {/* Proof Pillar 4 */}
              <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
                <div className="flex items-center space-x-2 text-purple-400 text-xs font-mono font-bold uppercase mb-1">
                  <Award className="w-4 h-4" />
                  <span>63 Automated Tests</span>
                </div>
                <h4 className="text-sm font-bold text-white">47 Scientific Laws Verified</h4>
                <p className="text-xs text-[#858B95] mt-1 leading-relaxed">
                  100% pass rate verifying physical and protocol constraints: monotonic tyre wear, fuel burn pace gain (0.033s/lap), circuit-specific Safety Car/VSC deltas, and the modeled FIA Article 30.5(m) two-compound rule.
                </p>
              </div>
            </div>

            {/* Bottom Actions */}
            <div className="border-t border-[#1C212A] pt-4 flex flex-col sm:flex-row items-center justify-between gap-3">
              <span className="text-xs text-[#858B95] font-mono">
                Dataset: 2021–2026 FastF1 / OpenF1 / Jolpica timing
              </span>

              <div className="flex items-center space-x-2 w-full sm:w-auto">
                {onNavigate && (
                  <button
                    onClick={() => {
                      setShowProofModal(false);
                      onNavigate('evaluation');
                    }}
                    className="flex-1 sm:flex-none px-5 py-2.5 rounded-full bg-[#E10600] hover:bg-[#FF1801] text-white font-bold text-xs shadow-lg shadow-red-950/40 transition-all cursor-pointer flex items-center justify-center space-x-1.5"
                  >
                    <span>View Full ML Metrics</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                )}
                <button
                  onClick={() => setShowProofModal(false)}
                  className="px-5 py-2.5 rounded-full bg-[#181B21] hover:bg-[#222630] text-[#F4F3EF] font-semibold text-xs border border-[#222630] transition-colors cursor-pointer"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Custom Stint Evaluator Modal */}
      {showCustomModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fadeIn">
          <div className="bg-[#111318] border border-[#222630] rounded-3xl p-6 sm:p-8 max-w-2xl w-full max-h-[90vh] overflow-y-auto space-y-6 shadow-2xl">
            {/* Modal Header */}
            <div className="flex items-center justify-between border-b border-[#1C212A] pb-4">
              <div className="flex items-center space-x-3">
                <div className="p-2.5 rounded-2xl bg-purple-500/10 border border-purple-500/20 text-purple-400">
                  <Sliders className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-xl font-display font-black text-white uppercase italic tracking-wide">
                    Custom Stint Evaluator
                  </h3>
                  <p className="text-xs text-[#858B95] font-mono">
                    {currentCircuit.name} • {currentCircuit.total_laps} Laps • #{currentDriver.number} {currentDriver.name}
                  </p>
                </div>
              </div>
              <button
                onClick={() => setShowCustomModal(false)}
                className="p-2 text-[#858B95] hover:text-white rounded-xl hover:bg-[#181B21] transition-colors cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Lap Allocation Meter */}
            {(() => {
              const totalPlanned = customStints.reduce((sum, s) => sum + (Number(s.laps) || 0), 0);
              const lapDiff = totalPlanned - currentCircuit.total_laps;
              const isMatch = lapDiff === 0;
              return (
                <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630] space-y-2">
                  <div className="flex items-center justify-between text-xs font-mono">
                    <span className="text-[#858B95] font-bold">TOTAL RACE DISTANCE</span>
                    <span className={isMatch ? 'text-emerald-400 font-bold' : 'text-amber-400 font-bold'}>
                      {totalPlanned} / {currentCircuit.total_laps} LAPS {isMatch ? '✓ EXACT MATCH' : `(${lapDiff > 0 ? `+${lapDiff} EXCEEDS` : `${lapDiff} DEFICIT`})`}
                    </span>
                  </div>
                  <div className="h-2 w-full bg-[#181B21] rounded-full overflow-hidden">
                    <div
                      className={`h-full transition-all duration-300 ${isMatch ? 'bg-emerald-500' : 'bg-amber-500'}`}
                      style={{ width: `${Math.min(100, (totalPlanned / currentCircuit.total_laps) * 100)}%` }}
                    />
                  </div>
                </div>
              );
            })()}

            {/* Stints List */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono font-bold text-white uppercase tracking-wider">
                  Configured Stints ({customStints.length})
                </span>
                {customStints.length < 4 && (
                  <button
                    onClick={handleAddCustomStint}
                    className="flex items-center space-x-1 px-3 py-1 rounded-lg bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30 text-xs font-bold transition-all cursor-pointer"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    <span>Add Stint</span>
                  </button>
                )}
              </div>

              {customStints.map((stint, idx) => (
                <div
                  key={idx}
                  className="p-3.5 rounded-2xl bg-[#0D0F14] border border-[#222630] flex flex-wrap items-center justify-between gap-3"
                >
                  <div className="flex items-center space-x-3">
                    <span className="px-2 py-1 rounded-md bg-[#181B21] text-xs font-mono font-bold text-[#858B95] border border-[#222630]">
                      STINT {idx + 1}
                    </span>
                    <div className="flex items-center space-x-2">
                      <select
                        value={stint.compound}
                        onChange={(e) => handleUpdateCustomStint(idx, 'compound', e.target.value)}
                        className="bg-[#181B21] border border-[#222630] text-white text-xs font-mono font-bold rounded-xl px-3 py-2 outline-none focus:border-purple-500 cursor-pointer"
                      >
                        <option value="SOFT">🔴 SOFT</option>
                        <option value="MEDIUM">🟡 MEDIUM</option>
                        <option value="HARD">⚪ HARD</option>
                        <option value="INTERMEDIATE">🟢 INTERMEDIATE</option>
                        <option value="WET">🔵 WET</option>
                      </select>
                    </div>
                  </div>

                  <div className="flex items-center space-x-3">
                    <div className="flex items-center space-x-1.5 font-mono text-xs">
                      <span className="text-[#858B95]">Laps:</span>
                      <input
                        type="number"
                        min="1"
                        max={currentCircuit.total_laps}
                        value={stint.laps}
                        onChange={(e) => handleUpdateCustomStint(idx, 'laps', parseInt(e.target.value) || 1)}
                        className="w-16 bg-[#181B21] border border-[#222630] text-white text-xs font-mono font-bold rounded-xl px-2 py-1.5 text-center outline-none focus:border-purple-500"
                      />
                    </div>

                    {customStints.length > 1 && (
                      <button
                        onClick={() => handleRemoveCustomStint(idx)}
                        className="p-2 text-zinc-500 hover:text-red-400 rounded-lg hover:bg-[#181B21] transition-colors cursor-pointer"
                        title="Remove Stint"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>

            {/* Run Custom Evaluation Action */}
            <div className="pt-2">
              <button
                onClick={handleRunCustomEvaluation}
                disabled={isEvaluatingCustom}
                className="w-full py-3 rounded-2xl bg-purple-600 hover:bg-purple-500 disabled:opacity-50 text-white font-mono font-bold text-xs uppercase tracking-wider transition-all shadow-xl shadow-purple-950/40 cursor-pointer flex items-center justify-center space-x-2"
              >
                <Sliders className="w-4 h-4" />
                <span>{isEvaluatingCustom ? 'Evaluating via ML Engine...' : 'Evaluate Custom Strategy'}</span>
              </button>
            </div>

            {/* Custom Evaluation Results */}
            {customEvalResult && (
              <div className="p-5 rounded-2xl bg-[#08090B] border border-[#222630] space-y-4 animate-fadeIn">
                {/* FIA Compliance Banner */}
                <div className={`p-3 rounded-xl border flex items-start space-x-3 ${
                  customEvalResult.is_fia_compliant
                    ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                    : 'bg-amber-500/10 border-amber-500/30 text-amber-300'
                }`}>
                  {customEvalResult.is_fia_compliant ? (
                    <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
                  ) : (
                    <AlertCircle className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
                  )}
                  <div>
                    <span className="font-mono text-xs font-bold uppercase tracking-wider block">
                      {customEvalResult.is_fia_compliant ? 'FIA SPORTING REGULATIONS: COMPLIANT' : 'FIA REGULATION WARNING'}
                    </span>
                    <p className="text-xs mt-0.5 leading-relaxed">
                      {customEvalResult.fia_validation_message}
                    </p>
                  </div>
                </div>

                {/* Performance Cards */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
                  <div className="p-3 rounded-xl bg-[#111318] border border-[#222630]">
                    <span className="text-[10px] text-[#858B95] font-mono block">PROJECTED TIME</span>
                    <span className="text-sm font-mono font-bold text-white mt-0.5 block">
                      {customEvalResult.formatted_total_time}
                    </span>
                  </div>
                  <div className="p-3 rounded-xl bg-[#111318] border border-[#222630]">
                    <span className="text-[10px] text-[#858B95] font-mono block">AVG PACE</span>
                    <span className="text-sm font-mono font-bold text-purple-400 mt-0.5 block">
                      {customEvalResult.fuel_corrected_pace_avg.toFixed(3)}s
                    </span>
                  </div>
                  <div className="p-3 rounded-xl bg-[#111318] border border-[#222630]">
                    <span className="text-[10px] text-[#858B95] font-mono block">STOP COUNT</span>
                    <span className="text-sm font-mono font-bold text-white mt-0.5 block">
                      {customEvalResult.stops} Stop{customEvalResult.stops > 1 ? 's' : ''}
                    </span>
                  </div>
                  <div className="p-3 rounded-xl bg-[#111318] border border-[#222630]">
                    <span className="text-[10px] text-[#858B95] font-mono block">DELTA TO REC</span>
                    {(() => {
                      const recTime = simulationResult.allStrats[0]?.total_time_s;
                      if (!recTime) return <span className="text-sm font-mono font-bold text-[#858B95]">--</span>;
                      const diff = customEvalResult.total_time_s - recTime;
                      return (
                        <span className={`text-sm font-mono font-bold mt-0.5 block ${diff <= 0 ? 'text-emerald-400' : 'text-amber-400'}`}>
                          {diff <= 0 ? 'FASTEST' : `+${diff.toFixed(2)}s`}
                        </span>
                      );
                    })()}
                  </div>
                </div>

                {/* Stint Timeline Preview */}
                <div className="h-8 w-full rounded-xl overflow-hidden bg-black/60 border border-[#222630] flex shadow-inner">
                  {customEvalResult.stints.map((st, i) => {
                    const cfg = COMPOUND_CONFIG[st.compound] || COMPOUND_CONFIG.MEDIUM;
                    const widthPct = (st.laps / customEvalResult.total_laps) * 100;
                    return (
                      <div
                        key={i}
                        style={{ width: `${widthPct}%`, backgroundColor: cfg.color }}
                        className="h-full flex items-center justify-center font-mono text-[10px] font-black text-black border-r border-black/40 last:border-r-0"
                        title={`${st.compound}: ${st.laps} Laps`}
                      >
                        {st.compound[0]} ({st.laps}L)
                      </div>
                    );
                  })}
                </div>

                {/* Provenance Badge */}
                <div className="flex items-center justify-between text-[11px] font-mono text-[#858B95] pt-1">
                  <span>PROVENANCE:</span>
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                    customEvalResult.data_provenance === 'LIVE_ML_MODEL'
                      ? 'bg-blue-500/20 text-blue-300 border border-blue-500/30'
                      : 'bg-zinc-800 text-zinc-300 border border-zinc-700'
                  }`}>
                    {customEvalResult.data_provenance || 'UNAVAILABLE'}
                  </span>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
