import React from 'react';

interface F1CarGraphicProps {
  className?: string;
  accentColor?: string;
  flDownforce?: string;
  tyreTemp?: string;
  drsState?: string;
  ersDeploy?: string;
  showOverlayNodes?: boolean;
}

export const F1CarGraphic: React.FC<F1CarGraphicProps> = ({
  className = 'w-full h-auto',
  accentColor = '#E10600',
  flDownforce = '38.4% FL (DEMO)',
  tyreTemp = '104°C (DEMO)',
  drsState = 'DRS: DEMO',
  ersDeploy = 'ERS: DEMO',
  showOverlayNodes = true
}) => {
  return (
    <div className={`relative select-none pointer-events-none ${className}`}>
      <svg
        viewBox="0 0 1000 360"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="w-full h-auto drop-shadow-2xl"
      >
        <defs>
          {/* Carbon body gradient */}
          <linearGradient id="carbonGradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#1E232E" />
            <stop offset="45%" stopColor="#14171E" />
            <stop offset="100%" stopColor="#0B0D12" />
          </linearGradient>

          {/* Red livery stripe */}
          <linearGradient id="redLivery" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#FF1E00" />
            <stop offset="60%" stopColor="#E10600" />
            <stop offset="100%" stopColor="#990000" />
          </linearGradient>

          {/* Aerodynamic streamline flow */}
          <linearGradient id="aeroFlow" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor={accentColor} stopOpacity="0" />
            <stop offset="35%" stopColor={accentColor} stopOpacity="0.4" />
            <stop offset="70%" stopColor="#38BDF8" stopOpacity="0.6" />
            <stop offset="100%" stopColor="#38BDF8" stopOpacity="0" />
          </linearGradient>

          {/* Ground effect glow */}
          <linearGradient id="groundGlow" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="10%" stopColor="#E10600" stopOpacity="0" />
            <stop offset="50%" stopColor="#E10600" stopOpacity="0.25" />
            <stop offset="90%" stopColor="#E10600" stopOpacity="0" />
          </linearGradient>

          {/* Tyre gradient */}
          <linearGradient id="tyreRubber" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#2A2F3B" />
            <stop offset="50%" stopColor="#12151B" />
            <stop offset="100%" stopColor="#08090C" />
          </linearGradient>

          {/* Wheel rim gradient */}
          <radialGradient id="wheelRim" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#4A5260" />
            <stop offset="60%" stopColor="#1E232C" />
            <stop offset="100%" stopColor="#0E1015" />
          </radialGradient>
        </defs>

        {/* Ambient Ground Effect Glow */}
        <ellipse cx="500" cy="305" rx="420" ry="18" fill="url(#groundGlow)" />

        {/* Speed Streamlines (Airflow Aerodynamics) */}
        <g opacity="0.85">
          <path
            d="M 40 180 Q 220 170 380 195 T 720 185 T 980 160"
            stroke="url(#aeroFlow)"
            strokeWidth="1.5"
            strokeDasharray="8 6"
            className="animate-pulse"
          />
          <path
            d="M 60 160 Q 240 150 400 170 T 740 155 T 990 135"
            stroke="url(#aeroFlow)"
            strokeWidth="1.2"
            strokeDasharray="12 8"
          />
          <path
            d="M 20 210 Q 200 205 370 215 T 710 220 T 960 215"
            stroke="url(#aeroFlow)"
            strokeWidth="1"
            strokeDasharray="6 10"
          />
          <path
            d="M 120 130 Q 320 110 500 135 T 820 120 T 995 105"
            stroke="url(#aeroFlow)"
            strokeWidth="1"
            strokeOpacity="0.4"
          />
        </g>

        {/* Underfloor Ground Venturi Tunnels */}
        <path
          d="M 290 280 L 730 280 L 780 270 L 820 240 L 800 290 L 260 290 Z"
          fill="#0D0F14"
          stroke="#222630"
          strokeWidth="1"
        />

        {/* REAR WING ASSEMBLY */}
        <g id="rear-wing">
          {/* Endplates */}
          <path
            d="M 120 115 L 175 110 L 195 240 L 140 245 Z"
            fill="url(#carbonGradient)"
            stroke="#2A303D"
            strokeWidth="1.5"
          />
          {/* Main Plane & DRS Flap */}
          <rect x="135" y="118" width="55" height="12" rx="2" fill="#0E1015" stroke="#E10600" strokeWidth="1" />
          <rect x="138" y="134" width="50" height="8" rx="1.5" fill="#1C2028" />
          {/* DRS Actuator pod */}
          <rect x="160" y="110" width="8" height="18" rx="2" fill="#E10600" />
          {/* Swan Neck Wing Supports */}
          <path d="M 170 142 L 190 220 L 205 220 L 180 142 Z" fill="#14171E" stroke="#222630" />
        </g>

        {/* MAIN CHASSIS & ENGINE COVER */}
        <g id="bodywork">
          {/* Cockpit / Halo / Airbox */}
          <path
            d="M 520 140 C 500 140 480 175 460 190 L 360 205 C 300 215 250 225 210 230 L 220 260 L 580 260 L 610 230 C 580 190 550 140 520 140 Z"
            fill="url(#carbonGradient)"
            stroke="#222630"
            strokeWidth="1"
          />

          {/* Engine cover shark fin */}
          <path
            d="M 215 228 L 360 170 L 490 145 L 485 175 L 340 220 Z"
            fill="#14171E"
            stroke="#222630"
            strokeWidth="1"
          />

          {/* Racing Red Livery Slash */}
          <path
            d="M 330 208 L 470 178 L 560 215 L 530 230 L 420 218 L 310 232 Z"
            fill="url(#redLivery)"
          />

          {/* Airbox roll hoop */}
          <path
            d="M 485 142 C 495 130 525 130 535 142 L 530 185 L 480 185 Z"
            fill="#0E1015"
            stroke="#384050"
            strokeWidth="1.5"
          />
          {/* Air intake opening */}
          <ellipse cx="510" cy="155" rx="14" ry="12" fill="#08090B" stroke="#E10600" strokeWidth="1.5" />

          {/* Titanium Halo Protection Structure */}
          <path
            d="M 515 178 C 555 178 600 185 625 208 L 615 218 C 590 198 550 192 515 192 Z"
            fill="#2E3440"
            stroke="#4A5260"
            strokeWidth="1.5"
          />
          {/* Halo Central Strut */}
          <path d="M 605 208 L 620 230 L 610 230 L 598 210 Z" fill="#2E3440" />

          {/* Driver Helmet */}
          <ellipse cx="535" cy="192" rx="12" ry="10" fill="#E10600" />
          <path d="M 538 188 L 546 193 L 538 198 Z" fill="#F4F3EF" />

          {/* Sidepods with Sculpted Undercut */}
          <path
            d="M 430 220 C 470 210 520 215 570 225 L 585 265 L 380 268 C 395 245 410 230 430 220 Z"
            fill="#181B21"
            stroke="#2A303D"
            strokeWidth="1"
          />
          {/* Sidepod cooling louvres */}
          <line x1="430" y1="230" x2="455" y2="230" stroke="#0E1015" strokeWidth="2" />
          <line x1="435" y1="235" x2="465" y2="235" stroke="#0E1015" strokeWidth="2" />
          <line x1="440" y1="240" x2="475" y2="240" stroke="#0E1015" strokeWidth="2" />
          <line x1="445" y1="245" x2="480" y2="245" stroke="#0E1015" strokeWidth="2" />

          {/* Long Nosecone */}
          <path
            d="M 610 230 L 760 248 C 820 255 860 260 900 265 L 895 272 L 760 265 L 610 260 Z"
            fill="url(#carbonGradient)"
            stroke="#2A303D"
            strokeWidth="1"
          />
          {/* Nose tip Pirelli branding strip */}
          <path d="M 820 258 L 880 264 L 878 268 L 818 262 Z" fill="#E10600" />

          {/* FRONT WING ASSEMBLY */}
          <g id="front-wing">
            {/* Front wing main cascades */}
            <path
              d="M 850 265 L 945 268 C 960 269 970 272 975 282 L 870 286 L 845 275 Z"
              fill="#14171E"
              stroke="#2A303D"
              strokeWidth="1"
            />
            <path
              d="M 865 260 L 950 263 C 962 265 968 270 970 276 L 880 278 Z"
              fill="#0E1015"
              stroke="#E10600"
              strokeWidth="1"
            />
            {/* Front Wing Endplate */}
            <path
              d="M 930 245 L 965 240 L 975 285 L 935 288 Z"
              fill="url(#carbonGradient)"
              stroke="#384050"
              strokeWidth="1.5"
            />
            {/* Front Wing Outwash Diveplane */}
            <path d="M 940 255 Q 958 252 970 258" stroke="#E10600" strokeWidth="2" fill="none" />
          </g>

          {/* Floor Edge Wing & Strakes */}
          <path
            d="M 370 272 L 670 272 L 690 280 L 350 280 Z"
            fill="#0A0C0F"
            stroke="#E10600"
            strokeWidth="1"
          />
        </g>

        {/* REAR WHEEL & 18-INCH PIRELLI TYRE */}
        <g id="rear-wheel">
          {/* Tyre Outer Ring */}
          <circle cx="255" cy="235" r="58" fill="url(#tyreRubber)" stroke="#222630" strokeWidth="3" />
          {/* Red Soft / Yellow Medium Tyre Stripe (P-Zero decal) */}
          <circle cx="255" cy="235" r="50" fill="none" stroke={accentColor} strokeWidth="3.5" strokeDasharray="35 15 35 15" />
          {/* Wheel Rim Wheelcover (FIA 2022+ Aero Wheel Cover) */}
          <circle cx="255" cy="235" r="35" fill="url(#wheelRim)" stroke="#384050" strokeWidth="2" />
          {/* Wheel Hub Center Nut */}
          <circle cx="255" cy="235" r="8" fill="#E10600" />
          <circle cx="255" cy="235" r="3" fill="#F4F3EF" />
          {/* Rear Brake Duct Winglet */}
          <path d="M 230 180 L 265 180 L 255 205 L 225 200 Z" fill="#14171E" stroke="#222630" />
        </g>

        {/* FRONT WHEEL & 18-INCH PIRELLI TYRE */}
        <g id="front-wheel">
          {/* Front Tyre Outer Ring */}
          <circle cx="785" cy="242" r="55" fill="url(#tyreRubber)" stroke="#222630" strokeWidth="3" />
          {/* Tyre Compound Stripe */}
          <circle cx="785" cy="242" r="47" fill="none" stroke={accentColor} strokeWidth="3.5" strokeDasharray="32 14 32 14" />
          {/* Wheel Rim Aero Cover */}
          <circle cx="785" cy="242" r="32" fill="url(#wheelRim)" stroke="#384050" strokeWidth="2" />
          {/* Center Hub Lock */}
          <circle cx="785" cy="242" r="7" fill="#E10600" />
          <circle cx="785" cy="242" r="2.5" fill="#F4F3EF" />
          {/* Front Tyre Deflector Wake Control Winglet */}
          <path
            d="M 740 185 Q 770 185 790 200 L 780 215 Q 755 200 735 200 Z"
            fill="#14171E"
            stroke="#2E3440"
            strokeWidth="1.5"
          />
        </g>

        {/* SUSPENSION WISHBONES (Pushrod / Pullrod geometry) */}
        <g id="suspension" stroke="#4A5260" strokeWidth="2.5">
          {/* Front upper & lower wishbones */}
          <line x1="680" y1="230" x2="770" y2="225" />
          <line x1="675" y1="248" x2="765" y2="252" />
          <line x1="685" y1="225" x2="760" y2="252" stroke="#E10600" strokeWidth="1.5" />

          {/* Rear suspension rods */}
          <line x1="310" y1="235" x2="270" y2="225" />
          <line x1="305" y1="255" x2="275" y2="248" />
        </g>

        {/* TELEMETRY NODES & OVERLAYS */}
        {showOverlayNodes && (
          <g id="telemetry-nodes" className="font-mono text-[9px]">
            {/* Node 1: Front Wing Downforce */}
            <g>
              <circle cx="910" cy="240" r="3.5" fill="#E10600" className="animate-ping" />
              <circle cx="910" cy="240" r="3.5" fill="#E10600" />
              <line x1="910" y1="240" x2="910" y2="200" stroke="#E10600" strokeWidth="1" strokeDasharray="2 2" />
              <rect x="830" y="175" width="140" height="22" rx="4" fill="#111318" stroke="#222630" />
              <text x="840" y="190" fill="#F4F3EF" fontWeight="600">DF: {flDownforce}</text>
            </g>

            {/* Node 2: Tyre Surface Temp */}
            <g>
              <circle cx="785" cy="185" r="3.5" fill="#10B981" />
              <line x1="785" y1="185" x2="785" y2="135" stroke="#10B981" strokeWidth="1" strokeDasharray="2 2" />
              <rect x="720" y="110" width="125" height="22" rx="4" fill="#111318" stroke="#222630" />
              <text x="730" y="125" fill="#10B981" fontWeight="600">TYRE: {tyreTemp}</text>
            </g>

            {/* Node 3: DRS State */}
            <g>
              <circle cx="165" cy="110" r="3.5" fill="#E10600" />
              <line x1="165" y1="110" x2="165" y2="70" stroke="#E10600" strokeWidth="1" strokeDasharray="2 2" />
              <rect x="100" y="45" width="125" height="22" rx="4" fill="#111318" stroke="#E10600" strokeWidth="1" />
              <text x="110" y="60" fill="#F4F3EF" fontWeight="700">{drsState}</text>
            </g>

            {/* Node 4: Power Unit & Energy Recovery */}
            <g>
              <circle cx="470" cy="205" r="3.5" fill="#38BDF8" />
              <line x1="470" y1="205" x2="470" y2="85" stroke="#38BDF8" strokeWidth="1" strokeDasharray="2 2" />
              <rect x="410" y="60" width="120" height="22" rx="4" fill="#111318" stroke="#222630" />
              <text x="420" y="75" fill="#38BDF8" fontWeight="600">{ersDeploy}</text>
            </g>
          </g>
        )}
      </svg>
    </div>
  );
};
