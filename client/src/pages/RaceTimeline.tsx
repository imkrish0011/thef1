import React, { useState, useEffect } from 'react';
import {
  Layers,
  Flag,
  Clock,
  Filter
} from 'lucide-react';
import { Circuit, Driver, LapTiming } from '../types';
import { fetchCircuits, fetchDrivers, fetchEventLaps } from '../api';

const COMPOUND_COLORS: Record<string, string> = {
  SOFT: '#EF4444',
  MEDIUM: '#F59E0B',
  HARD: '#F4F3EF',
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
      <div className="border-b border-[#1C212A] pb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-display font-black text-2xl sm:text-3xl text-white uppercase italic tracking-wide flex items-center space-x-2.5">
            <Layers className="w-6 h-6 text-[#E10600]" />
            <span>Grand Prix Stint & Strategy Timeline</span>
          </h1>
          <p className="text-xs text-[#858B95] mt-1 font-normal">
            Visual breakdown of driver tyre stints, pit stop execution laps, and degradation lifespans.
          </p>
        </div>

        {/* Circuit and Driver Selectors */}
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center space-x-2">
            <span className="text-xs text-[#858B95] font-mono">Circuit:</span>
            <select
              value={selectedCircuit}
              onChange={(e) => setSelectedCircuit(e.target.value)}
              className="bg-[#111318] border border-[#222630] text-white text-xs rounded-xl px-3 py-2 outline-none focus:border-[#E10600] font-mono"
            >
              {circuits.map(c => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center space-x-2">
            <span className="text-xs text-[#858B95] font-mono">Driver:</span>
            <select
              value={selectedDriver}
              onChange={(e) => setSelectedDriver(e.target.value)}
              className="bg-[#111318] border border-[#222630] text-white text-xs rounded-xl px-3 py-2 outline-none focus:border-[#E10600] font-mono"
            >
              {drivers.map(d => (
                <option key={d.code} value={d.code}>
                  {d.code} - {d.name} ({d.team})
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Main Timeline Card */}
      <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-[#1C212A] pb-4">
          <div>
            <h3 className="font-display font-black text-lg text-white uppercase italic tracking-wide">
              {selectedDriver} Race Progression — Bahrain Grand Prix
            </h3>
            <p className="text-xs text-[#858B95] font-mono mt-0.5">Total Distance: {totalRaceLaps} Laps</p>
          </div>
          <span className="text-xs font-mono text-emerald-400 font-bold px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20">
            2-Stop Strategy
          </span>
        </div>

        {/* Visual Timeline Bar */}
        <div className="space-y-2">
          <div className="flex items-center justify-between text-[11px] font-mono text-[#858B95] px-1">
            <span>Lap 1 (Start)</span>
            <span>Lap {Math.round(totalRaceLaps / 2)} (Mid-Race)</span>
            <span>Lap {totalRaceLaps} (Finish)</span>
          </div>

          <div className="h-11 w-full rounded-2xl bg-[#08090B] border border-[#222630] flex overflow-hidden p-1 gap-1 shadow-inner">
            {stintsList.length === 0 ? (
              // Default representative timeline if laps not yet synced
              <>
                <div
                  style={{ width: '31%', backgroundColor: COMPOUND_COLORS.SOFT }}
                  className="h-full rounded-xl flex items-center justify-center text-black font-black text-xs shadow-sm"
                  title="Stint 1: Soft (Laps 1-18)"
                >
                  SOFT • 18 Laps
                </div>
                <div
                  style={{ width: '37%', backgroundColor: COMPOUND_COLORS.HARD }}
                  className="h-full rounded-xl flex items-center justify-center text-black font-black text-xs shadow-sm"
                  title="Stint 2: Hard (Laps 19-39)"
                >
                  HARD • 21 Laps
                </div>
                <div
                  style={{ width: '32%', backgroundColor: COMPOUND_COLORS.SOFT }}
                  className="h-full rounded-xl flex items-center justify-center text-black font-black text-xs shadow-sm"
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
                  className="h-full rounded-xl flex items-center justify-center text-black font-black text-xs shadow-sm"
                  title={`Stint ${st.stint}: ${st.compound} (${st.lapsCount} Laps)`}
                >
                  {st.compound} ({st.lapsCount}L)
                </div>
              ))
            )}
          </div>
        </div>

        {/* Stint Cards Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-4 border-t border-[#1C212A]">
          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630] space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono text-[#858B95]">STINT 1</span>
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-red-500/20 text-red-400">SOFT (NEW)</span>
            </div>
            <div className="text-base font-bold text-white font-mono">Laps 1 – 18</div>
            <div className="text-xs text-[#858B95] space-y-1 font-mono">
              <div className="flex justify-between"><span>Pit Stop:</span> <span className="text-white font-bold">Lap 18</span></div>
              <div className="flex justify-between"><span>Stationary:</span> <span className="text-emerald-400 font-bold">2.28s</span></div>
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630] space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono text-[#858B95]">STINT 2</span>
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-slate-200/20 text-slate-200">HARD (NEW)</span>
            </div>
            <div className="text-base font-bold text-white font-mono">Laps 19 – 39</div>
            <div className="text-xs text-[#858B95] space-y-1 font-mono">
              <div className="flex justify-between"><span>Pit Stop:</span> <span className="text-white font-bold">Lap 39</span></div>
              <div className="flex justify-between"><span>Stationary:</span> <span className="text-emerald-400 font-bold">2.35s</span></div>
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630] space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono text-[#858B95]">STINT 3</span>
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-red-500/20 text-red-400">SOFT (SCRUBBED)</span>
            </div>
            <div className="text-base font-bold text-white font-mono">Laps 40 – 57</div>
            <div className="text-xs text-[#858B95] space-y-1 font-mono">
              <div className="flex justify-between"><span>Chequered:</span> <span className="text-white font-bold">P1 Finish</span></div>
              <div className="flex justify-between"><span>Fastest Lap:</span> <span className="text-purple-400 font-bold">1:32.608 (L56)</span></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
