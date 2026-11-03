import React, { useState } from 'react';
import f1RedBullRB19 from '../assets/f1_redbull_rb19_hero.jpg';
import f1RedBullRB20 from '../assets/f1_redbull_rb20_hero.jpg';
import f1RedBullRB20Action from '../assets/f1_redbull_rb20_action.jpg';
import { Activity, Flame, Gauge, Shield, Zap, ChevronRight } from 'lucide-react';

interface RedCarHeroDisplayProps {
  className?: string;
  onLaunchSim?: () => void;
}

export const RedCarHeroDisplay: React.FC<RedCarHeroDisplayProps> = ({
  className = '',
  onLaunchSim
}) => {
  const [activeChassis, setActiveChassis] = useState<'rb19' | 'rb20'>('rb19');

  const currentCarImage = activeChassis === 'rb19' ? f1RedBullRB19 : f1RedBullRB20Action;

  return (
    <div className={`relative w-full rounded-3xl bg-[#090B10] border border-[#222630] overflow-hidden shadow-2xl group ${className}`}>
      {/* Top Motorsport Accent Line */}
      <div className="absolute top-0 left-0 right-0 h-[2px] bg-gradient-to-r from-transparent via-[#E10600] to-transparent z-20" />

      {/* Top Broadcast HUD Bar */}
      <div className="relative z-20 flex flex-wrap items-center justify-between px-5 py-3.5 bg-[#0D0F14]/90 backdrop-blur-md border-b border-[#1C212A] text-xs font-mono">
        <div className="flex items-center space-x-3">
          <span className="flex h-2.5 w-2.5 relative">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-[#E10600]" />
          </span>
          <span className="font-display font-black tracking-wider text-white uppercase italic text-sm">
            ORACLE RED BULL RACING // SIMULATION BENCHMARK #1 VERSTAPPEN
          </span>
          <span className="hidden sm:inline-block px-2 py-0.5 rounded text-[9px] font-mono bg-[#141720] text-zinc-400 border border-[#222630]">
            ILLUSTRATIVE TELEMETRY DISPLAY
          </span>
        </div>

        {/* View & Model Switcher */}
        <div className="flex items-center space-x-2 mt-2 sm:mt-0">
          <span className="text-[#858B95] text-[11px] hidden md:inline">CHASSIS:</span>
          <button
            onClick={() => setActiveChassis('rb19')}
            className={`px-3 py-1 rounded-md text-[11px] font-bold transition-all cursor-pointer ${
              activeChassis === 'rb19'
                ? 'bg-[#E10600] text-white shadow-md shadow-red-950'
                : 'bg-[#181B21] text-[#858B95] hover:text-white'
            }`}
          >
            RB19 RED BULL RING
          </button>
          <button
            onClick={() => setActiveChassis('rb20')}
            className={`px-3 py-1 rounded-md text-[11px] font-bold transition-all cursor-pointer ${
              activeChassis === 'rb20'
                ? 'bg-[#E10600] text-white shadow-md shadow-red-950'
                : 'bg-[#181B21] text-[#858B95] hover:text-white'
            }`}
          >
            RB20 SHANGHAI
          </button>
        </div>
      </div>

      {/* Hero Photograph Container */}
      <div className="relative w-full aspect-[21/9] min-h-[340px] sm:min-h-[440px] max-h-[580px] bg-black overflow-hidden flex items-center justify-center">
        {/* Real Red Bull F1 Car Photography */}
        <img
          src={currentCarImage}
          alt="Oracle Red Bull Racing F1 Car on Track"
          className="w-full h-full object-cover object-center filter brightness-95 contrast-105 transition-all duration-700 group-hover:scale-[1.02]"
        />

        {/* Cinematic Vignette & Edge Blend Overlays */}
        <div className="absolute inset-0 bg-gradient-to-t from-[#090B10] via-transparent to-[#090B10]/40 pointer-events-none" />
        <div className="absolute inset-0 bg-gradient-to-r from-[#090B10]/80 via-transparent to-[#090B10]/80 pointer-events-none" />
        <div className="absolute inset-0 bg-radial from-transparent via-transparent to-[#08090B]/70 pointer-events-none" />

        {/* Reference Telemetry HUD Overlays (Visual Engineering Showcase) */}
        <div className="absolute inset-0 p-4 sm:p-8 flex flex-col justify-between pointer-events-none z-10">
          {/* Top HUD Badges */}
          <div className="flex justify-between items-start pointer-events-auto">
            <div className="p-3 rounded-xl bg-[#090B0E]/90 backdrop-blur-md border border-[#222630] space-y-1 shadow-lg max-w-[210px]">
              <div className="flex items-center justify-between text-[10px] font-mono text-[#858B95]">
                 <span>SPEED TRAP (ILLUSTRATIVE DEMO)</span>
                <Gauge className="w-3 h-3 text-[#E10600]" />
              </div>
              <div className="text-2xl font-display font-black text-white italic">
                344.8 <span className="text-xs font-mono font-normal text-[#858B95]">KM/H</span>
              </div>
              <div className="text-[9px] font-mono text-emerald-400">
                 PROVENANCE: ILLUSTRATIVE_DEMO · NOT MEASURED HERE
              </div>
            </div>

            <div className="p-3 rounded-xl bg-[#090B0E]/90 backdrop-blur-md border border-[#222630] space-y-1 shadow-lg max-w-[210px] text-right">
              <div className="flex items-center justify-between text-[10px] font-mono text-[#858B95]">
                <Activity className="w-3 h-3 text-amber-400" />
                 <span>RACE DELTA (ILLUSTRATIVE DEMO)</span>
              </div>
              <div className="text-2xl font-display font-black text-amber-400 italic">
                +14.8s
              </div>
              <div className="text-[9px] font-mono text-[#858B95]">
                GAP TO P2 // TARGET WINDOW L20
              </div>
            </div>
          </div>

          {/* Bottom HUD Badges */}
          <div className="flex flex-col sm:flex-row justify-between items-end gap-3 pointer-events-auto">
            <div className="p-3 rounded-xl bg-[#090B0E]/90 backdrop-blur-md border border-[#222630] space-y-1.5 shadow-lg">
              <div className="flex items-center space-x-2 text-[10px] font-mono text-[#858B95]">
                <Flame className="w-3 h-3 text-red-500" />
                 <span>TYRE BULK ENVELOPE (ILLUSTRATIVE DEMO)</span>
              </div>
              <div className="grid grid-cols-4 gap-3 text-center font-mono text-[11px]">
                <div className="bg-[#141720] px-2 py-1 rounded border border-[#222630]">
                  <span className="text-[#858B95] block text-[9px]">FL</span>
                  <span className="text-emerald-400 font-bold">102°C</span>
                </div>
                <div className="bg-[#141720] px-2 py-1 rounded border border-[#222630]">
                  <span className="text-[#858B95] block text-[9px]">FR</span>
                  <span className="text-amber-400 font-bold">107°C</span>
                </div>
                <div className="bg-[#141720] px-2 py-1 rounded border border-[#222630]">
                  <span className="text-[#858B95] block text-[9px]">RL</span>
                  <span className="text-emerald-400 font-bold">101°C</span>
                </div>
                <div className="bg-[#141720] px-2 py-1 rounded border border-[#222630]">
                  <span className="text-[#858B95] block text-[9px]">RR</span>
                  <span className="text-emerald-400 font-bold">104°C</span>
                </div>
              </div>
            </div>

            <div className="p-3 rounded-xl bg-[#090B0E]/90 backdrop-blur-md border border-[#222630] space-y-1 text-right shadow-lg">
              <span className="text-[10px] font-mono text-[#858B95] block">
                 DEGRADATION INDEX (ILLUSTRATIVE DEMO)
              </span>
              <span className="text-lg font-mono font-bold text-white">
                0.075 <span className="text-xs text-[#858B95]">s / lap</span>
              </span>
              <span className="text-[9px] font-mono text-emerald-400 block">
                 PROVENANCE: ILLUSTRATIVE_DEMO · NOT MEASURED HERE
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Telemetry Control Bar */}
      <div className="px-5 py-3.5 bg-[#0D0F14] border-t border-[#1C212A] flex flex-wrap items-center justify-between gap-3 text-xs font-mono text-[#858B95]">
        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-1.5">
            <span className="w-2 h-2 rounded-full bg-emerald-400" />
            <span className="text-white font-bold">NEWEY VENTURI UNDERFLOOR</span>
          </div>
          <span className="text-[#2B313D]">•</span>
          <span>HONDA RBPT 1.6L V6 TURBO</span>
          <span className="text-[#2B313D]">•</span>
          <span className="text-amber-400">CAR #1 (VER)</span>
        </div>

        {onLaunchSim && (
          <button
            onClick={onLaunchSim}
            className="flex items-center space-x-2 text-[#E10600] hover:text-[#FF3B30] font-bold tracking-wider cursor-pointer uppercase transition-colors"
          >
            <span>SIMULATE RED BULL STRATEGY</span>
            <ChevronRight className="w-3.5 h-3.5" />
          </button>
        )}
      </div>
    </div>
  );
};
