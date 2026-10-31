import React from 'react';
import {
  Cpu,
  Activity,
  CheckCircle2,
  TrendingDown,
  ArrowRight,
  Shield,
  Gauge,
  Flame,
  Clock,
  Compass
} from 'lucide-react';
import { TabKey } from '../components/Navigation';

interface DashboardProps {
  onNavigate: (tab: TabKey) => void;
  modelsReady: boolean;
}

export const Dashboard: React.FC<DashboardProps> = ({ onNavigate, modelsReady: _modelsReady }) => {
  return (
    <div className="space-y-8 animate-fadeIn pb-12">
      {/* Editorial Command Hero Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-[#14171E] via-[#111318] to-[#0A0C0F] border border-[#222630] p-6 sm:p-10 shadow-2xl">
        <div className="absolute top-0 right-0 -mr-20 -mt-20 w-96 h-96 bg-red-600/[0.08] rounded-full blur-3xl pointer-events-none" />
        <div className="absolute bottom-0 left-1/3 w-80 h-80 bg-blue-600/[0.03] rounded-full blur-3xl pointer-events-none" />

        <div className="relative z-10 max-w-4xl space-y-4">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-[#181B21] border border-[#222630] text-[11px] font-mono text-red-400">
            <Flame className="w-3.5 h-3.5" />
            <span>AUTONOMOUS RACE INTEL ENGINE</span>
            <span className="text-[#222630]">•</span>
            <span className="text-white font-bold">2024–2025 FIA SPEC</span>
          </div>

          <h1 className="font-display font-black text-3xl sm:text-5xl lg:text-6xl text-white uppercase italic tracking-tight leading-[0.95]">
            HIGH-PRECISION FORMULA 1<br />
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-[#E10600] to-[#FF3B30]">
              PIT STOP STRATEGY
            </span> ENGINE
          </h1>

          <p className="text-sm sm:text-base text-[#858B95] leading-relaxed max-w-2xl font-normal">
            Real-time multi-stop race simulation powered by historical FIA timing data, non-linear tyre thermal degradation curves, and live pit lane transit physics.
          </p>

          <div className="pt-2 flex flex-wrap items-center gap-3 sm:gap-4">
            <button
              onClick={() => onNavigate('strategy_lab')}
              className="flex items-center space-x-2 px-6 py-3 rounded-full bg-[#E10600] hover:bg-[#FF1801] text-white text-xs font-bold uppercase tracking-wider transition-all shadow-xl shadow-red-950/50 hover:-translate-y-0.5 cursor-pointer"
            >
              <Cpu className="w-4 h-4" />
              <span>Launch Strategy Lab</span>
              <ArrowRight className="w-4 h-4" />
            </button>

            <button
              onClick={() => onNavigate('tyre_analysis')}
              className="flex items-center space-x-2 px-6 py-3 rounded-full bg-[#181B21] hover:bg-[#222630] text-[#F4F3EF] border border-[#222630] text-xs font-semibold tracking-wide transition-all cursor-pointer"
            >
              <Activity className="w-4 h-4 text-amber-400" />
              <span>Degradation Curves</span>
            </button>

            <button
              onClick={() => onNavigate('explorer')}
              className="flex items-center space-x-2 px-5 py-3 rounded-full bg-[#111318] hover:bg-[#181B21] text-[#858B95] hover:text-white border border-[#222630] text-xs font-mono transition-all cursor-pointer"
            >
              <Compass className="w-4 h-4" />
              <span>Historical Archive</span>
            </button>
          </div>
        </div>
      </div>

      {/* 4 Core ML Pipeline Models Readiness */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-1 gap-2 border-b border-[#1C212A]">
          <h2 className="font-display font-black text-xl sm:text-2xl text-white uppercase italic tracking-wide flex items-center space-x-2">
            <Gauge className="w-5 h-5 text-[#E10600]" />
            <span>OPERATIONAL ML ARCHITECTURE</span>
          </h2>
          <span className="text-xs font-mono text-[#858B95]">
            Train 2021–2023 • Val 2024 • Test 2025 • Fwd 2026
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Model A */}
          <div className="p-5 rounded-2xl bg-[#111318] border border-[#222630] hover:border-[#384050] transition-all space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded-full bg-[#181B21] text-blue-400 border border-blue-500/20">
                MODEL A
              </span>
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            </div>
            <h3 className="font-display font-bold text-white text-lg uppercase italic">Lap-Time Predictor</h3>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Gradient boosted green-flag pace model conditioned on fuel load and track temperature.
            </p>
            <div className="pt-3 border-t border-[#1C212A] flex items-center justify-between text-xs font-mono">
              <span className="text-[#858B95]">2024 Val / 2025 Test MedAE:</span>
              <span className="text-emerald-400 font-bold">1.14s / 2.08s</span>
            </div>
          </div>

          {/* Model B */}
          <div className="p-5 rounded-2xl bg-[#111318] border border-[#222630] hover:border-[#384050] transition-all space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded-full bg-[#181B21] text-amber-400 border border-amber-500/20">
                MODEL B
              </span>
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            </div>
            <h3 className="font-display font-bold text-white text-lg uppercase italic">Hierarchical Wear</h3>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Empirical Bayes shrinkage across 1,723 authentic stints + Pirelli compound priors.
            </p>
            <div className="pt-3 border-t border-[#1C212A] flex items-center justify-between text-xs font-mono">
              <span className="text-[#858B95]">Indexed Venues:</span>
              <span className="text-amber-400 font-bold">24 Circuits (6 Schematic Track Maps)</span>
            </div>
          </div>

          {/* Model C */}
          <div className="p-5 rounded-2xl bg-[#111318] border border-[#222630] hover:border-[#384050] transition-all space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded-full bg-[#181B21] text-purple-400 border border-purple-500/20">
                MODEL C
              </span>
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            </div>
            <h3 className="font-display font-bold text-white text-lg uppercase italic">Pit-Stop Dynamics</h3>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Isolates stationary service time from circuit pit-lane speed delta under Green and SC.
            </p>
            <div className="pt-3 border-t border-[#1C212A] flex items-center justify-between text-xs font-mono">
              <span className="text-[#858B95]">Analyzed Stops:</span>
              <span className="text-purple-400 font-bold">1,858 Stops</span>
            </div>
          </div>

          {/* Model D */}
          <div className="p-5 rounded-2xl bg-[#111318] border border-[#222630] hover:border-[#384050] transition-all space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded-full bg-[#181B21] text-red-400 border border-red-500/20">
                MODEL D
              </span>
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            </div>
            <h3 className="font-display font-bold text-white text-lg uppercase italic">Strategy Optimizer</h3>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Combinatorial simulator evaluating 1-stop, 2-stop, and 3-stop permutations under FIA rules.
            </p>
            <div className="pt-3 border-t border-[#1C212A] flex items-center justify-between text-xs font-mono">
              <span className="text-[#858B95]">Backtest Match Rate:</span>
              <span className="text-emerald-400 font-bold">Exact 34.5% / Partial 48.3% (29 Races)</span>
            </div>
          </div>
        </div>
      </div>

      {/* Key Quick Facts & Engineering Integrity */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="p-6 rounded-2xl bg-[#111318] border border-[#222630] flex items-start space-x-4">
          <div className="p-3 rounded-2xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            <Shield className="w-5 h-5" />
          </div>
          <div>
            <h4 className="text-xs uppercase tracking-wider text-[#858B95] font-mono font-bold">Zero Future-Data Leakage</h4>
            <p className="text-base font-display font-bold text-white uppercase italic mt-1">Chronological Validation</p>
            <p className="text-xs text-[#858B95] mt-1.5 leading-relaxed">
              Features strictly adhere to causality; rolling pace uses preceding completed laps only.
            </p>
          </div>
        </div>

        <div className="p-6 rounded-2xl bg-[#111318] border border-[#222630] flex items-start space-x-4">
          <div className="p-3 rounded-2xl bg-blue-500/10 text-blue-400 border border-blue-500/20">
            <TrendingDown className="w-5 h-5" />
          </div>
          <div>
            <h4 className="text-xs uppercase tracking-wider text-[#858B95] font-mono font-bold">Safety Car Optimization</h4>
            <p className="text-base font-display font-bold text-white uppercase italic mt-1">Cheap Pit Stop Detection</p>
            <p className="text-xs text-[#858B95] mt-1.5 leading-relaxed">
              Simulates circuit-specific green-vs-SC/VSC pit transit deltas, with no blanket SC discounting.
            </p>
          </div>
        </div>

        <div className="p-6 rounded-2xl bg-[#111318] border border-[#222630] flex items-start space-x-4">
          <div className="p-3 rounded-2xl bg-red-500/10 text-red-400 border border-red-500/20">
            <Clock className="w-5 h-5" />
          </div>
          <div>
            <h4 className="text-xs uppercase tracking-wider text-[#858B95] font-mono font-bold">Live Pit Window Calculation</h4>
            <p className="text-base font-display font-bold text-white uppercase italic mt-1">Dynamic Lap Crossover</p>
            <p className="text-xs text-[#858B95] mt-1.5 leading-relaxed">
              Identifies the exact laps where tyre degradation outpaces new compound out-lap delta.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
