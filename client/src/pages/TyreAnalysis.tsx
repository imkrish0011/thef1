import React, { useState, useEffect } from 'react';
import {
  Activity,
  Layers,
  Thermometer,
  Shield,
  AlertCircle,
  HelpCircle,
  TrendingUp,
  Sliders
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
import { Circuit, DegradationPoint } from '../types';
import { fetchCircuits, fetchDegradationCurve } from '../api';

const COMPOUNDS = ['SOFT', 'MEDIUM', 'HARD', 'INTERMEDIATE', 'WET'];
const COMPOUND_COLORS: Record<string, string> = {
  SOFT: '#EF4444',
  MEDIUM: '#EAB308',
  HARD: '#F3F4F6',
  INTERMEDIATE: '#10B981',
  WET: '#3B82F6'
};

export const TyreAnalysis: React.FC = () => {
  const [circuits, setCircuits] = useState<Circuit[]>([]);
  const [selectedCircuit, setSelectedCircuit] = useState<string>('bahrain');
  const [trackTemp, setTrackTemp] = useState<number>(33.0);
  const [activeCompound, setActiveCompound] = useState<string>('MEDIUM');
  const [curveData, setCurveData] = useState<DegradationPoint[]>([]);
  const [multiCurveData, setMultiCurveData] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(false);

  useEffect(() => {
    fetchCircuits().then(setCircuits);
  }, []);

  useEffect(() => {
    setLoading(true);
    // Fetch all 3 dry compounds simultaneously for multi-line comparison
    Promise.all([
      fetchDegradationCurve('SOFT', selectedCircuit, trackTemp),
      fetchDegradationCurve('MEDIUM', selectedCircuit, trackTemp),
      fetchDegradationCurve('HARD', selectedCircuit, trackTemp)
    ]).then(([soft, med, hard]) => {
      // Merge into unified lap-indexed data for Recharts
      const combined = [];
      const maxLaps = Math.max(soft.length, med.length, hard.length);
      for (let i = 0; i < maxLaps; i++) {
        combined.push({
          lap: i + 1,
          SOFT: soft[i]?.pace_delta_s ?? null,
          MEDIUM: med[i]?.pace_delta_s ?? null,
          HARD: hard[i]?.pace_delta_s ?? null,
          SOFT_grip: soft[i]?.grip_percentage ?? null,
          MEDIUM_grip: med[i]?.grip_percentage ?? null,
          HARD_grip: hard[i]?.grip_percentage ?? null
        });
      }
      setMultiCurveData(combined);
      setCurveData(activeCompound === 'SOFT' ? soft : activeCompound === 'HARD' ? hard : med);
      setLoading(false);
    });
  }, [selectedCircuit, trackTemp, activeCompound]);

  const currentCircuit = circuits.find(c => c.id === selectedCircuit);

  return (
    <div className="space-y-6 animate-fadeIn pb-12">
      {/* Header */}
      <div className="border-b border-[#1F293D] pb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-wide flex items-center space-x-2">
            <Activity className="w-6 h-6 text-amber-400" />
            <span>Pirelli Tyre Degradation & Thermal Cliff Analysis</span>
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Empirical lap pace degradation models separated from fuel burn weight reductions.
          </p>
        </div>

        {/* Compound Selector Pills */}
        <div className="flex items-center space-x-2 bg-[#121722] p-1 rounded-xl border border-[#1F293D]">
          {COMPOUNDS.map(c => (
            <button
              key={c}
              onClick={() => setActiveCompound(c)}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all cursor-pointer ${
                activeCompound === c
                  ? 'bg-[#1F293D] text-white shadow-sm'
                  : 'text-slate-400 hover:text-white'
              }`}
              style={{
                borderBottom: activeCompound === c ? `2px solid ${COMPOUND_COLORS[c]}` : '2px solid transparent'
              }}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      {/* Circuit & Thermal Condition Controls */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 p-5 rounded-2xl bg-[#121722] border border-[#1F293D]">
        <div>
          <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-1.5">Circuit Severity</label>
          <select
            value={selectedCircuit}
            onChange={(e) => setSelectedCircuit(e.target.value)}
            className="w-full bg-[#182030] border border-[#27344F] text-white text-xs rounded-lg px-3 py-2 outline-none focus:border-[#E10600]"
          >
            {circuits.map(c => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.degradation_severity.toUpperCase()} DEG)
              </option>
            ))}
          </select>
        </div>

        <div>
          <div className="flex justify-between items-center mb-1.5">
            <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Track Surface Temp</label>
            <span className="text-xs font-mono text-amber-400">{trackTemp.toFixed(1)}°C</span>
          </div>
          <input
            type="range"
            min="20"
            max="55"
            step="0.5"
            value={trackTemp}
            onChange={(e) => setTrackTemp(parseFloat(e.target.value))}
            className="w-full accent-amber-400 h-1.5 bg-[#1F293D] rounded-lg cursor-pointer"
          />
        </div>

        <div className="flex items-center space-x-3 bg-[#182030] p-3 rounded-xl border border-[#27344F] text-xs">
          <Thermometer className="w-5 h-5 text-amber-400 flex-shrink-0" />
          <div className="text-[11px] text-slate-300">
            Thermal coefficient increases degradation by <strong>+1.5%</strong> per °C above 30°C baseline.
          </div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Chart 1: Net Pace Delta vs Tyre Age */}
        <div className="p-6 rounded-2xl bg-[#121722] border border-[#1F293D]">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-bold text-white uppercase tracking-wider">Relative Pace Delta vs Stint Age</h3>
              <p className="text-xs text-slate-400">Seconds delta relative to initial Medium baseline lap</p>
            </div>
            <span className="text-[11px] font-mono text-slate-500">Model B Output</span>
          </div>

          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={multiCurveData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1F293D" />
                <XAxis dataKey="lap" stroke="#64748B" label={{ value: 'Tyre Age (Laps)', position: 'insideBottom', offset: -5, fill: '#64748B', fontSize: 11 }} />
                <YAxis stroke="#64748B" label={{ value: 'Pace Delta (s)', angle: -90, position: 'insideLeft', fill: '#64748B', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0E121A', borderColor: '#1F293D', borderRadius: '8px', fontSize: '12px' }}
                />
                <Legend verticalAlign="top" height={36} />
                <Line type="monotone" dataKey="SOFT" stroke={COMPOUND_COLORS.SOFT} strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="MEDIUM" stroke={COMPOUND_COLORS.MEDIUM} strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="HARD" stroke={COMPOUND_COLORS.HARD} strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Chart 2: Tyre Grip Decay & Cliff Threshold */}
        <div className="p-6 rounded-2xl bg-[#121722] border border-[#1F293D]">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-bold text-white uppercase tracking-wider">Available Grip Percentage (%)</h3>
              <p className="text-xs text-slate-400">Shows non-linear cliff onset where grip degrades rapidly</p>
            </div>
            <span className="text-[11px] font-mono text-slate-500">Pirelli Calibration</span>
          </div>

          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={multiCurveData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1F293D" />
                <XAxis dataKey="lap" stroke="#64748B" label={{ value: 'Tyre Age (Laps)', position: 'insideBottom', offset: -5, fill: '#64748B', fontSize: 11 }} />
                <YAxis domain={[50, 100]} stroke="#64748B" label={{ value: 'Grip (%)', angle: -90, position: 'insideLeft', fill: '#64748B', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0E121A', borderColor: '#1F293D', borderRadius: '8px', fontSize: '12px' }}
                />
                <Legend verticalAlign="top" height={36} />
                <Line type="monotone" dataKey="SOFT_grip" name="Soft Grip" stroke={COMPOUND_COLORS.SOFT} strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="MEDIUM_grip" name="Medium Grip" stroke={COMPOUND_COLORS.MEDIUM} strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="HARD_grip" name="Hard Grip" stroke={COMPOUND_COLORS.HARD} strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Compound Benchmark Matrix Table */}
      <div className="p-6 rounded-2xl bg-[#121722] border border-[#1F293D] overflow-x-auto">
        <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-4 flex items-center space-x-2">
          <Layers className="w-4 h-4 text-[#E10600]" />
          <span>Compound Benchmark Parameters</span>
        </h3>

        <table className="w-full text-left text-xs font-mono">
          <thead>
            <tr className="border-b border-[#1F293D] text-slate-400">
              <th className="pb-3">Compound</th>
              <th className="pb-3">Delta at Lap 1</th>
              <th className="pb-3">Linear Wear Rate</th>
              <th className="pb-3">Thermal Cliff Lap</th>
              <th className="pb-3">Max Usable Life</th>
              <th className="pb-3">Optimal Role</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1F293D]/50 text-slate-200">
            <tr>
              <td className="py-3 font-bold text-red-400">SOFT (C3-C5)</td>
              <td className="py-3">-0.85s</td>
              <td className="py-3">0.115 s/lap</td>
              <td className="py-3">Lap 18</td>
              <td className="py-3">26 Laps</td>
              <td className="py-3 font-sans text-slate-400">Qualifying, start sprint, late safety car dash</td>
            </tr>
            <tr>
              <td className="py-3 font-bold text-amber-400">MEDIUM (C2-C4)</td>
              <td className="py-3">0.00s (Baseline)</td>
              <td className="py-3">0.072 s/lap</td>
              <td className="py-3">Lap 28</td>
              <td className="py-3">38 Laps</td>
              <td className="py-3 font-sans text-slate-400">Versatile starting stint, high flexibility</td>
            </tr>
            <tr>
              <td className="py-3 font-bold text-slate-200">HARD (C1-C3)</td>
              <td className="py-3">+0.75s</td>
              <td className="py-3">0.042 s/lap</td>
              <td className="py-3">Lap 40</td>
              <td className="py-3">52 Laps</td>
              <td className="py-3 font-sans text-slate-400">Long consolidation stint, 1-stop endurance</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
};
