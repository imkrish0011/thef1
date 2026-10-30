import React, { useState, useEffect } from 'react';
import { Navigation, TabKey } from './components/Navigation';
import { Dashboard } from './pages/Dashboard';
import { StrategyLab } from './pages/StrategyLab';
import { TyreAnalysis } from './pages/TyreAnalysis';
import { RaceTimeline } from './pages/RaceTimeline';
import { RaceExplorer } from './pages/RaceExplorer';
import { ModelEvaluation } from './pages/ModelEvaluation';
import { DataCentre } from './pages/DataCentre';
import { SettingsPage } from './pages/SettingsPage';
import { checkBackendHealth } from './api';
import { Radio, Zap, Shield, ChevronRight } from 'lucide-react';

export function App() {
  const [activeTab, setActiveTab] = useState<TabKey>('strategy_lab');
  const [apiOnline, setApiOnline] = useState<boolean>(false);
  const [modelsReady, setModelsReady] = useState<boolean>(true);

  // Probe backend health safely without throwing console 404s
  useEffect(() => {
    checkBackendHealth().then(setApiOnline);
  }, []);

  return (
    <div className="min-h-screen bg-[#070A10] text-slate-100 flex flex-col font-sans selection:bg-[#E10600] selection:text-white relative overflow-hidden">
      {/* Ambient background glows for cozy, high-end racing aesthetic */}
      <div className="pointer-events-none fixed top-0 left-1/2 -translate-x-1/2 w-[1000px] h-[300px] bg-red-600/10 blur-[140px] rounded-full" />
      <div className="pointer-events-none fixed bottom-0 right-0 w-[500px] h-[400px] bg-blue-600/5 blur-[120px] rounded-full" />
      <div className="pointer-events-none fixed top-1/3 left-0 w-[400px] h-[400px] bg-amber-600/5 blur-[120px] rounded-full" />

      {/* Top Sticky Navigation */}
      <Navigation
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        apiOnline={apiOnline}
      />

      {/* Main Page Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 relative z-10">
        {activeTab === 'dashboard' && <Dashboard onNavigate={setActiveTab} modelsReady={modelsReady} />}
        {activeTab === 'strategy_lab' && <StrategyLab onNavigate={setActiveTab} />}
        {activeTab === 'tyre_analysis' && <TyreAnalysis />}
        {activeTab === 'timeline' && <RaceTimeline />}
        {activeTab === 'explorer' && <RaceExplorer />}
        {activeTab === 'evaluation' && <ModelEvaluation />}
        {activeTab === 'data_centre' && <DataCentre />}
        {activeTab === 'settings' && <SettingsPage />}
      </main>

      {/* Global Premium F1 Footer */}
      <footer className="border-t border-[#162032] bg-[#080C14]/95 backdrop-blur-md py-6 px-6 mt-auto relative z-10 shadow-2xl">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4 text-xs text-slate-400">
          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded-full bg-[#E10600] shadow-[0_0_8px_#E10600]" />
              <span className="font-black italic tracking-wide text-white">PITSTRAT // F1 STRATEGY AI</span>
            </div>
            <span className="text-slate-600 hidden sm:inline">•</span>
            <span className="font-mono text-[11px] text-slate-400">Official 2019–2024 FIA Historical Database</span>
            <span className="text-slate-600 hidden sm:inline">•</span>
            <span className="px-2 py-0.5 rounded bg-emerald-950/60 text-emerald-400 border border-emerald-800/40 text-[10px] font-mono font-bold">
              ✓ FIA ART. 30.5 COMPLIANT
            </span>
          </div>

          <div className="flex items-center space-x-6 font-mono text-[11px] text-slate-400">
            <div className="flex items-center space-x-1.5">
              <Radio className="w-3.5 h-3.5 text-red-500 animate-pulse" />
              <span>PIT WALL TELEMETRY</span>
            </div>
            <span className="hidden sm:inline">FastF1 • OpenF1 • Open-Meteo</span>
            <span className="text-slate-300 font-semibold">Zoho Catalyst AppSail</span>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;
