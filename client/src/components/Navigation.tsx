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
  CheckCircle2,
  Sparkles,
  Zap,
  Flag
} from 'lucide-react';

export type TabKey =
  | 'dashboard'
  | 'explorer'
  | 'strategy_lab'
  | 'tyre_analysis'
  | 'timeline'
  | 'evaluation'
  | 'data_centre'
  | 'settings';

interface NavigationProps {
  activeTab: TabKey;
  onSelectTab: (tab: TabKey) => void;
  apiOnline: boolean;
}

export const Navigation: React.FC<NavigationProps> = ({ activeTab, onSelectTab, apiOnline }) => {
  const [showHelpModal, setShowHelpModal] = useState<boolean>(false);

  const tabs = [
    { key: 'strategy_lab' as TabKey, label: 'Strategy Lab', icon: Cpu, badge: 'Main', desc: 'Interactive Pit Wall' },
    { key: 'dashboard' as TabKey, label: 'Overview', icon: LayoutDashboard, desc: 'Season Telemetry' },
    { key: 'tyre_analysis' as TabKey, label: 'Tyre Wear', icon: Activity, desc: 'Degradation Curves' },
    { key: 'timeline' as TabKey, label: 'Race Timeline', icon: Layers, desc: 'Lap-by-Lap Stints' },
    { key: 'explorer' as TabKey, label: 'Race Explorer', icon: Compass, desc: 'Historical GP Archive' },
    { key: 'evaluation' as TabKey, label: 'Model Metrics', icon: BarChart3, desc: 'Validation & RMSE' },
    { key: 'data_centre' as TabKey, label: 'Data Centre', icon: Database, desc: 'FastF1 Ingestion' },
    { key: 'settings' as TabKey, label: 'Settings', icon: Settings, desc: 'Configuration' },
  ];

  return (
    <>
      <header className="sticky top-0 z-50 backdrop-blur-xl bg-[#080C14]/90 border-b border-[#1A2336] shadow-2xl transition-all">
        {/* Top Accent Racing Stripe */}
        <div className="h-[2px] w-full bg-gradient-to-r from-transparent via-[#E10600] to-transparent opacity-90" />

        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-2.5 flex items-center justify-between gap-4">
          {/* F1 Brand Logo & Subtitle */}
          <div
            className="flex items-center space-x-3 cursor-pointer group select-none"
            onClick={() => onSelectTab('strategy_lab')}
          >
            <div className="relative">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[#E10600] to-[#990000] flex items-center justify-center shadow-lg shadow-red-950/60 border border-red-500/40 group-hover:scale-105 transition-transform">
                <Flame className="w-5 h-5 text-white animate-pulse" />
              </div>
              <span className="absolute -bottom-1 -right-1 flex h-3 w-3">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
                <span className="relative inline-flex rounded-full h-3 w-3 bg-[#E10600]" />
              </span>
            </div>

            <div>
              <div className="flex items-center space-x-2">
                <span className="font-black italic tracking-tighter text-white text-xl flex items-center">
                  PITSTRAT<span className="text-[#E10600]">.AI</span>
                </span>
                <span className="text-[10px] font-mono font-bold px-1.5 py-0.5 rounded bg-red-950/60 text-red-400 border border-red-800/50 uppercase tracking-wider">
                  F1 PIT WALL
                </span>
              </div>
              <p className="text-[10px] text-slate-400 font-mono tracking-wider">
                FORMULA 1 STRATEGY OPTIMIZER
              </p>
            </div>
          </div>

          {/* Tab Navigation */}
          <nav className="hidden lg:flex items-center space-x-1 py-1">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.key;
              return (
                <button
                  key={tab.key}
                  onClick={() => onSelectTab(tab.key)}
                  className={`relative flex items-center space-x-1.5 px-3 py-2 rounded-lg text-xs font-semibold transition-all duration-200 cursor-pointer ${
                    isActive
                      ? 'bg-gradient-to-b from-[#192233] to-[#101724] text-white border border-[#2B3954] shadow-md shadow-black/40'
                      : 'text-slate-400 hover:text-white hover:bg-[#121824]'
                  }`}
                >
                  <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-[#E10600]' : 'text-slate-400'}`} />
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

          {/* Right Header Controls */}
          <div className="flex items-center space-x-3">
            {/* Quick How It Works Button */}
            <button
              onClick={() => setShowHelpModal(true)}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 border border-amber-500/30 text-xs font-semibold transition-all cursor-pointer shadow-sm hover:scale-102"
              title="Click for a quick, simple guide on how to use this app"
            >
              <HelpCircle className="w-3.5 h-3.5 text-amber-400" />
              <span className="hidden sm:inline">How It Works</span>
            </button>

            {/* Live Telemetry Health Badge */}
            <div className="flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-[#0D131F] border border-[#1E293D] shadow-inner text-xs">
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
                {apiOnline ? 'LIVE APPSAIL AI' : 'STANDBY MODE'}
              </span>
            </div>

            {/* FIA Compliance Chip */}
            <div className="hidden xl:flex items-center space-x-1.5 px-2.5 py-1.5 rounded-lg bg-[#0A0E17] border border-[#192234] text-slate-400 text-xs font-mono">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
              <span className="text-[11px]">FIA 2-Compound Rule</span>
            </div>
          </div>
        </div>

        {/* Mobile Navigation Sub-bar */}
        <div className="lg:hidden flex items-center space-x-1 overflow-x-auto px-4 py-2 border-t border-[#151D2C] bg-[#0A0E17]/95">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.key;
            return (
              <button
                key={tab.key}
                onClick={() => onSelectTab(tab.key)}
                className={`flex items-center space-x-1.5 px-2.5 py-1 rounded text-xs whitespace-nowrap transition-colors ${
                  isActive
                    ? 'bg-[#E10600] text-white font-bold'
                    : 'text-slate-400 hover:text-white bg-[#101623]'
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
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="bg-[#0E1422] border-2 border-[#283752] rounded-2xl max-w-xl w-full p-6 shadow-2xl relative text-left">
            <button
              onClick={() => setShowHelpModal(false)}
              className="absolute top-4 right-4 p-1.5 rounded-lg bg-[#182133] text-slate-400 hover:text-white transition-colors cursor-pointer"
            >
              <X className="w-5 h-5" />
            </button>

            <div className="flex items-center space-x-3 mb-4">
              <div className="w-10 h-10 rounded-xl bg-[#E10600] flex items-center justify-center shadow-lg shadow-red-950/50">
                <Sparkles className="w-5 h-5 text-white" />
              </div>
              <div>
                <h3 className="text-xl font-black text-white">How This F1 Pit Wall Works</h3>
                <p className="text-xs text-slate-400">Everything you need to know in 60 seconds</p>
              </div>
            </div>

            <div className="space-y-4 my-6">
              <div className="flex items-start space-x-3.5 bg-[#141C2B] p-3.5 rounded-xl border border-[#23314A]">
                <div className="w-7 h-7 rounded-lg bg-[#E10600] text-white font-black text-xs flex items-center justify-center shrink-0">
                  1
                </div>
                <div>
                  <h4 className="text-sm font-bold text-white">Select Your Driver & Circuit</h4>
                  <p className="text-xs text-slate-300 mt-0.5">
                    Click any driver (e.g. <span className="font-mono text-red-400 font-bold">VER</span>, <span className="font-mono text-cyan-400 font-bold">HAM</span>, or <span className="font-mono text-amber-400 font-bold">NOR</span>) and choose a circuit. The AI loads authentic car pace, tyre degradation, and track lap count.
                  </p>
                </div>
              </div>

              <div className="flex items-start space-x-3.5 bg-[#141C2B] p-3.5 rounded-xl border border-[#23314A]">
                <div className="w-7 h-7 rounded-lg bg-amber-500 text-black font-black text-xs flex items-center justify-center shrink-0">
                  2
                </div>
                <div>
                  <h4 className="text-sm font-bold text-white">Click Any Strategy or Preset</h4>
                  <p className="text-xs text-slate-300 mt-0.5">
                    Click between <span className="font-bold text-white">Strategy #1 (1-Stop)</span> and <span className="font-bold text-white">Strategy #2 (2-Stop)</span> or hit presets like <span className="text-amber-400 font-bold">🔥 Max Attack</span>.
                  </p>
                </div>
              </div>

              <div className="flex items-start space-x-3.5 bg-[#141C2B] p-3.5 rounded-xl border border-[#23314A]">
                <div className="w-7 h-7 rounded-lg bg-emerald-500 text-black font-black text-xs flex items-center justify-center shrink-0">
                  3
                </div>
                <div>
                  <h4 className="text-sm font-bold text-white">Read the Pit In-Window & Stint Timeline</h4>
                  <p className="text-xs text-slate-300 mt-0.5">
                    The top hero banner shows the predicted <span className="text-emerald-400 font-bold">Win Probability</span>, the exact <span className="text-[#E10600] font-bold">Pit In-Window (Laps to box)</span>, and the colored tyre progression (<span className="text-amber-400 font-bold">🟡 Medium</span> → <span className="text-white font-bold">⚪ Hard</span>).
                  </p>
                </div>
              </div>
            </div>

            <div className="border-t border-[#1F2C45] pt-4 flex items-center justify-between">
              <span className="text-xs text-slate-400 font-mono">
                FIA rule: Drivers must use at least 2 dry tyre compounds.
              </span>
              <button
                onClick={() => setShowHelpModal(false)}
                className="px-5 py-2 rounded-xl bg-[#E10600] hover:bg-red-600 text-white font-bold text-xs shadow-lg shadow-red-950/50 transition-all cursor-pointer"
              >
                Got It, Let's Race!
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
