import React from 'react';
import bahrainSvg from '../assets/circuits/dark_bahrain.svg';
import silverstoneSvg from '../assets/circuits/dark_silverstone.svg';
import spaSvg from '../assets/circuits/dark_spa.svg';
import monacoSvg from '../assets/circuits/dark_monaco.svg';
import monzaSvg from '../assets/circuits/dark_monza.svg';
import suzukaSvg from '../assets/circuits/dark_suzuka.svg';

interface CircuitMapGraphicProps {
  circuitId?: string;
  className?: string;
  accentColor?: string;
  showDetails?: boolean;
}

interface CircuitMeta {
  name: string;
  country: string;
  svg: string;
  lengthKm: string;
  turns: number;
  drsZones: number;
  lapRecord: string;
  lapRecordHolder: string;
  pitLossGreen: string;
  pitLossSC: string;
}

const CIRCUIT_REGISTRY: Record<string, CircuitMeta> = {
  bahrain: {
    name: 'Bahrain International Circuit',
    country: 'Sakhir, Bahrain',
    svg: bahrainSvg,
    lengthKm: '5.412 km',
    turns: 15,
    drsZones: 3,
    lapRecord: '1:31.447',
    lapRecordHolder: 'Pedro de la Rosa (2005)',
    pitLossGreen: '24.2s',
    pitLossSC: '13.0s'
  },
  silverstone: {
    name: 'Silverstone Circuit',
    country: 'Northamptonshire, UK',
    svg: silverstoneSvg,
    lengthKm: '5.891 km',
    turns: 18,
    drsZones: 2,
    lapRecord: '1:27.097',
    lapRecordHolder: 'Max Verstappen (2020)',
    pitLossGreen: '20.5s',
    pitLossSC: '11.2s'
  },
  spa: {
    name: 'Circuit de Spa-Francorchamps',
    country: 'Stavelot, Belgium',
    svg: spaSvg,
    lengthKm: '7.004 km',
    turns: 19,
    drsZones: 2,
    lapRecord: '1:46.286',
    lapRecordHolder: 'Valtteri Bottas (2018)',
    pitLossGreen: '22.8s',
    pitLossSC: '12.4s'
  },
  monaco: {
    name: 'Circuit de Monaco',
    country: 'Monte Carlo, Monaco',
    svg: monacoSvg,
    lengthKm: '3.337 km',
    turns: 19,
    drsZones: 1,
    lapRecord: '1:12.909',
    lapRecordHolder: 'Lewis Hamilton (2021)',
    pitLossGreen: '24.8s',
    pitLossSC: '13.5s'
  },
  monza: {
    name: 'Autodromo Nazionale Monza',
    country: 'Monza, Italy',
    svg: monzaSvg,
    lengthKm: '5.793 km',
    turns: 11,
    drsZones: 2,
    lapRecord: '1:21.046',
    lapRecordHolder: 'Rubens Barrichello (2004)',
    pitLossGreen: '23.4s',
    pitLossSC: '12.8s'
  },
  suzuka: {
    name: 'Suzuka International Racing Course',
    country: 'Mie Prefecture, Japan',
    svg: suzukaSvg,
    lengthKm: '5.807 km',
    turns: 18,
    drsZones: 1,
    lapRecord: '1:30.983',
    lapRecordHolder: 'Lewis Hamilton (2019)',
    pitLossGreen: '22.1s',
    pitLossSC: '12.0s'
  }
};

export const CircuitMapGraphic: React.FC<CircuitMapGraphicProps> = ({
  circuitId = 'bahrain',
  className = 'w-full h-48',
  accentColor = '#E10600',
  showDetails = false
}) => {
  const normId = circuitId.toLowerCase().replace(/[^a-z]/g, '');
  const data = CIRCUIT_REGISTRY[normId] || CIRCUIT_REGISTRY.bahrain;

  return (
    <div className={`relative flex flex-col items-center justify-center p-3 rounded-2xl bg-[#090A0D]/80 border border-[#1A1E26] overflow-hidden ${className}`}>
      {/* Background Track Ambient Glow */}
      <div
        className="absolute inset-0 pointer-events-none opacity-25 blur-2xl"
        style={{
          background: `radial-gradient(circle at center, ${accentColor} 0%, transparent 70%)`
        }}
      />

      {/* Top Header Badge */}
      <div className="w-full flex items-center justify-between text-[11px] font-mono border-b border-[#181C24] pb-2 mb-2 z-10">
        <div className="flex items-center space-x-2">
          <span className="w-2 h-2 rounded-full bg-[#E10600]" />
          <span className="font-bold text-white tracking-wide uppercase">{data.name}</span>
        </div>
        <span className="text-[#858B95] text-[10px] uppercase font-mono">Schematic Layout • {data.country}</span>
      </div>

      {/* Schematic 2D Circuit Map Image */}
      <div className="relative w-full flex-1 flex items-center justify-center py-2 z-10 min-h-0">
        <img
          src={data.svg}
          alt={`${data.name} Schematic Track Map`}
          className="max-h-full max-w-full object-contain filter drop-shadow-[0_0_10px_rgba(225,6,0,0.3)] transition-transform duration-300 hover:scale-105 select-none pointer-events-none"
        />
      </div>

      {/* Track Telemetry Specifications Footer */}
      <div className="w-full grid grid-cols-4 gap-2 pt-2 border-t border-[#181C24] text-[10px] font-mono z-10">
        <div>
          <span className="text-[#858B95] block text-[9px]">LENGTH</span>
          <span className="text-white font-bold">{data.lengthKm}</span>
        </div>
        <div>
          <span className="text-[#858B95] block text-[9px]">TURNS</span>
          <span className="text-white font-bold">{data.turns} corners</span>
        </div>
        <div>
          <span className="text-[#858B95] block text-[9px]">DRS</span>
          <span className="text-[#E10600] font-bold">{data.drsZones} Zones</span>
        </div>
        <div>
          <span className="text-[#858B95] block text-[9px]">RECORD</span>
          <span className="text-emerald-400 font-bold truncate block">{data.lapRecord}</span>
        </div>
      </div>

      {showDetails && (
        <div className="w-full mt-2 pt-2 border-t border-[#181C24] flex items-center justify-between text-[10px] font-mono text-[#858B95] z-10">
          <span>Pit Delta (Green / SC):</span>
          <span className="text-white font-bold">{data.pitLossGreen} / {data.pitLossSC}</span>
        </div>
      )}
    </div>
  );
};
