import React, { useState, useEffect, useMemo } from 'react';
import {
  Layers,
  Flag,
  Clock,
  Filter,
  Calendar,
  AlertCircle,
  Database
} from 'lucide-react';
import { Circuit, Driver, LapTiming } from '../types';
import { fetchCircuits, fetchDrivers, fetchEvents, fetchEventLaps, RaceEvent } from '../api';

const COMPOUND_COLORS: Record<string, string> = {
  SOFT: '#EF4444',
  MEDIUM: '#F59E0B',
  HARD: '#F4F3EF',
  INTERMEDIATE: '#10B981',
  WET: '#3B82F6'
};

const SEASONS = [2024, 2023, 2022, 2021, 2025, 2026];

export const RaceTimeline: React.FC = () => {
  const [circuits, setCircuits] = useState<Circuit[]>([]);
  const [events, setEvents] = useState<RaceEvent[]>([]);
  const [selectedSeason, setSelectedSeason] = useState<number>(2024);
  const [selectedRound, setSelectedRound] = useState<number>(1);
  const [laps, setLaps] = useState<LapTiming[]>([]);
  const [selectedDriver, setSelectedDriver] = useState<string>('VER');
  const [drivers, setDrivers] = useState<Driver[]>([]);
  const [loading, setLoading] = useState<boolean>(false);

  useEffect(() => {
    fetchCircuits().then(setCircuits);
    fetchDrivers().then(setDrivers);
  }, []);

  // Fetch events when season changes
  useEffect(() => {
    fetchEvents(selectedSeason).then((evs) => {
      setEvents(evs);
      if (evs.length > 0) {
        // Keep round if valid in this season, else set to first round
        const hasRound = evs.some(e => e.round === selectedRound);
        if (!hasRound) {
          setSelectedRound(evs[0].round);
        }
      }
    });
  }, [selectedSeason]);

  // Fetch laps when season, round, or driver changes
  useEffect(() => {
    setLoading(true);
    fetchEventLaps(selectedSeason, selectedRound, selectedDriver)
      .then(setLaps)
      .finally(() => setLoading(false));
  }, [selectedSeason, selectedRound, selectedDriver]);

  // Find active event details
  const activeEvent = useMemo(() => {
    return events.find(e => e.round === selectedRound) || {
      season: selectedSeason,
      round: selectedRound,
      circuit_name: `Round ${selectedRound} Grand Prix`,
      circuit_id: 'unknown',
      country: ''
    };
  }, [events, selectedRound, selectedSeason]);

  // Aggregate laps into authentic stints
  const stintsList = useMemo(() => {
    const list: {
      stint: number;
      compound: string;
      startLap: number;
      endLap: number;
      lapsCount: number;
      avgLapTimeS: number;
      pitStopInLap?: number;
    }[] = [];
    let currentStint: any = null;
    let lapTimes: number[] = [];

    laps.forEach((l) => {
      if (!currentStint || currentStint.stint !== l.stint) {
        if (currentStint) {
          currentStint.avgLapTimeS = lapTimes.length > 0 ? lapTimes.reduce((a, b) => a + b, 0) / lapTimes.length : 0;
          list.push(currentStint);
        }
        currentStint = {
          stint: l.stint,
          compound: (l.compound || 'UNKNOWN').toUpperCase(),
          startLap: l.lap_number,
          endLap: l.lap_number,
          lapsCount: 1,
          avgLapTimeS: 0
        };
        lapTimes = l.lap_time_s ? [l.lap_time_s] : [];
      } else {
        currentStint.endLap = l.lap_number;
        currentStint.lapsCount += 1;
        if (l.lap_time_s) lapTimes.push(l.lap_time_s);
      }
      if (l.is_pit_in_lap && currentStint) {
        currentStint.pitStopInLap = l.lap_number;
      }
    });
    if (currentStint) {
      currentStint.avgLapTimeS = lapTimes.length > 0 ? lapTimes.reduce((a, b) => a + b, 0) / lapTimes.length : 0;
      list.push(currentStint);
    }
    return list;
  }, [laps]);

  const totalRaceLaps = useMemo(() => {
    if (laps.length > 0) {
      return Math.max(...laps.map(l => l.lap_number));
    }
    const matchedCircuit = circuits.find(c => c.id === activeEvent.circuit_id);
    return matchedCircuit?.total_laps || 57;
  }, [laps, circuits, activeEvent]);

  const activeDriverObj = drivers.find(d => d.code === selectedDriver);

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
            Telemetry reconstruction of historical stints, compound wear, and pit stop execution.
          </p>
        </div>

        {/* Season, Round, and Driver Selectors */}
        <div className="flex flex-wrap items-center gap-2.5">
          {/* Season Selector */}
          <div className="flex items-center space-x-1.5">
            <span className="text-[11px] text-[#858B95] font-mono">Season:</span>
            <select
              value={selectedSeason}
              onChange={(e) => setSelectedSeason(Number(e.target.value))}
              className="bg-[#111318] border border-[#222630] text-white text-xs rounded-xl px-2.5 py-1.5 outline-none focus:border-[#E10600] font-mono"
            >
              {SEASONS.map(s => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>

          {/* Round Selector */}
          <div className="flex items-center space-x-1.5">
            <span className="text-[11px] text-[#858B95] font-mono">Grand Prix:</span>
            <select
              value={selectedRound}
              onChange={(e) => setSelectedRound(Number(e.target.value))}
              className="bg-[#111318] border border-[#222630] text-white text-xs rounded-xl px-3 py-1.5 outline-none focus:border-[#E10600] font-mono max-w-[210px] truncate"
            >
              {events.map(ev => (
                <option key={ev.round} value={ev.round}>
                  R{ev.round}: {ev.circuit_name || ev.circuit_id}
                </option>
              ))}
            </select>
          </div>

          {/* Driver Selector */}
          <div className="flex items-center space-x-1.5">
            <span className="text-[11px] text-[#858B95] font-mono">Driver:</span>
            <select
              value={selectedDriver}
              onChange={(e) => setSelectedDriver(e.target.value)}
              className="bg-[#111318] border border-[#222630] text-white text-xs rounded-xl px-2.5 py-1.5 outline-none focus:border-[#E10600] font-mono"
            >
              {drivers.map(d => (
                <option key={d.code} value={d.code}>
                  {d.code} ({d.team})
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Main Timeline Card */}
      <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-6 shadow-2xl">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b border-[#1C212A] pb-4 gap-2">
          <div>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded-full bg-[#E10600]" />
              <h3 className="font-display font-black text-lg text-white uppercase italic tracking-wide">
                {selectedDriver} ({activeDriverObj?.team || 'F1 Team'}) — {selectedSeason} {activeEvent.circuit_name || 'Grand Prix'}
              </h3>
            </div>
            <p className="text-xs text-[#858B95] font-mono mt-1">
              Recorded Laps: {laps.length} / {totalRaceLaps} • Stints Evaluated: {stintsList.length}
            </p>
          </div>

          <div className="flex items-center space-x-2">
            <span className="text-xs font-mono text-emerald-400 font-bold px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20">
              {stintsList.length > 1 ? `${stintsList.length - 1}-Stop Strategy` : 'Single Stint Recorded'}
            </span>
            <span className="text-[10px] font-mono text-[#858B95] px-2 py-1 rounded bg-[#08090B] border border-[#222630]">
              {laps[0]?.provenance || 'AUTHENTIC_HISTORICAL_DATA'}
            </span>
          </div>
        </div>

        {/* Visual Timeline Bar */}
        <div className="space-y-2">
          <div className="flex items-center justify-between text-[11px] font-mono text-[#858B95] px-1">
            <span>Lap 1 (Start)</span>
            <span>Lap {Math.round(totalRaceLaps / 2)} (Halfway)</span>
            <span>Lap {totalRaceLaps} (Chequered)</span>
          </div>

          <div className="h-12 w-full rounded-2xl bg-[#08090B] border border-[#222630] flex overflow-hidden p-1.5 gap-1.5 shadow-inner">
            {loading ? (
              <div className="w-full h-full flex items-center justify-center text-xs font-mono text-[#858B95] animate-pulse">
                Loading telemetry stream for Round {selectedRound}...
              </div>
            ) : stintsList.length === 0 ? (
              <div className="w-full h-full flex items-center justify-center text-xs font-mono text-[#858B95]">
                No stint telemetry found for {selectedDriver} in this session
              </div>
            ) : (
              stintsList.map((st, i) => (
                <div
                  key={i}
                  style={{
                    width: `${Math.max(8, (st.lapsCount / totalRaceLaps) * 100)}%`,
                    backgroundColor: COMPOUND_COLORS[st.compound] || '#888'
                  }}
                  className="h-full rounded-xl flex items-center justify-center text-black font-black text-xs shadow-sm transition-transform hover:scale-[1.01] select-none truncate px-1"
                  title={`Stint ${st.stint}: ${st.compound} (Laps ${st.startLap}–${st.endLap})`}
                >
                  <span className="truncate">{st.compound} ({st.lapsCount}L)</span>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Dynamic Stint Cards Grid */}
        <div className="space-y-3 pt-4 border-t border-[#1C212A]">
          <span className="text-[11px] font-mono text-[#858B95] uppercase font-bold tracking-wider block">
            Stint Breakdown & Compound Lifespan:
          </span>

          {stintsList.length === 0 ? (
            <div className="p-6 rounded-2xl bg-[#08090B] border border-[#222630] text-center text-xs font-mono text-[#858B95]">
              No timing records available for the selected event and driver. Select another season or round from the menu above.
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {stintsList.map((st, idx) => (
                <div key={idx} className="p-4 rounded-2xl bg-[#08090B] border border-[#222630] space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-mono text-[#858B95]">STINT {st.stint}</span>
                    <span
                      style={{ color: COMPOUND_COLORS[st.compound] || '#FFF' }}
                      className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-[#181B21] border border-[#222630]"
                    >
                      {st.compound}
                    </span>
                  </div>
                  <div className="text-base font-bold text-white font-mono">
                    Laps {st.startLap} – {st.endLap} ({st.lapsCount} laps)
                  </div>
                  <div className="text-xs text-[#858B95] space-y-1 font-mono pt-1 border-t border-[#181B21]">
                    <div className="flex justify-between">
                      <span>Stint Duration:</span>
                      <span className="text-white font-bold">{st.lapsCount} Laps</span>
                    </div>
                    {st.avgLapTimeS > 0 && (
                      <div className="flex justify-between">
                        <span>Pace Avg:</span>
                        <span className="text-emerald-400 font-bold">
                          {`${Math.floor(st.avgLapTimeS / 60)}:${(st.avgLapTimeS % 60).toFixed(3).padStart(6, '0')}`}
                        </span>
                      </div>
                    )}
                    {st.pitStopInLap && (
                      <div className="flex justify-between">
                        <span>Box Lap:</span>
                        <span className="text-[#E10600] font-bold">Lap {st.pitStopInLap}</span>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
