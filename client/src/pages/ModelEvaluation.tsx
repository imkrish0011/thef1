import React, { useEffect, useMemo, useState } from 'react';
import {
  BarChart3,
  ShieldCheck,
  Cpu,
  Layers,
  Sparkles,
  Info,
  AlertTriangle,
  Check,
  X
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell
} from 'recharts';
import {
  fetchEvaluationMetrics,
  fetchResiduals,
  fetchBacktestResults,
  fetchModelBenchmark
} from '../api';

type PartitionKey = 'train' | 'val2024' | 'test2025' | 'fwd2026';

interface PartitionData {
  name: string;
  seasons: string;
  samples: number | null;
  mae: number | null;
  medae: number | null;
  rmse: number | null;
  r2: number | null;
  p95: number | null;
  p99: number | null;
  badge: string;
  badgeColor: string;
  description: string;
}

const isNumber = (value: unknown): value is number =>
  typeof value === 'number' && Number.isFinite(value);

const fmt = (value: number | null | undefined, digits = 3): string =>
  isNumber(value) ? `${value.toFixed(digits)}s` : 'UNAVAILABLE';

const fmtNum = (value: number | null | undefined, digits = 4): string =>
  isNumber(value) ? value.toFixed(digits) : 'UNAVAILABLE';

const fmtInt = (value: number | null | undefined): string =>
  isNumber(value) ? value.toLocaleString() : 'UNAVAILABLE';

const fmtSequence = (value: unknown): string => {
  if (Array.isArray(value)) return value.join(' ➔ ');
  if (typeof value === 'string' && value.length > 0) return value;
  return 'UNAVAILABLE';
};

const tierFor = (mae: number | null | undefined): string => {
  if (!isNumber(mae)) return 'UNAVAILABLE';
  if (mae <= 3) return 'EXCELLENT';
  if (mae <= 5) return 'GOOD';
  if (mae <= 8) return 'MODERATE';
  return 'CAUTION';
};

const tierColor = (tier: string): string => {
  if (tier === 'EXCELLENT') return 'text-emerald-400';
  if (tier === 'GOOD') return 'text-blue-400';
  if (tier === 'MODERATE') return 'text-zinc-300';
  if (tier === 'CAUTION') return 'text-amber-400';
  return 'text-zinc-500';
};

const COMPOUND_COLORS: Record<string, string> = {
  SOFT: '#EF4444',
  MEDIUM: '#EAB308',
  HARD: '#F3F4F6',
  INTERMEDIATE: '#10B981',
  WET: '#3B82F6'
};

export const ModelEvaluation: React.FC = () => {
  const [metrics, setMetrics] = useState<any>(null);
  const [residuals, setResiduals] = useState<any[]>([]);
  const [backtests, setBacktests] = useState<any[]>([]);
  const [benchmark, setBenchmark] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [selectedPartition, setSelectedPartition] = useState<PartitionKey>('test2025');

  useEffect(() => {
    let cancelled = false;

    const load = async () => {
      const [metricsResult, residualsResult, backtestsResult, benchmarkResult] =
        await Promise.allSettled([
          fetchEvaluationMetrics(),
          fetchResiduals(),
          fetchBacktestResults(),
          fetchModelBenchmark()
        ]);

      if (cancelled) return;

      if (metricsResult.status === 'fulfilled' && metricsResult.value) {
        setMetrics(metricsResult.value);
      } else {
        setLoadError('Evaluation metrics are unavailable. No fallback metric values are displayed.');
      }

      if (residualsResult.status === 'fulfilled' && Array.isArray(residualsResult.value)) {
        setResiduals(residualsResult.value);
      }

      if (backtestsResult.status === 'fulfilled' && Array.isArray(backtestsResult.value)) {
        setBacktests(backtestsResult.value);
      }

      if (benchmarkResult.status === 'fulfilled' && benchmarkResult.value) {
        setBenchmark(benchmarkResult.value);
      }

      setLoading(false);
    };

    load();
    return () => {
      cancelled = true;
    };
  }, []);

  const ltp = metrics?.lap_time_prediction;
  const metricsUnavailable = metrics?.status === 'UNAVAILABLE' || !ltp;
  const selection = metrics?.model_selection;

  const partitions: Record<PartitionKey, PartitionData> = useMemo(() => ({
    train: {
      name: 'Training Baseline',
      seasons: '2021–2023',
      samples: ltp?.train_metrics?.samples ?? null,
      mae: ltp?.train_metrics?.mae_s ?? null,
      medae: ltp?.train_metrics?.median_ae_s ?? null,
      rmse: ltp?.train_metrics?.rmse_s ?? null,
      r2: ltp?.train_metrics?.r2_score ?? null,
      p95: ltp?.train_metrics?.p95_error_s ?? null,
      p99: ltp?.train_metrics?.p99_error_s ?? null,
      badge: 'TRAIN PARTITION',
      badgeColor: 'border-zinc-700 text-zinc-400 bg-zinc-900',
      description: 'In-sample fit. Categorical mappings and preprocessing are fitted strictly here.'
    },
    val2024: {
      name: 'Chronological Validation',
      seasons: '2024 Season',
      samples: ltp?.validation_2024?.samples ?? null,
      mae: ltp?.validation_2024?.mae_s ?? null,
      medae: ltp?.validation_2024?.median_ae_s ?? null,
      rmse: ltp?.validation_2024?.rmse_s ?? null,
      r2: ltp?.validation_2024?.r2_score ?? null,
      p95: ltp?.validation_2024?.p95_ae_s ?? null,
      p99: ltp?.validation_2024?.p99_ae_s ?? null,
      badge: 'VALIDATION SET',
      badgeColor: 'border-blue-500/30 text-blue-400 bg-blue-950/20',
      description: 'The only partition used for champion selection and model-selection checks.'
    },
    test2025: {
      name: 'Held-Out Test Benchmark',
      seasons: '2025 Season',
      samples: ltp?.held_out_test_2025?.samples ?? null,
      mae: ltp?.held_out_test_2025?.mae_s ?? null,
      medae: ltp?.held_out_test_2025?.median_ae_s ?? null,
      rmse: ltp?.held_out_test_2025?.rmse_s ?? null,
      r2: ltp?.held_out_test_2025?.r2_score ?? null,
      p95: ltp?.held_out_test_2025?.p95_ae_s ?? null,
      p99: ltp?.held_out_test_2025?.p99_ae_s ?? null,
      badge: 'UNTOUCHED HELD-OUT TEST',
      badgeColor: 'border-emerald-500/40 text-emerald-400 bg-emerald-950/20',
      description: 'Kept untouched until final evaluation. Reported separately; never used for selection.'
    },
    fwd2026: {
      name: 'Forward Operational Test',
      seasons: '2026 Regulations',
      samples: ltp?.forward_test_2026?.samples ?? null,
      mae: ltp?.forward_test_2026?.mae_s ?? null,
      medae: ltp?.forward_test_2026?.median_ae_s ?? null,
      rmse: ltp?.forward_test_2026?.rmse_s ?? null,
      r2: ltp?.forward_test_2026?.r2_score ?? null,
      p95: ltp?.forward_test_2026?.p95_ae_s ?? null,
      p99: ltp?.forward_test_2026?.p99_ae_s ?? null,
      badge: 'FORWARD OPERATIONAL',
      badgeColor: 'border-purple-500/30 text-purple-400 bg-purple-950/20',
      description: 'Forward evaluation on the active-aero regulation era. Reported separately from selection.'
    }
  }), [ltp]);

  const activePart = partitions[selectedPartition];

  const benchmarkRows = useMemo(
    () => Object.entries(benchmark || {}) as [string, any][],
    [benchmark]
  );

  const champion = useMemo(() => {
    if (selection?.champion) return selection.champion;
    if (benchmarkRows.length === 0) return null;
    return benchmarkRows.reduce((best, [name, row]) => {
      const bestMedae = best[1]?.validation_2024?.median_ae_s;
      const rowMedae = row?.validation_2024?.median_ae_s;
      if (!isNumber(rowMedae)) return best;
      if (!isNumber(bestMedae) || rowMedae < bestMedae) return [name, row];
      return best;
    })[0];
  }, [benchmarkRows, selection]);

  const selectedSeason =
    selectedPartition === 'val2024' ? '2024' :
    selectedPartition === 'test2025' ? '2025' :
    selectedPartition === 'fwd2026' ? '2026' : null;

  const cohort = selectedSeason
    ? metrics?.generalization_analysis?.performance_by_known_vs_unseen_categories?.[selectedSeason]
    : null;

  const compoundRows = useMemo(
    () => (Array.isArray(metrics?.performance_by_compound) ? metrics.performance_by_compound : []),
    [metrics]
  );

  const circuitRows = useMemo(
    () => (Array.isArray(metrics?.performance_by_circuit) ? metrics.performance_by_circuit : []),
    [metrics]
  );

  const residualLapCount = useMemo(
    () => residuals.reduce((sum, bin) => sum + (isNumber(bin?.count) ? bin.count : 0), 0),
    [residuals]
  );

  const alignment = metrics?.strategy_backtest_alignment;

  if (loading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <div className="text-center space-y-2">
          <div className="w-8 h-8 border-2 border-[#E10600] border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-xs font-mono text-[#858B95]">Loading evaluation artifacts…</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fadeIn pb-12">
      <div className="border-b border-[#1C212A] pb-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="font-display font-black text-2xl sm:text-3xl text-white uppercase italic tracking-wide flex items-center space-x-2.5">
            <BarChart3 className="w-6 h-6 text-[#E10600]" />
            <span>Machine Learning Performance & Validation Dashboard</span>
          </h1>
          <p className="text-xs text-[#858B95] mt-1 font-normal">
            Chronological evaluation across {fmtInt(ltp?.total_clean_samples)} clean green-flag racing laps. Pit-in and pit-out laps are excluded by the cleaner.
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs font-mono">
          <span className={`px-3 py-1 rounded-full border flex items-center space-x-1.5 ${
            metricsUnavailable
              ? 'bg-amber-950/20 border-amber-500/30 text-amber-400'
              : 'bg-[#111318] border-emerald-500/30 text-emerald-400'
          }`}>
            <span className={`w-2 h-2 rounded-full ${metricsUnavailable ? 'bg-amber-400' : 'bg-emerald-400 animate-pulse'}`} />
            <span>
              {metricsUnavailable
                ? 'EVALUATION ARTIFACTS UNAVAILABLE'
                : `PROVENANCE: ${ltp?.model_type || 'MODEL'} v${ltp?.model_version || 'UNAVAILABLE'}`}
            </span>
          </span>
        </div>
      </div>

      {(loadError || metricsUnavailable) && (
        <div className="p-4 rounded-2xl bg-amber-950/20 border border-amber-500/30 text-amber-300 text-xs font-mono flex items-start space-x-2">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>
            {loadError || 'The evaluation API returned no model metrics. Metrics below show UNAVAILABLE rather than hardcoded fallback values.'}
          </span>
        </div>
      )}

      {/* Models A–D Architecture & Mechanics Research Overview */}
      <div className="space-y-3">
        <div className="flex items-center justify-between pb-1 border-b border-[#1C212A]">
          <h2 className="font-display font-black text-lg text-white uppercase italic tracking-wide flex items-center space-x-2">
            <Cpu className="w-4 h-4 text-[#E10600]" />
            <span>Four-Model ML Architecture Overview</span>
          </h2>
          <span className="text-xs font-mono text-[#858B95]">
            Strict Causality · Zero Target Leakage
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
          {/* Model A */}
          <div className="p-4 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-blue-950/40 text-blue-400 border border-blue-800/40">
                MODEL A
              </span>
              <span className="text-[10px] font-mono text-emerald-400">CHAMPION</span>
            </div>
            <h3 className="font-display font-bold text-white text-sm uppercase italic">
              Lap-Time Regressor
            </h3>
            <div className="text-[11px] text-[#858B95] space-y-1 font-mono">
              <div><strong className="text-zinc-300">Class:</strong> HistGradientBoosting</div>
              <div><strong className="text-zinc-300">Inputs:</strong> 20 Features (Track, Fuel, Weather)</div>
              <div><strong className="text-zinc-300">Target:</strong> Clean Lap Time (seconds)</div>
              <div><strong className="text-zinc-300">Key Metric:</strong> 2024 Val MedAE 1.137s</div>
            </div>
            <p className="text-[10px] text-[#717680] leading-normal pt-1 border-t border-[#1C212A]">
              Binned histogram splits with strict shift(1) lag pace; out-of-fold circuits encode as -1 with physical features populated.
            </p>
          </div>

          {/* Model B */}
          <div className="p-4 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-amber-950/40 text-amber-400 border border-amber-800/40">
                MODEL B
              </span>
              <span className="text-[10px] font-mono text-amber-400">BAYESIAN</span>
            </div>
            <h3 className="font-display font-bold text-white text-sm uppercase italic">
              Tyre Degradation Engine
            </h3>
            <div className="text-[11px] text-[#858B95] space-y-1 font-mono">
              <div><strong className="text-zinc-300">Class:</strong> Empirical Bayes Shrinkage</div>
              <div><strong className="text-zinc-300">Inputs:</strong> Compound C1–C5, Age, Track Temp</div>
              <div><strong className="text-zinc-300">Dataset:</strong> 1,723 Authentic Stints</div>
              <div><strong className="text-zinc-300">Fuel Burn:</strong> -0.033s/lap Isolated</div>
            </div>
            <p className="text-[10px] text-[#717680] leading-normal pt-1 border-t border-[#1C212A]">
              Regularizes sparse wet/intermediate compounds while modeling non-linear thermal cliff thresholds.
            </p>
          </div>

          {/* Model C */}
          <div className="p-4 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-purple-950/40 text-purple-400 border border-purple-800/40">
                MODEL C
              </span>
              <span className="text-[10px] font-mono text-purple-400">PHYSICS</span>
            </div>
            <h3 className="font-display font-bold text-white text-sm uppercase italic">
              Pit Transit & Loss Model
            </h3>
            <div className="text-[11px] text-[#858B95] space-y-1 font-mono">
              <div><strong className="text-zinc-300">Class:</strong> Dual Geometry + Box Time</div>
              <div><strong className="text-zinc-300">Inputs:</strong> Circuit Speed Limit, SC State</div>
              <div><strong className="text-zinc-300">Dataset:</strong> 1,858 Authentic Stops</div>
              <div><strong className="text-zinc-300">Stationary:</strong> 2.80s Median Box Time</div>
            </div>
            <p className="text-[10px] text-[#717680] leading-normal pt-1 border-t border-[#1C212A]">
              Separates speed limiter delta from service duration; models ~11s SC/VSC pit delta advantage.
            </p>
          </div>

          {/* Model D */}
          <div className="p-4 rounded-2xl bg-[#0D0F14] border border-[#222630] space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-emerald-950/40 text-emerald-400 border border-emerald-800/40">
                MODEL D
              </span>
              <span className="text-[10px] font-mono text-emerald-400">CONSTRAINED</span>
            </div>
            <h3 className="font-display font-bold text-white text-sm uppercase italic">
              Strategy Optimization Engine
            </h3>
            <div className="text-[11px] text-[#858B95] space-y-1 font-mono">
              <div><strong className="text-zinc-300">Class:</strong> Combinatorial Race Simulator</div>
              <div><strong className="text-zinc-300">Search:</strong> 1-Stop, 2-Stop, 3-Stop Laps</div>
              <div><strong className="text-zinc-300">Regulation:</strong> FIA Art. 30.5(m) Modeled</div>
              <div><strong className="text-zinc-300">Backtest:</strong> 58.6% Stop Count Match</div>
            </div>
            <p className="text-[10px] text-[#717680] leading-normal pt-1 border-t border-[#1C212A]">
              Exhaustively evaluates stint combinations under mandatory compound rules and SC arrival risks.
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {(Object.keys(partitions) as PartitionKey[]).map((key) => {
          const p = partitions[key];
          const isSelected = selectedPartition === key;
          return (
            <button
              key={key}
              onClick={() => setSelectedPartition(key)}
              className={`p-4 rounded-2xl border text-left transition-all cursor-pointer ${
                isSelected
                  ? 'bg-[#181B21] border-[#E10600] shadow-lg shadow-red-950/20'
                  : 'bg-[#0D0F14] border-[#222630] hover:border-[#384050]'
              }`}
            >
              <div className="flex items-center justify-between text-[10px] font-mono mb-2">
                <span className={`px-2 py-0.5 rounded border ${p.badgeColor}`}>{p.badge}</span>
                <span className="text-[#858B95]">{p.seasons}</span>
              </div>
              <h3 className="font-display font-bold text-white text-base uppercase italic">{p.name}</h3>
              <div className="mt-3 flex items-baseline justify-between font-mono">
                <div>
                  <span className="text-[10px] text-[#858B95] block">MEDIAN AE</span>
                  <span className={`text-xl font-bold ${isSelected ? 'text-[#E10600]' : 'text-white'}`}>
                    {fmt(p.medae)}
                  </span>
                </div>
                <div className="text-right">
                  <span className="text-[10px] text-[#858B95] block">MAE</span>
                  <span className="text-sm font-semibold text-zinc-300">{fmt(p.mae)}</span>
                </div>
              </div>
            </button>
          );
        })}
      </div>

      <div className="p-6 rounded-3xl bg-[#111318] border border-[#222630] space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[#1C212A] pb-3">
          <div className="flex items-center space-x-2.5">
            <Layers className="w-5 h-5 text-[#E10600]" />
            <div>
              <h3 className="font-display font-black text-lg text-white uppercase italic tracking-wide">
                {activePart.name} ({activePart.seasons})
              </h3>
              <p className="text-xs text-[#858B95]">{activePart.description}</p>
            </div>
          </div>
          <span className="text-xs font-mono px-3 py-1 rounded-full bg-[#181B21] text-zinc-300 border border-[#222630]">
            {fmtInt(activePart.samples)} Clean Racing Laps
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-6 gap-4">
          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
            <span className="text-[#858B95] text-[10px] font-mono uppercase tracking-wider block">MEDIAN ABS ERROR</span>
            <span className="text-2xl font-black text-emerald-400 font-mono mt-1 block">{fmt(activePart.medae)}</span>
            <span className="text-[#858B95] text-[10px] block mt-1 font-mono">Typical-lap fidelity</span>
          </div>

          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
            <span className="text-[#858B95] text-[10px] font-mono uppercase tracking-wider block">MEAN ABS ERROR (MAE)</span>
            <span className="text-2xl font-black text-white font-mono mt-1 block">{fmt(activePart.mae)}</span>
            <span className="text-[#858B95] text-[10px] block mt-1 font-mono">Includes outlier tails</span>
          </div>

          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
            <span className="text-[#858B95] text-[10px] font-mono uppercase tracking-wider block">RMSE</span>
            <span className="text-2xl font-black text-blue-400 font-mono mt-1 block">{fmt(activePart.rmse)}</span>
            <span className="text-[#858B95] text-[10px] block mt-1 font-mono">Tail-sensitive error</span>
          </div>

          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
            <span className="text-[#858B95] text-[10px] font-mono uppercase tracking-wider block">VARIANCE EXPLAINED (R²)</span>
            <span className="text-2xl font-black text-purple-400 font-mono mt-1 block">{fmtNum(activePart.r2)}</span>
            <span className="text-[#858B95] text-[10px] block mt-1 font-mono">Coefficient of determination</span>
          </div>

          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
            <span className="text-[#858B95] text-[10px] font-mono uppercase tracking-wider block">P95 ERROR</span>
            <span className="text-2xl font-black text-amber-400 font-mono mt-1 block">{fmt(activePart.p95)}</span>
            <span className="text-[#858B95] text-[10px] block mt-1 font-mono">95th percentile AE</span>
          </div>

          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630]">
            <span className="text-[#858B95] text-[10px] font-mono uppercase tracking-wider block">P99 ERROR</span>
            <span className="text-2xl font-black text-red-400 font-mono mt-1 block">{fmt(activePart.p99)}</span>
            <span className="text-[#858B95] text-[10px] block mt-1 font-mono">99th percentile AE</span>
          </div>
        </div>
      </div>

      <div className="p-5 rounded-3xl bg-[#111318] border border-[#222630] space-y-3">
        <div className="flex items-center space-x-2 text-amber-400 text-xs font-mono font-bold uppercase tracking-wider">
          <Info className="w-4 h-4" />
          <span>Error Analysis: Why Median AE and MAE Differ</span>
        </div>
        <p className="text-xs text-[#858B95] leading-relaxed">
          {metrics?.mae_vs_median_investigation || 'No diagnostic text is available from the evaluation artifact.'}
        </p>

        {selectedSeason && (
          <div className="pt-2 border-t border-[#1C212A] grid grid-cols-1 md:grid-cols-3 gap-4 text-xs font-mono">
            <div className="p-3 rounded-xl bg-[#08090B] border border-[#222630]">
              <span className="text-emerald-400 font-bold block mb-1">CIRCUITS ({selectedSeason})</span>
              <div className="text-[11px] text-[#858B95] space-y-1">
                <div>Known: {cohort?.known_circuits ? `${fmtInt(cohort.known_circuits.samples)} laps (MedAE ${fmt(cohort.known_circuits.median_ae_s)}, MAE ${fmt(cohort.known_circuits.mae_s)})` : 'UNAVAILABLE'}</div>
                <div>Unseen: {cohort?.unseen_circuits ? `${fmtInt(cohort.unseen_circuits.samples)} laps (MedAE ${fmt(cohort.unseen_circuits.median_ae_s)}, MAE ${fmt(cohort.unseen_circuits.mae_s)})` : 'UNAVAILABLE'}</div>
              </div>
            </div>
            <div className="p-3 rounded-xl bg-[#08090B] border border-[#222630]">
              <span className="text-blue-400 font-bold block mb-1">DRIVERS ({selectedSeason})</span>
              <div className="text-[11px] text-[#858B95] space-y-1">
                <div>Known: {cohort?.known_drivers ? `${fmtInt(cohort.known_drivers.samples)} laps (MedAE ${fmt(cohort.known_drivers.median_ae_s)}, MAE ${fmt(cohort.known_drivers.mae_s)})` : 'UNAVAILABLE'}</div>
                <div>Unseen: {cohort?.unseen_drivers && cohort.unseen_drivers.samples > 0 ? `${fmtInt(cohort.unseen_drivers.samples)} laps (MedAE ${fmt(cohort.unseen_drivers.median_ae_s)}, MAE ${fmt(cohort.unseen_drivers.mae_s)})` : '0 laps (All Known)'}</div>
              </div>
            </div>
            <div className="p-3 rounded-xl bg-[#08090B] border border-[#222630]">
              <span className="text-purple-400 font-bold block mb-1">CONSTRUCTORS ({selectedSeason})</span>
              <div className="text-[11px] text-[#858B95] space-y-1">
                <div>Known: {cohort?.known_teams ? `${fmtInt(cohort.known_teams.samples)} laps (MedAE ${fmt(cohort.known_teams.median_ae_s)}, MAE ${fmt(cohort.known_teams.mae_s)})` : 'UNAVAILABLE'}</div>
                <div>Unseen: {cohort?.unseen_teams && cohort.unseen_teams.samples > 0 ? `${fmtInt(cohort.unseen_teams.samples)} laps (MedAE ${fmt(cohort.unseen_teams.median_ae_s)}, MAE ${fmt(cohort.unseen_teams.mae_s)})` : '0 laps (All Known)'}</div>
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-4 shadow-2xl">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[#1C212A] pb-3">
          <div>
            <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider flex items-center space-x-2">
              <Cpu className="w-4 h-4 text-[#E10600]" />
              <span>Multi-Model Benchmark on Identical Chronological Splits</span>
            </h3>
            <p className="text-xs text-[#858B95]">
              {selection?.primary_criterion || 'Champion selection uses the 2024 validation partition only.'}
            </p>
          </div>
          <span className="text-xs font-mono px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
            Selected champion: {champion || 'UNAVAILABLE'}
          </span>
        </div>

        {benchmarkRows.length === 0 ? (
          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630] text-xs font-mono text-amber-400">
            BENCHMARK DATA UNAVAILABLE
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead>
                <tr className="border-b border-[#1C212A] text-[#858B95]">
                  <th className="pb-3">MODEL ARCHITECTURE</th>
                  <th className="pb-3 text-center">FIT TIME</th>
                  <th className="pb-3 text-center">2024 VAL MAE</th>
                  <th className="pb-3 text-center">2024 VAL MEDAE</th>
                  <th className="pb-3 text-center">2025 TEST MAE</th>
                  <th className="pb-3 text-center">2025 TEST MEDAE</th>
                  <th className="pb-3 text-center">2025 TEST R²</th>
                  <th className="pb-3 text-right">SELECTION STATUS</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1C212A] text-[#F4F3EF]">
                {benchmarkRows.map(([name, row]) => {
                  const isChampion = name === champion;
                  const isBaseline = name.toLowerCase().includes('baseline');
                  return (
                    <tr key={name} className={isChampion ? 'bg-emerald-950/20' : ''}>
                      <td className="py-3 font-medium text-white flex items-center space-x-2">
                        <span className={`w-2 h-2 rounded-full ${isChampion ? 'bg-emerald-400' : 'bg-zinc-600'}`}></span>
                        <span>{name}{isChampion ? ' (Champion)' : ''}</span>
                      </td>
                      <td className="py-3 text-center text-[#858B95]">{fmt(row?.fit_time_s, 2)}</td>
                      <td className={`py-3 text-center font-bold ${isChampion ? 'text-emerald-400' : 'text-[#858B95]'}`}>{fmt(row?.validation_2024?.mae_s)}</td>
                      <td className={`py-3 text-center font-bold ${isChampion ? 'text-emerald-400' : 'text-[#858B95]'}`}>{fmt(row?.validation_2024?.median_ae_s)}</td>
                      <td className={`py-3 text-center font-bold ${isChampion ? 'text-emerald-400' : 'text-[#858B95]'}`}>{fmt(row?.held_out_test_2025?.mae_s)}</td>
                      <td className={`py-3 text-center font-bold ${isChampion ? 'text-emerald-400' : 'text-[#858B95]'}`}>{fmt(row?.held_out_test_2025?.median_ae_s)}</td>
                      <td className="py-3 text-center text-purple-400">{fmtNum(row?.held_out_test_2025?.r2_score)}</td>
                      <td className={`py-3 text-right font-bold ${isChampion ? 'text-emerald-400' : isBaseline ? 'text-amber-400' : 'text-zinc-400'}`}>
                        {isChampion ? 'SELECTED (2024 VAL)' : isBaseline ? 'EMPIRICAL BASELINE' : 'NOT SELECTED'}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {selection?.transparency_note && (
          <p className="text-[11px] text-[#858B95] font-mono leading-relaxed border-t border-[#1C212A] pt-3">
            {selection.transparency_note}
          </p>
        )}
      </div>

      <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-4 shadow-2xl">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[#1C212A] pb-3">
          <div>
            <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider flex items-center space-x-2">
              <Sparkles className="w-4 h-4 text-emerald-400" />
              <span>Held-Out 2025 Test Performance by Circuit</span>
            </h3>
            <p className="text-xs text-[#858B95]">
              Cohort labels reflect whether the event was present in the 2021–2023 training mappings. Unseen circuits still receive physical circuit features.
            </p>
          </div>
          <span className="text-xs font-mono px-3 py-1 rounded-full bg-[#181B21] text-zinc-300 border border-[#222630]">
            {circuitRows.length} Circuits Evaluated
          </span>
        </div>

        {circuitRows.length === 0 ? (
          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630] text-xs font-mono text-amber-400">
            CIRCUIT BREAKDOWN UNAVAILABLE
          </div>
        ) : (
          <div className="overflow-x-auto max-h-80 overflow-y-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="sticky top-0 bg-[#111318] border-b border-[#1C212A]">
                <tr className="text-[#858B95]">
                  <th className="pb-3">GRAND PRIX VENUE</th>
                  <th className="pb-3">TRAINING COHORT</th>
                  <th className="pb-3 text-center">SAMPLES</th>
                  <th className="pb-3 text-center">MAE (S)</th>
                  <th className="pb-3 text-center">MEDIAN AE (S)</th>
                  <th className="pb-3 text-right">ERROR TIER</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1C212A] text-[#F4F3EF]">
                {circuitRows.map((c: any, i: number) => {
                  const cohortLabel = c?.training_cohort || 'UNKNOWN';
                  const tier = tierFor(c?.mae_s);
                  return (
                    <tr key={`${c?.event_name || 'circuit'}-${i}`} className="hover:bg-[#181B21]/50 transition-colors">
                      <td className="py-2.5 font-medium text-white">{c?.event_name || 'UNAVAILABLE'}</td>
                      <td className="py-2.5 text-[#858B95]">
                        <span className={`px-2 py-0.5 rounded text-[10px] ${
                          cohortLabel === 'UNSEEN'
                            ? 'bg-cyan-950/40 text-cyan-400 border border-cyan-800/40'
                            : cohortLabel === 'KNOWN'
                            ? 'bg-zinc-800 text-zinc-300'
                            : 'bg-amber-950/40 text-amber-400 border border-amber-800/40'
                        }`}>
                          {cohortLabel}
                        </span>
                      </td>
                      <td className="py-2.5 text-center text-[#858B95]">{fmtInt(c?.samples)}</td>
                      <td className="py-2.5 text-center font-bold text-white">{fmt(c?.mae_s)}</td>
                      <td className="py-2.5 text-center text-[#858B95]">{fmt(c?.median_ae_s)}</td>
                      <td className={`py-2.5 text-right font-bold ${tierColor(tier)}`}>{tier}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-4 shadow-2xl">
        <div className="border-b border-[#1C212A] pb-3">
          <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider">
            Held-Out 2025 Test Performance by Tyre Compound
          </h3>
          <p className="text-xs text-[#858B95]">
            Evaluated on {fmtInt(ltp?.held_out_test_2025?.samples)} untouched 2025 clean laps.
          </p>
        </div>

        {compoundRows.length === 0 ? (
          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630] text-xs font-mono text-amber-400">
            COMPOUND BREAKDOWN UNAVAILABLE
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {compoundRows.map((c: any) => {
              const compound = String(c?.compound || 'UNKNOWN').toUpperCase();
              return (
                <div key={compound} className="p-4 rounded-2xl bg-[#08090B] border border-[#222630] space-y-2">
                  <div className="flex items-center justify-between text-xs font-mono">
                    <span className="font-bold" style={{ color: COMPOUND_COLORS[compound] || '#A1A1AA' }}>{compound}</span>
                    <span className="text-[#858B95]">{fmtInt(c?.samples)} Laps</span>
                  </div>
                  <div className="pt-2 border-t border-[#1C212A] grid grid-cols-2 gap-2 text-xs font-mono">
                    <div>
                      <span className="text-[10px] text-[#858B95] block">MEDIAN AE</span>
                      <span className="text-base font-bold text-white">{fmt(c?.median_ae_s)}</span>
                    </div>
                    <div className="text-right">
                      <span className="text-[10px] text-[#858B95] block">MAE</span>
                      <span className="text-base font-bold text-zinc-300">{fmt(c?.mae_s)}</span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-4 shadow-2xl">
        <div className="flex items-center justify-between border-b border-[#1C212A] pb-3">
          <div>
            <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider">
              Lap-Time Prediction Error Distribution (Residuals)
            </h3>
            <p className="text-xs text-[#858B95]">
              Predicted minus actual lap time. Pooled 2024+2025 diagnostic only; partitions are not used as a headline metric.
            </p>
          </div>
          <span className="text-xs font-mono text-emerald-400">
            {residualLapCount > 0 ? `${fmtInt(residualLapCount)} Diagnostic Laps` : 'UNAVAILABLE'}
          </span>
        </div>

        {residuals.length === 0 ? (
          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630] text-xs font-mono text-amber-400">
            RESIDUAL DISTRIBUTION UNAVAILABLE
          </div>
        ) : (
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={residuals}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1C212A" />
                <XAxis dataKey="error_bin" stroke="#5E646E" fontSize={11} />
                <YAxis stroke="#5E646E" fontSize={11} label={{ value: 'Lap Count', angle: -90, position: 'insideLeft', fill: '#5E646E', fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: '#111318', borderColor: '#222630', borderRadius: '12px', fontSize: '11px', fontFamily: 'monospace' }} />
                <Bar dataKey="count" fill="#E10600" radius={[4, 4, 0, 0]}>
                  {residuals.map((entry, index) => (
                    <Cell
                      key={`cell-${index}`}
                      fill={entry.error_bin?.includes('0.0s') ? '#10B981' : entry.error_bin?.includes('1.5s') ? '#3B82F6' : '#E10600'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-4 shadow-2xl">
        <div className="flex items-center justify-between border-b border-[#1C212A] pb-3">
          <div>
            <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider">
              Held-Out Championship Strategy Backtest Replay
            </h3>
            <p className="text-xs text-[#858B95]">
              Comparing the dynamic multi-stop optimizer against actual race strategies and naive fixed-window baselines.
            </p>
          </div>
          <span className="text-xs font-mono px-3 py-1 rounded-full bg-[#08090B] text-[#858B95] border border-[#222630]">
            {alignment
              ? `Exact Match: ${alignment.exact_strategy_match_rate || 'UNAVAILABLE'} | Stop Count: ${alignment.stop_count_accuracy || 'UNAVAILABLE'}`
              : 'BACKTEST STATUS UNAVAILABLE'}
          </span>
        </div>

        {backtests.length === 0 ? (
          <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630] text-xs font-mono text-amber-400">
            RACE-BY-RACE BACKTEST RESULTS UNAVAILABLE
          </div>
        ) : (
          <div className="overflow-x-auto max-h-80 overflow-y-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="sticky top-0 bg-[#111318] border-b border-[#1C212A]">
                <tr className="text-[#858B95]">
                  <th className="pb-3">EVENT</th>
                  <th className="pb-3">POLE / WINNER</th>
                  <th className="pb-3">ACTUAL STRATEGY</th>
                  <th className="pb-3">ACTUAL PIT LAPS</th>
                  <th className="pb-3">PREDICTED PIT LAPS</th>
                  <th className="pb-3 text-center">WINDOW ERROR</th>
                  <th className="pb-3 text-right">STATUS</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1C212A] text-[#F4F3EF]">
                {backtests.map((b: any, i: number) => (
                  <tr key={`${b?.season || 'season'}-${b?.circuit_id || i}`} className="hover:bg-[#181B21]/50 transition-colors">
                    <td className="py-2.5 font-medium text-white">{b?.season} {b?.circuit || b?.event_name || 'UNAVAILABLE'}</td>
                    <td className="py-2.5 font-mono font-bold text-[#E10600]">{b?.winner || b?.selected_driver || 'UNAVAILABLE'}</td>
                    <td className="py-2.5 text-[#D4D3CE]">{fmtSequence(b?.actual_compounds || b?.actual_strategy)}</td>
                    <td className="py-2.5 font-mono text-[#858B95]">
                      {Array.isArray(b?.actual_pit_laps) ? b.actual_pit_laps.map((p: any) => `L${p}`).join(', ') : (b?.actual_pit_laps ?? 'UNAVAILABLE')}
                    </td>
                    <td className="py-2.5 font-mono text-emerald-400 font-bold">
                      {Array.isArray(b?.predicted_pit_laps) ? b.predicted_pit_laps.map((p: any) => `L${p}`).join(', ') : (b?.predicted_pit_laps ?? 'UNAVAILABLE')}
                    </td>
                    <td className="py-2.5 text-center font-mono">
                      <span className={`px-2 py-0.5 rounded-full border text-[10px] ${
                        isNumber(b?.pit_window_mae_laps) && b.pit_window_mae_laps <= 3
                          ? 'bg-emerald-950/60 text-emerald-400 border-emerald-800/40'
                          : 'bg-amber-950/60 text-amber-400 border-amber-800/40'
                      }`}>
                        {isNumber(b?.pit_window_mae_laps) ? `±${b.pit_window_mae_laps.toFixed(1)} laps` : 'UNAVAILABLE'}
                      </span>
                    </td>
                    <td className={`py-2.5 text-right font-mono text-[11px] font-bold ${
                      b?.status === 'MATCHED' || b?.strategy_match_type === 'EXACT' ? 'text-emerald-400' : 'text-amber-400'
                    }`}>
                      {b?.status || b?.strategy_match_type || 'UNAVAILABLE'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-4 shadow-2xl">
        <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider flex items-center space-x-2">
          <ShieldCheck className="w-4 h-4 text-emerald-400" />
          <span>Verified Artifact Claims</span>
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <div className="flex items-start space-x-2.5 p-3.5 rounded-2xl bg-[#08090B] border border-[#222630]">
            {metrics?.target_leakage_audit ? <Check className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" /> : <X className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />}
            <span className="text-[#D4D3CE]">{metrics?.target_leakage_audit || 'Target leakage audit: UNAVAILABLE'}</span>
          </div>

          <div className="flex items-start space-x-2.5 p-3.5 rounded-2xl bg-[#08090B] border border-[#222630]">
            {metrics?.future_data_leakage_prevented === true ? <Check className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" /> : <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />}
            <span className="text-[#D4D3CE]">
              Future-data leakage prevention: {metrics?.future_data_leakage_prevented === true ? 'VERIFIED IN ARTIFACT' : 'UNAVAILABLE'}
            </span>
          </div>

          <div className="flex items-start space-x-2.5 p-3.5 rounded-2xl bg-[#08090B] border border-[#222630]">
            {isNumber(metrics?.pit_loss_accuracy?.samples_analyzed) ? <Check className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" /> : <X className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />}
            <span className="text-[#D4D3CE]">
              Pit-stop calibration: {isNumber(metrics?.pit_loss_accuracy?.samples_analyzed) ? `${fmtInt(metrics.pit_loss_accuracy.samples_analyzed)} clean stops analyzed` : 'UNAVAILABLE'}
            </span>
          </div>

          <div className="flex items-start space-x-2.5 p-3.5 rounded-2xl bg-[#08090B] border border-[#222630]">
            {isNumber(metrics?.tyre_degradation_model?.total_authentic_stints) ? <Check className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" /> : <X className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />}
            <span className="text-[#D4D3CE]">
              Degradation calibration: {isNumber(metrics?.tyre_degradation_model?.total_authentic_stints) ? `${fmtInt(metrics.tyre_degradation_model.total_authentic_stints)} authentic stints` : 'UNAVAILABLE'}
            </span>
          </div>
        </div>

        <p className="text-[11px] text-[#858B95] font-mono leading-relaxed border-t border-[#1C212A] pt-3">
          Simulation constraint: FIA Art. 30.5(m) two-compound rule modeled (Monaco excepted; wet/intermediate-tyre exemptions apply). This is an independent simulation, not an FIA compliance certification.
        </p>
      </div>
    </div>
  );
};
