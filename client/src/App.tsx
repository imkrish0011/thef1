import React, { useState, useEffect } from 'react';
import { Navigation, TabKey } from './components/Navigation';
import { LandingPage } from './pages/LandingPage';
import { Dashboard } from './pages/Dashboard';
import { StrategyLab } from './pages/StrategyLab';
import { TyreAnalysis } from './pages/TyreAnalysis';
import { RaceTimeline } from './pages/RaceTimeline';
import { RaceExplorer } from './pages/RaceExplorer';
import { ModelEvaluation } from './pages/ModelEvaluation';
import { DataCentre } from './pages/DataCentre';
import { SettingsPage } from './pages/SettingsPage';
import { checkBackendStatus, BackendStatus } from './api';
import { Radio } from 'lucide-react';

export function App() {
  // Determine initial view from URL hash
  const getInitialState = (): { view: 'landing' | 'app'; tab: TabKey } => {
    if (typeof window !== 'undefined') {
      const hash = window.location.hash.toLowerCase();
      const validTabs: TabKey[] = [
        'strategy_lab',
        'dashboard',
        'tyre_analysis',
        'timeline',
        'explorer',
        'evaluation',
        'data_centre',
        'settings'
      ];

      for (const t of validTabs) {
        if (hash.includes(t)) {
          return { view: 'app', tab: t };
        }
      }
      if (hash.startsWith('#app')) {
        return { view: 'app', tab: 'strategy_lab' };
      }
    }
    return { view: 'landing', tab: 'strategy_lab' };
  };

  const initial = getInitialState();
  const [view, setView] = useState<'landing' | 'app'>(initial.view);
  const [activeTab, setActiveTab] = useState<TabKey>(initial.tab);
  const [backendStatus, setBackendStatus] = useState<BackendStatus>({
    reachable: false,
    ready: false,
    modelLoaded: false,
    source: 'UNREACHABLE'
  });
  const modelsReady = backendStatus.ready;

  // Probe reachability and model readiness separately.
  useEffect(() => {
    checkBackendStatus().then(setBackendStatus);
  }, []);

  // Listen to browser hash changes (Back / Forward navigation)
  useEffect(() => {
    const handleHashChange = () => {
      const state = getInitialState();
      setView(state.view);
      setActiveTab(state.tab);
    };

    window.addEventListener('hashchange', handleHashChange);
    return () => window.removeEventListener('hashchange', handleHashChange);
  }, []);

  const handleEnterApp = (targetTab: TabKey = 'strategy_lab') => {
    setView('app');
    setActiveTab(targetTab);
    window.location.hash = `#app/${targetTab}`;
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleReturnHome = () => {
    setView('landing');
    window.location.hash = '#';
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleSelectTab = (tab: TabKey) => {
    setActiveTab(tab);
    window.location.hash = `#app/${tab}`;
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  if (view === 'landing') {
    return (
      <LandingPage
        onEnterApp={handleEnterApp}
        apiOnline={modelsReady}
      />
    );
  }

  return (
    <div className="app-shell min-h-screen bg-[#08090B] text-[#F4F3EF] flex flex-col font-sans selection:bg-[#E10600] selection:text-white relative overflow-hidden">
      {/* Ambient background glows for racing command centre aesthetic */}
      <div className="pointer-events-none fixed top-0 left-1/2 -translate-x-1/2 w-[1100px] h-[350px] bg-red-600/[0.06] blur-[150px] rounded-full animate-pulse-glow" />
      <div className="pointer-events-none fixed bottom-0 right-0 w-[500px] h-[400px] bg-blue-600/[0.04] blur-[140px] rounded-full" />
      <div className="pointer-events-none fixed top-1/3 left-0 w-[400px] h-[400px] bg-amber-600/[0.03] blur-[130px] rounded-full" />

      {/* Top Application Command Center Navigation */}
      <Navigation
        activeTab={activeTab}
        onSelectTab={handleSelectTab}
        apiOnline={modelsReady}
        onReturnHome={handleReturnHome}
      />

      {/* Main Page Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-8 sm:py-10 relative z-10">
        {activeTab === 'dashboard' && <Dashboard onNavigate={handleSelectTab} modelsReady={modelsReady} />}
        {activeTab === 'strategy_lab' && <StrategyLab onNavigate={handleSelectTab} />}
        {activeTab === 'tyre_analysis' && <TyreAnalysis />}
        {activeTab === 'timeline' && <RaceTimeline />}
        {activeTab === 'explorer' && <RaceExplorer />}
        {activeTab === 'evaluation' && <ModelEvaluation />}
        {activeTab === 'data_centre' && <DataCentre />}
        {activeTab === 'settings' && <SettingsPage />}
      </main>

      {/* Internal Motorsport Command Center Telemetry Footer */}
      <footer className="border-t border-[#1A1E26] bg-[#07080A] py-3.5 px-4 sm:px-6 mt-auto relative z-10">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-3 text-xs font-mono text-[#858B95]">
          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={handleReturnHome}
              className="flex items-center space-x-2 text-white hover:text-red-400 transition-colors cursor-pointer group"
            >
              <span className="w-2 h-2 rounded-full bg-[#E10600] shadow-[0_0_8px_#E10600]" />
              <span className="font-display font-black italic tracking-wide text-white group-hover:text-red-400">
                PITSTRAT.AI
              </span>
              <span className="text-[10px] text-[#5E646E] group-hover:text-white transition-colors">
                (← Return Home)
              </span>
            </button>
            <span className="text-[#222630] hidden md:inline">•</span>
            <span className="px-2 py-0.5 rounded bg-emerald-950/40 text-emerald-400 border border-emerald-800/30 text-[10px] font-bold">
              ✓ FIA ART. 30.5
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-4 text-[11px]">
            <div className="flex items-center space-x-1.5">
              <span className={`w-2 h-2 rounded-full ${
                backendStatus.ready
                  ? 'bg-emerald-400'
                  : backendStatus.reachable
                  ? 'bg-amber-400'
                  : 'bg-zinc-500'
              }`} />
              <span className="text-[#A0A6B2]">
                {backendStatus.ready
                  ? 'Catalyst AppSail: ML Ready'
                  : backendStatus.reachable
                  ? 'AppSail Reachable • ML Unavailable'
                  : 'Standalone Physics Engine'}
              </span>
            </div>
            <span className="text-[#222630] hidden md:inline">•</span>
            <button
              onClick={() => handleSelectTab('settings')}
              className="text-[#858B95] hover:text-white transition-colors cursor-pointer underline decoration-dotted"
            >
              Configure API
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;
