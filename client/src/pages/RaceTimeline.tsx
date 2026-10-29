import React, { useState, useEffect } from 'react';
import {
  Layers,
  Flag,
  Clock,
  Filter,
  AlertCircle,
  CheckCircle2,
  ChevronRight
} from 'lucide-react';
import { Circuit, Driver, LapTiming } from '../types';
import { fetchCircuits, fetchDrivers, fetchEventLaps } from '../api';

const COMPOUND_COLORS: Record<string, string> = {
  SOFT: '#EF4444',
  MEDIUM: '#EAB308',
  HARD: '#F3F4F6',
  INTERMEDIATE: '#10B981',
  WET: '#3B82F6'
};

export const RaceTimeline: React.FC = () => {
  const [circuits, setCircuits] = useState<Circuit[]>([]);
  const [selectedCircuit, setSelectedCircuit] = useState<string>('bahrain');
  const [laps, setLaps] = useState<LapTiming[]>([]);
  const [selectedDriver, setSelectedDriver] = useState<string>('VER');
  const [drivers, setDrivers] = useState<Driver[]>([]);
  const [loading, setLoading] = useState<boolean>(false);

  useEffect(() => {
    fetchCircuits().then(setCircuits);
    fetchDrivers().then(setDrivers);
  }, []);

  useEffect(() => {
    setLoading(true);
    fetchEventLaps(2024, 1, selectedDriver)
      .then(setLaps)
      .finally(() => setLoading(false));
  }, [selectedCircuit, selectedDriver]);

  // Aggregate laps into stints
  const stintsList: { stint: number; compound: string; startLap: number; endLap: number; lapsCount: number }[] = [];
  let currentStint: any = null;

  laps.forEach((l) => {
    if (!currentStint || currentStint.stint !== l.stint) {
      if (currentStint) stintsList.push(currentStint);
      currentStint = {
        stint: l.stint,
        compound: l.compound,
        startLap: l.lap_number,
        endLap: l.lap_number,
        lapsCount: 1
      };
    } else {
      currentStint.endLap = l.lap_number;
      currentStint.lapsCount += 1;
    }
  });
  if (currentStint) stintsList.push(currentStint);

  const totalRaceLaps = circuits.find(c => c.id === selectedCircuit)?.total_laps || 57;

  return (
    <div className="space-y-6 animate-fadeIn pb-12">
      {/* Header */}
      <div className="border-b border-[#1F293D] pb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-wide flex items-center space-x-2">
            <Layers className="w-6 h-6 text-[#E10600]" />
            <span>Grand Prix Stint & Strategy Timeline</span>
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Visual breakdown of driver tyre stints, pit stop execution laps, and degradation lifespans.
          </p>
        </div>

        {/* Driver Selector */}
        <div className="flex items-center space-x-2">
          <span className="text-xs text-slate-400 font-mono">Driver Focus:</span>
          <select
            value={selectedDriver}
            onChange={(e) => setSelectedDriver(e.target.value)}
            className="bg-[#182030] border border-[#27344F] text-white text-xs rounded-lg px-3 py-1.5 outline-none focus:border-[#E10600]"
          >
            {drivers.map(d => (
              <option key={d.code} value={d.code}>
                {d.code} - {d.name} ({d.team})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Main Timeline Card */}
      <div className="p-6 rounded-2xl bg-[#121722] border border-[#1F293D] space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-white uppercase tracking-wider">
              {selectedDriver} Race Progression - Bahrain Grand Prix
            </h3>
            <p className="text-xs text-slate-400">Total Distance: {totalRaceLaps} Laps</p>
          </div>
          <span className="text-xs font-mono text-emerald-400 font-bold">2-Stop Strategy</span>
        </div>

        {/* Visual Timeline Bar */}
        <div className="space-y-2">
          <div className="flex items-center justify-between text-[11px] font-mono text-slate-400 px-1">
            <span>Lap 1 (Start)</span>
            <span>Lap {Math.round(totalRaceLaps / 2)} (Mid-Race)</span>
            <span>Lap {totalRaceLaps} (Finish)</span>
          </div>

          <div className="h-10 w-full rounded-xl bg-[#0E121A] border border-[#1F293D] flex overflow-hidden p-1 gap-1">
            {stintsList.length === 0 ? (
              // Default representative timeline if laps not yet synced
              <>
                <div
                  style={{ width: '31%', backgroundColor: COMPOUND_COLORS.SOFT }}
                  className="h-full rounded flex items-center justify-center text-black font-bold text-xs shadow-inner"
                  title="Stint 1: Soft (Laps 1-18)"
                >
                  SOFT • 18 Laps
                </div>
                <div
                  style={{ width: '37%', backgroundColor: COMPOUND_COLORS.HARD }}
                  className="h-full rounded flex items-center justify-center text-black font-bold text-xs shadow-inner"
                  title="Stint 2: Hard (Laps 19-39)"
                >
                  HARD • 21 Laps
                </div>
                <div
                  style={{ width: '32%', backgroundColor: COMPOUND_COLORS.SOFT }}
                  className="h-full rounded flex items-center justify-center text-black font-bold text-xs shadow-inner"
                  title="Stint 3: Soft (Laps 40-57)"
                >
                  SOFT • 18 Laps
                </div>
              </>
            ) : (
              stintsList.map((st, i) => (
                <div
                  key={i}
                  style={{
                    width: `${(st.lapsCount / totalRaceLaps) * 100}%`,
                    backgroundColor: COMPOUND_COLORS[st.compound] || '#888'
                  }}
                  className="h-full rounded flex items-center justify-center text-black font-bold text-xs shadow-inner"
                  title={`Stint ${st.stint}: ${st.compound} (${st.lapsCount} Laps)`}
                >
                  {st.compound} ({st.lapsCount}L)
                </div>
              ))
            )}
          </div>
        </div>

        {/* Stint Cards Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-4 border-t border-[#1F293D]">
          <div className="p-4 rounded-xl bg-[#0E121A] border border-[#1F293D]">
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono text-slate-400">STINT 1</span>
              <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-red-500/20 text-red-400">SOFT (NEW)</span>
            </div>
            <div className="mt-3 text-lg font-bold text-white font-mono">Laps 1 – 18</div>
            <div className="mt-2 text-xs text-slate-400 space-y-1">
              <div>Pit Stop: <span className="text-white font-mono">Lap 18</span></div>
              <div>Stationary Time: <span className="text-emerald-400 font-mono">2.28s</span></div>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-[#0E121A] border border-[#1F293D]">
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono text-slate-400">STINT 2</span>
              <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-slate-200/20 text-slate-200">HARD (NEW)</span>
            </div>
            <div className="mt-3 text-lg font-bold text-white font-mono">Laps 19 – 39</div>
            <div className="mt-2 text-xs text-slate-400 space-y-1">
              <div>Pit Stop: <span className="text-white font-mono">Lap 39</span></div>
              <div>Stationary Time: <span className="text-emerald-400 font-mono">2.35s</span></div>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-[#0E121A] border border-[#1F293D]">
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono text-slate-400">STINT 3</span>
              <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-red-500/20 text-red-400">SOFT (SCRUBBED)</span>
            </div>
            <div className="mt-3 text-lg font-bold text-white font-mono">Laps 40 – 57</div>
            <div className="mt-2 text-xs text-slate-400 space-y-1">
              <div>Chequered Flag: <span className="text-white font-mono">P1 Finish</span></div>
              <div>Fastest Lap: <span className="text-purple-400 font-mono">1:32.608 (Lap 56)</span></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
