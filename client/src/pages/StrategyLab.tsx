import React, { useState, useEffect } from 'react';
import {
  Play,
  Cpu,
  AlertTriangle,
  CheckCircle,
  HelpCircle,
  Sliders,
  Flag,
  CloudRain,
  Sun,
  Thermometer,
  ShieldAlert,
  ArrowRight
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
import { Circuit, Driver, SimulateResponse, StrategyAlternative } from '../types';
import { fetchCircuits, fetchDrivers, simulateStrategy } from '../api';

const COMPOUND_COLORS: Record<string, string> = {
  SOFT: '#EF4444',
  MEDIUM: '#EAB308',
  HARD: '#F3F4F6',
  INTERMEDIATE: '#10B981',
  WET: '#3B82F6'
};

export const StrategyLab: React.FC = () => {
  const [circuits, setCircuits] = useState<Circuit[]>([]);
  const [drivers, setDrivers] = useState<Driver[]>([]);
  
  // Simulation Inputs
  const [selectedCircuit, setSelectedCircuit] = useState<string>('bahrain');
  const [selectedDriver, setSelectedDriver] = useState<string>('VER');
  const [startCompound, setStartCompound] = useState<string>('MEDIUM');
  const [weather, setWeather] = useState<string>('DRY');
  const [trackTemp, setTrackTemp] = useState<number>(33.0);
  const [scProb, setScProb] = useState<number>(0.20);
  const [trafficPenalty, setTrafficPenalty] = useState<number>(0.15);

  // Simulation State
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<SimulateResponse | null>(null);
  const [selectedStrategy, setSelectedStrategy] = useState<StrategyAlternative | null>(null);

  useEffect(() => {
    fetchCircuits().then(setCircuits);
    fetchDrivers().then(setDrivers);
  }, []);

  const handleSimulate = async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await simulateStrategy({
        circuit_id: selectedCircuit,
        driver: selectedDriver,
        start_compound: startCompound,
        weather,
        track_temp: trackTemp,
        sc_probability: scProb,
        traffic_penalty: trafficPenalty
      });
      setResult(resp);
      if (resp.strategies.length > 0) {
        setSelectedStrategy(resp.strategies[0]);
      }
    } catch (err: any) {
      setError(err.message || 'Simulation execution failed');
    } finally {
      setLoading(false);
    }
  };

  // Run initial simulation once circuits are loaded
  useEffect(() => {
    if (circuits.length > 0 && !result) {
      handleSimulate();
    }
  }, [circuits]);

  const currentCircuitData = circuits.find(c => c.id === selectedCircuit);

  return (
    <div className="space-y-6 animate-fadeIn pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1F293D] pb-5">
        <div>
          <h1 className="text-2xl font-black text-white tracking-wide flex items-center space-x-2">
            <Cpu className="w-6 h-6 text-[#E10600]" />
            <span>F1 Strategy Optimization Lab</span>
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Simulate dynamic pit stop windows, multi-stop trade-offs, and tyre degradation models.
          </p>
        </div>

        <button
          onClick={handleSimulate}
          disabled={loading}
          className="flex items-center justify-center space-x-2 px-6 py-2.5 rounded-lg bg-[#E10600] hover:bg-[#FF1801] disabled:bg-slate-800 disabled:text-slate-500 text-white text-sm font-bold shadow-lg shadow-red-950/40 transition-all cursor-pointer"
        >
          {loading ? (
            <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
          ) : (
            <Play className="w-4 h-4 fill-current" />
          )}
          <span>{loading ? 'SIMULATING...' : 'RUN SIMULATION'}</span>
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-950/30 border border-red-800 text-red-300 text-xs flex items-center space-x-3">
          <AlertTriangle className="w-5 h-5 text-red-500 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Control Panel: Grid of inputs */}
      <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-4 p-5 rounded-2xl bg-[#121722] border border-[#1F293D]">
        {/* Circuit Selector */}
        <div>
          <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-1.5">Circuit</label>
          <select
            value={selectedCircuit}
            onChange={(e) => setSelectedCircuit(e.target.value)}
            className="w-full bg-[#182030] border border-[#27344F] text-white text-xs rounded-lg px-3 py-2 outline-none focus:border-[#E10600]"
          >
            {circuits.map(c => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.total_laps} Laps)
              </option>
            ))}
          </select>
        </div>

        {/* Driver Selector */}
        <div>
          <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-1.5">Driver</label>
          <select
            value={selectedDriver}
            onChange={(e) => setSelectedDriver(e.target.value)}
            className="w-full bg-[#182030] border border-[#27344F] text-white text-xs rounded-lg px-3 py-2 outline-none focus:border-[#E10600]"
          >
            {drivers.map(d => (
              <option key={d.code} value={d.code}>
                #{d.number} {d.name} ({d.team})
              </option>
            ))}
          </select>
        </div>

        {/* Starting Compound */}
        <div>
          <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-1.5">Start Tyre</label>
          <select
            value={startCompound}
            onChange={(e) => setStartCompound(e.target.value)}
            className="w-full bg-[#182030] border border-[#27344F] text-white text-xs rounded-lg px-3 py-2 outline-none focus:border-[#E10600]"
          >
            <option value="SOFT">Soft (Red)</option>
            <option value="MEDIUM">Medium (Yellow)</option>
            <option value="HARD">Hard (White)</option>
          </select>
        </div>

        {/* Weather */}
        <div>
          <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-1.5">Track Weather</label>
          <select
            value={weather}
            onChange={(e) => setWeather(e.target.value)}
            className="w-full bg-[#182030] border border-[#27344F] text-white text-xs rounded-lg px-3 py-2 outline-none focus:border-[#E10600]"
          >
            <option value="DRY">Dry (Slicks)</option>
            <option value="LIGHT_RAIN">Light Rain (Inters)</option>
            <option value="HEAVY_RAIN">Heavy Rain (Wets)</option>
          </select>
        </div>

        {/* Track Temperature Slider */}
        <div>
          <div className="flex justify-between items-center mb-1.5">
            <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Track Temp</label>
            <span className="text-xs font-mono text-amber-400">{trackTemp.toFixed(1)}°C</span>
          </div>
          <input
            type="range"
            min="20"
            max="55"
            step="0.5"
            value={trackTemp}
            onChange={(e) => setTrackTemp(parseFloat(e.target.value))}
            className="w-full accent-[#E10600] h-1.5 bg-[#1F293D] rounded-lg cursor-pointer"
          />
        </div>

        {/* Safety Car Probability */}
        <div>
          <div className="flex justify-between items-center mb-1.5">
            <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">SC Risk</label>
            <span className="text-xs font-mono text-blue-400">{Math.round(scProb * 100)}%</span>
          </div>
          <input
            type="range"
            min="0"
            max="0.80"
            step="0.05"
            value={scProb}
            onChange={(e) => setScProb(parseFloat(e.target.value))}
            className="w-full accent-[#E10600] h-1.5 bg-[#1F293D] rounded-lg cursor-pointer"
          />
        </div>
      </div>

      {/* Main Results View */}
      {result && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column: Ranked Candidates List */}
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center space-x-2">
                <Flag className="w-4 h-4 text-[#E10600]" />
                <span>Evaluated Strategy Options</span>
              </h3>
              <span className="text-xs text-slate-400">{result.strategies.length} candidate plans</span>
            </div>

            <div className="space-y-3">
              {result.strategies.map((strat) => {
                const isSelected = selectedStrategy?.id === strat.id;
                return (
                  <div
                    key={strat.id}
                    onClick={() => setSelectedStrategy(strat)}
                    className={`p-4 rounded-xl border transition-all cursor-pointer ${
                      isSelected
                        ? 'bg-[#182030] border-[#E10600] shadow-md shadow-red-950/20'
                        : 'bg-[#121722] border-[#1F293D] hover:border-slate-600'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <span className={`w-5 h-5 rounded-full flex items-center justify-center text-[10px] font-black ${
                          strat.rank === 1 ? 'bg-[#E10600] text-white' : 'bg-[#1F293D] text-slate-300'
                        }`}>
                          {strat.rank}
                        </span>
                        <h4 className="font-bold text-white text-xs sm:text-sm">{strat.name}</h4>
                      </div>
                      
                      {strat.is_recommended && (
                        <span className="px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 text-[10px] font-bold border border-emerald-500/30">
                          RECOMMENDED
                        </span>
                      )}
                    </div>

                    {/* Stint Compound Visual Bar */}
                    <div className="mt-3 flex h-3 w-full rounded overflow-hidden bg-slate-900 border border-[#27344F]">
                      {strat.stints.map((st, idx) => (
                        <div
                          key={idx}
                          style={{
                            width: `${(st.laps / result.total_laps) * 100}%`,
                            backgroundColor: COMPOUND_COLORS[st.compound] || '#888'
                          }}
                          className="h-full relative group transition-all"
                          title={`Stint ${idx + 1}: ${st.compound} (${st.laps} laps)`}
                        />
                      ))}
                    </div>

                    <div className="mt-3 flex items-center justify-between text-xs font-mono">
                      <span className="text-slate-400">Total: {strat.formatted_total_time}</span>
                      <span className={strat.time_delta_to_leader_s === 0 ? 'text-emerald-400 font-bold' : 'text-slate-400'}>
                        {strat.time_delta_to_leader_s === 0 ? 'LEADER PACE' : `+${strat.time_delta_to_leader_s.toFixed(2)}s`}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Right Column: Selected Strategy Deep Dive */}
          <div className="lg:col-span-2 space-y-5">
            {selectedStrategy && (
              <>
                {/* Optimal Pit Window Highlight Card */}
                <div className="p-6 rounded-2xl bg-gradient-to-br from-[#151D2A] to-[#10141D] border border-[#1F293D] shadow-xl">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#222C40] pb-4">
                    <div>
                      <div className="flex items-center space-x-2">
                        <h2 className="text-xl font-black text-white">{selectedStrategy.name}</h2>
                        <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-xs font-mono">
                          {selectedStrategy.stops} Stop{selectedStrategy.stops > 1 ? 's' : ''}
                        </span>
                      </div>
                      <p className="text-xs text-slate-400 mt-1">{selectedStrategy.explanation}</p>
                    </div>

                    <div className="flex sm:flex-col items-end justify-between sm:justify-center">
                      <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Optimal Pit Window</span>
                      <span className="text-xl font-black text-[#E10600] font-mono">
                        Laps {selectedStrategy.pit_window_optimal[0]}–{selectedStrategy.pit_window_optimal[1]}
                      </span>
                    </div>
                  </div>

                  {/* Stints breakdown details */}
                  <div className="mt-5 grid grid-cols-1 sm:grid-cols-3 gap-3">
                    {selectedStrategy.stints.map((st, i) => (
                      <div key={i} className="p-3 rounded-lg bg-[#0E121A] border border-[#1F293D]">
                        <div className="flex items-center justify-between text-xs">
                          <span className="text-slate-400 font-mono">STINT {i + 1}</span>
                          <span
                            className="font-bold px-2 py-0.5 rounded text-[10px]"
                            style={{
                              backgroundColor: `${COMPOUND_COLORS[st.compound]}20`,
                              color: COMPOUND_COLORS[st.compound]
                            }}
                          >
                            {st.compound}
                          </span>
                        </div>
                        <div className="mt-2 text-sm font-black text-white font-mono">
                          {st.laps} Laps <span className="text-xs font-normal text-slate-400">({st.start_lap} ➔ {st.end_lap})</span>
                        </div>
                      </div>
                    ))}
                  </div>

                  {/* Key Tactical Metrics */}
                  <div className="mt-5 pt-4 border-t border-[#222C40] grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                    <div>
                      <span className="text-slate-500 block">Avg Pace (Fuel Corr):</span>
                      <span className="font-mono font-bold text-white text-sm">{selectedStrategy.fuel_corrected_pace_avg.toFixed(3)}s</span>
                    </div>
                    <div>
                      <span className="text-slate-500 block">Risk Profile:</span>
                      <span className={`font-bold text-sm ${
                        selectedStrategy.risk_level === 'Low' ? 'text-emerald-400' : selectedStrategy.risk_level === 'Medium' ? 'text-amber-400' : 'text-red-400'
                      }`}>
                        {selectedStrategy.risk_level}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-500 block">Pit Lane Loss (Green):</span>
                      <span className="font-mono font-bold text-white text-sm">{currentCircuitData?.pit_loss_green || 24.2}s</span>
                    </div>
                    <div>
                      <span className="text-slate-500 block">Under SC / Cheap Pit:</span>
                      <span className="font-mono font-bold text-emerald-400 text-sm">{currentCircuitData?.pit_loss_sc || 14.5}s</span>
                    </div>
                  </div>
                </div>

                {/* Strategy Comparative Insight Box */}
                <div className="p-5 rounded-xl bg-[#121722] border border-[#1F293D]">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center space-x-2 mb-2">
                    <ShieldAlert className="w-4 h-4 text-amber-400" />
                    <span>Tactical Decision Rationale</span>
                  </h4>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    Strategy #{selectedStrategy.rank} commits to tyre change windows between Lap {selectedStrategy.pit_window_optimal[0]} and {selectedStrategy.pit_window_optimal[1]}.
                    At {currentCircuitData?.name}, overtaking difficulty is rated as <strong className="text-white">{currentCircuitData?.overtake_difficulty}</strong> with a <strong className="text-white">{currentCircuitData?.degradation_severity}</strong> tyre wear factor.
                    If a Virtual Safety Car (VSC) or full Safety Car occurs during your pit window, you will save approximately <strong className="text-emerald-400 font-mono">{( (currentCircuitData?.pit_loss_green || 24.2) - (currentCircuitData?.pit_loss_sc || 14.5) ).toFixed(1)}s</strong> relative to green-flag runners.
                  </p>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
