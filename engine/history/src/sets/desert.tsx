// The desert set: a pale sky, flat-topped mesas, far dunes with a caravan crossing slowly along a crest, an oasis with
// palms (left of the pond, never behind a spot people stand on), mud houses and a well, a hill at the crest, the dunes people stand on (the stage, p = 1), and in front (p = 1.12) a camp: a
// striped tent, saddle bags, a clay pot on stones by a fire of paper flames (a cooking pot: it fits any century).
import React from "react";
import { INK, camT, rnd } from "../lib/util";
import { Bird, Cloud, Palm, Rock, Shrub, groundPath, loop } from "./common";
import { SETS } from "./info";
import type { SetProps } from "./city";
import { Sky } from "./light";

const Camel: React.FC<{ x: number; y: number; s: number; f: number; i: number; rider?: boolean }> = ({ x, y, s, f, i, rider }) => {
  const g = f / 7 + i * 1.7;
  const leg = (k: number) => Math.sin(g + k * Math.PI) * 12;
  const c = i % 2 ? "#a77b52" : "#9a6e47";
  return (
    <g transform={`translate(${x} ${y + Math.abs(Math.sin(g)) * -2}) scale(${-s} ${s})`}>
      {[[-40, 0], [-24, 1], [30, 1], [44, 0]].map(([lx, k], j) => (
        <path key={j} d={`M ${lx} -70 L ${lx + leg(k + j * 0.5)} 0`} stroke={INK} strokeWidth={9} strokeLinecap="round" />
      ))}
      {[[-40, 0], [-24, 1], [30, 1], [44, 0]].map(([lx, k], j) => (
        <path key={`i${j}`} d={`M ${lx} -70 L ${lx + leg(k + j * 0.5)} 0`} stroke={c} strokeWidth={5} strokeLinecap="round" />
      ))}
      <path d="M -60 -66 Q -64 -100 -30 -104 Q -8 -150 16 -108 Q 40 -112 56 -88 Q 62 -66 50 -60 Q 0 -52 -60 -66 Z" fill={c} stroke={INK} strokeWidth={4} strokeLinejoin="round" />
      <path d="M 52 -86 Q 76 -96 80 -130 Q 84 -150 104 -150 Q 118 -146 116 -134 Q 100 -134 96 -120 Q 92 -90 60 -66 Z" fill={c} stroke={INK} strokeWidth={4} strokeLinejoin="round" />
      {rider ? (
        <g>
          <path d="M -8 -130 Q -12 -168 4 -176 Q 20 -168 16 -130 Z" fill={i % 2 ? "#efe3c8" : "#3f6f6a"} stroke={INK} strokeWidth={3.5} />
          <circle cx={4} cy={-190} r={15} fill="#c98b5e" stroke={INK} strokeWidth={3.5} />
          <path d="M -12 -196 Q 4 -214 20 -196 Q 4 -202 -12 -196 Z" fill="#f6f0e2" stroke={INK} strokeWidth={3} />
        </g>
      ) : (
        <path d="M -30 -104 L 30 -108 L 26 -92 L -26 -90 Z" fill="#b4452f" stroke={INK} strokeWidth={3} />
      )}
    </g>
  );
};

const Mesas: React.FC = () => {
  let d = "M -3000 640";
  let x = -3000;
  for (let i = 0; x < 5000; i++) {
    const w = 260 + rnd(i + 5) * 420, gap = 120 + rnd(i + 9) * 380, h = 40 + rnd(i + 13) * 70;
    d += ` L ${x + gap} 640 L ${x + gap + 40} ${640 - h} L ${x + gap + w - 40} ${640 - h} L ${x + gap + w} 640`;
    x += gap + w;
  }
  return <path d={`${d} L 5000 640 L 5000 2000 L -3000 2000 Z`} fill="#d4ae8c" />;
};

const MudHouse: React.FC<{ x: number; y: number; w: number; h: number; i: number }> = ({ x, y, w, h, i }) => (
  <g>
    <path d={`M ${x} ${y} L ${x} ${y - h} L ${x + w} ${y - h} L ${x + w} ${y} Z`} fill={i % 2 ? "#d9b27c" : "#cfa56e"} stroke={INK} strokeWidth={3} strokeLinejoin="round" />
    {Array.from({ length: Math.floor(w / 22) }, (_, k) => (
      <path key={k} d={`M ${x + 6 + k * 22} ${y - h} l 5 -10 l 5 10`} fill={i % 2 ? "#d9b27c" : "#cfa56e"} stroke={INK} strokeWidth={2.5} />
    ))}
    <path d={`M ${x + w * 0.4} ${y} L ${x + w * 0.4} ${y - h * 0.5} Q ${x + w * 0.5} ${y - h * 0.62} ${x + w * 0.6} ${y - h * 0.5} L ${x + w * 0.6} ${y} Z`} fill="#6e5440" stroke={INK} strokeWidth={2.5} />
    <rect x={x + w * 0.12} y={y - h * 0.7} width={w * 0.12} height={h * 0.16} fill="#6e5440" />
  </g>
);

const Fire: React.FC<{ x: number; y: number; f: number }> = ({ x, y, f }) => {
  const flame = (k: number, c: string, sc: number) => {
    const a = Math.sin(f / 3 + k) * 6, b = Math.cos(f / 4 + k * 2) * 5;
    return <path key={`${k}${c}`} d={`M ${-28 * sc} 0 Q ${-34 * sc + a} ${-50 * sc} ${b} ${-96 * sc} Q ${30 * sc + a} ${-50 * sc} ${28 * sc} 0 Z`} fill={c} stroke={INK} strokeWidth={3} strokeLinejoin="round" />;
  };
  return (
    <g transform={`translate(${x} ${y})`}>
      <path d="M -60 -6 L 50 -22 M -50 -22 L 60 -6" stroke="#6b4a2a" strokeWidth={14} strokeLinecap="round" />
      <path d="M -60 -6 L 50 -22 M -50 -22 L 60 -6" stroke={INK} strokeWidth={3} strokeLinecap="round" opacity={0.5} />
      {flame(0, "#d9752f", 1)}
      {flame(1, "#f0b13d", 0.66)}
      {flame(2, "#fbe39a", 0.34)}
      {[-70, -40, 40, 70].map((sx, k) => <ellipse key={k} cx={sx} cy={-2} rx={18} ry={11} fill="#a59a88" stroke={INK} strokeWidth={3} />)}
    </g>
  );
};

const Tent: React.FC<{ x: number; y: number }> = ({ x, y }) => (
  <g transform={`translate(${x} ${y})`}>
    <path d="M -230 0 L -170 -210 L 170 -230 L 250 0 Z" fill="#3a2e28" stroke={INK} strokeWidth={5} strokeLinejoin="round" />
    {[-150, -80, -10, 60, 130].map((sx, k) => (
      <path key={k} d={`M ${sx - 40} 0 L ${sx + 4} -220 L ${sx + 30} -221 L ${sx - 10} 0 Z`} fill={k % 2 ? "#8a3b2a" : "#efe3c8"} opacity={0.9} />
    ))}
    <path d="M -230 0 L -170 -210 L 170 -230 L 250 0" stroke={INK} strokeWidth={5} fill="none" strokeLinejoin="round" />
    <path d="M -60 0 L -40 -150 L 40 -152 L 60 0 Z" fill="#2a1e16" opacity={0.7} />
    <path d="M -170 -210 L -260 -20 M 170 -230 L 290 -16" stroke="#6b4a2a" strokeWidth={4} />
  </g>
);

const ClayPot: React.FC<{ x: number; y: number }> = ({ x, y }) => (
  <g transform={`translate(${x} ${y})`}>
    {/* two stones, then a round clay pot with a wide mouth and a rolled rim */}
    <path d="M -40 0 Q -42 -16 -26 -18 Q -14 -16 -14 0 Z M 14 0 Q 14 -16 28 -18 Q 42 -16 40 0 Z" fill="#9a8a74" stroke={INK} strokeWidth={3} strokeLinejoin="round" />
    <path d="M -34 -14 Q -44 -50 -22 -62 L 22 -62 Q 44 -50 34 -14 Q 0 -2 -34 -14 Z" fill="#b5663f" stroke={INK} strokeWidth={3.5} strokeLinejoin="round" />
    <path d="M -26 -62 Q 0 -70 26 -62 L 24 -70 Q 0 -78 -24 -70 Z" fill="#c97a4f" stroke={INK} strokeWidth={3} strokeLinejoin="round" />
    <path d="M -30 -40 Q 0 -32 30 -40" stroke="#8d4a2c" strokeWidth={3} fill="none" strokeLinecap="round" />
  </g>
);

export const DesertSet: React.FC<SetProps> = ({ f, cam, vw, vh, stage, front, time }) => {
  const T = (p: number) => camT(cam, p, vw, vh);
  const dune = SETS.desert.areas.dune.ground;
  const near = (x: number) => 942 + Math.sin(x / 420) * 10;
  // the caravan's first camel: in view from the start, it wraps far off both sides (every 2 min 50 s)
  const car = loop(f, 1900, -0.9, -1700, 3000);
  return (
    <svg width={vw} height={vh} viewBox={`0 0 ${vw} ${vh}`} style={{ position: "absolute", inset: 0 }}>
      <defs>
        <linearGradient id="sky-desert" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#a9c6c9" />
          <stop offset="0.6" stopColor="#f0dfbd" />
          <stop offset="1" stopColor="#f4d8a8" />
        </linearGradient>
      </defs>
      <g transform={T(0.08)}>
        <rect x={-2400} y={-1400} width={6600} height={2000} fill="url(#sky-desert)" />
        <rect x={-2400} y={599} width={6600} height={1400} fill="#f4d8a8" />
        <circle cx={1480} cy={230} r={70} fill="#fff1cf" opacity={0.95} />
        <Cloud x={loop(f, 200, 0.12, -700, 2700)} y={160} s={0.7} />
        <Cloud x={loop(f, 1900, 0.12, -700, 2700)} y={120} s={0.6} />
        <Sky time={time} f={f} />
      </g>
      <g transform={T(0.2)}>
        <Mesas />
      </g>
      <g transform={T(0.32)}>
        <path d="M -3000 670 Q -2200 630 -1500 660 Q -700 625 0 662 Q 700 630 1400 664 Q 2100 628 2800 660 Q 3600 630 5000 664 L 5000 2000 L -3000 2000 Z" fill="#e7c38e" />
        <path d="M -3000 690 Q -1800 662 -600 684 Q 600 660 1800 686 Q 3000 664 5000 684" stroke="#f3d9a8" strokeWidth={6} fill="none" opacity={0.8} />
      </g>
      {/* the caravan, far away, crossing along a crest */}
      <g transform={T(0.45)}>
        <path d="M -3000 712 Q -1600 690 -300 704 Q 900 684 2100 706 Q 3300 690 5000 708 L 5000 2000 L -3000 2000 Z" fill="#e9c58b" />
        {Array.from({ length: 6 }, (_, k) => (
          <Camel key={k} x={car - k * 92} y={702 - Math.sin((car - k * 92) / 600) * 4} s={0.42} f={f} i={k} rider={k % 2 === 0} />
        ))}
        <Bird x={loop(f, 600, 1.6, -1100, 2900)} y={420 + Math.sin(f / 25) * 10} f={f} s={0.8} seed={1} />
        <Bird x={loop(f, 680, 1.6, -1100, 2900)} y={450 + Math.sin(f / 23) * 10} f={f} s={0.65} seed={3} />
      </g>
      {/* the oasis */}
      <g transform={T(0.68)}>
        <path d="M -3500 760 Q -1800 745 -400 756 Q 600 742 1700 760 Q 3200 748 5500 758 L 5500 2400 L -3500 2400 Z" fill="#e4bd7f" />
        <ellipse cx={520} cy={782} rx={230} ry={24} fill="#8fb3a9" stroke={INK} strokeWidth={3} />
        <MudHouse x={120} y={772} w={150} h={84} i={0} />
        {/* with the others, left of the pond: at x 760 its corner stood behind the hip of whoever stood at the oasis */}
        <MudHouse x={-420} y={770} w={120} h={70} i={1} />
        <MudHouse x={-200} y={774} w={130} h={64} i={2} />
        {[[300, 790, 0.85], [420, 784, 1.0], [180, 788, 0.9], [60, 786, 0.75], [-150, 792, 0.8], [-40, 792, 0.7]].map(([x, y, s], i) => <Palm key={i} x={x} y={y} s={s} f={f} i={i} />)}
        <g transform="translate(560 800)">
          <ellipse cx={0} cy={0} rx={46} ry={14} fill="#a59a88" stroke={INK} strokeWidth={3} />
          <path d="M -46 0 L -46 -26 Q 0 -40 46 -26 L 46 0 Q 0 14 -46 0 Z" fill="#b8ab96" stroke={INK} strokeWidth={3} />
          <path d="M -40 -30 L -40 -86 L 40 -86 L 40 -30 M -46 -86 L 46 -86" stroke="#6b4a2a" strokeWidth={6} fill="none" />
        </g>
      </g>
      {/* the dunes people stand on (the stage) */}
      <g transform={T(1)}>
        <path d={groundPath(dune, -3500, 5500, 2400)} fill="#e8c27f" stroke={INK} strokeWidth={5} strokeLinejoin="round" />
        {Array.from({ length: 34 }, (_, k) => {
          const x = -1400 + k * 120 + rnd(k) * 60, y = dune(x) + 40 + rnd(k + 9) * 220;
          return <path key={k} d={`M ${x} ${y} q 30 -10 60 0 q 30 10 60 0`} stroke="#cf9f5c" strokeWidth={4} fill="none" strokeLinecap="round" />;
        })}
        <Rock x={1720} y={dune(1720) + 6} s={0.9} c="#c9a77a" />
        <Rock x={260} y={dune(260) + 8} s={0.7} c="#c9a77a" />
        <Shrub x={1880} y={dune(1880) + 4} s={0.9} i={0} dry />
        <Shrub x={-180} y={dune(-180) + 4} s={0.8} i={1} dry />
        {stage}
      </g>
      {/* the camp, in front */}
      <g transform={T(1.12)}>
        <path d={groundPath(near, -3500, 5500, 2400)} fill="#f0cf8f" stroke={INK} strokeWidth={5} strokeLinejoin="round" />
        {Array.from({ length: 24 }, (_, k) => {
          const x = -1400 + k * 160 + rnd(k + 40) * 80, y = near(x) + 30 + rnd(k + 49) * 170;
          return <path key={k} d={`M ${x} ${y} q 26 -8 52 0`} stroke="#d4a866" strokeWidth={4} fill="none" strokeLinecap="round" />;
        })}
        <Tent x={70} y={near(70) + 26} />
        <Fire x={1610} y={near(1610) + 40} f={f} />
        <ClayPot x={1500} y={near(1500) + 44} />
        <g transform={`translate(1880 ${near(1880) + 40})`}>
          <path d="M -60 0 Q -64 -50 -20 -56 L 40 -56 Q 66 -50 62 0 Z" fill="#8a3b2a" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
          <path d="M -50 -30 L 52 -30" stroke="#efe3c8" strokeWidth={6} strokeDasharray="12 8" />
        </g>
        {front}
      </g>
    </svg>
  );
};
