import React, { useState } from 'react';
import {
  Activity,
  ArrowDownRight,
  ArrowRight,
  BarChart3,
  Check,
  ChevronRight,
  CircleDot,
  Cpu,
  Gauge,
  Layers3,
  Menu,
  Radio,
  ShieldCheck,
  Sparkles,
  TimerReset,
  X,
  Zap
} from 'lucide-react';
import f1RedBullRB20Action from '../assets/f1_redbull_rb20_action.jpg';
import f1RedBullRB19 from '../assets/f1_redbull_rb19_hero.jpg';
import { CircuitMapGraphic } from '../components/CircuitMapGraphic';
import { TabKey } from '../components/Navigation';

interface LandingPageProps {
  onEnterApp: (targetTab?: TabKey) => void;
  apiOnline: boolean;
}

type ComparisonMetric = 'median_ae_s' | 'mae_s';

const comparisonData = [
  { label: '2021–23', oldMedian: 0.4225, newMedian: 0.4231, oldMae: 1.0823, newMae: 1.1008 },
  { label: '2024 VAL', oldMedian: 1.1374, newMedian: 1.0935, oldMae: 4.4823, newMae: 4.4493 },
  { label: '2025 TEST', oldMedian: 2.0807, newMedian: 1.7416, oldMae: 5.4716, newMae: 5.5181 },
  { label: '2026 FWD', oldMedian: 1.7237, newMedian: 1.5597, oldMae: 5.2504, newMae: 4.884 }
];

const featureCards = [
  {
    number: '01',
    title: 'Pace model',
    detail: '25 causal features. Lap-time signal without future data.',
    icon: Gauge,
    accent: 'red'
  },
  {
    number: '02',
    title: 'Tyre intelligence',
    detail: 'Empirical Bayes curves reveal the cliff before it arrives.',
    icon: Activity,
    accent: 'amber'
  },
  {
    number: '03',
    title: 'Pit geometry',
    detail: 'Transit, service and neutralisation loss — separated.',
    icon: TimerReset,
    accent: 'cyan'
  },
  {
    number: '04',
    title: 'Race optimizer',
    detail: 'Every valid 1, 2 and 3-stop permutation, ranked.',
    icon: Layers3,
    accent: 'violet'
  }
];

const pipeline = [
  { label: 'INGEST', value: '53,087 laps', icon: Radio },
  { label: 'LEARN', value: '25 features', icon: Cpu },
  { label: 'SIMULATE', value: '1, 2 & 3 stops', icon: Zap },
  { label: 'DECIDE', value: 'Pit window', icon: Check }
];

function ComparisonChart({ metric }: { metric: ComparisonMetric }) {
  const oldKey = metric === 'median_ae_s' ? 'oldMedian' : 'oldMae';
  const newKey = metric === 'median_ae_s' ? 'newMedian' : 'newMae';
  const values = comparisonData.flatMap((point) => [point[oldKey], point[newKey]]);
  const max = Math.max(...values) * 1.08;
  const width = 720;
  const height = 270;
  const padding = { top: 26, right: 24, bottom: 48, left: 44 };
  const chartWidth = width - padding.left - padding.right;
  const chartHeight = height - padding.top - padding.bottom;
  const point = (index: number, value: number) => ({
    x: padding.left + (index * chartWidth) / (comparisonData.length - 1),
    y: padding.top + chartHeight - (value / max) * chartHeight
  });
  const oldPoints = comparisonData.map((item, index) => point(index, item[oldKey]));
  const newPoints = comparisonData.map((item, index) => point(index, item[newKey]));
  const toPath = (points: Array<{ x: number; y: number }>) => points.map((item, index) => `${index ? 'L' : 'M'} ${item.x} ${item.y}`).join(' ');

  return (
    <div className="relative h-[275px] w-full overflow-hidden rounded-2xl border border-white/[0.07] bg-[#090b0f]/80 p-2 sm:p-4">
      <svg viewBox={`0 0 ${width} ${height}`} className="h-full w-full" role="img" aria-label="Model median absolute error comparison chart">
        <defs>
          <linearGradient id="chartGlow" x1="0" x2="1">
            <stop offset="0%" stopColor="#ff3b30" />
            <stop offset="100%" stopColor="#ffb454" />
          </linearGradient>
          <filter id="softGlow"><feGaussianBlur stdDeviation="4" result="blur" /><feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
        </defs>
        {[0, 0.33, 0.66, 1].map((tick) => {
          const y = padding.top + chartHeight - tick * chartHeight;
          return <line key={tick} x1={padding.left} x2={width - padding.right} y1={y} y2={y} stroke="#ffffff" strokeOpacity="0.08" strokeDasharray="3 7" />;
        })}
        <path d={toPath(oldPoints)} fill="none" stroke="#697280" strokeWidth="2" strokeDasharray="6 6" />
        <path d={toPath(newPoints)} fill="none" stroke="url(#chartGlow)" strokeWidth="4" filter="url(#softGlow)" />
        {oldPoints.map((item, index) => <circle key={`old-${index}`} cx={item.x} cy={item.y} r="4" fill="#0b0d11" stroke="#89919e" strokeWidth="2" />)}
        {newPoints.map((item, index) => <circle key={`new-${index}`} cx={item.x} cy={item.y} r="5" fill="#ff3b30" stroke="#ffd0c9" strokeWidth="2" />)}
        {comparisonData.map((item, index) => (
          <text key={item.label} x={padding.left + (index * chartWidth) / (comparisonData.length - 1)} y={height - 18} textAnchor="middle" fill="#8e96a4" fontSize="11" fontFamily="monospace">{item.label}</text>
        ))}
      </svg>
      <div className="absolute left-5 top-4 flex items-center gap-4 text-[10px] font-mono uppercase tracking-[0.14em] text-[#88919e]">
        <span className="flex items-center gap-2"><i className="h-1.5 w-5 rounded-full bg-[#697280]" /> v2.2.0</span>
        <span className="flex items-center gap-2 text-[#ff837b]"><i className="h-1.5 w-5 rounded-full bg-[#ff3b30]" /> v2.3.0</span>
      </div>
      <span className="absolute bottom-3 left-4 text-[9px] font-mono uppercase tracking-widest text-[#59616d]">lower is better</span>
    </div>
  );
}

function StrategyPulse() {
  return (
    <div className="relative min-h-[360px] overflow-hidden rounded-[28px] border border-white/[0.09] bg-[#101318] p-5 shadow-2xl shadow-black/30 sm:p-7">
      <div className="absolute -right-16 -top-16 h-56 w-56 rounded-full bg-[#e10600]/20 blur-[80px]" />
      <div className="absolute bottom-[-80px] left-1/3 h-48 w-48 rounded-full bg-cyan-400/10 blur-[70px]" />
      <div className="relative z-10 flex items-center justify-between">
        <div>
          <div className="eyebrow text-[#ff6d64]">LIVE STRATEGY PULSE</div>
          <h3 className="mt-2 font-display text-3xl font-black uppercase italic tracking-tight text-white">The undercut window</h3>
        </div>
        <div className="flex items-center gap-2 rounded-full border border-emerald-300/20 bg-emerald-400/10 px-3 py-1.5 text-[10px] font-mono font-bold uppercase tracking-wider text-emerald-300"><span className="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-300" /> Optimized</div>
      </div>
      <div className="relative mt-8 h-[154px]">
        <div className="absolute inset-x-0 top-1/2 border-t border-dashed border-white/10" />
        <div className="absolute inset-x-0 bottom-0 h-px bg-white/10" />
        <div className="absolute bottom-0 left-[10%] h-[44%] w-[17%] rounded-t-lg bg-gradient-to-t from-[#7a1718] to-[#fa5147] opacity-80" />
        <div className="absolute bottom-0 left-[28%] h-[58%] w-[17%] rounded-t-lg bg-gradient-to-t from-[#7a1718] to-[#fa5147] opacity-80" />
        <div className="absolute bottom-0 left-[46%] h-[76%] w-[17%] rounded-t-lg bg-gradient-to-t from-[#db7f1c] to-[#ffd166]" />
        <div className="absolute bottom-0 left-[64%] h-[91%] w-[17%] rounded-t-lg bg-gradient-to-t from-[#0c6e69] to-[#54ead1] shadow-[0_0_30px_rgba(84,234,209,0.2)]" />
        <div className="absolute bottom-[98%] left-[71%] -translate-x-1/2 whitespace-nowrap rounded-md border border-emerald-300/30 bg-[#092523] px-2 py-1 text-[10px] font-mono font-bold text-emerald-300">BOX LAP 26 ± 2</div>
        <svg className="absolute inset-0 h-full w-full overflow-visible" viewBox="0 0 600 160" preserveAspectRatio="none" aria-hidden="true">
          <path d="M 15 132 C 100 124, 150 116, 220 105 S 325 92, 380 72 S 485 39, 580 26" fill="none" stroke="#f5f7fa" strokeOpacity="0.85" strokeWidth="2.5" />
          <circle cx="580" cy="26" r="5" fill="#fff" stroke="#ff4137" strokeWidth="3" />
        </svg>
        <div className="absolute -bottom-6 inset-x-0 flex justify-between px-[7%] text-[9px] font-mono uppercase tracking-wider text-[#68717f]"><span>+2.0s</span><span>+1.0s</span><span>0.0s</span><span>−1.0s</span></div>
      </div>
      <div className="relative z-10 mt-12 grid grid-cols-3 gap-2 border-t border-white/[0.07] pt-4">
        <div><span className="block text-[9px] font-mono uppercase tracking-widest text-[#68717f]">Current gap</span><strong className="mt-1 block font-display text-2xl italic text-white">1.8<span className="text-sm text-[#7a8492]">s</span></strong></div>
        <div><span className="block text-[9px] font-mono uppercase tracking-widest text-[#68717f]">Pit loss</span><strong className="mt-1 block font-display text-2xl italic text-white">19.4<span className="text-sm text-[#7a8492]">s</span></strong></div>
        <div><span className="block text-[9px] font-mono uppercase tracking-widest text-[#68717f]">Delta gain</span><strong className="mt-1 block font-display text-2xl italic text-[#55e8cf]">+0.7<span className="text-sm text-[#7a8492]">s</span></strong></div>
      </div>
    </div>
  );
}

export const LandingPage: React.FC<LandingPageProps> = ({ onEnterApp, apiOnline }) => {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [metric, setMetric] = useState<ComparisonMetric>('median_ae_s');
  const [compound, setCompound] = useState<'SOFT' | 'MEDIUM' | 'HARD'>('MEDIUM');
  const [circuit, setCircuit] = useState('bahrain');

  const compoundData = {
    SOFT: { laps: '16', color: 'text-[#ff5b52]', width: '100%', note: 'peak grip / early cliff' },
    MEDIUM: { laps: '22', color: 'text-[#ffd166]', width: '68%', note: 'balanced race window' },
    HARD: { laps: '32', color: 'text-[#d8dee8]', width: '50%', note: 'longest usable life' }
  }[compound];

  const scrollTo = (id: string) => {
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' });
    setMobileMenuOpen(false);
  };

  return (
    <div className="app-shell landing-page min-h-screen overflow-hidden bg-[#07080a] text-[#f4f3ef] selection:bg-[#e10600] selection:text-white">
      <div className="pointer-events-none fixed inset-0 z-0 telemetry-grid opacity-30 [mask-image:linear-gradient(to_bottom,black,transparent_72%)]" />
      <div className="pointer-events-none fixed left-1/2 top-[-14rem] z-0 h-[34rem] w-[54rem] -translate-x-1/2 rounded-full bg-[#e10600]/10 blur-[130px]" />
      <div className="pointer-events-none fixed bottom-0 right-[-10rem] z-0 h-[32rem] w-[32rem] rounded-full bg-cyan-400/[0.04] blur-[120px]" />

      <header className="fixed inset-x-0 top-0 z-50 px-4 py-4 sm:px-6 sm:py-5">
        <div className="mx-auto flex max-w-6xl items-center justify-between rounded-full border border-white/[0.1] bg-[#0b0d11]/80 px-4 py-2.5 shadow-2xl shadow-black/40 backdrop-blur-xl sm:px-5">
          <button onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })} className="group flex items-center gap-2.5" aria-label="Back to top">
            <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[#e10600] font-display text-lg font-black italic text-white shadow-[0_0_22px_rgba(225,6,0,0.35)]">P</span>
            <span className="font-display text-xl font-black italic tracking-tight text-white">PITSTRAT<span className="text-[#ff3b30]">.AI</span></span>
          </button>
          <nav className="hidden items-center gap-1 md:flex">
            {[
              ['SYSTEM', 'system'],
              ['PERFORMANCE', 'performance'],
              ['ENGINE', 'engine']
            ].map(([label, id]) => <button key={id} onClick={() => scrollTo(id)} className="rounded-full px-4 py-2 text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-[#8c95a3] transition hover:bg-white/[0.06] hover:text-white">{label}</button>)}
          </nav>
          <div className="flex items-center gap-2">
            <div className="hidden items-center gap-2 rounded-full border border-white/[0.08] bg-white/[0.03] px-3 py-2 text-[9px] font-mono uppercase tracking-wider text-[#8c95a3] lg:flex"><span className={`h-1.5 w-1.5 rounded-full ${apiOnline ? 'bg-emerald-300' : 'bg-amber-300'}`} /> {apiOnline ? 'ML ONLINE' : 'LOCAL ENGINE'}</div>
            <button onClick={() => onEnterApp('strategy_lab')} className="group flex items-center gap-2 rounded-full bg-[#e10600] px-4 py-2.5 text-[10px] font-bold uppercase tracking-[0.12em] text-white shadow-lg shadow-red-950/50 transition hover:-translate-y-0.5 hover:bg-[#ff1801]">Enter pit wall <ArrowRight className="h-3.5 w-3.5 transition group-hover:translate-x-0.5" /></button>
            <button onClick={() => setMobileMenuOpen(!mobileMenuOpen)} className="rounded-full border border-white/10 p-2 md:hidden" aria-label="Toggle menu">{mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}</button>
          </div>
        </div>
        {mobileMenuOpen && <div className="mx-auto mt-2 grid max-w-6xl gap-1 rounded-2xl border border-white/10 bg-[#101318]/95 p-2 backdrop-blur-xl md:hidden">{[['SYSTEM', 'system'], ['PERFORMANCE', 'performance'], ['ENGINE', 'engine']].map(([label, id]) => <button key={id} onClick={() => scrollTo(id)} className="rounded-xl px-4 py-3 text-left text-xs font-mono font-bold uppercase tracking-wider text-[#aab2bd] hover:bg-white/5 hover:text-white">{label}</button>)}</div>}
      </header>

      <main className="relative z-10">
        <section className="mx-auto grid max-w-6xl gap-10 px-5 pb-20 pt-36 sm:px-8 sm:pt-44 lg:grid-cols-[0.88fr_1.12fr] lg:items-center lg:gap-16 lg:pb-28">
          <div className="relative z-10">
            <div className="mb-7 inline-flex items-center gap-2 rounded-full border border-[#ff3b30]/25 bg-[#e10600]/10 px-3 py-1.5 text-[10px] font-mono font-bold uppercase tracking-[0.18em] text-[#ff827a]"><span className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#ff4b43]" /> Formula 1 strategy intelligence</div>
            <h1 className="max-w-xl font-display text-[4.5rem] font-black uppercase italic leading-[0.82] tracking-[-0.055em] text-white sm:text-[6.5rem] lg:text-[7.5rem]">Find the<br /><span className="text-gradient-red">faster</span><br />decision.</h1>
            <p className="mt-8 max-w-md text-sm leading-6 text-[#929aa6] sm:text-base">A race strategy engine that turns real lap data, tyre physics and pit windows into a clear call from the pit wall.</p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <button onClick={() => onEnterApp('strategy_lab')} className="group flex items-center gap-3 rounded-full bg-[#f4f3ef] px-5 py-3.5 text-xs font-black uppercase tracking-wider text-[#111318] transition hover:-translate-y-0.5 hover:bg-white">Launch the engine <ArrowRight className="h-4 w-4 transition group-hover:translate-x-1" /></button>
              <button onClick={() => scrollTo('performance')} className="flex items-center gap-2 rounded-full border border-white/10 px-5 py-3.5 text-xs font-bold uppercase tracking-wider text-[#c1c6cf] transition hover:border-white/30 hover:text-white">See the swing <ArrowDownRight className="h-4 w-4" /></button>
            </div>
            <div className="mt-12 flex items-center gap-3 text-[10px] font-mono uppercase tracking-[0.12em] text-[#68717e]"><ShieldCheck className="h-4 w-4 text-emerald-300" /> chronological validation <span className="text-white/15">/</span> zero target leakage</div>
          </div>

          <div className="relative min-h-[430px] overflow-hidden rounded-[30px] border border-white/[0.1] bg-[#101318] shadow-2xl shadow-black/50 sm:min-h-[530px]">
            <img src={f1RedBullRB20Action} alt="Formula 1 car driving through a corner" className="absolute inset-0 h-full w-full object-cover object-center opacity-90 transition duration-700 hover:scale-[1.03]" />
            <div className="absolute inset-0 bg-gradient-to-br from-[#08090b]/70 via-transparent to-[#08090b]/90" />
            <div className="absolute inset-0 bg-gradient-to-t from-[#08090b] via-transparent to-transparent" />
            <div className="absolute inset-0 hero-noise opacity-20" />
            <div className="absolute left-5 right-5 top-5 flex items-start justify-between sm:left-7 sm:right-7 sm:top-7"><div className="rounded-xl border border-white/15 bg-[#08090b]/65 px-3 py-2 backdrop-blur-md"><div className="flex items-center gap-2 text-[9px] font-mono uppercase tracking-widest text-[#aab2bd]"><CircleDot className="h-3 w-3 text-[#ff3b30]" /> session 04 / sector 2</div><div className="mt-1 font-display text-2xl font-black italic text-white">CAR #01 <span className="text-[#ff5a52]">+0.184</span></div></div><div className="rounded-xl border border-white/15 bg-[#08090b]/65 px-3 py-2 text-right backdrop-blur-md"><div className="text-[9px] font-mono uppercase tracking-widest text-[#aab2bd]">speed trap</div><div className="mt-1 font-display text-2xl font-black italic text-white">341<span className="ml-1 text-xs text-[#9ca4b0]">km/h</span></div></div></div>
            <div className="absolute bottom-5 left-5 right-5 sm:bottom-7 sm:left-7 sm:right-7"><div className="mb-3 flex items-end justify-between"><div><div className="eyebrow text-[#aab2bd]">Decision confidence</div><div className="mt-1 font-display text-5xl font-black italic text-white">92<span className="text-2xl text-[#ff5a52]">%</span></div></div><div className="text-right"><div className="eyebrow text-[#aab2bd]">Next action</div><div className="mt-1 font-display text-2xl font-black italic text-[#55e8cf]">BOX LAP 26</div></div></div><div className="h-1.5 overflow-hidden rounded-full bg-white/15"><div className="h-full w-[92%] rounded-full bg-gradient-to-r from-[#e10600] to-[#ffd166] shadow-[0_0_18px_rgba(255,91,82,0.7)]" /></div><div className="mt-3 flex items-center justify-between text-[9px] font-mono uppercase tracking-wider text-[#8d96a3]"><span>tyre: medium / age 18</span><span className="text-emerald-300">live model output</span></div></div>
          </div>
        </section>

        <section className="border-y border-white/[0.07] bg-[#0b0d10]/80" aria-label="Platform metrics"><div className="mx-auto grid max-w-6xl grid-cols-2 divide-x divide-y divide-white/[0.07] px-5 sm:grid-cols-4 sm:divide-y-0 sm:px-8">{[['53K+', 'clean green laps'], ['1,858', 'pit stops modeled'], ['25', 'causal features'], ['2.3.0', 'current model']].map(([value, label]) => <div key={label} className="px-4 py-5 sm:px-6 sm:py-7"><div className="font-display text-3xl font-black italic text-white sm:text-4xl">{value}</div><div className="mt-1 text-[9px] font-mono uppercase tracking-[0.14em] text-[#737c89]">{label}</div></div>)}</div></section>

        <section id="system" className="mx-auto max-w-6xl px-5 py-24 sm:px-8 sm:py-32"><div className="mb-12 flex flex-col justify-between gap-5 sm:flex-row sm:items-end"><div><div className="eyebrow text-[#ff6d64]">One system. Four signals.</div><h2 className="mt-3 max-w-2xl font-display text-4xl font-black uppercase italic leading-[0.9] tracking-tight text-white sm:text-6xl">From raw data<br /><span className="text-[#707987]">to race call.</span></h2></div><p className="max-w-xs text-sm leading-6 text-[#818a97]">The useful kind of complexity: hidden behind a decision you can act on.</p></div><div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">{featureCards.map(({ number, title, detail, icon: Icon, accent }) => <div key={number} className="premium-card group relative min-h-[205px] overflow-hidden rounded-2xl p-5"><div className={`mb-12 flex items-center justify-between text-[10px] font-mono font-bold uppercase tracking-widest ${accent === 'red' ? 'text-[#ff6b62]' : accent === 'amber' ? 'text-[#ffd166]' : accent === 'cyan' ? 'text-[#55e8cf]' : 'text-[#bba4ff]'}`}><span>{number} / 04</span><Icon className="h-4 w-4 transition group-hover:scale-110" /></div><h3 className="font-display text-2xl font-black uppercase italic text-white">{title}</h3><p className="mt-2 max-w-[220px] text-xs leading-5 text-[#818a97]">{detail}</p><div className="absolute -bottom-10 -right-8 h-28 w-28 rounded-full border border-white/[0.05] transition group-hover:scale-125" /></div>)}</div><div className="mt-16 grid items-center gap-3 lg:grid-cols-7">{pipeline.map(({ label, value, icon: Icon }, index) => <React.Fragment key={label}><div className="flex items-center gap-3 rounded-xl border border-white/[0.07] bg-white/[0.025] p-3"><Icon className="h-4 w-4 text-[#ff665d]" /><div><div className="text-[9px] font-mono uppercase tracking-widest text-[#69727f]">{label}</div><div className="mt-0.5 text-xs font-bold text-white">{value}</div></div></div>{index < pipeline.length - 1 && <ChevronRight className="mx-auto hidden h-4 w-4 text-[#4b535f] lg:block" />}</React.Fragment>)}</div></section>

        <section id="performance" className="border-y border-white/[0.07] bg-[#0b0d10] py-24 sm:py-32"><div className="mx-auto max-w-6xl px-5 sm:px-8"><div className="grid gap-12 lg:grid-cols-[0.78fr_1.22fr] lg:items-end"><div><div className="eyebrow flex items-center gap-2 text-[#ff6d64]"><BarChart3 className="h-3.5 w-3.5" /> Version performance swing</div><h2 className="mt-4 max-w-lg font-display text-5xl font-black uppercase italic leading-[0.86] tracking-tight text-white sm:text-7xl">It got<br /><span className="text-gradient-red">sharper.</span></h2><p className="mt-7 max-w-sm text-sm leading-6 text-[#8b94a1]">v2.3 adds five causal features and holds its edge where it matters: unseen, forward-era racing.</p><div className="mt-8 grid grid-cols-2 gap-3"><div className="rounded-2xl border border-[#ff3b30]/20 bg-[#e10600]/[0.07] p-4"><div className="font-display text-3xl font-black italic text-[#ff6a62]">−0.34s</div><div className="mt-1 text-[9px] font-mono uppercase tracking-wider text-[#89929f]">2025 median error</div></div><div className="rounded-2xl border border-[#55e8cf]/20 bg-[#55e8cf]/[0.06] p-4"><div className="font-display text-3xl font-black italic text-[#55e8cf]">+0.047</div><div className="mt-1 text-[9px] font-mono uppercase tracking-wider text-[#89929f]">2026 R² lift</div></div></div></div><div><div className="mb-4 flex items-center justify-between"><div className="flex gap-1 rounded-full border border-white/[0.08] bg-white/[0.03] p-1"><button onClick={() => setMetric('median_ae_s')} className={`rounded-full px-3 py-1.5 text-[10px] font-mono font-bold uppercase tracking-wider ${metric === 'median_ae_s' ? 'bg-white text-[#111318]' : 'text-[#7d8794]'}`}>MedAE</button><button onClick={() => setMetric('mae_s')} className={`rounded-full px-3 py-1.5 text-[10px] font-mono font-bold uppercase tracking-wider ${metric === 'mae_s' ? 'bg-white text-[#111318]' : 'text-[#7d8794]'}`}>MAE</button></div><span className="text-[10px] font-mono uppercase tracking-wider text-[#68717e]">v2.2 → v2.3 / seconds</span></div><ComparisonChart metric={metric} /><div className="mt-3 flex items-center justify-between text-[10px] font-mono uppercase tracking-wider text-[#69727f]"><span>Train / validation / held-out / forward</span><span className="flex items-center gap-1 text-emerald-300"><Check className="h-3 w-3" /> same partitions</span></div></div></div></div></section>

        <section id="engine" className="mx-auto max-w-6xl px-5 py-24 sm:px-8 sm:py-32"><div className="mb-12 flex items-end justify-between gap-5"><div><div className="eyebrow text-[#ffd166]">Open the black box</div><h2 className="mt-3 font-display text-4xl font-black uppercase italic leading-[0.9] text-white sm:text-6xl">The pit wall,<br /><span className="text-[#707987]">in your hands.</span></h2></div><button onClick={() => onEnterApp('strategy_lab')} className="hidden items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#ff665d] hover:text-white sm:flex">Open full simulator <ArrowRight className="h-4 w-4" /></button></div><div className="grid gap-5 lg:grid-cols-[1.18fr_0.82fr]"><StrategyPulse /><div className="premium-card rounded-[28px] p-5 sm:p-7"><div className="flex items-center justify-between"><div className="eyebrow text-[#8d96a3]">Compound model</div><Sparkles className="h-4 w-4 text-[#ffd166]" /></div><div className="mt-3 font-display text-3xl font-black uppercase italic text-white">Choose your stint</div><div className="mt-6 grid grid-cols-3 gap-2">{(['SOFT', 'MEDIUM', 'HARD'] as const).map((item) => <button key={item} onClick={() => setCompound(item)} className={`rounded-xl border px-2 py-3 text-[10px] font-mono font-bold tracking-wider transition ${compound === item ? 'border-white/25 bg-white/10 text-white' : 'border-white/[0.07] bg-white/[0.025] text-[#727c89] hover:text-white'}`}><span className={`mx-auto mb-1 block h-3 w-3 rounded-full ${item === 'SOFT' ? 'bg-[#f23b31]' : item === 'MEDIUM' ? 'bg-[#f4b63e]' : 'bg-[#d3d9e3]'}`} />{item}</button>)}</div><div className="mt-8 rounded-2xl border border-white/[0.07] bg-[#090b0f] p-4"><div className="flex items-center justify-between text-[10px] font-mono uppercase tracking-wider text-[#7c8592]"><span>Usable race life</span><span className={compoundData.color}>{compoundData.laps} laps</span></div><div className="mt-3 h-2 overflow-hidden rounded-full bg-white/10"><div className={`h-full rounded-full ${compound === 'SOFT' ? 'bg-[#f23b31]' : compound === 'MEDIUM' ? 'bg-[#f4b63e]' : 'bg-[#d3d9e3]'}`} style={{ width: compoundData.width }} /></div><div className="mt-3 flex items-center justify-between text-[10px] font-mono text-[#66707d]"><span>{compoundData.note}</span><span>cliff model: on</span></div></div><div className="mt-6 border-t border-white/[0.07] pt-5"><div className="flex items-center justify-between"><span className="text-xs text-[#8a93a0]">Recommendation</span><span className="rounded-full bg-emerald-400/10 px-2 py-1 text-[9px] font-mono font-bold uppercase tracking-wider text-emerald-300">FIA valid</span></div><div className="mt-2 flex items-end justify-between"><span className="font-display text-3xl font-black italic text-white">{compound === 'SOFT' ? 'BOX 16' : compound === 'MEDIUM' ? 'BOX 22' : 'BOX 32'}</span><span className="text-right text-[10px] font-mono uppercase tracking-wider text-[#69727f]">optimal<br />window</span></div></div></div></div><div className="mt-5 grid gap-5 lg:grid-cols-[0.82fr_1.18fr]"><div className="premium-card rounded-[28px] p-5 sm:p-7"><div className="eyebrow text-[#55e8cf]">Venue intelligence</div><div className="mt-3 flex items-end justify-between"><h3 className="font-display text-3xl font-black uppercase italic text-white">Circuit lens</h3><span className="text-[10px] font-mono uppercase tracking-wider text-[#6e7784]">{circuit}</span></div><div className="mt-5 flex flex-wrap gap-1.5">{['bahrain', 'silverstone', 'spa', 'monaco', 'monza', 'suzuka'].map((item) => <button key={item} onClick={() => setCircuit(item)} className={`rounded-lg px-2.5 py-1.5 text-[9px] font-mono font-bold uppercase ${circuit === item ? 'bg-[#e10600] text-white' : 'bg-white/[0.05] text-[#7d8794] hover:text-white'}`}>{item}</button>)}</div><CircuitMapGraphic circuitId={circuit} className="mt-5 h-44 w-full" showDetails /></div><div className="relative overflow-hidden rounded-[28px] border border-[#ff3b30]/15 bg-gradient-to-br from-[#2b1113] via-[#160c0e] to-[#0d0f13] p-6 sm:p-8"><div className="absolute right-0 top-0 h-60 w-60 rounded-full bg-[#e10600]/20 blur-[90px]" /><img src={f1RedBullRB19} alt="Formula 1 car detail" className="absolute inset-0 h-full w-full object-cover opacity-25 mix-blend-screen" /><div className="relative z-10 flex h-full flex-col justify-between"><div><div className="eyebrow text-[#ff8a83]">Built for the final lap</div><h3 className="mt-4 max-w-sm font-display text-4xl font-black uppercase italic leading-[0.9] text-white sm:text-5xl">Make the call<br /><span className="text-[#ff5c54]">before the gap</span><br />disappears.</h3></div><button onClick={() => onEnterApp('strategy_lab')} className="mt-12 flex w-fit items-center gap-3 rounded-full bg-white px-5 py-3.5 text-xs font-black uppercase tracking-wider text-[#17191d] transition hover:bg-[#ffdad7]">Run a scenario <ArrowRight className="h-4 w-4" /></button></div></div></div></section>

        <section className="border-t border-white/[0.07] bg-[#0b0d10] px-5 py-20 text-center sm:px-8 sm:py-28"><div className="mx-auto max-w-3xl"><div className="eyebrow text-[#ff6d64]">Ready when the lights go out</div><h2 className="mt-4 font-display text-5xl font-black uppercase italic leading-[0.86] tracking-tight text-white sm:text-8xl">Think faster.<br /><span className="text-gradient-red">Stay ahead.</span></h2><button onClick={() => onEnterApp('strategy_lab')} className="group mt-9 inline-flex items-center gap-3 rounded-full bg-[#e10600] px-7 py-4 text-xs font-black uppercase tracking-[0.14em] text-white shadow-xl shadow-red-950/50 transition hover:-translate-y-0.5 hover:bg-[#ff1801]">Enter the strategy lab <ArrowRight className="h-4 w-4 transition group-hover:translate-x-1" /></button></div></section>
      </main>

      <footer className="relative z-10 border-t border-white/[0.07] bg-[#07080a] px-5 py-8 sm:px-8"><div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 text-center sm:flex-row sm:text-left"><div><div className="font-display text-xl font-black italic text-white">PITSTRAT<span className="text-[#e10600]">.AI</span></div><div className="mt-1 text-[9px] font-mono uppercase tracking-[0.16em] text-[#606975]">F1 strategy intelligence / research platform</div></div><div className="flex items-center gap-4 text-[9px] font-mono uppercase tracking-wider text-[#606975]"><span className="flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-emerald-300" /> zero target leakage</span><span className="text-white/10">•</span><span>model v2.3.0</span></div></div></footer>
    </div>
  );
};
