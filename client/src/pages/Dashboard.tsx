import React from 'react';
import {
  Cpu,
  Activity,
  Layers,
  CheckCircle2,
  TrendingDown,
  ArrowRight,
  Shield,
  Gauge,
  Flame,
  Clock
} from 'lucide-react';
import { TabKey } from '../components/Navigation';

interface DashboardProps {
  onNavigate: (tab: TabKey) => void;
  modelsReady: boolean;
}

export const Dashboard: React.FC<DashboardProps> = ({ onNavigate, modelsReady }) => {
  return (
    <div className="space-y-8 animate-fadeIn">
      {/* Hero Banner */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-[#141A26] via-[#111622] to-[#0E121A] border border-[#1F293D] p-8">
        <div className="absolute top-0 right-0 -mr-16 -mt-16 w-80 h-80 bg-red-600/10 rounded-full blur-3xl pointer-events-none" />
        
        <div className="relative z-10 max-w-3xl">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-red-500/10 border border-red-500/30 text-red-400 text-xs font-semibold mb-4">
            <Flame className="w-3.5 h-3.5" />
            <span>Autonomous ML Strategy Optimizer</span>
          </div>

          <h1 className="text-3xl sm:text-4xl font-black text-white tracking-tight leading-tight">
            High-Precision Formula 1 <span className="text-[#E10600]">Pit Stop Strategy</span> Engine
          </h1>

          <p className="mt-3 text-slate-400 text-sm sm:text-base leading-relaxed">
            Real-time multi-stop race simulation powered by historical FIA timing data, non-linear tyre thermal degradation curves, and live pit lane transit physics.
          </p>

          <div className="mt-6 flex flex-wrap items-center gap-4">
            <button
              onClick={() => onNavigate('strategy_lab')}
              className="flex items-center space-x-2 px-5 py-2.5 rounded-lg bg-[#E10600] hover:bg-[#FF1801] text-white text-sm font-semibold transition-all shadow-lg shadow-red-950/40 cursor-pointer"
            >
              <Cpu className="w-4 h-4" />
              <span>Launch Strategy Lab</span>
              <ArrowRight className="w-4 h-4" />
            </button>

            <button
              onClick={() => onNavigate('tyre_analysis')}
              className="flex items-center space-x-2 px-5 py-2.5 rounded-lg bg-[#182030] hover:bg-[#202B40] text-slate-200 border border-[#27344F] text-sm font-medium transition-all cursor-pointer"
            >
              <Activity className="w-4 h-4 text-amber-400" />
              <span>Analyze Degradation Curves</span>
            </button>
          </div>
        </div>
      </div>

      {/* 4 Core ML Pipeline Models Readiness */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-bold text-white tracking-wide flex items-center space-x-2">
            <Gauge className="w-5 h-5 text-[#E10600]" />
            <span>Operational ML Architecture</span>
          </h2>
          <span className="text-xs text-slate-400">Chronologically Validated (2019–2024)</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Model A */}
          <div className="p-5 rounded-xl bg-[#121722] border border-[#1F293D] hover:border-slate-700 transition-all">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-mono font-semibold px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 border border-blue-500/20">
                MODEL A
              </span>
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            </div>
            <h3 className="mt-3 font-bold text-white text-sm">Lap-Time Predictor</h3>
            <p className="mt-1 text-xs text-slate-400">Gradient boosted green-flag pace model conditioned on fuel load and track temperature.</p>
            <div className="mt-4 pt-3 border-t border-[#1F293D] flex items-center justify-between text-xs font-mono">
              <span className="text-slate-500">Median Lap AE:</span>
              <span className="text-emerald-400 font-bold">1.091s (95.2% Acc)</span>
            </div>
          </div>

          {/* Model B */}
          <div className="p-5 rounded-xl bg-[#121722] border border-[#1F293D] hover:border-slate-700 transition-all">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-mono font-semibold px-2 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20">
                MODEL B
              </span>
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            </div>
            <h3 className="mt-3 font-bold text-white text-sm">Hierarchical Degradation</h3>
            <p className="mt-1 text-xs text-slate-400">Empirical Bayes shrinkage across 1,723 authentic stints + Pirelli priors.</p>
            <div className="mt-4 pt-3 border-t border-[#1F293D] flex items-center justify-between text-xs font-mono">
              <span className="text-slate-500">Calibrated Circuits:</span>
              <span className="text-amber-400 font-bold">21 Venues</span>
            </div>
          </div>

          {/* Model C */}
          <div className="p-5 rounded-xl bg-[#121722] border border-[#1F293D] hover:border-slate-700 transition-all">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-mono font-semibold px-2 py-0.5 rounded bg-purple-500/10 text-purple-400 border border-purple-500/20">
                MODEL C
              </span>
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            </div>
            <h3 className="mt-3 font-bold text-white text-sm">Pit-Stop Loss Dynamics</h3>
            <p className="mt-1 text-xs text-slate-400">Isolates stationary service time from circuit pit-lane speed delta under Green and SC.</p>
            <div className="mt-4 pt-3 border-t border-[#1F293D] flex items-center justify-between text-xs font-mono">
              <span className="text-slate-500">Authentic Stops:</span>
              <span className="text-purple-400 font-bold">1,895 Pit Stops</span>
            </div>
          </div>

          {/* Model D */}
          <div className="p-5 rounded-xl bg-[#121722] border border-[#1F293D] hover:border-slate-700 transition-all">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-mono font-semibold px-2 py-0.5 rounded bg-red-500/10 text-red-400 border border-red-500/20">
                MODEL D
              </span>
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            </div>
            <h3 className="mt-3 font-bold text-white text-sm">Strategy Optimizer</h3>
            <p className="mt-1 text-xs text-slate-400">Combinatorial simulator evaluating 1-stop, 2-stop, and 3-stop permutations under FIA rules.</p>
            <div className="mt-4 pt-3 border-t border-[#1F293D] flex items-center justify-between text-xs font-mono">
              <span className="text-slate-500">Backtest Match Rate:</span>
              <span className="text-emerald-400 font-bold">70.0% (20 Races)</span>
            </div>
          </div>
        </div>
      </div>

      {/* Key Quick Facts & Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="p-6 rounded-xl bg-[#121722] border border-[#1F293D] flex items-start space-x-4">
          <div className="p-3 rounded-lg bg-emerald-500/10 text-emerald-400">
            <Shield className="w-6 h-6" />
          </div>
          <div>
            <h4 className="text-xs uppercase tracking-wider text-slate-400 font-bold">Zero Future-Data Leakage</h4>
            <p className="text-lg font-bold text-white mt-1">Chronological Validation</p>
            <p className="text-xs text-slate-400 mt-1">
              Features strictly adhere to causality; rolling pace uses preceding laps only.
            </p>
          </div>
        </div>

        <div className="p-6 rounded-xl bg-[#121722] border border-[#1F293D] flex items-start space-x-4">
          <div className="p-3 rounded-lg bg-blue-500/10 text-blue-400">
            <TrendingDown className="w-6 h-6" />
          </div>
          <div>
            <h4 className="text-xs uppercase tracking-wider text-slate-400 font-bold">Safety Car Optimization</h4>
            <p className="text-lg font-bold text-white mt-1">Cheap Pit Stop Detection</p>
            <p className="text-xs text-slate-400 mt-1">
              Simulates dynamic pit deltas saving 10-12s under full safety car deployments.
            </p>
          </div>
        </div>

        <div className="p-6 rounded-xl bg-[#121722] border border-[#1F293D] flex items-start space-x-4">
          <div className="p-3 rounded-lg bg-red-500/10 text-red-400">
            <Clock className="w-6 h-6" />
          </div>
          <div>
            <h4 className="text-xs uppercase tracking-wider text-slate-400 font-bold">Live Pit Window Calculation</h4>
            <p className="text-lg font-bold text-white mt-1">Dynamic Lap Crossover</p>
            <p className="text-xs text-slate-400 mt-1">
              Identifies the exact laps where tyre degradation outpaces new compound out-lap delta.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
