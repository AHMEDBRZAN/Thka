// Pieces every set shares: paper clouds, birds, palms, rocks, shrubs, and a ground band drawn from a ground line.
// The look: flat gouache colours, a dark-brown ink line (never black), no glows, no glossy gradients.
import React from "react";
import { INK } from "../lib/util";

/** where a thing that crosses the sky or the far land again and again is: from x0 at frame 0, v units a frame, it
 * wraps from one end of [lo, hi] to the other, both well outside anything a camera can show (it popped in on screen
 * when it wrapped inside the frame) */
export const loop = (f: number, x0: number, v: number, lo: number, hi: number) => {
  const span = hi - lo;
  return lo + ((((x0 - lo + v * f) % span) + span) % span);
};

export const Cloud: React.FC<{ x: number; y: number; s: number }> = ({ x, y, s }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <path d="M -150 30 Q -160 -10 -110 -14 Q -100 -64 -40 -56 Q -10 -96 50 -70 Q 110 -80 118 -28 Q 168 -24 158 30 Z" fill="#fbf3e2" />
    <path d="M -150 30 Q -60 12 158 30 Q 150 44 120 46 L -128 46 Q -152 44 -150 30 Z" fill="#ead7b6" />
  </g>
);

export const Bird: React.FC<{ x: number; y: number; f: number; s?: number; seed: number }> = ({ x, y, f, s = 1, seed }) => {
  const flap = Math.sin(f / 3.2 + seed) * 10;
  return <path transform={`translate(${x} ${y}) scale(${s})`} d={`M -18 ${-flap * 0.4} Q -9 ${-6 - flap} 0 0 Q 9 ${-6 - flap} 18 ${-flap * 0.4}`} stroke="#4a3a2e" strokeWidth={3.5} fill="none" strokeLinecap="round" />;
};

export const Palm: React.FC<{ x: number; y: number; s: number; f?: number; i?: number }> = ({ x, y, s, f = 0, i = 0 }) => {
  const sway = Math.sin(f / 40 + i) * 3;
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <path d={`M -6 0 Q 4 -90 ${-4 + sway} -190 L ${6 + sway} -190 Q 16 -90 8 0 Z`} fill="#8a6440" stroke={INK} strokeWidth={3} strokeLinejoin="round" />
      {[0, 1, 2, 3, 4, 5].map((k) => (
        <path key={`r${k}`} d={`M -4 ${-30 - k * 28} L 8 ${-34 - k * 28}`} stroke="#5f4228" strokeWidth={3} />
      ))}
      {[-150, -110, -70, -30, 15, 60, 105, 150].map((a, j) => (
        <path
          key={j}
          transform={`translate(${1 + sway} -192) rotate(${a + sway * 2})`}
          d="M 0 0 Q 40 -26 92 8 Q 60 -4 40 4 Q 22 -6 0 0 Z"
          fill={j % 2 ? "#6f8048" : "#7d8f50"}
          stroke={INK}
          strokeWidth={3}
          strokeLinejoin="round"
        />
      ))}
    </g>
  );
};

export const Rock: React.FC<{ x: number; y: number; s: number; c?: string }> = ({ x, y, s, c = "#c6aa80" }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <path d="M -40 0 Q -44 -28 -14 -36 Q 16 -44 36 -22 Q 46 -6 40 0 Z" fill={c} stroke={INK} strokeWidth={3.5} strokeLinejoin="round" />
    <path d="M -18 -24 Q 0 -30 18 -20" stroke="#8f7656" strokeWidth={3} fill="none" />
  </g>
);

export const Shrub: React.FC<{ x: number; y: number; s: number; i: number; dry?: boolean }> = ({ x, y, s, i, dry }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    {dry ? (
      <path d="M 0 0 L -22 -40 M 0 0 L -6 -52 M 0 0 L 12 -46 M 0 0 L 28 -30 M -12 -22 L -26 -30 M 8 -26 L 20 -40" stroke="#8a6a3c" strokeWidth={4} strokeLinecap="round" fill="none" />
    ) : (
      <path d="M -34 0 Q -40 -30 -14 -34 Q 0 -54 18 -38 Q 42 -38 36 0 Z" fill={i % 2 ? "#8c9356" : "#7d8a4e"} stroke={INK} strokeWidth={3} strokeLinejoin="round" />
    )}
  </g>
);

/** a ground band from a ground line: filled down to `bottom`, inked along its top */
export const groundPath = (fn: (x: number) => number, x0: number, x1: number, bottom: number, step = 60) => {
  let d = `M ${x0} ${fn(x0)}`;
  for (let x = x0 + step; x <= x1; x += step) d += ` L ${x} ${fn(x).toFixed(1)}`;
  return `${d} L ${x1} ${bottom} L ${x0} ${bottom} Z`;
};

/** tufts of grass or sand marks scattered on a band (seeded, so they never jump between frames) */
export const Tufts: React.FC<{ n: number; x0: number; x1: number; y: (x: number) => number; dy: number; c: string; seed: number }> = ({ n, x0, x1, y, dy, c, seed }) => {
  const out: React.ReactNode[] = [];
  for (let k = 0; k < n; k++) {
    const r = (i: number) => {
      const v = Math.sin((k + seed * 31) * 127.1 + i * 311.7) * 43758.5453;
      return v - Math.floor(v);
    };
    const x = x0 + r(1) * (x1 - x0), yy = y(x) + 18 + r(2) * dy;
    out.push(<path key={k} d={`M ${x} ${yy} l -6 -15 M ${x + 5} ${yy} l 2 -19 M ${x + 10} ${yy} l 8 -13`} stroke={c} strokeWidth={3} strokeLinecap="round" />);
  }
  return <g>{out}</g>;
};

// a bird coming in to land (for a story about flight): it glides in flapping, then flares, body up, wings back and
// its TAIL FANNED wide as a brake, puts its feet down, and folds up. Drawn facing +x; dir -1 mirrors it.
export const LandingBird: React.FC<{ x: number; y: number; f: number; at: number; s: number; dir: 1 | -1; seed: number; reach?: number }> = ({ x, y, f, at, s, dir, seed, reach = 520 }) => {
  const t = f - at;
  if (t < 0) return null;
  const u = Math.min(1, t / 26);
  const flare = Math.max(0, Math.min(1, (t - 20) / 10));
  const down = Math.max(0, Math.min(1, (t - 32) / 12));
  const px = t < 26 ? x - dir * reach * (1 - u) * (1 - u) : x;
  const py = t < 26 ? y - 40 - 300 * (1 - u) * (1 - u) : y - 40 * (1 - Math.min(1, (t - 26) / 8));
  const flap = t < 22 ? Math.sin((t + seed) / 2.2) : -0.2;
  const pitch = -6 - flare * 32 * (1 - down) - down * 4;
  const tailSpread = 8 + flare * 70 * (1 - down * 0.85);
  const wingA = t < 22 ? -40 + flap * 55 : -70 * (1 - down) - 10 + down * 70;
  const C = seed % 2 ? "#d9d2c4" : "#cfc6b4";
  return (
    <g transform={`translate(${px} ${py}) scale(${s * dir} ${s})`}>
      <g transform={`rotate(${pitch})`}>
        {Array.from({ length: 7 }, (_, i) => {
          const a = 180 + (i - 3) * (tailSpread / 6);
          return <path key={i} transform={`translate(-40 2) rotate(${a})`} d="M 0 -7 L 62 -9 Q 70 0 62 9 L 0 7 Z" fill={i % 2 ? "#b8ad98" : "#a59a86"} stroke={INK} strokeWidth={3} strokeLinejoin="round" />;
        })}
        {down > 0.2 || flare > 0.3 ? (
          <path d="M -6 18 L -2 44 M 10 18 L 16 44 M -10 44 L 4 44 M 8 44 L 24 44" stroke="#c77a4a" strokeWidth={5} strokeLinecap="round" />
        ) : null}
        <ellipse cx={0} cy={0} rx={50} ry={27} fill={C} stroke={INK} strokeWidth={4} />
        <circle cx={44} cy={-20} r={18} fill={C} stroke={INK} strokeWidth={4} />
        <path d="M 60 -22 L 78 -16 L 60 -12 Z" fill="#c9a45a" stroke={INK} strokeWidth={3} strokeLinejoin="round" />
        <circle cx={50} cy={-24} r={4} fill={INK} />
        <path d="M 30 -2 Q 36 8 26 14" stroke="#7d9a86" strokeWidth={5} fill="none" opacity={0.7} />
        <g transform={`translate(4 -10) rotate(${wingA})`}>
          <path d="M 0 0 Q -20 -30 -86 -24 Q -60 -10 -70 4 Q -30 10 0 0 Z" fill="#e8e2d4" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
          {[0, 1, 2].map((k) => <path key={k} d={`M ${-30 - k * 16} -6 L ${-48 - k * 16} -20`} stroke="#a59a86" strokeWidth={3} />)}
        </g>
      </g>
    </g>
  );
};
