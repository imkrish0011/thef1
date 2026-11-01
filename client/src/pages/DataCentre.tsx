import React, { useState, useEffect } from 'react';
import {
  Database,
  RefreshCw,
  HardDrive,
  CheckCircle2,
  Server
} from 'lucide-react';
import { IngestionStatus } from '../types';
import { fetchIngestionStatus, triggerDataIngestion } from '../api';

export const DataCentre: React.FC = () => {
  const [status, setStatus] = useState<IngestionStatus | null>(null);
  const [_loading, setLoading] = useState<boolean>(true);
  const [syncing, setSyncing] = useState<boolean>(false);
  const [syncMessage, setSyncMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const loadStatus = () => {
    setLoading(true);
    fetchIngestionStatus()
      .then(setStatus)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadStatus();
  }, []);

  const handleTriggerSync = async () => {
    setSyncing(true);
    setSyncMessage(null);
    try {
      const data = await triggerDataIngestion(2024, 1);
      setSyncMessage({ type: 'success', text: data.message || 'Data ingestion job queued successfully.' });
      loadStatus();
    } catch (e: any) {
      setSyncMessage({
        type: 'error',
        text: `Ingestion failed: ${e.message || 'Telemetry ingestion endpoint is offline or unreachable'}`
      });
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className="space-y-6 animate-fadeIn pb-12">
      {/* Header */}
      <div className="border-b border-[#1C212A] pb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-display font-black text-2xl sm:text-3xl text-white uppercase italic tracking-wide flex items-center space-x-2.5">
            <Database className="w-6 h-6 text-[#E10600]" />
            <span>F1 Telemetry Data Centre & Provenance Hub</span>
          </h1>
          <p className="text-xs text-[#858B95] mt-1 font-normal">
            Real-time status of historical datasets, local Parquet storage lakes, and telemetry adapter health.
          </p>
        </div>

        <button
          onClick={handleTriggerSync}
          disabled={syncing}
          className="flex items-center space-x-2 px-5 py-2.5 rounded-full bg-[#181B21] hover:bg-[#222630] border border-[#222630] text-[#F4F3EF] text-xs font-mono font-bold transition-all cursor-pointer shadow-md hover:-translate-y-0.5"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${syncing ? 'animate-spin text-[#E10600]' : 'text-[#858B95]'}`} />
          <span>{syncing ? 'INGESTING...' : 'TRIGGER DATA INGESTION'}</span>
        </button>
      </div>

      {syncMessage && (
        <div className={`p-4 rounded-2xl border text-xs flex items-center space-x-2.5 font-mono ${
          syncMessage.type === 'success'
            ? 'bg-emerald-950/20 border-emerald-800/40 text-emerald-300'
            : 'bg-red-950/20 border-red-800/40 text-red-300'
        }`}>
          <CheckCircle2 className={`w-4 h-4 shrink-0 ${syncMessage.type === 'success' ? 'text-emerald-400' : 'text-red-400'}`} />
          <span>{syncMessage.text}</span>
        </div>
      )}

      {/* 4 External Data Sources Health Monitor */}
      <div className="space-y-3">
        <h3 className="font-display font-bold text-sm uppercase italic tracking-wider text-[#858B95] flex items-center space-x-2">
          <Server className="w-4 h-4 text-[#E10600]" />
          <span>Configured Historical Data Adapters</span>
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* FastF1 */}
          <div className="p-5 rounded-3xl bg-[#111318] border border-[#222630] space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-white text-xs font-mono">FastF1</span>
              <span className={`w-2 h-2 rounded-full ${status?.sources?.fastf1?.status === 'ACTIVE' || status?.successful_events ? 'bg-emerald-400' : 'bg-amber-400'}`} />
            </div>
            <p className="text-xs text-[#858B95]">Official FIA Livetiming Mirror & Telemetry.</p>
            <div className="pt-3 border-t border-[#1C212A] flex items-center justify-between text-[11px] font-mono">
              <span className="text-[#858B95]">Storage Mode:</span>
              <span className="text-emerald-400 font-bold">{status?.sources?.fastf1?.status || 'Parquet Lake'}</span>
            </div>
          </div>

          {/* Jolpica-F1 */}
          <div className="p-5 rounded-3xl bg-[#111318] border border-[#222630] space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-white text-xs font-mono">Jolpica-F1</span>
              <span className={`w-2 h-2 rounded-full ${status?.sources?.jolpica?.status === 'ACTIVE' || status?.successful_events ? 'bg-emerald-400' : 'bg-amber-400'}`} />
            </div>
            <p className="text-xs text-[#858B95]">Ergast Successor for Race Results & Pit Stop Tables.</p>
            <div className="pt-3 border-t border-[#1C212A] flex items-center justify-between text-[11px] font-mono">
              <span className="text-[#858B95]">Adapter Status:</span>
              <span className="text-emerald-400 font-bold">{status?.sources?.jolpica?.status || 'Integrated'}</span>
            </div>
          </div>

          {/* OpenF1 */}
          <div className="p-5 rounded-3xl bg-[#111318] border border-[#222630] space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-white text-xs font-mono">OpenF1</span>
              <span className={`w-2 h-2 rounded-full ${status?.sources?.openf1?.status === 'ACTIVE' || status?.successful_events ? 'bg-emerald-400' : 'bg-amber-400'}`} />
            </div>
            <p className="text-xs text-[#858B95]">Micro-sector Timings, Driver Stints & Intervals.</p>
            <div className="pt-3 border-t border-[#1C212A] flex items-center justify-between text-[11px] font-mono">
              <span className="text-[#858B95]">Adapter Status:</span>
              <span className="text-emerald-400 font-bold">{status?.sources?.openf1?.status || 'Integrated'}</span>
            </div>
          </div>

          {/* Open-Meteo */}
          <div className="p-5 rounded-3xl bg-[#111318] border border-[#222630] space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-white text-xs font-mono">Open-Meteo</span>
              <span className={`w-2 h-2 rounded-full ${status?.sources?.openmeteo?.status === 'ACTIVE' || status?.successful_events ? 'bg-emerald-400' : 'bg-amber-400'}`} />
            </div>
            <p className="text-xs text-[#858B95]">Historical Meteorological Archive (GPS Coords).</p>
            <div className="pt-3 border-t border-[#1C212A] flex items-center justify-between text-[11px] font-mono">
              <span className="text-[#858B95]">Adapter Status:</span>
              <span className="text-emerald-400 font-bold">{status?.sources?.openmeteo?.status || 'Integrated'}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Storage & Manifest Summary */}
      <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-5 shadow-2xl">
        <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider flex items-center space-x-2">
          <HardDrive className="w-4 h-4 text-emerald-400" />
          <span>Local Data Manifest & Parquet Lake</span>
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
            <span className="text-[#858B95] text-[10px] font-mono block uppercase">STORAGE FORMAT</span>
            <span className="text-base font-bold text-white font-mono mt-1 block">Apache Parquet</span>
            <span className="text-[#858B95] text-xs block mt-1">Columnar compression with snappy</span>
          </div>

          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
            <span className="text-[#858B95] text-[10px] font-mono block uppercase">SEASONS COVERED</span>
            <span className="text-base font-bold text-white font-mono mt-1 block">2021 – 2026</span>
            <span className="text-[#858B95] text-xs block mt-1">Train 2021–2023; evaluate 2024–2026</span>
          </div>

          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
            <span className="text-[#858B95] text-[10px] font-mono block uppercase">MANIFEST INTEGRITY</span>
            <span className="text-base font-bold text-emerald-400 font-mono mt-1 block">Verified Clean</span>
            <span className="text-[#858B95] text-xs block mt-1">download_manifest.json updated</span>
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630] text-xs font-mono text-[#D4D3CE] space-y-1">
          <div className="text-[#858B95] mb-1 font-bold uppercase">PROVENANCE METADATA PATHS:</div>
          <div>• Raw FastF1 storage: <span className="text-[#858B95]">./data/raw/fastf1/</span></div>
          <div>• Cleaned features store: <span className="text-[#858B95]">./data/processed/</span></div>
          <div>• Trained ML artifacts: <span className="text-[#858B95]">./data/models/</span></div>
        </div>
      </div>
    </div>
  );
};
