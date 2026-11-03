import React, { useState } from 'react';
import { Terminal } from 'lucide-react';

interface CommandOutput {
  command: string;
  lines: string[];
  status: 'valid' | 'warning' | 'info';
}

const PRESET_COMMANDS: Record<string, CommandOutput> = {
  simulate: {
    command: 'pitstrat simulate --driver=VER --circuit=bahrain --laps=57 --compounds=S,M,H',
    lines: [
      '[INIT] Loading verified chassis pace index: Oracle Red Bull Racing (RB19/20)',
      '[PHYSICS] Evaluating fuel burn mass effect: -0.033s / lap',
      '[TYRES] Applying Empirical Bayes shrinkage across 1,723 authentic stints',
      '[OPTIMIZER] 1-Stop: S (16) -> H (41) | Total: 1:33:45.2',
      '[OPTIMIZER] 2-Stop (RECOMMENDED): S (16) -> M (22) -> H (19) | Total: 1:33:28.4',
      '[REGULATION] Applying modeled FIA Article 30.5(m) rule PASSED: two distinct dry-compound specs (simulation constraint)',
      '[OPTIMALITY] Rank #1 Strategy Delta: 0.000s | Delta to 1-Stop: -16.8s | Coarse-to-Fine Lattice Optimum'
    ],
    status: 'valid'
  },
  undercut: {
    command: 'pitstrat undercut --gap=1.8s --target_lap=18 --outlap_delta=-1.2s',
    lines: [
      '[PARAM] Deficit to leader: 1.824s',
      '[BOX CALL] Box command issued on Lap 18',
      '[OUTLAP] Fresh C2 Hard compound tyre warm-up: Sector 1 (+0.4s), Sector 2 (-1.6s)',
      '[NET GAIN] Pit transit + stationary wheel change duration: 24.2s (2.8s stationary benchmark)',
      '[VERDICT] Rival stays out: Out-lap delta overcomes 1.8s gap by Lap 20 Turn 1',
      '[STATUS] UNDERCUT EVALUATION: Net Delta +0.94s (Kinematic Out-Lap Margin)'
    ],
    status: 'valid'
  },
  tyres: {
    command: 'pitstrat deg-curve --compound=C3 --track_temp=42C --circuit=bahrain',
    lines: [
      '[DATA] Querying 24-circuit empirical telemetry priors for Medium compound',
      '[THERMAL] High track temp condition detected (42.0°C)',
      '[WEAR RATE] Linear degradation slope: 0.045s / lap (Empirical Bayes baseline)',
      '[CLIFF] Non-linear thermal degradation inflection: Lap 23.4',
      '[WINDOW] Maximum stint recommendation before pace drop-off: 21 Laps'
    ],
    status: 'info'
  },
  fia_rules: {
    command: 'pitstrat check-rules --stints=SOFT,SOFT --weather=DRY',
    lines: [
      '[SPORTING CODE] Evaluating modeled FIA Sporting Regulations Article 30.5(m) two-compound rule (Independent Simulation, Not FIA Endorsed)',
      '[RULE REQUIREMENT] During dry races, each driver must use at least two different dry compounds',
      '[SUBMITTED] Stint 1: SOFT, Stint 2: SOFT',
      '[VIOLATION] Simulated candidate rejected: only one dry compound specification used throughout race distance',
      '[PENALTY EXTRAPOLATION] Under actual FIA Sporting Code rules this would trigger post-race penalties',
      '[FIX RECOMMENDATION] Replace Stint 2 with a second distinct dry compound to satisfy modeled Art. 30.5(m)'
    ],
    status: 'warning'
  }
};

export const TelemetryTerminal: React.FC = () => {
  const [activeKey, setActiveKey] = useState<string>('simulate');
  const [displayedLines, setDisplayedLines] = useState<string[]>(PRESET_COMMANDS.simulate.lines);

  const handleSelect = (key: string) => {
    setActiveKey(key);
    setDisplayedLines(PRESET_COMMANDS[key].lines);
  };

  const current = PRESET_COMMANDS[activeKey];

  return (
    <div className="rounded-3xl bg-[#090A0E] border border-[#222630] overflow-hidden shadow-2xl font-mono text-xs">
      {/* Terminal Top Window Bar */}
      <div className="flex items-center justify-between px-4 py-3 bg-[#0D0F15] border-b border-[#1C212A]">
        <div className="flex items-center space-x-2">
          <div className="w-3 h-3 rounded-full bg-[#E10600]/80" />
          <div className="w-3 h-3 rounded-full bg-amber-400/80" />
          <div className="w-3 h-3 rounded-full bg-emerald-400/80" />
          <span className="text-[11px] text-[#858B95] ml-2 font-bold flex items-center space-x-1.5">
            <Terminal className="w-3.5 h-3.5 text-[#E10600]" />
           <span>pitstrat-cli // illustrative output sandbox</span>
          </span>
        </div>

        <div className="flex items-center space-x-2 text-[10px] text-[#858B95]">
          <span className="px-2 py-0.5 rounded bg-[#141720] text-zinc-400 border border-[#222630]">
            ILLUSTRATIVE SIMULATION CONSOLE
          </span>
          <span className="w-2 h-2 rounded-full bg-emerald-400" />
        </div>
      </div>

      {/* Preset Command Selector Tabs */}
      <div className="flex flex-wrap items-center gap-2 p-3 bg-[#0B0D12] border-b border-[#181B22] text-[11px]">
        <span className="text-[#858B95] text-[10px] px-1">QUICK RUN:</span>
        <button
          onClick={() => handleSelect('simulate')}
          className={`px-3 py-1 rounded-lg font-bold transition-all cursor-pointer ${
            activeKey === 'simulate'
              ? 'bg-[#E10600] text-white shadow-md shadow-red-950'
              : 'bg-[#141720] text-[#858B95] hover:text-white'
          }`}
        >
          simulate race
        </button>
        <button
          onClick={() => handleSelect('undercut')}
          className={`px-3 py-1 rounded-lg font-bold transition-all cursor-pointer ${
            activeKey === 'undercut'
              ? 'bg-[#E10600] text-white shadow-md shadow-red-950'
              : 'bg-[#141720] text-[#858B95] hover:text-white'
          }`}
        >
          undercut delta
        </button>
        <button
          onClick={() => handleSelect('tyres')}
          className={`px-3 py-1 rounded-lg font-bold transition-all cursor-pointer ${
            activeKey === 'tyres'
              ? 'bg-[#E10600] text-white shadow-md shadow-red-950'
              : 'bg-[#141720] text-[#858B95] hover:text-white'
          }`}
        >
          tyre deg curve
        </button>
        <button
          onClick={() => handleSelect('fia_rules')}
          className={`px-3 py-1 rounded-lg font-bold transition-all cursor-pointer ${
            activeKey === 'fia_rules'
              ? 'bg-[#E10600] text-white shadow-md shadow-red-950'
              : 'bg-[#141720] text-[#858B95] hover:text-white'
          }`}
        >
          FIA art 30.5 test
        </button>
      </div>

      {/* Terminal Screen Body */}
      <div className="p-5 space-y-3 min-h-[220px] max-h-[340px] overflow-y-auto bg-[#07080B] text-slate-300">
        <div className="flex items-center space-x-2 text-emerald-400 font-bold">
          <span>user@pitwall:~$</span>
          <span className="text-white">{current.command}</span>
        </div>

        <div className="space-y-1.5 pt-1 text-[11px] leading-relaxed">
          {displayedLines.map((line, idx) => {
            const isWarning = line.includes('[VIOLATION]') || line.includes('[PENALTY');
            const isSuccess = line.includes('[RESULT]') || line.includes('[STATUS]') || line.includes('PASSED');
            const isOptimizer = line.includes('[OPTIMIZER]');
            return (
              <div
                key={idx}
                className={`flex items-start space-x-2 ${
                  isWarning
                    ? 'text-red-400'
                    : isSuccess
                    ? 'text-emerald-400 font-bold'
                    : isOptimizer
                    ? 'text-amber-300'
                    : 'text-[#858B95]'
                }`}
              >
                <span className="text-[#3A404E] select-none">{String(idx + 1).padStart(2, '0')}</span>
                <span>{line}</span>
              </div>
            );
          })}
        </div>

        <div className="pt-2 flex items-center space-x-2 text-[#5E646E] text-[10px]">
          <span className="w-2 h-3.5 bg-red-500 animate-pulse inline-block" />
           <span>illustrative output • commands are not executed by this display</span>
        </div>
      </div>
    </div>
  );
};
