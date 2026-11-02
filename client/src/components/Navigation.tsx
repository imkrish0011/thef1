import React, { useState } from 'react';
import {
  Flame,
  LayoutDashboard,
  Compass,
  Cpu,
  Activity,
  Layers,
  BarChart3,
  Database,
  Settings,
  ShieldCheck,
  HelpCircle,
  X,
  Sparkles,
  ArrowLeft
} from 'lucide-react';

export type TabKey =
  | 'strategy_lab'
  | 'dashboard'
  | 'tyre_analysis'
  | 'timeline'
  | 'explorer'
  | 'evaluation'
  | 'data_centre'
  | 'settings';

interface NavigationProps {
  activeTab: TabKey;
  onSelectTab: (tab: TabKey) => void;
  apiOnline: boolean;
  onReturnHome?: () => void;
}

export const Navigation: React.FC<NavigationProps> = ({
  activeTab,
  onSelectTab,
  apiOnline,
  onReturnHome
}) => {
  const [showHelpModal, setShowHelpModal] = useState<boolean>(false);

  const tabs = [
    { key: 'strategy_lab' as TabKey, label: 'Strategy Lab', icon: Cpu, badge: 'Main', desc: 'Interactive Pit Wall' },
    { key: 'dashboard' as TabKey, label: 'Overview', icon: LayoutDashboard, desc: 'Telemetry & Readiness' },
    { key: 'tyre_analysis' as TabKey, label: 'Tyre Wear', icon: Activity, desc: 'Degradation Curves' },
    { key: 'timeline' as TabKey, label: 'Race Timeline', icon: Layers, desc: 'Stint Progression' },
    { key: 'explorer' as TabKey, label: 'Race Explorer', icon: Compass, desc: 'Historical Archive' },
    { key: 'evaluation' as TabKey, label: 'Model Metrics', icon: BarChart3, desc: 'Validation & RMSE' },
    { key: 'data_centre' as TabKey, label: 'Data Centre', icon: Database, desc: 'FastF1 Ingestion' },
    { key: 'settings' as TabKey, label: 'Settings', icon: Settings, desc: 'System Config' },
  ];

  return (
    <>
      <header className="sticky top-0 z-50 backdrop-blur-xl bg-[#08090B]/88 border-b border-[#252B36] shadow-2xl transition-all">
        {/* Top Accent Racing Stripe */}
        <div className="h-[2px] w-full bg-gradient-to-r from-transparent via-[#E10600] to-transparent opacity-85" />

        <div className="max-w-7xl mx-auto px-3 sm:px-6 py-3 flex items-center justify-between gap-3">
          {/* Brand & Return to Homepage */}
          <div className="flex items-center space-x-3">
            {onReturnHome && (
              <button
                onClick={onReturnHome}
                className="hidden sm:flex items-center space-x-1 px-2.5 py-1.5 rounded-lg bg-[#111318] hover:bg-[#181B21] text-[#858B95] hover:text-white border border-[#222630] text-xs font-mono transition-all cursor-pointer group"
                title="Return to the marketing landing page"
              >
                <ArrowLeft className="w-3.5 h-3.5 group-hover:-translate-x-0.5 transition-transform" />
                <span className="hidden lg:inline">Home</span>
              </button>
            )}

            <div
              className="flex items-center space-x-2.5 cursor-pointer group select-none"
              onClick={() => onSelectTab('strategy_lab')}
            >
              <div className="relative shrink-0">
                <div className="w-10 h-10 rounded-2xl bg-gradient-to-br from-[#FF3B30] to-[#B00000] flex items-center justify-center shadow-lg shadow-red-950/60 group-hover:scale-105 transition-transform">
                  <Flame className="w-4 h-4 text-white" />
                </div>
                <span className="absolute -bottom-0.5 -right-0.5 flex h-2.5 w-2.5">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
                  <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-[#E10600]" />
                </span>
              </div>

              <div className="min-w-0">
                <div className="flex items-center space-x-2">
                  <span className="font-display font-black italic tracking-tight text-white text-lg sm:text-xl flex items-center">
                    PITSTRAT<span className="text-[#E10600]">.AI</span>
                  </span>
                  <span className="hidden sm:inline text-[10px] font-mono font-bold px-1.5 py-0.2 rounded bg-red-950/60 text-red-400 border border-red-800/40 uppercase tracking-wider">
                    PIT WALL
                  </span>
                </div>
                <p className="hidden sm:block text-[10px] text-[#858B95] font-mono tracking-wider truncate">
                  STRATEGY COMMAND CENTRE
                </p>
              </div>
            </div>
          </div>

          {/* Desktop Navigation Tabs */}
          <nav className="hidden 2xl:flex items-center space-x-1 py-1" aria-label="Primary navigation">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.key;
              return (
                <button
                  key={tab.key}
                  onClick={() => onSelectTab(tab.key)}
                  aria-current={isActive ? 'page' : undefined}
                  className={`relative flex items-center space-x-1.5 px-3 py-2.5 rounded-xl text-xs font-semibold transition-all duration-200 cursor-pointer ${
                    isActive
                      ? 'bg-[#181B21] text-white border border-[#2D3340] shadow-md shadow-black/50'
                      : 'text-[#858B95] hover:text-white hover:bg-[#111318]'
                  }`}
                >
                  <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-[#E10600]' : 'text-[#858B95]'}`} />
                  <span>{tab.label}</span>
                  {tab.badge && (
                    <span className="px-1.5 py-0.2 rounded-full text-[9px] font-black bg-[#E10600]/20 text-red-400 border border-[#E10600]/40 font-mono">
                      {tab.badge}
                    </span>
                  )}
                  {isActive && (
                    <span className="absolute bottom-0 left-2 right-2 h-[2px] bg-[#E10600] rounded-full shadow-[0_0_8px_#E10600]" />
                  )}
                </button>
              );
            })}
          </nav>

          {/* Right Header Status Controls */}
          <div className="flex items-center space-x-2 sm:space-x-3">
            {/* Quick How It Works Button */}
            <button
              onClick={() => setShowHelpModal(true)}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 border border-amber-500/30 text-xs font-semibold transition-all cursor-pointer"
              title="How the pit wall strategy engine works"
            >
              <HelpCircle className="w-3.5 h-3.5 text-amber-400" />
              <span className="hidden md:inline">How It Works</span>
            </button>

            {/* Real Telemetry Engine Status */}
            <div className="flex items-center space-x-2 px-3 py-1.5 rounded-xl bg-[#111318] border border-[#222630] text-xs">
              <span className="relative flex h-2 w-2">
                <span
                  className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${
                    apiOnline ? 'bg-emerald-400' : 'bg-amber-400'
                  }`}
                />
                <span
                  className={`relative inline-flex rounded-full h-2 w-2 ${
                    apiOnline ? 'bg-emerald-500' : 'bg-amber-500'
                  }`}
                />
              </span>
              <span
                className={`font-mono text-[11px] font-bold ${
                  apiOnline ? 'text-emerald-400' : 'text-amber-400'
                }`}
              >
                {apiOnline ? 'ML READY' : 'STANDBY'}
              </span>
            </div>

            {/* FIA Rule Chip */}
            <div className="hidden 2xl:flex items-center space-x-1.5 px-2.5 py-1.5 rounded-xl bg-[#111318] border border-[#222630] text-[#858B95] text-xs font-mono">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
              <span className="text-[11px]">FIA Art 30.5(m)</span>
            </div>
          </div>
        </div>

        {/* Secondary / Mobile Horizontal Navigation Scroll */}
        <div className="nav-scroll 2xl:hidden flex items-center space-x-1.5 overflow-x-auto px-4 py-2.5 border-t border-[#1C212A] bg-[#0A0C0F]/95" aria-label="Application sections">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.key;
            return (
              <button
                key={tab.key}
                onClick={() => onSelectTab(tab.key)}
                aria-current={isActive ? 'page' : undefined}
                className={`flex items-center space-x-1.5 px-3.5 py-2 rounded-xl text-xs whitespace-nowrap transition-colors cursor-pointer ${
                  isActive
                    ? 'bg-[#E10600] text-white font-bold shadow-md shadow-red-950/60'
                    : 'text-[#858B95] hover:text-white bg-[#111318]'
                }`}
              >
                <Icon className="w-3 h-3" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>
      </header>

      {/* HOW IT WORKS MODAL */}
      {showHelpModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-md animate-in fade-in duration-200">
          <div className="bg-[#111318] border border-[#2D3340] rounded-3xl max-w-xl w-full p-6 sm:p-8 shadow-2xl relative text-left">
            <button
              onClick={() => setShowHelpModal(false)}
              className="absolute top-5 right-5 p-2 rounded-xl bg-[#181B21] text-[#858B95] hover:text-white transition-colors cursor-pointer border border-[#222630]"
            >
              <X className="w-4 h-4" />
            </button>

            <div className="flex items-center space-x-3 mb-6">
              <div className="w-10 h-10 rounded-2xl bg-[#E10600] flex items-center justify-center shadow-lg shadow-red-950/50">
                <Sparkles className="w-5 h-5 text-white" />
              </div>
              <div>
                <h3 className="text-xl font-display font-black text-white uppercase italic">
                  HOW THE PIT WALL WORKS
                </h3>
                <p className="text-xs text-[#858B95] font-mono">Formula 1 Strategy Engine Guide</p>
              </div>
            </div>

            <div className="space-y-4 my-6">
              <div className="flex items-start space-x-3.5 bg-[#0D0F14] p-4 rounded-2xl border border-[#1C212A]">
                <div className="w-7 h-7 rounded-xl bg-[#E10600] text-white font-black text-xs flex items-center justify-center shrink-0">
                  1
                </div>
                <div>
                  <h4 className="text-sm font-bold text-white">Select Your Driver & Circuit</h4>
                  <p className="text-xs text-[#858B95] mt-1 leading-relaxed">
                    Select a driver (e.g. <span className="font-mono text-blue-400 font-bold">VER</span>, <span className="font-mono text-teal-400 font-bold">HAM</span>, or <span className="font-mono text-amber-400 font-bold">NOR</span>) and choose a circuit. The engine loads chassis pace deltas, track lap count, and base pit transit loss.
                  </p>
                </div>
              </div>

              <div className="flex items-start space-x-3.5 bg-[#0D0F14] p-4 rounded-2xl border border-[#1C212A]">
                <div className="w-7 h-7 rounded-xl bg-amber-500 text-black font-black text-xs flex items-center justify-center shrink-0">
                  2
                </div>
                <div>
                  <h4 className="text-sm font-bold text-white">Compare Strategies & Test Presets</h4>
                  <p className="text-xs text-[#858B95] mt-1 leading-relaxed">
                    Toggle between <span className="font-bold text-white">Strategy #1 (1-Stop)</span> and <span className="font-bold text-white">Strategy #2 (2-Stop)</span>, or activate presets like <span className="text-amber-400 font-bold">🔥 Max Attack</span> or <span className="text-cyan-400 font-bold">🎯 Undercut Hunter</span>.
                  </p>
                </div>
              </div>

              <div className="flex items-start space-x-3.5 bg-[#0D0F14] p-4 rounded-2xl border border-[#1C212A]">
                <div className="w-7 h-7 rounded-xl bg-emerald-500 text-black font-black text-xs flex items-center justify-center shrink-0">
                  3
                </div>
                <div>
                  <h4 className="text-sm font-bold text-white">Evaluate Pit In-Windows & Stints</h4>
                  <p className="text-xs text-[#858B95] mt-1 leading-relaxed">
                    The command banner calculates the predicted <span className="text-emerald-400 font-bold">Win Probability</span>, exact <span className="text-red-400 font-bold">Pit In-Window (Laps to box)</span>, and compound progression (<span className="text-amber-400 font-bold">🟡 Medium</span> → <span className="text-white font-bold">⚪ Hard</span>).
                  </p>
                </div>
              </div>
            </div>

            <div className="border-t border-[#1C212A] pt-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <span className="text-[11px] text-[#858B95] font-mono">
                FIA rule: Drivers must run at least two different dry compounds.
              </span>
              <button
                onClick={() => setShowHelpModal(false)}
                className="px-6 py-2.5 rounded-full bg-[#E10600] hover:bg-[#FF1801] text-white font-bold text-xs shadow-lg shadow-red-950/50 transition-all cursor-pointer"
              >
                GOT IT, LET'S RACE
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
