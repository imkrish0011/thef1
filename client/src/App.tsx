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

export function App() {
  const [activeTab, setActiveTab] = useState<TabKey>('dashboard');
  const [apiOnline, setApiOnline] = useState<boolean>(false);
  const [modelsReady, setModelsReady] = useState<boolean>(true);

  // Probe backend health
  useEffect(() => {
    fetch('/api/health')
      .then((res) => {
        if (res.ok) setApiOnline(true);
      })
      .catch(() => setApiOnline(false));
  }, []);

  return (
    <div className="min-h-screen bg-[#0B0E14] text-slate-100 flex flex-col font-sans">
      {/* Top Sticky Navigation */}
      <Navigation
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        apiOnline={apiOnline}
      />

      {/* Main Page Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">
        {activeTab === 'dashboard' && <Dashboard onNavigate={setActiveTab} modelsReady={modelsReady} />}
        {activeTab === 'strategy_lab' && <StrategyLab />}
        {activeTab === 'tyre_analysis' && <TyreAnalysis />}
        {activeTab === 'timeline' && <RaceTimeline />}
        {activeTab === 'explorer' && <RaceExplorer />}
        {activeTab === 'evaluation' && <ModelEvaluation />}
        {activeTab === 'data_centre' && <DataCentre />}
        {activeTab === 'settings' && <SettingsPage />}
      </main>

      {/* Global Footer */}
      <footer className="border-t border-[#1F293D] bg-[#0E121A] py-6 px-6 mt-auto">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-400">
          <div className="flex items-center space-x-2">
            <span className="w-2 h-2 rounded-full bg-[#E10600]" />
            <span className="font-bold text-white tracking-wide">F1 PIT STRATEGY AI</span>
            <span>•</span>
            <span>2019–2024 FIA Championship Seasons</span>
          </div>

          <div className="flex items-center space-x-6 font-mono text-[11px]">
            <span>FastF1 • OpenF1 • Jolpica • Open-Meteo</span>
            <span>Zoho Catalyst AppSail</span>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;
