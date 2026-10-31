import React from 'react';
import { ArrowUp, ArrowRight, Radio, ExternalLink, ShieldCheck, Cpu } from 'lucide-react';
import { TabKey } from './Navigation';

interface GlobalFooterProps {
  onNavigate?: (tab: TabKey) => void;
  apiOnline?: boolean;
}

export const GlobalFooter: React.FC<GlobalFooterProps> = ({
  onNavigate,
  apiOnline = true
}) => {
  const scrollToTop = () => {
    if (typeof window !== 'undefined') {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  return (
    <footer className="border-t border-[#1A1E26] bg-[#07080A] text-[#858B95] relative z-10">
      {/* Top Pre-Footer Bar: Quick Action & Back to Top */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 border-b border-[#151820] flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-center space-x-3">
          <div className="w-8 h-8 rounded-lg bg-[#E10600] flex items-center justify-center shadow-lg shadow-red-950/50">
            <span className="font-display font-black text-white text-base italic leading-none">P</span>
          </div>
          <div>
            <span className="font-display font-black text-lg tracking-tight text-white uppercase italic block">
              PITSTRAT<span className="text-[#E10600]">.AI</span>
            </span>
            <span className="text-[10px] font-mono tracking-widest text-[#5E646E] uppercase block">
              Autonomous F1 Race Strategy Intelligence
            </span>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          {onNavigate && (
            <button
              onClick={() => onNavigate('strategy_lab')}
              className="flex items-center space-x-2 bg-[#E10600] hover:bg-[#FF1801] text-white px-5 py-2.5 rounded-full text-xs font-bold uppercase tracking-wider transition-all duration-200 shadow-md shadow-red-950/60 cursor-pointer"
            >
              <span>ENTER PIT WALL</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          )}

          <button
            onClick={scrollToTop}
            aria-label="Back to top"
            className="flex items-center space-x-1.5 bg-[#111318] hover:bg-[#181B21] text-[#A0A6B2] hover:text-white border border-[#222630] px-4 py-2.5 rounded-full text-xs font-mono transition-all cursor-pointer"
          >
            <span>TOP</span>
            <ArrowUp className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Main 4-Column Structured Directory */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-14">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-10">
          {/* Column 1: Platform Modules */}
          <div className="space-y-4">
            <div className="text-white text-xs font-mono font-bold tracking-wider uppercase flex items-center space-x-2">
              <span className="w-1.5 h-1.5 rounded-full bg-[#E10600]" />
              <span>01 // PLATFORM</span>
            </div>
            <ul className="space-y-2.5 text-xs font-mono">
              <li>
                <button
                  onClick={() => onNavigate?.('strategy_lab')}
                  className="hover:text-white transition-colors cursor-pointer text-left block"
                >
                  Strategy Lab (Pit Wall)
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigate?.('tyre_analysis')}
                  className="hover:text-white transition-colors cursor-pointer text-left block"
                >
                  Tyre Degradation Curves
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigate?.('timeline')}
                  className="hover:text-white transition-colors cursor-pointer text-left block"
                >
                  Multi-Stint Race Timeline
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigate?.('dashboard')}
                  className="hover:text-white transition-colors cursor-pointer text-left block"
                >
                  Telemetry Overview Hub
                </button>
              </li>
            </ul>
          </div>

          {/* Column 2: Engineering & ML */}
          <div className="space-y-4">
            <div className="text-white text-xs font-mono font-bold tracking-wider uppercase flex items-center space-x-2">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />
              <span>02 // MODELS & PHYSICS</span>
            </div>
            <ul className="space-y-2.5 text-xs font-mono">
              <li>
                <button
                  onClick={() => onNavigate?.('evaluation')}
                  className="hover:text-white transition-colors cursor-pointer text-left block"
                >
                  Lap-Time Model Validation
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigate?.('evaluation')}
                  className="hover:text-white transition-colors cursor-pointer text-left block"
                >
                  Empirical Bayes Shrinkage
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigate?.('strategy_lab')}
                  className="hover:text-white transition-colors cursor-pointer text-left block"
                >
                  Safety Car & VSC Dynamics
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigate?.('strategy_lab')}
                  className="hover:text-white transition-colors cursor-pointer text-left block"
                >
                  Pit Lane Transit Benchmark
                </button>
              </li>
            </ul>
          </div>

          {/* Column 3: Data & Historical */}
          <div className="space-y-4">
            <div className="text-white text-xs font-mono font-bold tracking-wider uppercase flex items-center space-x-2">
              <span className="w-1.5 h-1.5 rounded-full bg-cyan-400" />
              <span>03 // ARCHIVE & ETL</span>
            </div>
            <ul className="space-y-2.5 text-xs font-mono">
              <li>
                <button
                  onClick={() => onNavigate?.('explorer')}
                  className="hover:text-white transition-colors cursor-pointer text-left block"
                >
                  Historical Grand Prix Archive
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigate?.('data_centre')}
                  className="hover:text-white transition-colors cursor-pointer text-left block"
                >
                  FastF1 & OpenF1 Data Pipeline
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigate?.('settings')}
                  className="hover:text-white transition-colors cursor-pointer text-left block"
                >
                  Cloud API Endpoint Configuration
                </button>
              </li>
              <li className="text-[11px] text-[#5E646E] pt-1">
                ✓ FIA Sporting Reg. Art. 30.5
              </li>
            </ul>
          </div>

          {/* Column 4: Infrastructure & Cloud */}
          <div className="space-y-4">
            <div className="text-white text-xs font-mono font-bold tracking-wider uppercase flex items-center space-x-2">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
              <span>04 // CLOUD ARCHITECTURE</span>
            </div>
            <div className="p-4 rounded-xl bg-[#0D0F14] border border-[#1A1E26] space-y-2 text-xs font-mono">
              <div className="flex items-center justify-between">
                <span className="text-[#858B95]">DEPLOYMENT:</span>
                <span className="text-emerald-400 font-bold">Zoho Catalyst</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[#858B95]">APPSAIL STATUS:</span>
                <span className="inline-flex items-center space-x-1.5 text-white">
                  <span className={`w-2 h-2 rounded-full ${apiOnline ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'}`} />
                  <span>{apiOnline ? 'Connected' : 'Standalone'}</span>
                </span>
              </div>
              <div className="flex items-center justify-between border-t border-[#181C24] pt-2 text-[10px] text-[#5E646E]">
                <span>WEB CLIENT:</span>
                <span>/app/index.html</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Legal & Independence Bar */}
      <div className="border-t border-[#151820] bg-[#050608] py-6 px-4 sm:px-6">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4 text-[11px] font-mono text-[#5E646E]">
          <div>
            © 2026 PITSTRAT.AI. All simulation models and algorithms developed independently.
          </div>
          <div className="max-w-2xl text-center md:text-right leading-relaxed">
            Independent motorsport research tool. Not affiliated with, endorsed by, or associated with Formula 1, the FIA, or Formula One Licensing B.V.
          </div>
        </div>
      </div>
    </footer>
  );
};
