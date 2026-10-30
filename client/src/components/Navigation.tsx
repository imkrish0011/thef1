import React from 'react';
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
  ShieldCheck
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
  const tabs = [
    { key: 'strategy_lab' as TabKey, label: 'Strategy Lab', icon: Cpu, badge: 'Main' },
    { key: 'dashboard' as TabKey, label: 'Overview', icon: LayoutDashboard },
    { key: 'tyre_analysis' as TabKey, label: 'Tyre Wear', icon: Activity },
    { key: 'timeline' as TabKey, label: 'Race Timeline', icon: Layers },
    { key: 'explorer' as TabKey, label: 'Race Explorer', icon: Compass },
    { key: 'evaluation' as TabKey, label: 'Model Evaluation', icon: BarChart3 },
    { key: 'data_centre' as TabKey, label: 'Data Centre', icon: Database },
    { key: 'settings' as TabKey, label: 'Settings', icon: Settings },
  ];

  return (
    <header className="bg-[#0e121a] border-b border-[#1F293D] sticky top-0 z-50 px-6 py-3">
      <div className="max-w-7xl mx-auto flex items-center justify-between">
        {/* Brand */}
        <div className="flex items-center space-x-3 cursor-pointer" onClick={() => onSelectTab('dashboard')}>
          <div className="w-9 h-9 rounded-lg bg-[#E10600] flex items-center justify-center shadow-lg shadow-red-950/40">
            <Flame className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <span className="font-black tracking-wider text-white text-lg">PITSTRAT</span>
              <span className="text-xs font-semibold px-1.5 py-0.5 rounded bg-[#1F293D] text-[#E10600] border border-[#E10600]/30">AI</span>
            </div>
            <p className="text-[10px] text-slate-400 uppercase tracking-widest">Formula 1 Strategy Engine</p>
          </div>
        </div>

        {/* Tab Items */}
        <nav className="flex items-center space-x-1 overflow-x-auto py-1">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.key;
            return (
              <button
                key={tab.key}
                onClick={() => onSelectTab(tab.key)}
                className={`flex items-center space-x-2 px-3.5 py-2 rounded-md text-xs font-medium transition-all ${
                  isActive
                    ? 'bg-[#182030] text-white border-b-2 border-[#E10600] shadow-sm'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-[#131824]'
                }`}
              >
                <Icon className={`w-4 h-4 ${isActive ? 'text-[#E10600]' : 'text-slate-400'}`} />
                <span>{tab.label}</span>
                {tab.badge && (
                  <span className="px-1.5 py-0.2 rounded text-[9px] font-black bg-red-500/20 text-red-400 border border-red-500/30 uppercase font-mono">
                    {tab.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* System Status Indicator */}
        <div className="flex items-center space-x-3">
          <div className="flex items-center space-x-2 px-2.5 py-1 rounded-full bg-[#131824] border border-[#1F293D] text-[11px]">
            <span className={`w-2 h-2 rounded-full ${apiOnline ? 'bg-emerald-500 animate-pulse' : 'bg-amber-500'}`} />
            <span className={`font-mono font-semibold ${apiOnline ? 'text-emerald-400' : 'text-amber-400'}`}>
              {apiOnline ? 'LIVE APPSAIL ML' : '[OFFLINE / DEMO MODE]'}
            </span>
          </div>
          <div className="hidden sm:flex items-center space-x-1 text-slate-400 text-xs">
            <ShieldCheck className="w-4 h-4 text-emerald-500" />
            <span>FIA 2-Slick Verified</span>
          </div>
        </div>
      </div>
    </header>
  );
};
