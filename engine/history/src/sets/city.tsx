// The city set: a hill outside an old walled city by a river, drawn as Córdoba (the old bridge; the great mosque only
// as a far roofline). Layers, far to near: the sky, far hills, the upper town and the walled city with the river and
// the bridge, birds, olive and cypress trees, the hill (the stage, p = 1), and the near field (p = 1.12) where a crowd
// stands in two rows.
import React from "react";
import { Cam, INK, camT, rnd } from "../lib/util";
import { Sky, type Time } from "./light";
import { Bird, Cloud, Rock, Shrub, Tufts, loop } from "./common";

export type SetProps = { f: number; cam: Cam; vw: number; vh: number; stage?: React.ReactNode; front?: React.ReactNode; time?: Time; variant?: string };

const House: React.FC<{ x: number; y: number; w: number; h: number; i: number }> = ({ x, y, w, h, i }) => (
  <g>
    <rect x={x} y={y - h} width={w} height={h} fill={i % 3 ? "#ead3a6" : "#e2c697"} stroke="#9c7d58" strokeWidth={1.6} />
    <rect x={x + w} y={y - h + 4} width={w * 0.28} height={h - 4} fill="#c9aa7c" stroke="#9c7d58" strokeWidth={1.6} />
    <path d={`M ${x - 4} ${y - h} L ${x + w * 0.5} ${y - h - 12 - (i % 2) * 4} L ${x + w + 4} ${y - h} Z`} fill={i % 2 ? "#c4704c" : "#b8643f"} stroke="#8a4a30" strokeWidth={1.4} />
    {i % 2 ? <rect x={x + w * 0.35} y={y - h * 0.62} width={w * 0.18} height={h * 0.28} rx={w * 0.09} fill="#6e5440" /> : null}
  </g>
);

// the upper town climbing behind the river wall: smaller and paler with distance
const UpperTown: React.FC = () => {
  const out: React.ReactNode[] = [];
  for (let i = 0; i < 40; i++) {
    const x = 380 + i * 31 + rnd(i + 200) * 12, w = 20 + rnd(i + 203) * 14, h = 16 + rnd(i + 209) * 20;
    const y = 586 - Math.sin((i / 40) * Math.PI) * 26 - rnd(i + 221) * 8;
    out.push(<rect key={`u${i}`} x={x} y={y - h} width={w} height={h} fill={i % 3 ? "#efdfbd" : "#e8d4ad"} stroke="#b39a78" strokeWidth={1.2} />);
    out.push(<path key={`r${i}`} d={`M ${x - 3} ${y - h} L ${x + w / 2} ${y - h - 8} L ${x + w + 3} ${y - h} Z`} fill={i % 2 ? "#d08a68" : "#c98060"} opacity={0.85} />);
  }
  return <g opacity={0.92}>{out}</g>;
};

const City: React.FC = () => {
  const houses: React.ReactNode[] = [];
  for (let i = 0; i < 34; i++) {
    const x = 360 + i * 34 + rnd(i) * 14, w = 26 + rnd(i + 3) * 18, h = 22 + rnd(i + 9) * 30;
    houses.push(<House key={i} x={x} y={612 - rnd(i + 21) * 10} w={w} h={h} i={i} />);
  }
  return (
    <g>
      {/* the great mosque: long low roofs with many ridges, and a square minaret, far away */}
      <rect x={880} y={548} width={330} height={60} fill="#e6cfa3" stroke="#9c7d58" strokeWidth={1.6} />
      {Array.from({ length: 11 }, (_, k) => (
        <path key={k} d={`M ${880 + k * 30} 548 L ${895 + k * 30} 536 L ${910 + k * 30} 548 Z`} fill="#c06b47" stroke="#8a4a30" strokeWidth={1.2} />
      ))}
      <rect x={1214} y={470} width={34} height={138} fill="#ecd7ac" stroke="#9c7d58" strokeWidth={1.8} />
      <rect x={1220} y={452} width={22} height={20} fill="#ecd7ac" stroke="#9c7d58" strokeWidth={1.6} />
      <path d="M 1218 452 Q 1231 432 1244 452 Z" fill="#cf9a5a" stroke="#9c7d58" strokeWidth={1.4} />
      {[0, 1, 2].map((k) => <path key={k} d={`M ${1222 + k * 8} 500 q 3 -8 6 0 v 12 h -6 z`} fill="#7d6247" />)}
      {houses}
      {/* the wall along the river, with towers */}
      <path d="M 300 640 L 300 606 L 1640 606 L 1640 640 Z" fill="#e0c493" stroke="#9c7d58" strokeWidth={1.8} />
      {Array.from({ length: 56 }, (_, k) => (
        <rect key={k} x={300 + k * 24} y={598} width={13} height={9} fill="#e0c493" stroke="#9c7d58" strokeWidth={1.2} />
      ))}
      {[340, 610, 905, 1290, 1585].map((x, k) => (
        <g key={k}>
          <rect x={x} y={578} width={38} height={62} fill="#d8b986" stroke="#9c7d58" strokeWidth={1.6} />
          {[0, 1, 2].map((j) => <rect key={j} x={x + j * 14} y={571} width={9} height={8} fill="#d8b986" stroke="#9c7d58" strokeWidth={1.1} />)}
        </g>
      ))}
      {/* palms over the wall */}
      {[470, 760, 1120, 1450].map((x, k) => (
        <g key={k} transform={`translate(${x} 600)`}>
          <path d="M 0 0 Q 4 -40 -2 -70" stroke="#7a5a3a" strokeWidth={5} fill="none" />
          {[-60, -25, 15, 50, 90, 140].map((a, j) => (
            <path key={j} transform={`translate(-2 -70) rotate(${a})`} d="M 0 0 Q 18 -10 36 4 Q 18 -2 0 0 Z" fill="#6f8048" stroke="#4d5a30" strokeWidth={1.2} />
          ))}
        </g>
      ))}
    </g>
  );
};

const Bridge: React.FC = () => (
  <g>
    <path d="M 120 652 L 760 664 L 760 684 L 120 672 Z" fill="#d6bb8c" stroke="#8f7252" strokeWidth={2} />
    {Array.from({ length: 9 }, (_, k) => {
      const x = 140 + k * 68, y = 674 + k * 1.3;
      return <path key={k} d={`M ${x} ${y + 26} L ${x} ${y + 4} Q ${x + 24} ${y - 14} ${x + 48} ${y + 4} L ${x + 48} ${y + 26} Z`} fill="#86a39d" stroke="#8f7252" strokeWidth={1.6} />;
    })}
    <path d="M 120 652 L 760 664" stroke="#8f7252" strokeWidth={3} />
  </g>
);

const Olive: React.FC<{ x: number; y: number; s: number; i: number }> = ({ x, y, s, i }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <path d="M -6 0 Q -10 -30 -2 -56 Q 4 -30 8 0 Z" fill="#6b4f35" stroke={INK} strokeWidth={2.5} />
    <path d="M -64 -60 Q -70 -104 -24 -108 Q -6 -138 30 -116 Q 72 -118 66 -74 Q 76 -40 30 -44 Q 0 -30 -30 -42 Q -66 -36 -64 -60 Z" fill={i % 2 ? "#87925a" : "#7c8a52"} stroke={INK} strokeWidth={3} strokeLinejoin="round" />
    <path d="M -40 -62 Q -10 -50 30 -58" stroke="#5f6b3a" strokeWidth={4} fill="none" opacity={0.6} />
  </g>
);

const Cypress: React.FC<{ x: number; y: number; s: number }> = ({ x, y, s }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <path d="M 0 -190 Q 22 -120 20 -40 Q 18 -4 0 0 Q -18 -4 -20 -40 Q -22 -120 0 -190 Z" fill="#56653a" stroke={INK} strokeWidth={3} strokeLinejoin="round" />
    <path d="M 2 -150 Q 10 -100 8 -30" stroke="#3f4c2a" strokeWidth={4} fill="none" opacity={0.6} />
  </g>
);

export const CitySet: React.FC<SetProps> = ({ f, cam, vw, vh, stage, front, time }) => {
  const T = (p: number) => camT(cam, p, vw, vh);
  return (
    <svg width={vw} height={vh} viewBox={`0 0 ${vw} ${vh}`} style={{ position: "absolute", inset: 0 }}>
      <defs>
        <linearGradient id="sky-city" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#a6c6c2" />
          <stop offset="0.55" stopColor="#e7dcbf" />
          <stop offset="1" stopColor="#f2d3a0" />
        </linearGradient>
      </defs>
      {/* sky: a painted wash, teal to sand */}
      <g transform={T(0.08)}>
        <rect x={-2400} y={-1400} width={6600} height={1990} fill="url(#sky-city)" />
        <rect x={-2400} y={589} width={6600} height={1400} fill="#f2d3a0" />
        <circle cx={430} cy={250} r={74} fill="#fff3d4" opacity={0.9} />
        <Cloud x={loop(f, -200, 0.25, -700, 2700)} y={170} s={1.2} />
        <Cloud x={loop(f, 700, 0.2, -700, 2700)} y={110} s={0.9} />
        <Cloud x={loop(f, 1500, 0.225, -700, 2700)} y={230} s={1.05} />
        <Cloud x={loop(f, -300, 0.25, -700, 2700)} y={150} s={0.8} />
        <Sky time={time} f={f} />
      </g>
      {/* far hills */}
      <g transform={T(0.25)}>
        <path d="M -3000 560 Q -2000 500 -1000 540 Q -400 470 200 520 Q 600 460 980 510 Q 1400 450 1800 500 Q 2200 470 2600 520 Q 3400 480 5000 530 L 5000 2000 L -3000 2000 Z" fill="#c4c5a2" />
        <path d="M -3000 600 Q -1500 560 -600 590 Q 0 540 500 580 Q 1000 530 1500 572 Q 2000 540 2600 580 Q 3600 550 5000 590 L 5000 2000 L -3000 2000 Z" fill="#b2b98f" />
      </g>
      {/* the city and the river */}
      <g transform={T(0.42)}>
        <UpperTown />
        <City />
        <rect x={-3000} y={636} width={8000} height={70} fill="#9dbab2" />
        {/* each dash drifts downstream and fades out before it wraps back 160 units (wrapped in plain view, a dash
            jumped about once a second in every river shot of T09's demo) */}
        {Array.from({ length: 24 }, (_, k) => {
          const ph = (f * 0.6 + k * 37) % 160;
          return <path key={k} d={`M ${-1400 + k * 160 + ph} ${648 + (k % 4) * 13} l 46 0`} stroke="#cfe0d6" strokeWidth={3} strokeLinecap="round" opacity={0.8 * Math.min(1, ph / 30, (160 - ph) / 30)} />;
        })}
        <Bridge />
        <path d="M -3000 700 Q 400 686 1200 700 Q 1900 712 5000 698 L 5000 2000 L -3000 2000 Z" fill="#a9ac74" />
      </g>
      {/* birds over the river */}
      <g transform={T(0.5)}>
        {[0, 1, 2].map((k) => (
          <Bird key={k} x={loop(f, k * 260 - 300, 2.2 + k * 0.4, -1100, 2900)} y={300 + k * 46 + Math.sin(f / 20 + k) * 12} f={f} s={1 - k * 0.15} seed={k * 2} />
        ))}
      </g>
      {/* mid ground trees */}
      <g transform={T(0.68)}>
        <path d="M -3500 760 Q -1500 735 -600 752 Q 300 730 900 752 Q 1500 770 2600 744 Q 3800 730 5500 750 L 5500 2400 L -3500 2400 Z" fill="#b9a66c" />
        {[[-900, 790, 0.85], [-520, 800, 1.0], [-180, 790, 0.9], [60, 800, 1.1], [300, 780, 0.8], [660, 795, 0.95], [860, 780, 0.75], [2300, 790, 0.9], [2650, 800, 1]].map(([x, y, s], i) => <Olive key={i} x={x} y={y} s={s} i={i} />)}
        {[[-700, 800, 1.0], [-60, 800, 1.1], [180, 790, 0.9], [760, 788, 1.0], [960, 780, 0.8], [2480, 795, 1.0]].map(([x, y, s], i) => <Cypress key={i} x={x} y={y} s={s} />)}
      </g>
      {/* the hill (the stage) */}
      <g transform={T(1)}>
        <path d="M 980 1300 Q 1080 900 1230 708 Q 1300 652 1420 650 Q 1560 648 1640 690 Q 1800 760 2400 820 Q 3200 880 4200 880 L 4200 2400 L 980 2400 Z" fill="#d1a866" stroke={INK} strokeWidth={5} strokeLinejoin="round" />
        <path d="M 1250 720 Q 1300 690 1360 700 M 1500 690 Q 1560 680 1610 710 M 1120 900 Q 1160 860 1210 850 M 1680 760 Q 1760 780 1830 790" stroke="#a9813f" strokeWidth={4} fill="none" strokeLinecap="round" />
        {Array.from({ length: 26 }, (_, k) => {
          const x = 1080 + rnd(k) * 900, y = 700 + rnd(k + 40) * 380;
          if (y < 650 + Math.max(0, (1240 - x) * 1.6) || (x > 1640 && y < 700 + (x - 1640) * 0.42)) return null;
          return <path key={k} d={`M ${x} ${y} l -6 -16 M ${x + 5} ${y} l 2 -20 M ${x + 10} ${y} l 8 -14`} stroke="#8d7a3e" strokeWidth={3} strokeLinecap="round" />;
        })}
        <path d="M 1236 706 Q 1330 676 1420 676 Q 1520 676 1600 700 Q 1500 694 1420 694 Q 1320 694 1236 706 Z" fill="#b98f52" opacity={0.6} />
        <path d="M 1330 1300 Q 1360 1100 1460 980 Q 1540 880 1520 760" stroke="#e2c58a" strokeWidth={22} fill="none" strokeLinecap="round" opacity={0.75} />
        {[[1180, 860, 1], [1760, 830, 0.8], [1900, 900, 1.1], [1280, 1010, 0.9]].map(([x, y, k], i) => <Shrub key={`sh${i}`} x={x} y={y} s={k} i={i} />)}
        <Rock x={1290} y={664} s={0.8} />
        <Rock x={1585} y={676} s={1.0} />
        <Rock x={1700} y={738} s={0.7} />
        {stage}
      </g>
      {/* the near field and the crowd */}
      <g transform={T(1.12)}>
        <path d="M -3500 950 Q -2700 930 -1900 945 T -600 938 T 900 930 Q 1140 942 1250 1050 Q 1330 1150 1350 1400 L 1350 2400 L -3500 2400 Z" fill="#c8b077" stroke={INK} strokeWidth={5} strokeLinejoin="round" />
        <path d="M 980 960 Q 1120 990 1190 1070 M 760 990 Q 860 980 940 1010" stroke="#a9904f" strokeWidth={4} fill="none" strokeLinecap="round" />
        <Tufts n={40} x0={-1700} x1={1100} y={() => 942} dy={160} c="#8d7a3e" seed={7} />
        {front}
      </g>
    </svg>
  );
};
