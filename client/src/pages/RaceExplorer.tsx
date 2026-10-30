import React, { useState, useEffect } from 'react';
import {
  Compass,
  Calendar,
  MapPin,
  Users,
  Search,
  Filter,
  CheckCircle2,
  Clock,
  Layers
} from 'lucide-react';
import { Circuit, Driver, LapTiming } from '../types';
import { fetchCircuits, fetchDrivers, fetchEventLaps } from '../api';

export const RaceExplorer: React.FC = () => {
  const [circuits, setCircuits] = useState<Circuit[]>([]);
  const [drivers, setDrivers] = useState<Driver[]>([]);
  const [selectedCircuit, setSelectedCircuit] = useState<string>('bahrain');
  const [selectedDriver, setSelectedDriver] = useState<string>('ALL');
  const [season, setSeason] = useState<number>(2024);
  const [laps, setLaps] = useState<LapTiming[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [searchQuery, setSearchQuery] = useState<string>('');

  useEffect(() => {
    fetchCircuits().then(setCircuits);
    fetchDrivers().then(setDrivers);
  }, []);

  useEffect(() => {
    setLoading(true);
    fetchEventLaps(season, 1, selectedDriver === 'ALL' ? undefined : selectedDriver)
      .then(setLaps)
      .finally(() => setLoading(false));
  }, [season, selectedCircuit, selectedDriver]);

  const activeCircuit = circuits.find(c => c.id === selectedCircuit);
  const filteredCircuits = circuits.filter(c =>
    c.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    c.country.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="space-y-6 animate-fadeIn pb-12">
      {/* Header */}
      <div className="border-b border-[#1F293D] pb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-wide flex items-center space-x-2">
            <Compass className="w-6 h-6 text-[#E10600]" />
            <span>F1 Championship & Telemetry Explorer</span>
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Browse official circuits, driver rosters, and recorded race stint timing.
          </p>
        </div>

        {/* Season Selector */}
        <div className="flex items-center space-x-2">
          <Calendar className="w-4 h-4 text-slate-400" />
          <select
            value={season}
            onChange={(e) => setSeason(parseInt(e.target.value))}
            className="bg-[#182030] border border-[#27344F] text-white text-xs rounded-lg px-3 py-1.5 outline-none focus:border-[#E10600]"
          >
            {[2024, 2023, 2022, 2021, 2020, 2019].map(s => (
              <option key={s} value={s}>{s} FIA Season</option>
            ))}
          </select>
        </div>
      </div>

      {/* Circuit Directory & Quick Stats */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Circuit List */}
        <div className="space-y-3">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search Grand Prix or country..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full bg-[#121722] border border-[#1F293D] text-white text-xs rounded-xl pl-9 pr-3 py-2 outline-none focus:border-[#E10600]"
            />
          </div>

          <div className="max-h-[500px] overflow-y-auto space-y-2 pr-1">
            {filteredCircuits.map(c => {
              const isSelected = selectedCircuit === c.id;
              return (
                <div
                  key={c.id}
                  onClick={() => setSelectedCircuit(c.id)}
                  className={`p-3.5 rounded-xl border transition-all cursor-pointer ${
                    isSelected
                      ? 'bg-[#182030] border-[#E10600]'
                      : 'bg-[#121722] border-[#1F293D] hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <h4 className="font-bold text-white text-xs">{c.name}</h4>
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-[#1F293D] text-slate-300">
                      {c.total_laps} LAPS
                    </span>
                  </div>
                  <div className="mt-1 flex items-center space-x-3 text-[11px] text-slate-400">
                    <span className="flex items-center space-x-1">
                      <MapPin className="w-3 h-3 text-red-500" />
                      <span>{c.location}, {c.country}</span>
                    </span>
                    <span>•</span>
                    <span className="capitalize">{c.degradation_severity} Deg</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right Column: Selected Circuit Telemetry & Laps */}
        <div className="lg:col-span-2 space-y-5">
          {activeCircuit && (
            <div className="p-6 rounded-2xl bg-[#121722] border border-[#1F293D]">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#1F293D] pb-4">
                <div>
                  <h2 className="text-xl font-bold text-white">{activeCircuit.name}</h2>
                  <p className="text-xs text-slate-400">{activeCircuit.location}, {activeCircuit.country}</p>
                </div>

                <div className="flex items-center space-x-2">
                  <span className="text-xs text-slate-400 font-mono">Driver Filter:</span>
                  <select
                    value={selectedDriver}
                    onChange={(e) => setSelectedDriver(e.target.value)}
                    className="bg-[#182030] border border-[#27344F] text-white text-xs rounded-lg px-2.5 py-1 outline-none"
                  >
                    <option value="ALL">All Drivers</option>
                    {drivers.map(d => (
                      <option key={d.code} value={d.code}>{d.code} ({d.name})</option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Circuit Parameters Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4 text-xs font-mono">
                <div className="p-3 rounded-lg bg-[#0E121A] border border-[#1F293D]">
                  <span className="text-slate-500 block text-[10px]">TOTAL RACE LAPS</span>
                  <span className="font-bold text-white text-sm">{activeCircuit.total_laps}</span>
                </div>
                <div className="p-3 rounded-lg bg-[#0E121A] border border-[#1F293D]">
                  <span className="text-slate-500 block text-[10px]">BASE LAP TIME</span>
                  <span className="font-bold text-white text-sm">{(activeCircuit.base_laptime ?? (activeCircuit as any).base_lap_s ?? 90.0).toFixed(1)}s</span>
                </div>
                <div className="p-3 rounded-lg bg-[#0E121A] border border-[#1F293D]">
                  <span className="text-slate-500 block text-[10px]">PIT LOSS (GREEN)</span>
                  <span className="font-bold text-white text-sm">{activeCircuit.pit_loss_green ?? (activeCircuit as any).pit_loss_green_s ?? 22.0}s</span>
                </div>
                <div className="p-3 rounded-lg bg-[#0E121A] border border-[#1F293D]">
                  <span className="text-slate-500 block text-[10px]">PIT LOSS (SC/VSC)</span>
                  <span className="font-bold text-emerald-400 text-sm">{activeCircuit.pit_loss_sc ?? (activeCircuit as any).pit_loss_sc_s ?? 13.5}s</span>
                </div>
              </div>

              {/* Lap Timing Records Preview */}
              <div className="mt-5">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center space-x-1.5">
                    <Clock className="w-3.5 h-3.5 text-[#E10600]" />
                    <span>Historical Lap Timing Telemetry</span>
                  </h3>
                  <span className="text-[11px] font-mono text-slate-500">{laps.length} laps loaded</span>
                </div>

                <div className="overflow-x-auto max-h-72 border border-[#1F293D] rounded-xl">
                  <table className="w-full text-left text-xs font-mono">
                    <thead className="bg-[#0E121A] sticky top-0 text-slate-400">
                      <tr>
                        <th className="p-2.5">Lap</th>
                        <th className="p-2.5">Driver</th>
                        <th className="p-2.5">Lap Time (s)</th>
                        <th className="p-2.5">Stint</th>
                        <th className="p-2.5">Compound</th>
                        <th className="p-2.5">Tyre Life</th>
                        <th className="p-2.5">Track Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#1F293D]/40 text-slate-200">
                      {laps.length === 0 ? (
                        <tr>
                          <td colSpan={7} className="p-6 text-center text-slate-500 font-sans text-xs">
                            {loading ? 'Retrieving session telemetry from FastF1 cache...' : 'No telemetry laps loaded yet for this event.'}
                          </td>
                        </tr>
                      ) : (
                        laps.slice(0, 50).map((l, idx) => (
                          <tr key={idx} className="hover:bg-[#182030]/50">
                            <td className="p-2.5 font-bold">{l.lap_number}</td>
                            <td className="p-2.5 text-[#E10600] font-bold">{l.driver}</td>
                            <td className="p-2.5 font-bold">
                              {l.lap_time_s ? `${l.lap_time_s.toFixed(3)}s` : 'PIT / OUT'}
                            </td>
                            <td className="p-2.5">{l.stint}</td>
                            <td className="p-2.5">
                              <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                                l.compound === 'SOFT' ? 'bg-red-500/20 text-red-400' :
                                l.compound === 'MEDIUM' ? 'bg-amber-500/20 text-amber-400' :
                                l.compound === 'HARD' ? 'bg-slate-200/20 text-slate-200' : 'bg-blue-500/20 text-blue-400'
                              }`}>
                                {l.compound}
                              </span>
                            </td>
                            <td className="p-2.5">{l.tyre_life || '-'}</td>
                            <td className="p-2.5">
                              {l.track_status === '1' ? (
                                <span className="text-emerald-400">Green</span>
                              ) : l.is_safety_car ? (
                                <span className="text-amber-400 font-bold">SC</span>
                              ) : (
                                <span className="text-slate-400">{l.track_status}</span>
                              )}
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
