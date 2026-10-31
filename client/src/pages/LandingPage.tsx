import React, { useState } from 'react';
import {
  Flame,
  ArrowRight,
  Cpu,
  Activity,
  ChevronRight,
  Sparkles,
  CheckCircle2,
  Gauge,
  Sliders,
  Terminal,
  Zap,
  Layers,
  Shield,
  Compass,
  Clock,
  Code2,
  Workflow
} from 'lucide-react';
import { RedCarHeroDisplay } from '../components/RedCarHeroDisplay';
import { CircuitMapGraphic } from '../components/CircuitMapGraphic';
import { TelemetryTerminal } from '../components/TelemetryTerminal';
import { GlobalFooter } from '../components/GlobalFooter';
import { TabKey } from '../components/Navigation';

interface LandingPageProps {
  onEnterApp: (targetTab?: TabKey) => void;
  apiOnline: boolean;
}

export const LandingPage: React.FC<LandingPageProps> = ({ onEnterApp, apiOnline }) => {
  const [activeCircuitPreview, setActiveCircuitPreview] = useState<string>('bahrain');
  const [selectedSimCompound, setSelectedSimCompound] = useState<'soft' | 'medium' | 'hard'>('medium');
  const [undercutGap, setUndercutGap] = useState<number>(1.8);

  // Marquee telemetry ticker items
  const marqueeItems = [
    'ORACLE RED BULL RACING RB19/RB20',
    'HISTGRADIENTBOOSTING REGRESSOR (2024 VAL MEDAE 1.14s)',
    'HIERARCHICAL EMPIRICAL BAYES DEGRADATION',
    'PIRELLI P-ZERO C1–C5 PRIORS',
    'BAHRAIN SAKHIR 5.412 KM (15 TURNS)',
    'SILVERSTONE COPSE (290 KM/H ENTRY)',
    'CIRCUIT DE SPA-FRANCORCHAMPS (EAU ROUGE)',
    'CIRCUIT DE MONACO (1:12.909 RECORD)',
    'AUTODROMO NAZIONALE MONZA (TEMPLE OF SPEED)',
    'INDEPENDENT SIMULATOR: FIA SPORTING REGS ART 30.5(M) MODELED',
    'ZERO FUTURE-DATA TARGET LEAKAGE',
    'ZOHO CATALYST APPSAIL SERVERLESS'
  ];

  return (
    <div className="min-h-screen bg-[#08090B] text-[#F4F3EF] flex flex-col font-sans selection:bg-[#E10600] selection:text-white relative overflow-hidden">
      {/* =========================================================================
          AMBIENT BACKGROUND GLOWS & TECHNICAL DOT GRID
          ========================================================================= */}
      <div className="pointer-events-none fixed inset-0 dot-grid opacity-35 [mask-image:radial-gradient(ellipse_at_center,black_40%,transparent_80%)]" />
      <div className="pointer-events-none fixed top-[-10%] left-1/2 -translate-x-1/2 w-[1000px] h-[450px] bg-red-600/[0.08] blur-[160px] rounded-full animate-pulse-glow" />
      <div className="pointer-events-none fixed top-[40%] right-[-10%] w-[600px] h-[500px] bg-amber-600/[0.04] blur-[150px] rounded-full" />
      <div className="pointer-events-none fixed bottom-[-10%] left-[-10%] w-[700px] h-[500px] bg-blue-600/[0.03] blur-[150px] rounded-full" />

      {/* =========================================================================
          SECTION 1: FLOATING PILL NAVIGATION (INSPIRED BY KRISH'S SITE)
          ========================================================================= */}
      <header className="fixed top-3 sm:top-5 inset-x-0 z-50 px-4 max-w-5xl mx-auto w-full transition-all">
        <div className="backdrop-blur-xl bg-[#090B10]/85 border border-[#222630]/90 rounded-full px-4 sm:px-6 py-2.5 flex items-center justify-between shadow-2xl shadow-black/80">
          {/* Brand Avatar */}
          <div
            onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
            className="flex items-center space-x-2.5 cursor-pointer group select-none"
          >
            <div className="w-7 h-7 rounded-full bg-[#E10600] flex items-center justify-center shadow-lg shadow-red-900/50 group-hover:scale-105 transition-transform">
              <Flame className="w-3.5 h-3.5 text-white" />
            </div>
            <span className="font-display font-black text-lg tracking-tight text-white uppercase italic">
              PITSTRAT<span className="text-[#E10600]">.AI</span>
            </span>
          </div>

          {/* Operational Status Pill */}
          <div className="hidden lg:flex items-center space-x-2 px-3 py-1 rounded-full bg-[#11141A] border border-[#1E232E] text-[10px] font-mono text-[#858B95]">
            <span className="relative flex h-2 w-2">
              <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${apiOnline ? 'bg-emerald-400' : 'bg-amber-400'}`} />
              <span className={`relative inline-flex rounded-full h-2 w-2 ${apiOnline ? 'bg-emerald-400' : 'bg-amber-400'}`} />
            </span>
            <span>{apiOnline ? 'ML Ready • Engine Live' : 'Standalone Physics Engine'}</span>
          </div>

          {/* Nav Links */}
          <nav className="hidden md:flex items-center space-x-1 font-mono text-xs text-[#858B95]">
            <a
              href="#bento-work"
              className="px-3 py-1.5 rounded-full hover:text-white hover:bg-[#181B21] transition-all"
            >
              Modules
            </a>
            <a
              href="#sandbox"
              className="px-3 py-1.5 rounded-full hover:text-white hover:bg-[#181B21] transition-all"
            >
              Sandbox
            </a>
            <a
              href="#engineering-log"
              className="px-3 py-1.5 rounded-full hover:text-white hover:bg-[#181B21] transition-all"
            >
              Engineering
            </a>
            <a
              href="#technology"
              className="px-3 py-1.5 rounded-full hover:text-white hover:bg-[#181B21] transition-all"
            >
              Stack
            </a>
          </nav>

          {/* Primary CTA */}
          <button
            onClick={() => onEnterApp('strategy_lab')}
            className="group flex items-center space-x-2 bg-[#E10600] hover:bg-[#FF1801] text-white px-4 sm:px-5 py-2 rounded-full text-xs font-bold uppercase tracking-wider transition-all duration-200 shadow-lg shadow-red-950/60 hover:-translate-y-0.5 cursor-pointer"
          >
            <span>ENTER PIT WALL</span>
            <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
          </button>
        </div>
      </header>

      {/* =========================================================================
          SECTION 2: HERO SECTION (EDITORIAL + AUTHENTIC RED BULL RACING)
          ========================================================================= */}
      <section className="relative pt-28 sm:pt-36 pb-16 px-4 sm:px-6 max-w-7xl mx-auto w-full flex flex-col items-center text-center">
        {/* Top Badges */}
        <div className="inline-flex items-center space-x-2 px-3.5 py-1.5 rounded-full bg-[#111318]/90 border border-[#222630] mb-8 shadow-inner">
          <span className="w-2 h-2 rounded-full bg-[#E10600] animate-pulse" />
          <span className="text-[11px] font-mono tracking-widest text-[#858B95] uppercase">
            FORMULA 1 · MACHINE LEARNING · DATA SCIENCE RESEARCH PLATFORM
          </span>
          <span className="text-[#222630]">•</span>
          <span className="text-[11px] font-mono text-emerald-400 font-bold">ZERO TARGET LEAKAGE</span>
        </div>

        {/* Editorial Headline */}
        <h1 className="font-display font-black text-5xl sm:text-7xl lg:text-8xl tracking-tight text-white uppercase italic leading-[0.92] max-w-5xl">
          EVERY LAP.<br />
          EVERY SECOND.<br />
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-[#E10600] via-[#FF3B30] to-[#E10600]">
            EVERY DECISION.
          </span>
        </h1>

        {/* Supporting Copy */}
        <p className="mt-8 text-base sm:text-xl text-[#858B95] max-w-3xl font-normal leading-relaxed">
          A scientific machine learning and race strategy simulation platform designed to study tyre degradation mechanics, evaluate dynamic pit windows, and benchmark predictive models across 53,087 clean Formula 1 racing laps.
        </p>

        {/* Action Buttons */}
        <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
          <button
            onClick={() => onEnterApp('strategy_lab')}
            className="group flex items-center space-x-3 bg-[#E10600] hover:bg-[#FF1801] text-white px-8 py-4 rounded-full text-sm font-bold uppercase tracking-wider transition-all duration-200 shadow-xl shadow-red-950/70 hover:-translate-y-0.5 cursor-pointer"
          >
            <span>LAUNCH STRATEGY ENGINE</span>
            <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
          </button>

          <a
            href="#bento-work"
            className="flex items-center space-x-2 bg-[#111318] hover:bg-[#181B21] text-[#F4F3EF] border border-[#222630] hover:border-[#384050] px-7 py-4 rounded-full text-sm font-semibold tracking-wide transition-all duration-200 cursor-pointer"
          >
            <span>EXPLORE BENTO ARCHITECTURE</span>
            <ChevronRight className="w-4 h-4 text-[#858B95]" />
          </a>
        </div>

        {/* Live Telemetry Chips Banner */}
        <div className="mt-12 grid grid-cols-2 sm:grid-cols-4 gap-3 max-w-4xl w-full">
          <div className="p-3.5 rounded-2xl bg-[#111318]/90 border border-[#222630] text-left">
            <span className="text-[10px] font-mono text-[#858B95] uppercase tracking-wider block">Pace Degradation</span>
            <span className="text-sm font-mono font-bold text-white mt-1 block">Empirical Bayes C1–C5</span>
          </div>
          <div className="p-3.5 rounded-2xl bg-[#111318]/90 border border-[#222630] text-left">
            <span className="text-[10px] font-mono text-[#858B95] uppercase tracking-wider block">SC Pit Advantage</span>
            <span className="text-sm font-mono font-bold text-emerald-400 mt-1 block">SC / VSC Lane Modeled</span>
          </div>
          <div className="p-3.5 rounded-2xl bg-[#111318]/90 border border-[#222630] text-left">
            <span className="text-[10px] font-mono text-[#858B95] uppercase tracking-wider block">Historical Stints</span>
            <span className="text-sm font-mono font-bold text-white mt-1 block">1,723 Verified Stints</span>
          </div>
          <div className="p-3.5 rounded-2xl bg-[#111318]/90 border border-[#222630] text-left">
            <span className="text-[10px] font-mono text-[#858B95] uppercase tracking-wider block">Permutations</span>
            <span className="text-sm font-mono font-bold text-red-400 mt-1 block">1, 2 & 3-Stop Stops</span>
          </div>
        </div>

        {/* Real Red Bull Racing Showcase with Broadcast Telemetry */}
        <div className="mt-14 w-full max-w-5xl">
          <RedCarHeroDisplay onLaunchSim={() => onEnterApp('strategy_lab')} />
        </div>
      </section>

      {/* =========================================================================
          SECTION 3: CONTINUOUS MARQUEE TICKER (LIKE KRISH'S SITE)
          ========================================================================= */}
      <section className="relative py-6 border-y border-[#1A1E26] bg-[#0A0C10] overflow-hidden select-none">
        <div className="animate-marquee flex items-center space-x-8 text-xs font-mono tracking-wider text-[#858B95]">
          {marqueeItems.concat(marqueeItems).map((item, index) => (
            <div key={index} className="flex items-center space-x-4 shrink-0">
              <span className="w-1.5 h-1.5 rounded-full bg-[#E10600]" />
              <span className="text-[#C4C9D4] hover:text-white transition-colors">{item}</span>
            </div>
          ))}
        </div>
      </section>

      {/* =========================================================================
          SECTION 3.5: WHAT THE PLATFORM PREDICTS & CORE RESEARCH CAPABILITIES
          ========================================================================= */}
      <section className="relative py-20 px-4 sm:px-6 max-w-7xl mx-auto w-full">
        <div className="text-center max-w-3xl mx-auto mb-14">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-[#181B21] border border-[#222630] text-[11px] font-mono text-[#E10600] mb-4">
            <Activity className="w-3.5 h-3.5" />
            <span>RESEARCH SCOPE</span>
          </div>
          <h2 className="font-display font-black text-3xl sm:text-5xl text-white uppercase italic tracking-tight">
            WHAT THE PLATFORM PREDICTS.
          </h2>
          <p className="mt-4 text-xs sm:text-sm text-[#858B95] leading-relaxed">
            PITSTRAT.AI combines machine learning regression with physics-calibrated mechanics to model four interconnected dimensions of Formula 1 race strategy.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] hover:border-red-500/40 transition-all space-y-3">
            <span className="text-[10px] font-mono font-bold text-red-400 px-2 py-0.5 rounded bg-red-950/30 border border-red-800/30">
              01 // PACE REGRESSION
            </span>
            <h3 className="font-display font-bold text-white text-lg uppercase italic">Green-Flag Lap Times</h3>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Predicts instantaneous lap times (s) using 20 features: tyre age, compound wear, fuel burn (~1.7kg/lap), track evolution, and physical circuit geometry.
            </p>
            <div className="pt-2 border-t border-[#1C212A] text-[11px] font-mono text-emerald-400">
              Model A · HistGradientBoosting
            </div>
          </div>

          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] hover:border-amber-500/40 transition-all space-y-3">
            <span className="text-[10px] font-mono font-bold text-amber-400 px-2 py-0.5 rounded bg-amber-950/30 border border-amber-800/30">
              02 // THERMAL WEAR
            </span>
            <h3 className="font-display font-bold text-white text-lg uppercase italic">Tyre Degradation Curves</h3>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Isolates tyre grip decay from fuel burn using Empirical Bayes shrinkage across 1,723 authentic stints, estimating linear slope and non-linear cliff thresholds.
            </p>
            <div className="pt-2 border-t border-[#1C212A] text-[11px] font-mono text-amber-400">
              Model B · Empirical Bayes C1–C5
            </div>
          </div>

          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] hover:border-purple-500/40 transition-all space-y-3">
            <span className="text-[10px] font-mono font-bold text-purple-400 px-2 py-0.5 rounded bg-purple-950/30 border border-purple-800/30">
              03 // PIT LOSS PHYSICS
            </span>
            <h3 className="font-display font-bold text-white text-lg uppercase italic">Pit Transit & SC Advantage</h3>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Calculates venue-specific pit loss by decomposing pit lane speed limit transit (60/80 km/h) and stationary box time (2.80s median) under green and SC/VSC speed limits.
            </p>
            <div className="pt-2 border-t border-[#1C212A] text-[11px] font-mono text-purple-400">
              Model C · 1,858 Authentic Stops
            </div>
          </div>

          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] hover:border-blue-500/40 transition-all space-y-3">
            <span className="text-[10px] font-mono font-bold text-blue-400 px-2 py-0.5 rounded bg-blue-950/30 border border-blue-800/30">
              04 // STRATEGY OPTIMIZER
            </span>
            <h3 className="font-display font-bold text-white text-lg uppercase italic">Multi-Stop Permutations</h3>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Ranks 1, 2, and 3-stop permutations, calculates crossover laps, and evaluates total expected race duration under FIA Article 30.5(m) sporting constraints.
            </p>
            <div className="pt-2 border-t border-[#1C212A] text-[11px] font-mono text-blue-400">
              Model D · Combinatorial Optimizer
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION 4: FLAGSHIP MODULES — INTERACTIVE BENTO GRID (INSPIRED BY KRISH'S SITE)
          ========================================================================= */}
      <section id="bento-work" className="relative py-24 px-4 sm:px-6 max-w-7xl mx-auto w-full">
        <div className="text-center max-w-3xl mx-auto mb-16">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-[#181B21] border border-[#222630] text-[11px] font-mono text-[#E10600] mb-4">
            <Sparkles className="w-3.5 h-3.5" />
            <span>INTERACTIVE ARCHITECTURE</span>
          </div>
          <h2 className="font-display font-black text-4xl sm:text-6xl text-white uppercase italic tracking-tight">
            FLAGSHIP STRATEGY MODULES.
          </h2>
          <p className="mt-4 text-sm sm:text-base text-[#858B95]">
            Explore the actual engines, 2D circuit models, and live physics estimators built into the platform.
          </p>
        </div>

        {/* Bento Grid Container */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Bento Card 1: Multi-Stint Strategy Lab Simulator (7 Cols) */}
          <div className="lg:col-span-7 p-6 sm:p-8 rounded-3xl bg-[#0D0F14] border border-[#222630] hover:border-[#384050] transition-all flex flex-col justify-between space-y-6 shadow-xl relative overflow-hidden group">
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono font-bold px-2.5 py-1 rounded-full bg-[#E10600]/20 text-red-400 border border-red-500/30 uppercase">
                  MODULE 01 // PIT WALL SIMULATOR
                </span>
                <span className="text-xs font-mono text-emerald-400 flex items-center space-x-1">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Independent Simulator: FIA Art 30.5(m) Modeled</span>
                </span>
              </div>
              <h3 className="font-display font-black text-3xl sm:text-4xl text-white uppercase italic">
                Combinatorial Multi-Stint Optimizer
              </h3>
              <p className="text-xs sm:text-sm text-[#858B95] leading-relaxed">
                Evaluates every valid combination of 1-stop, 2-stop, and 3-stop strategies, modeling tyre wear cliff drop-off and green-flag fuel burn pace acceleration.
              </p>
            </div>

            {/* Interactive Compound Tester inside the card */}
            <div className="p-4 rounded-2xl bg-[#08090B] border border-[#1A1E26] space-y-3">
              <div className="flex items-center justify-between text-xs font-mono">
                <span className="text-[#858B95]">TEST STARTING TYRE:</span>
                <div className="flex space-x-2">
                  <button
                    onClick={() => setSelectedSimCompound('soft')}
                    className={`px-3 py-1 rounded text-xs font-bold transition-all cursor-pointer ${
                      selectedSimCompound === 'soft'
                        ? 'bg-red-600 text-white shadow-md'
                        : 'bg-[#181B21] text-red-400 hover:text-white'
                    }`}
                  >
                    SOFT (C4)
                  </button>
                  <button
                    onClick={() => setSelectedSimCompound('medium')}
                    className={`px-3 py-1 rounded text-xs font-bold transition-all cursor-pointer ${
                      selectedSimCompound === 'medium'
                        ? 'bg-amber-500 text-black shadow-md'
                        : 'bg-[#181B21] text-amber-400 hover:text-white'
                    }`}
                  >
                    MEDIUM (C3)
                  </button>
                  <button
                    onClick={() => setSelectedSimCompound('hard')}
                    className={`px-3 py-1 rounded text-xs font-bold transition-all cursor-pointer ${
                      selectedSimCompound === 'hard'
                        ? 'bg-slate-200 text-black shadow-md'
                        : 'bg-[#181B21] text-slate-300 hover:text-white'
                    }`}
                  >
                    HARD (C2)
                  </button>
                </div>
              </div>

              {/* Stint Breakdown Preview */}
              <div className="grid grid-cols-3 gap-2 text-center font-mono text-[11px] pt-1">
                <div className="p-2 rounded bg-[#111318] border border-[#1C212A]">
                  <span className="text-[#858B95] block text-[9px]">STINT 1</span>
                  <span className="font-bold text-white">
                    {selectedSimCompound === 'soft' ? 'Laps 1–16' : selectedSimCompound === 'medium' ? 'Laps 1–22' : 'Laps 1–32'}
                  </span>
                </div>
                <div className="p-2 rounded bg-[#111318] border border-[#1C212A]">
                  <span className="text-[#858B95] block text-[9px]">BOX WINDOW</span>
                  <span className="font-bold text-amber-400">
                    {selectedSimCompound === 'soft' ? 'Lap 16 (Box)' : selectedSimCompound === 'medium' ? 'Lap 22 (Box)' : 'Lap 32 (Box)'}
                  </span>
                </div>
                <div className="p-2 rounded bg-[#111318] border border-[#1C212A]">
                  <span className="text-[#858B95] block text-[9px]">PROJECTED TOTAL</span>
                  <span className="font-bold text-emerald-400">
                    {selectedSimCompound === 'soft' ? '1:33:28.4' : selectedSimCompound === 'medium' ? '1:33:34.1' : '1:33:52.0'}
                  </span>
                </div>
              </div>
            </div>

            <div className="flex items-center justify-between pt-2">
              <span className="text-xs font-mono text-[#858B95]">
                Trained on 2021–2023 archives • Evaluated on 2024–2026 held-out eras
              </span>
              <button
                onClick={() => onEnterApp('strategy_lab')}
                className="flex items-center space-x-2 text-[#E10600] hover:text-[#FF1801] font-bold text-xs uppercase tracking-wider cursor-pointer"
              >
                <span>OPEN STRATEGY LAB</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          {/* Bento Card 2: Authentic 2D Circuit Telemetry Explorer (5 Cols) */}
          <div className="lg:col-span-5 p-6 sm:p-8 rounded-3xl bg-[#0D0F14] border border-[#222630] hover:border-[#384050] transition-all flex flex-col justify-between space-y-4 shadow-xl">
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono font-bold px-2.5 py-1 rounded-full bg-[#181B21] text-[#858B95] border border-[#222630] uppercase">
                  MODULE 02 // 2D CIRCUIT SPECS
                </span>
                <span className="text-xs font-mono text-[#858B95]">6 SCHEMATIC TRACK MAPS</span>
              </div>
              <h3 className="font-display font-black text-2xl sm:text-3xl text-white uppercase italic">
                Official 2D Track Telemetry
              </h3>
              <p className="text-xs text-[#858B95] leading-relaxed">
                2D schematic track layout diagrams with turn counts, DRS zones, and pit loss benchmarks.
              </p>
            </div>

            {/* Circuit Selector Buttons */}
            <div className="flex flex-wrap gap-1.5 font-mono text-[10px]">
              {['bahrain', 'silverstone', 'spa', 'monaco', 'monza', 'suzuka'].map(c => (
                <button
                  key={c}
                  onClick={() => setActiveCircuitPreview(c)}
                  className={`px-2.5 py-1 rounded-lg uppercase font-bold transition-all cursor-pointer ${
                    activeCircuitPreview === c
                      ? 'bg-[#E10600] text-white shadow-md shadow-red-950'
                      : 'bg-[#181B21] text-[#858B95] hover:text-white'
                  }`}
                >
                  {c}
                </button>
              ))}
            </div>

            {/* Authentic 2D Map Graphic */}
            <div className="w-full">
              <CircuitMapGraphic circuitId={activeCircuitPreview} className="h-56 w-full" showDetails />
            </div>
          </div>

          {/* Bento Card 3: Interactive Undercut & SC Calculator (5 Cols) */}
          <div className="lg:col-span-5 p-6 sm:p-8 rounded-3xl bg-[#0D0F14] border border-[#222630] hover:border-[#384050] transition-all flex flex-col justify-between space-y-4 shadow-xl">
            <div className="space-y-2">
              <span className="text-xs font-mono font-bold px-2.5 py-1 rounded-full bg-amber-500/20 text-amber-400 border border-amber-500/30 uppercase inline-block">
                MODULE 03 // UNDERCUT CALCULATOR
              </span>
              <h3 className="font-display font-black text-2xl sm:text-3xl text-white uppercase italic">
                Undercut & Safety Car Dynamics
              </h3>
              <p className="text-xs text-[#858B95] leading-relaxed">
                Simulate fresh out-lap tyre grip against worn track tyres. Test whether a 1.8s gap can be overcome in the pit cycle.
              </p>
            </div>

            {/* Interactive Gap Slider */}
            <div className="p-4 rounded-2xl bg-[#08090B] border border-[#1A1E26] space-y-3 font-mono">
              <div className="flex justify-between items-center text-xs">
                <span className="text-[#858B95]">DEFICIT TO CAR AHEAD:</span>
                <span className="text-white font-bold">{undercutGap.toFixed(1)}s</span>
              </div>
              <input
                type="range"
                min="0.5"
                max="4.0"
                step="0.1"
                value={undercutGap}
                onChange={(e) => setUndercutGap(parseFloat(e.target.value))}
                className="w-full accent-red-600 cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-[#5E646E]">
                <span>0.5s (Critical)</span>
                <span>2.0s (Nominal)</span>
                <span>4.0s (Overcut Territory)</span>
              </div>

              {/* Dynamic Undercut Verdict */}
              <div className="p-3 rounded-xl bg-[#111318] border border-[#1C212A] flex items-center justify-between text-xs">
                <div>
                  <span className="text-[#858B95] block text-[10px]">VERDICT:</span>
                  <span className={undercutGap <= 2.2 ? 'text-emerald-400 font-bold' : 'text-amber-400 font-bold'}>
                    {undercutGap <= 2.2 ? '✓ HIGH UNDERCUT SUCCESS' : '⚠ MARGINAL // OUTLAP RISK'}
                  </span>
                </div>
                <div className="text-right">
                  <span className="text-[#858B95] block text-[10px]">SC PIT LOSS:</span>
                  <span className="text-white font-bold">Circuit-Speed-Limit Model</span>
                </div>
              </div>
            </div>

            <button
              onClick={() => onEnterApp('strategy_lab')}
              className="flex items-center space-x-2 text-[#E10600] hover:text-[#FF1801] font-bold text-xs uppercase tracking-wider cursor-pointer"
            >
              <span>RUN LIVE SIMULATION</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {/* Bento Card 4: Hierarchical Tyre Degradation Engine (7 Cols) */}
          <div className="lg:col-span-7 p-6 sm:p-8 rounded-3xl bg-[#0D0F14] border border-[#222630] hover:border-[#384050] transition-all flex flex-col justify-between space-y-4 shadow-xl">
            <div className="space-y-2">
              <span className="text-xs font-mono font-bold px-2.5 py-1 rounded-full bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 uppercase inline-block">
                MODULE 04 // TYRE DEGRADATION PHYSICS
              </span>
              <h3 className="font-display font-black text-3xl sm:text-4xl text-white uppercase italic">
                Empirical Bayes Shrinkage Engine
              </h3>
              <p className="text-xs sm:text-sm text-[#858B95] leading-relaxed">
                Isolates fuel burn mass effect (-0.033s/lap) from tyre rubber wear across 1,723 authentic stints, predicting non-linear thermal cliff drop-offs.
              </p>
            </div>

            {/* Visual Compound Curves Snapshot */}
            <div className="p-4 rounded-2xl bg-[#08090B] border border-[#1A1E26] space-y-3 font-mono">
              <div className="flex justify-between items-center text-xs">
                <span className="text-[#858B95]">DEGRADATION SLOPE COMPARISON:</span>
                <span className="text-emerald-400 text-[11px]">24 VENUES INDEXED · 6 SCHEMATIC TRACK MAPS</span>
              </div>

              <div className="space-y-2 text-xs">
                <div>
                  <div className="flex justify-between text-[11px] mb-1">
                    <span className="text-red-400 font-bold">SOFT (HIGH GRIP / FASTEST WEAR)</span>
                    <span className="text-white">0.070s / lap</span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-[#181B21] overflow-hidden">
                    <div className="h-full bg-red-600 rounded-full" style={{ width: '100%' }} />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-[11px] mb-1">
                    <span className="text-amber-400 font-bold">MEDIUM (BALANCED WEAR)</span>
                    <span className="text-white">0.045s / lap</span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-[#181B21] overflow-hidden">
                    <div className="h-full bg-amber-500 rounded-full" style={{ width: '64%' }} />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-[11px] mb-1">
                    <span className="text-slate-300 font-bold">HARD (DURABLE / LOWEST WEAR)</span>
                    <span className="text-white">0.0355s / lap</span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-[#181B21] overflow-hidden">
                    <div className="h-full bg-slate-300 rounded-full" style={{ width: '51%' }} />
                  </div>
                </div>
              </div>
            </div>

            <div className="flex items-center justify-between pt-1">
              <span className="text-xs font-mono text-[#858B95]">
                Pirelli compound priors regularized against wet sessions
              </span>
              <button
                onClick={() => onEnterApp('tyre_analysis')}
                className="flex items-center space-x-2 text-[#E10600] hover:text-[#FF1801] font-bold text-xs uppercase tracking-wider cursor-pointer"
              >
                <span>INSPECT DEGRADATION CURVES</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION 4.5: END-TO-END PIPELINE ARCHITECTURE
          ========================================================================= */}
      <section className="relative py-20 px-4 sm:px-6 max-w-7xl mx-auto w-full border-t border-[#1C212A]">
        <div className="text-center max-w-3xl mx-auto mb-14">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-[#181B21] border border-[#222630] text-[11px] font-mono text-emerald-400 mb-4">
            <Workflow className="w-3.5 h-3.5" />
            <span>FULL SYSTEM LIFECYCLE</span>
          </div>
          <h2 className="font-display font-black text-3xl sm:text-5xl text-white uppercase italic tracking-tight">
            END-TO-END PIPELINE ARCHITECTURE.
          </h2>
          <p className="mt-4 text-xs sm:text-sm text-[#858B95] leading-relaxed">
            From raw FIA telemetry streams and meteorological stations to live browser strategy simulation.
          </p>
        </div>

        {/* Pipeline Diagram Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-3 font-mono text-xs">
          {/* Step 1 */}
          <div className="p-4 rounded-2xl bg-[#0D0F14] border border-[#222630] flex flex-col justify-between space-y-3 relative group hover:border-[#384050] transition-colors">
            <div className="space-y-2">
              <span className="text-[10px] text-red-400 font-bold block">01 // INGESTION</span>
              <h4 className="font-display font-bold text-white uppercase italic text-sm">Data Sources</h4>
              <p className="text-[11px] text-[#858B95] leading-normal font-sans">
                FastF1 timing, OpenF1 stints & pits, Jolpica results, Open-Meteo weather.
              </p>
            </div>
            <div className="pt-2 border-t border-[#1C212A] text-[10px] text-[#5E646E]">
              53k Laps · 1.8k Stops
            </div>
          </div>

          {/* Step 2 */}
          <div className="p-4 rounded-2xl bg-[#0D0F14] border border-[#222630] flex flex-col justify-between space-y-3 relative group hover:border-[#384050] transition-colors">
            <div className="space-y-2">
              <span className="text-[10px] text-amber-400 font-bold block">02 // CLEANING</span>
              <h4 className="font-display font-bold text-white uppercase italic text-sm">Quality Gates</h4>
              <p className="text-[11px] text-[#858B95] leading-normal font-sans">
                Pit-in/out exclusion, green-flag validation, constructor canonicalization.
              </p>
            </div>
            <div className="pt-2 border-t border-[#1C212A] text-[10px] text-emerald-400">
              Zero In-Lap Skew
            </div>
          </div>

          {/* Step 3 */}
          <div className="p-4 rounded-2xl bg-[#0D0F14] border border-[#222630] flex flex-col justify-between space-y-3 relative group hover:border-[#384050] transition-colors">
            <div className="space-y-2">
              <span className="text-[10px] text-blue-400 font-bold block">03 // FEATURES</span>
              <h4 className="font-display font-bold text-white uppercase italic text-sm">20-Feature Schema</h4>
              <p className="text-[11px] text-[#858B95] leading-normal font-sans">
                Track geometry, compound code, shift(1) lag pace, dynamic fuel mass.
              </p>
            </div>
            <div className="pt-2 border-t border-[#1C212A] text-[10px] text-blue-400">
              v3.0.0 · Causal Lags
            </div>
          </div>

          {/* Step 4 */}
          <div className="p-4 rounded-2xl bg-[#0D0F14] border border-[#222630] flex flex-col justify-between space-y-3 relative group hover:border-[#384050] transition-colors">
            <div className="space-y-2">
              <span className="text-[10px] text-purple-400 font-bold block">04 // ML CORE</span>
              <h4 className="font-display font-bold text-white uppercase italic text-sm">Models A, B, C</h4>
              <p className="text-[11px] text-[#858B95] leading-normal font-sans">
                HistGradientBoosting, Empirical Bayes wear, empirical pit transit loss.
              </p>
            </div>
            <div className="pt-2 border-t border-[#1C212A] text-[10px] text-purple-400">
              2024 Val MedAE 1.14s
            </div>
          </div>

          {/* Step 5 */}
          <div className="p-4 rounded-2xl bg-[#0D0F14] border border-[#222630] flex flex-col justify-between space-y-3 relative group hover:border-[#384050] transition-colors">
            <div className="space-y-2">
              <span className="text-[10px] text-emerald-400 font-bold block">05 // OPTIMIZER</span>
              <h4 className="font-display font-bold text-white uppercase italic text-sm">Model D Strategy</h4>
              <p className="text-[11px] text-[#858B95] leading-normal font-sans">
                Permutation search, FIA Art 30.5(m) rules, undercut & SC windows.
              </p>
            </div>
            <div className="pt-2 border-t border-[#1C212A] text-[10px] text-emerald-400">
              1, 2, 3-Stop Search
            </div>
          </div>

          {/* Step 6 */}
          <div className="p-4 rounded-2xl bg-[#0D0F14] border border-[#222630] flex flex-col justify-between space-y-3 relative group hover:border-[#384050] transition-colors">
            <div className="space-y-2">
              <span className="text-[10px] text-cyan-400 font-bold block">06 // SERVING</span>
              <h4 className="font-display font-bold text-white uppercase italic text-sm">FastAPI & React</h4>
              <p className="text-[11px] text-[#858B95] leading-normal font-sans">
                Serverless AppSail backend with sub-50ms latency & rich React 19 UI.
              </p>
            </div>
            <div className="pt-2 border-t border-[#1C212A] text-[10px] text-cyan-400">
              Catalyst Serverless
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION 5: INTERACTIVE TELEMETRY TERMINAL SANDBOX (COOL FACTOR!)
          ========================================================================= */}
      <section id="sandbox" className="relative py-24 px-4 sm:px-6 max-w-7xl mx-auto w-full border-t border-[#1C212A]">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          {/* Left Explanatory Text */}
          <div className="lg:col-span-5 space-y-6">
            <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-[#181B21] border border-[#222630] text-[11px] font-mono text-[#E10600]">
              <Terminal className="w-3.5 h-3.5" />
              <span>LIVE INTERACTION SANDBOX</span>
            </div>

            <h2 className="font-display font-black text-4xl sm:text-5xl lg:text-6xl text-white uppercase italic tracking-tight leading-[0.95]">
              TEST THE STRATEGY ENGINE IN REAL TIME.
            </h2>

            <p className="text-xs sm:text-sm text-[#858B95] leading-relaxed">
              Execute live command-line queries against the simulation pipeline. Observe how the engine balances pit loss transit deltas, compound tyre degradation, and FIA Article 30.5 regulations.
            </p>

            <div className="space-y-3 font-mono text-xs text-[#858B95]">
              <div className="flex items-center space-x-3">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                <span>Deterministic reproducible simulation outputs</span>
              </div>
              <div className="flex items-center space-x-3">
                <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />
                <span>Non-linear cliff threshold calculations</span>
              </div>
              <div className="flex items-center space-x-3">
                <span className="w-1.5 h-1.5 rounded-full bg-red-400" />
                <span>FIA two-compound requirement enforcement</span>
              </div>
            </div>

            <div className="pt-2">
              <button
                onClick={() => onEnterApp('strategy_lab')}
                className="group flex items-center space-x-2 bg-[#E10600] hover:bg-[#FF1801] text-white px-6 py-3.5 rounded-full text-xs font-bold uppercase tracking-wider transition-all duration-200 shadow-xl shadow-red-950/50 cursor-pointer"
              >
                <span>OPEN FULL PIT WALL</span>
                <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
              </button>
            </div>
          </div>

          {/* Right Terminal Sandbox */}
          <div className="lg:col-span-7">
            <TelemetryTerminal />
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION 6: "BUILT IT. BROKE IT. FIXED IT." — MOTORSPORT ENGINEERING LOG
          (INSPIRED DIRECTLY BY KRISH'S SITE!)
          ========================================================================= */}
      <section id="engineering-log" className="relative py-24 px-4 sm:px-6 max-w-7xl mx-auto w-full border-t border-[#1C212A]">
        <div className="text-center max-w-3xl mx-auto mb-16">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-[#181B21] border border-[#222630] text-[11px] font-mono text-amber-400 mb-4">
            <Code2 className="w-3.5 h-3.5" />
            <span>RIGOROUS VALIDATION</span>
          </div>
          <h2 className="font-display font-black text-4xl sm:text-6xl text-white uppercase italic tracking-tight">
            BUILT IT. BROKE IT. FIXED IT.
          </h2>
          <p className="mt-4 text-sm sm:text-base text-[#858B95]">
            How we eliminated future-data leakage, handled sparse compound priors, and enforced official FIA regulations.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Milestone 1 */}
          <div className="p-7 rounded-3xl bg-[#0D0F14] border border-[#222630] hover:border-[#384050] transition-all space-y-4">
            <div className="flex items-center justify-between font-mono text-xs">
              <span className="text-[#E10600] font-bold">MILESTONE 01</span>
              <span className="text-emerald-400 font-bold">✓ SOLVED</span>
            </div>
            <h3 className="font-display font-black text-2xl text-white uppercase italic">
              Eliminated Future-Data Target Leakage
            </h3>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Standard random k-fold cross-validation leaks intra-session telemetry. We restructured the entire training pipeline to chronological event-split partitions (2021–2023 train, 2024 validation, held-out 2025 out-of-sample) with strictly shifted lag features ($t-1$).
            </p>
            <div className="pt-2 border-t border-[#181B22] font-mono text-[11px] text-[#858B95] flex justify-between">
              <span>Validation / Held-Out Test MedAE:</span>
              <span className="text-white font-bold">1.14s (2024 Val) / 2.08s (2025 Test)</span>
            </div>
          </div>

          {/* Milestone 2 */}
          <div className="p-7 rounded-3xl bg-[#0D0F14] border border-[#222630] hover:border-[#384050] transition-all space-y-4">
            <div className="flex items-center justify-between font-mono text-xs">
              <span className="text-amber-400 font-bold">MILESTONE 02</span>
              <span className="text-emerald-400 font-bold">✓ SOLVED</span>
            </div>
            <h3 className="font-display font-black text-2xl text-white uppercase italic">
              Hierarchical Empirical Bayes Shrinkage
            </h3>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Linear regression failed to separate fuel burn from tyre degradation. We isolated the -0.035s/lap fuel effect and applied Empirical Bayes shrinkage across 1,723 authentic stints to regularize sparse wet and intermediate compounds.
            </p>
            <div className="pt-2 border-t border-[#181B22] font-mono text-[11px] text-[#858B95] flex justify-between">
              <span>Calibrated Stints:</span>
              <span className="text-amber-400 font-bold">1,723 Verified Stints</span>
            </div>
          </div>

          {/* Milestone 3 */}
          <div className="p-7 rounded-3xl bg-[#0D0F14] border border-[#222630] hover:border-[#384050] transition-all space-y-4">
            <div className="flex items-center justify-between font-mono text-xs">
              <span className="text-cyan-400 font-bold">MILESTONE 03</span>
              <span className="text-emerald-400 font-bold">✓ SOLVED</span>
            </div>
            <h3 className="font-display font-black text-2xl text-white uppercase italic">
              Separated Pit Transit & Stationary Loss
            </h3>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Standard simulators assume a flat pit loss time. We separated stationary wheel-change duration (2.8s median) from circuit pit lane speed limit deltas across 1,858 clean stops under both green-flag and Safety Car speed reductions.
            </p>
            <div className="pt-2 border-t border-[#181B22] font-mono text-[11px] text-[#858B95] flex justify-between">
              <span>SC Pit Transit:</span>
              <span className="text-cyan-400 font-bold">Speed-Limit Delta Modeled</span>
            </div>
          </div>

          {/* Milestone 4 */}
          <div className="p-7 rounded-3xl bg-[#0D0F14] border border-[#222630] hover:border-[#384050] transition-all space-y-4">
            <div className="flex items-center justify-between font-mono text-xs">
              <span className="text-purple-400 font-bold">MILESTONE 04</span>
              <span className="text-emerald-400 font-bold">✓ SOLVED</span>
            </div>
            <h3 className="font-display font-black text-2xl text-white uppercase italic">
              FIA Article 30.5(m) Tyre-Rule Modeler
            </h3>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Unconstrained optimizers frequently recommend single-compound strategies that violate sporting regulations. We baked combinatorial regulation checking directly into every candidate permutation (Algorithmically modeled rule, independent simulation).
            </p>
            <div className="pt-2 border-t border-[#181B22] font-mono text-[11px] text-[#858B95] flex flex-col sm:flex-row sm:justify-between gap-1">
              <span>Authentic Backtest Alignment:</span>
              <span className="text-purple-400 font-bold">58.6% Stop Count | 34.5% Exact Match | 48.3% Partial</span>
            </div>
            <p className="text-[10px] text-[#858B95] font-mono italic">
              Note: Simulated time savings are counterfactual comparisons against naive fixed baselines under identical simulated conditions, not real-world proven savings.
            </p>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION 6.5: SCIENTIFIC DISCLOSURES & ENGINEERING LIMITATIONS
          ========================================================================= */}
      <section className="relative py-20 px-4 sm:px-6 max-w-7xl mx-auto w-full border-t border-[#1C212A]">
        <div className="text-center max-w-3xl mx-auto mb-14">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-[#181B21] border border-[#222630] text-[11px] font-mono text-cyan-400 mb-4">
            <Shield className="w-3.5 h-3.5" />
            <span>HONEST SCIENTIFIC DISCLOSURES</span>
          </div>
          <h2 className="font-display font-black text-3xl sm:text-5xl text-white uppercase italic tracking-tight">
            ENGINEERING LIMITATIONS.
          </h2>
          <p className="mt-4 text-xs sm:text-sm text-[#858B95] leading-relaxed">
            Transparently delineating measured empirical facts from modeled hypotheses and simulation boundaries.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5 font-mono text-xs">
          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-3">
            <div className="flex items-center space-x-2 text-amber-400 font-bold">
              <span>⚠️</span>
              <span>UNSEEN CIRCUIT GENERALIZATION</span>
            </div>
            <p className="text-[11px] text-[#858B95] leading-relaxed font-sans">
              Physical circuit features (length, turns, base lap, pit loss) are populated for all circuits. When evaluating unseen venues, categorical identity maps to -1, producing an empirical signed residual shift (-2.2s to -5.1s). This gap is hypothesized to stem from unparameterized asphalt macro-roughness and kerb geometries.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-3">
            <div className="flex items-center space-x-2 text-cyan-400 font-bold">
              <span>🌦️</span>
              <span>METEOROLOGICAL RESOLUTION</span>
            </div>
            <p className="text-[11px] text-[#858B95] leading-relaxed font-sans">
              Weather telemetry is sourced from circuit-level weather stations and Open-Meteo GPS interpolations. Micro-climatic fluctuations (such as localized rain across Turn 14 while the main straight is dry at Spa) are treated as venue-wide values.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-3">
            <div className="flex items-center space-x-2 text-blue-400 font-bold">
              <span>💨</span>
              <span>AERODYNAMIC WAKE & TRAFFIC</span>
            </div>
            <p className="text-[11px] text-[#858B95] leading-relaxed font-sans">
              Dirty air turbulence, DRS trains, and slipstreaming are modeled through parameterized pace penalty multipliers based on traffic density, rather than real-time computational fluid dynamics (CFD) wake simulations.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-3">
            <div className="flex items-center space-x-2 text-purple-400 font-bold">
              <span>📊</span>
              <span>COUNTERFACTUAL SIMULATION SCOPE</span>
            </div>
            <p className="text-[11px] text-[#858B95] leading-relaxed font-sans">
              Predicted time savings and strategy rankings are counterfactual comparisons against naive fixed-window baselines under identical simulated conditions. They represent decision-support insights rather than guaranteed real-world race outcomes.
            </p>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION 7: TECHNOLOGY SECTION (ACTUAL STACK)
          ========================================================================= */}
      <section id="technology" className="relative py-24 px-4 sm:px-6 max-w-7xl mx-auto w-full border-t border-[#1C212A]">
        <div className="text-center max-w-3xl mx-auto mb-16">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-[#181B21] border border-[#222630] text-[11px] font-mono text-[#E10600] mb-4">
            <Cpu className="w-3.5 h-3.5" />
            <span>CORE ARCHITECTURE</span>
          </div>
          <h2 className="font-display font-black text-4xl sm:text-6xl text-white uppercase italic tracking-tight">
            ENGINEERING STACK.
          </h2>
          <p className="mt-4 text-sm sm:text-base text-[#858B95]">
            Built with zero heuristic claims, Python FastAPI serverless backends, and React 19 frontends.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {/* Tech 1 */}
          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-3">
            <span className="text-xs font-mono font-bold text-blue-400">MODEL A</span>
            <h4 className="font-bold text-white text-base">HistGradientBoosting Regressor</h4>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Trained on chronological event-split partitions with physical track features and shift(1) telemetry to eliminate target leakage.
            </p>
            <div className="pt-2 border-t border-[#1C212A] text-[11px] font-mono text-emerald-400">
              2024 Val MedAE: 1.14s | 2025 Test MedAE: 2.08s
            </div>
          </div>

          {/* Tech 2 */}
          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-3">
            <span className="text-xs font-mono font-bold text-amber-400">MODEL B</span>
            <h4 className="font-bold text-white text-base">Hierarchical Empirical Bayes</h4>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Decouples fuel mass acceleration from tyre rubber wear across 1,723 authentic race stints.
            </p>
            <div className="pt-2 border-t border-[#1C212A] text-[11px] font-mono text-amber-400">
              Degradation: C4 Soft 0.070s | C3 Med 0.045s/lap
            </div>
          </div>

          {/* Tech 3 */}
          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-3">
            <span className="text-xs font-mono font-bold text-purple-400">MODEL C</span>
            <h4 className="font-bold text-white text-base">Dual Pit Transit Loss Physics</h4>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Separates 2.8s wheel changes from speed limiter delta under both green-flag and SC conditions.
            </p>
            <div className="pt-2 border-t border-[#1C212A] text-[11px] font-mono text-purple-400">
              Analyzed Stops: 1,858 Clean Stops (24 Venues Indexed)
            </div>
          </div>

          {/* Tech 4 */}
          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-3">
            <span className="text-xs font-mono font-bold text-red-400">MODEL D</span>
            <h4 className="font-bold text-white text-base">Combinatorial Permutation Optimizer</h4>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Evaluates complete race permutations across 1, 2, and 3 stops, applying the modeled FIA Art. 30.5(m) two-compound rule.
            </p>
            <div className="pt-2 border-t border-[#1C212A] text-[11px] font-mono text-red-400">
              Alignment: 58.6% Stop Count | 34.5% Exact | 48.3% Partial Match
            </div>
            <div className="text-[10px] text-[#858B95] font-mono italic">
              Counterfactual in-silico simulation (not real-world proven savings).
            </div>
          </div>

          {/* Tech 5 */}
          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-3">
            <span className="text-xs font-mono font-bold text-cyan-400">DATA ETL</span>
            <h4 className="font-bold text-white text-base">FastF1 & OpenF1 Pipeline</h4>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Ingests sectors, speed traps, telemetry, weather, and Safety Car states stored in Apache Parquet.
            </p>
            <div className="pt-2 border-t border-[#1C212A] text-[11px] font-mono text-cyan-400">
              Format: Parquet Columnar Storage
            </div>
          </div>

          {/* Tech 6 */}
          <div className="p-6 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-3">
            <span className="text-xs font-mono font-bold text-emerald-400">DEPLOYMENT</span>
            <h4 className="font-bold text-white text-base">Zoho Catalyst AppSail</h4>
            <p className="text-xs text-[#858B95] leading-relaxed">
              Python FastAPI microservices with zero cold-start delay, automatic fallback, and low latency.
            </p>
            <div className="pt-2 border-t border-[#1C212A] text-[11px] font-mono text-emerald-400">
              Host: Catalyst Web Client + AppSail
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION 8: FINAL CALL TO ACTION
          ========================================================================= */}
      <section className="relative py-28 px-4 sm:px-6 max-w-7xl mx-auto w-full text-center border-t border-[#1C212A]">
        <div className="p-10 sm:p-20 rounded-3xl bg-gradient-to-b from-[#14171E] via-[#111318] to-[#0A0C0F] border border-[#222630] relative overflow-hidden shadow-2xl">
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[700px] h-[300px] bg-red-600/[0.14] blur-[140px] pointer-events-none rounded-full" />
          
          <div className="relative z-10 max-w-3xl mx-auto space-y-6">
            <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-[#181B21] border border-[#222630] text-[11px] font-mono text-red-400">
              <Flame className="w-3.5 h-3.5" />
              <span>THE PIT WALL IS READY</span>
            </div>

            <h2 className="font-display font-black text-5xl sm:text-7xl lg:text-8xl text-white uppercase italic tracking-tight leading-[0.92]">
              THE PIT WALL<br />IS YOURS.
            </h2>

            <p className="text-base sm:text-lg text-[#858B95] max-w-xl mx-auto">
              Turn race data into strategic decisions. Launch the live simulator, test tyre compounds, and command the pit wall.
            </p>

            <div className="pt-4 flex flex-wrap items-center justify-center gap-4">
              <button
                onClick={() => onEnterApp('strategy_lab')}
                className="group flex items-center space-x-3 bg-[#E10600] hover:bg-[#FF1801] text-white px-9 py-4 rounded-full text-sm font-bold uppercase tracking-wider transition-all duration-200 shadow-xl shadow-red-950/70 hover:-translate-y-0.5 cursor-pointer"
              >
                <span>ENTER PITSTRAT.AI</span>
                <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
              </button>

              <button
                onClick={() => onEnterApp('dashboard')}
                className="flex items-center space-x-2 bg-[#181B21] hover:bg-[#222630] text-[#F4F3EF] border border-[#222630] px-7 py-4 rounded-full text-sm font-semibold tracking-wide transition-all cursor-pointer"
              >
                <span>TELEMETRY DASHBOARD</span>
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION 9: GLOBAL FOOTER (ELEGANT 4-COLUMN MOTORSPORT DIRECTORY)
          ========================================================================= */}
      <GlobalFooter onNavigate={onEnterApp} apiOnline={apiOnline} />
    </div>
  );
};
