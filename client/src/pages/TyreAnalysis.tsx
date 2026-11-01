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
  MEDIUM: '#F59E0B',
  HARD: '#F4F3EF',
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
    // Fetch all compounds including wet specifications for comprehensive degradation analysis
    Promise.all([
      fetchDegradationCurve('SOFT', selectedCircuit, trackTemp),
      fetchDegradationCurve('MEDIUM', selectedCircuit, trackTemp),
      fetchDegradationCurve('HARD', selectedCircuit, trackTemp),
      fetchDegradationCurve('INTERMEDIATE', selectedCircuit, trackTemp),
      fetchDegradationCurve('WET', selectedCircuit, trackTemp)
    ]).then(([soft, med, hard, inter, wet]) => {
      const compoundMap: Record<string, DegradationPoint[]> = {
        SOFT: soft,
        MEDIUM: med,
        HARD: hard,
        INTERMEDIATE: inter,
        WET: wet
      };
      const maxLaps = Math.max(soft.length, med.length, hard.length, inter.length, wet.length);
      const combined = [];
      for (let i = 0; i < maxLaps; i++) {
        combined.push({
          lap: i + 1,
          SOFT: soft[i]?.pace_delta_s ?? null,
          MEDIUM: med[i]?.pace_delta_s ?? null,
          HARD: hard[i]?.pace_delta_s ?? null,
          INTERMEDIATE: inter[i]?.pace_delta_s ?? null,
          WET: wet[i]?.pace_delta_s ?? null,
          SOFT_grip: soft[i]?.grip_percentage ?? null,
          MEDIUM_grip: med[i]?.grip_percentage ?? null,
          HARD_grip: hard[i]?.grip_percentage ?? null,
          INTERMEDIATE_grip: inter[i]?.grip_percentage ?? null,
          WET_grip: wet[i]?.grip_percentage ?? null
        });
      }
      setMultiCurveData(combined);
      setCurveData(compoundMap[activeCompound] || med);
      setLoading(false);
    });
  }, [selectedCircuit, trackTemp, activeCompound]);

  const currentCircuit = circuits.find(c => c.id === selectedCircuit);

  return (
    <div className="space-y-6 animate-fadeIn pb-12">
      {/* Header */}
      <div className="border-b border-[#1C212A] pb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-display font-black text-2xl sm:text-3xl text-white uppercase italic tracking-wide flex items-center space-x-2.5">
            <Activity className="w-6 h-6 text-amber-400" />
            <span>Pirelli Tyre Degradation & Thermal Cliff Analysis</span>
          </h1>
          <p className="text-xs text-[#858B95] mt-1 font-normal">
            Empirical lap pace degradation models separated from fuel burn mass reductions.
          </p>
        </div>

        {/* Compound Selector Pills */}
        <div className="flex items-center space-x-1.5 bg-[#111318] p-1.5 rounded-2xl border border-[#222630]">
          {COMPOUNDS.map(c => (
            <button
              key={c}
              onClick={() => setActiveCompound(c)}
              className={`px-3 py-1.5 rounded-xl text-xs font-mono font-bold transition-all cursor-pointer ${
                activeCompound === c
                  ? 'bg-[#181B21] text-white shadow-sm border border-[#2D3340]'
                  : 'text-[#858B95] hover:text-white'
              }`}
              style={{
                borderBottom: activeCompound === c ? `2px solid ${COMPOUND_COLORS[c]}` : undefined
              }}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      {/* Circuit & Thermal Condition Controls */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 p-5 rounded-3xl bg-[#111318] border border-[#222630]">
        <div>
          <label className="text-[10px] font-mono font-bold text-[#858B95] uppercase tracking-wider block mb-1.5">
            Circuit Severity
          </label>
          <select
            value={selectedCircuit}
            onChange={(e) => setSelectedCircuit(e.target.value)}
            className="w-full bg-[#08090B] border border-[#222630] text-white text-xs rounded-xl px-3 py-2 outline-none focus:border-[#E10600] font-mono"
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
            <label className="text-[10px] font-mono font-bold text-[#858B95] uppercase tracking-wider">
              Track Surface Temp
            </label>
            <span className="text-xs font-mono text-amber-400 font-bold">{trackTemp.toFixed(1)}°C</span>
          </div>
          <input
            type="range"
            min="20"
            max="55"
            step="0.5"
            value={trackTemp}
            onChange={(e) => setTrackTemp(parseFloat(e.target.value))}
            className="w-full accent-amber-400 h-1.5 bg-[#08090B] rounded-lg cursor-pointer"
          />
        </div>

        <div className="flex items-center space-x-3 bg-[#181B21] p-3.5 rounded-2xl border border-[#222630] text-xs">
          <Thermometer className="w-5 h-5 text-amber-400 shrink-0" />
          <div className="text-[11px] text-[#858B95] leading-relaxed">
            Thermal coefficient increases wear by <strong className="text-white">+1.5%</strong> per °C above 30°C baseline.
          </div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Chart 1: Net Pace Delta vs Tyre Age */}
        <div className="p-6 rounded-3xl bg-[#111318] border border-[#222630] space-y-4">
          <div className="flex items-center justify-between border-b border-[#1C212A] pb-3">
            <div>
              <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider">
                Relative Pace Delta vs Stint Age
              </h3>
              <p className="text-xs text-[#858B95]">Seconds delta relative to initial Medium baseline lap</p>
            </div>
            <span className="text-[10px] font-mono text-[#858B95] px-2 py-0.5 rounded bg-[#181B21] border border-[#222630]">
              Model B Output
            </span>
          </div>

          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={multiCurveData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1C212A" />
                <XAxis dataKey="lap" stroke="#5E646E" label={{ value: 'Tyre Age (Laps)', position: 'insideBottom', offset: -5, fill: '#5E646E', fontSize: 11 }} />
                <YAxis stroke="#5E646E" label={{ value: 'Pace Delta (s)', angle: -90, position: 'insideLeft', fill: '#5E646E', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#111318', borderColor: '#222630', borderRadius: '12px', fontSize: '11px', fontFamily: 'monospace' }}
                />
                <Legend verticalAlign="top" height={36} wrapperStyle={{ fontSize: '11px' }} />
                <Line type="monotone" dataKey="SOFT" stroke={COMPOUND_COLORS.SOFT} strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="MEDIUM" stroke={COMPOUND_COLORS.MEDIUM} strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="HARD" stroke={COMPOUND_COLORS.HARD} strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Chart 2: Tyre Grip Decay & Cliff Threshold */}
        <div className="p-6 rounded-3xl bg-[#111318] border border-[#222630] space-y-4">
          <div className="flex items-center justify-between border-b border-[#1C212A] pb-3">
            <div>
              <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider">
                Available Grip Percentage (%)
              </h3>
              <p className="text-xs text-[#858B95]">Shows non-linear cliff onset where grip degrades rapidly</p>
            </div>
            <span className="text-[10px] font-mono text-[#858B95] px-2 py-0.5 rounded bg-[#181B21] border border-[#222630]">
              Pirelli Calibration
            </span>
          </div>

          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={multiCurveData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1C212A" />
                <XAxis dataKey="lap" stroke="#5E646E" label={{ value: 'Tyre Age (Laps)', position: 'insideBottom', offset: -5, fill: '#5E646E', fontSize: 11 }} />
                <YAxis domain={[50, 100]} stroke="#5E646E" label={{ value: 'Grip (%)', angle: -90, position: 'insideLeft', fill: '#5E646E', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#111318', borderColor: '#222630', borderRadius: '12px', fontSize: '11px', fontFamily: 'monospace' }}
                />
                <Legend verticalAlign="top" height={36} wrapperStyle={{ fontSize: '11px' }} />
                <Line type="monotone" dataKey="SOFT_grip" name="Soft Grip" stroke={COMPOUND_COLORS.SOFT} strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="MEDIUM_grip" name="Medium Grip" stroke={COMPOUND_COLORS.MEDIUM} strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="HARD_grip" name="Hard Grip" stroke={COMPOUND_COLORS.HARD} strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Compound Benchmark Matrix Table */}
      <div className="p-6 rounded-3xl bg-[#111318] border border-[#222630] overflow-x-auto shadow-xl">
        <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider mb-4 flex items-center space-x-2">
          <Layers className="w-4 h-4 text-[#E10600]" />
          <span>Compound Benchmark Parameters</span>
        </h3>

        <table className="w-full text-left text-xs font-mono">
          <thead>
            <tr className="border-b border-[#1C212A] text-[#858B95]">
              <th className="pb-3">Compound</th>
              <th className="pb-3">Delta at Lap 1</th>
              <th className="pb-3">Linear Wear Rate</th>
              <th className="pb-3">Thermal Cliff Lap</th>
              <th className="pb-3">Max Usable Life</th>
              <th className="pb-3">Optimal Role</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1C212A] text-[#F4F3EF]">
            <tr>
              <td className="py-3 font-bold text-red-400">SOFT (C3-C5)</td>
              <td className="py-3">-0.85s</td>
              <td className="py-3 font-bold text-emerald-400">0.070 s/lap</td>
              <td className="py-3">Lap 18</td>
              <td className="py-3">26 Laps</td>
              <td className="py-3 font-sans text-[#858B95]">Empirical Bayes rate fitted from authentic stints</td>
            </tr>
            <tr>
              <td className="py-3 font-bold text-amber-400">MEDIUM (C2-C4)</td>
              <td className="py-3">0.00s (Baseline)</td>
              <td className="py-3 font-bold text-emerald-400">0.045 s/lap</td>
              <td className="py-3">Lap 28</td>
              <td className="py-3">38 Laps</td>
              <td className="py-3 font-sans text-[#858B95]">Versatile baseline, 1,723 authentic stints</td>
            </tr>
            <tr>
              <td className="py-3 font-bold text-slate-200">HARD (C1-C3)</td>
              <td className="py-3">+0.75s</td>
              <td className="py-3 font-bold text-emerald-400">0.0355 s/lap</td>
              <td className="py-3">Lap 40</td>
              <td className="py-3">52 Laps</td>
              <td className="py-3 font-sans text-[#858B95]">Low degradation endurance, high stability</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
};
