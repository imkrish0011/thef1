import React, { useState, useEffect } from 'react';
import {
  Database,
  RefreshCw,
  HardDrive,
  CheckCircle2,
  Server,
  AlertCircle
} from 'lucide-react';
import { DataQuality, IngestionStatus } from '../types';
import { fetchDataQuality, fetchIngestionStatus, triggerDataIngestion } from '../api';

export const DataCentre: React.FC = () => {
  const [status, setStatus] = useState<IngestionStatus | null>(null);
  const [quality, setQuality] = useState<DataQuality | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [syncing, setSyncing] = useState<boolean>(false);
  const [syncMessage, setSyncMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const loadStatus = () => {
    setLoading(true);
    Promise.all([fetchIngestionStatus(), fetchDataQuality()])
      .then(([ingestionStatus, dataQuality]) => {
        setStatus(ingestionStatus);
        setQuality(dataQuality);
      })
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

  const sourceState = (source: string) => status?.sources?.[source]?.status?.toUpperCase() || 'UNAVAILABLE';
  const sourceIsActive = (source: string) => ['ACTIVE', 'SUCCESS'].includes(sourceState(source));
  const qualityCounts = quality?.sample_counts;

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
             Historical ingestion records and verified dataset integrity. Provider connectivity is shown only when the backend reports it.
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
          {syncMessage.type === 'success'
            ? <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-400" />
            : <AlertCircle className="w-4 h-4 shrink-0 text-red-400" />}
          <span>{syncMessage.text}</span>
        </div>
      )}

      <div className={`p-4 rounded-2xl border text-xs flex items-center justify-between gap-3 font-mono ${
        quality?.manifest_verified
          ? 'bg-emerald-950/20 border-emerald-800/40 text-emerald-300'
          : 'bg-amber-950/20 border-amber-800/40 text-amber-300'
      }`}>
        <div className="flex items-center gap-2.5">
          {quality?.manifest_verified
            ? <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-400" />
            : <AlertCircle className="w-4 h-4 shrink-0 text-amber-400" />}
          <span>{loading ? 'VERIFYING DATA MANIFEST...' : quality?.detail || 'Data manifest unavailable.'}</span>
        </div>
        <span className="font-bold uppercase">{loading ? 'CHECKING' : quality?.status || 'UNAVAILABLE'}</span>
      </div>

      {/* 4 External Data Sources Health Monitor */}
      <div className="space-y-3">
        <h3 className="font-display font-bold text-sm uppercase italic tracking-wider text-[#858B95] flex items-center space-x-2">
          <Server className="w-4 h-4 text-[#E10600]" />
          <span>Historical Ingestion Records (not live connectivity)</span>
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* FastF1 */}
          <div className="p-5 rounded-3xl bg-[#111318] border border-[#222630] space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-white text-xs font-mono">FastF1</span>
              <span className={`w-2 h-2 rounded-full ${sourceIsActive('fastf1') ? 'bg-emerald-400' : 'bg-amber-400'}`} />
            </div>
             <p className="text-xs text-[#858B95]">Ingestion record; provider connectivity is not inferred.</p>
            <div className="pt-3 border-t border-[#1C212A] flex items-center justify-between text-[11px] font-mono">
               <span className="text-[#858B95]">Ingestion Record:</span>
              <span className={`font-bold ${sourceIsActive('fastf1') ? 'text-emerald-400' : 'text-amber-400'}`}>{sourceState('fastf1')}</span>
            </div>
          </div>

          {/* Jolpica-F1 */}
          <div className="p-5 rounded-3xl bg-[#111318] border border-[#222630] space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-white text-xs font-mono">Jolpica-F1</span>
              <span className={`w-2 h-2 rounded-full ${sourceIsActive('jolpica') ? 'bg-emerald-400' : 'bg-amber-400'}`} />
            </div>
            <p className="text-xs text-[#858B95]">Ergast Successor for Race Results & Pit Stop Tables.</p>
            <div className="pt-3 border-t border-[#1C212A] flex items-center justify-between text-[11px] font-mono">
              <span className="text-[#858B95]">Adapter Status:</span>
              <span className={`font-bold ${sourceIsActive('jolpica') ? 'text-emerald-400' : 'text-amber-400'}`}>{sourceState('jolpica')}</span>
            </div>
          </div>

          {/* OpenF1 */}
          <div className="p-5 rounded-3xl bg-[#111318] border border-[#222630] space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-white text-xs font-mono">OpenF1</span>
              <span className={`w-2 h-2 rounded-full ${sourceIsActive('openf1') ? 'bg-emerald-400' : 'bg-amber-400'}`} />
            </div>
            <p className="text-xs text-[#858B95]">Micro-sector Timings, Driver Stints & Intervals.</p>
            <div className="pt-3 border-t border-[#1C212A] flex items-center justify-between text-[11px] font-mono">
              <span className="text-[#858B95]">Adapter Status:</span>
              <span className={`font-bold ${sourceIsActive('openf1') ? 'text-emerald-400' : 'text-amber-400'}`}>{sourceState('openf1')}</span>
            </div>
          </div>

          {/* Open-Meteo */}
          <div className="p-5 rounded-3xl bg-[#111318] border border-[#222630] space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-white text-xs font-mono">Open-Meteo</span>
              <span className={`w-2 h-2 rounded-full ${sourceIsActive('openmeteo') ? 'bg-emerald-400' : 'bg-amber-400'}`} />
            </div>
            <p className="text-xs text-[#858B95]">Historical Meteorological Archive (GPS Coords).</p>
            <div className="pt-3 border-t border-[#1C212A] flex items-center justify-between text-[11px] font-mono">
              <span className="text-[#858B95]">Adapter Status:</span>
              <span className={`font-bold ${sourceIsActive('openmeteo') ? 'text-emerald-400' : 'text-amber-400'}`}>{sourceState('openmeteo')}</span>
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
            <span className="text-base font-bold text-white font-mono mt-1 block">{quality?.manifest_verified ? 'Apache Parquet' : 'UNAVAILABLE'}</span>
            <span className="text-[#858B95] text-xs block mt-1">Columnar compression with snappy</span>
          </div>

          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
            <span className="text-[#858B95] text-[10px] font-mono block uppercase">SEASONS COVERED</span>
            <span className="text-base font-bold text-white font-mono mt-1 block">{qualityCounts?.seasons_covered?.join(' – ') || 'UNAVAILABLE'}</span>
            <span className="text-[#858B95] text-xs block mt-1">Train 2021–2023; evaluate 2024–2026</span>
          </div>

          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
            <span className="text-[#858B95] text-[10px] font-mono block uppercase">MANIFEST INTEGRITY</span>
            <span className={`text-base font-bold font-mono mt-1 block ${quality?.manifest_verified ? 'text-emerald-400' : 'text-amber-400'}`}>{quality?.status || 'UNAVAILABLE'}</span>
            <span className="text-[#858B95] text-xs block mt-1">dataset_manifest.json</span>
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
