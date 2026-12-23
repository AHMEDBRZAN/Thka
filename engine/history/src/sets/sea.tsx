// The sea set: a pale sky with gulls, the open sea with a far sail, a white town on the shore with wind towers and a
// round fort tower, a dhow at anchor rocking on the water, the stone quay people stand on (the stage, p = 1), and in
// front (p = 1.12) the near planks with a barrel, a coil of rope and a net.
import React from "react";
import { INK, camT, rnd } from "../lib/util";
import { Bird, Cloud, Palm, loop } from "./common";
import type { SetProps } from "./city";
import { Sky } from "./light";

const Dhow: React.FC<{ x: number; y: number; s: number; f: number; sail?: boolean }> = ({ x, y, s, f, sail = true }) => {
  const rock = Math.sin(f / 22) * 1.6, bob = Math.sin(f / 17) * 4;
  return (
    <g transform={`translate(${x} ${y + bob}) rotate(${rock}) scale(${s})`}>
      <path d="M -220 -40 L 200 -52 Q 236 -54 250 -86 L 262 -82 Q 250 -20 190 10 L -170 14 Q -214 4 -220 -40 Z" fill="#8a5a3c" stroke={INK} strokeWidth={5} strokeLinejoin="round" />
      <path d="M -206 -22 L 230 -40" stroke="#c98a2c" strokeWidth={6} />
      <path d="M -200 -6 L 214 -20" stroke="#6b4428" strokeWidth={3} opacity={0.6} />
      <path d="M -40 -46 L -34 -330" stroke="#6b4a2a" strokeWidth={9} strokeLinecap="round" />
      {sail ? (
        <>
          <path d="M -190 -270 L 150 -380 Q 60 -230 -30 -70 Q -110 -150 -190 -270 Z" fill="#f1e6cc" stroke={INK} strokeWidth={4.5} strokeLinejoin="round" />
          <path d="M -150 -250 Q -60 -200 -40 -100 M -80 -280 Q 0 -220 0 -130" stroke="#d8c7a2" strokeWidth={4} fill="none" />
          <path d="M -210 -262 L 170 -388" stroke="#6b4a2a" strokeWidth={7} strokeLinecap="round" />
        </>
      ) : (
        <path d="M -180 -250 L 150 -360" stroke="#6b4a2a" strokeWidth={8} strokeLinecap="round" />
      )}
      <path d="M -34 -330 L 248 -90 M -34 -330 L -216 -44" stroke={INK} strokeWidth={2} opacity={0.6} />
    </g>
  );
};

const TownHouse: React.FC<{ x: number; y: number; w: number; h: number; i: number; tower?: boolean }> = ({ x, y, w, h, i, tower }) => (
  <g>
    <rect x={x} y={y - h} width={w} height={h} fill={i % 3 ? "#f1e7d2" : "#e8dcc2"} stroke="#9c8a6c" strokeWidth={2} />
    <path d={`M ${x - 3} ${y - h} L ${x + w + 3} ${y - h}`} stroke="#9c8a6c" strokeWidth={4} />
    {Array.from({ length: Math.max(1, Math.floor(w / 26)) }, (_, k) => (
      <rect key={k} x={x + 8 + k * 26} y={y - h * 0.62} width={9} height={h * 0.22} rx={4} fill="#6e5440" opacity={0.8} />
    ))}
    {tower ? (
      // a wind tower (barjeel): a square stack with open slots at the top
      <g>
        <rect x={x + w * 0.55} y={y - h - 46} width={w * 0.34} height={48} fill="#efe4cd" stroke="#9c8a6c" strokeWidth={2} />
        {[0, 1, 2].map((k) => <rect key={k} x={x + w * 0.58 + k * (w * 0.1)} y={y - h - 40} width={w * 0.06} height={24} fill="#6e5440" opacity={0.8} />)}
      </g>
    ) : null}
  </g>
);

export const SeaSet: React.FC<SetProps> = ({ f, cam, vw, vh, stage, front, time }) => {
  const T = (p: number) => camT(cam, p, vw, vh);
  return (
    <svg width={vw} height={vh} viewBox={`0 0 ${vw} ${vh}`} style={{ position: "absolute", inset: 0 }}>
      <defs>
        <linearGradient id="sky-sea" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#9cc3c8" />
          <stop offset="1" stopColor="#efe2c4" />
        </linearGradient>
      </defs>
      <g transform={T(0.08)}>
        <rect x={-2400} y={-1400} width={6600} height={2000} fill="url(#sky-sea)" />
        <rect x={-2400} y={599} width={6600} height={1400} fill="#efe2c4" />
        <circle cx={1500} cy={260} r={66} fill="#fff4d8" opacity={0.9} />
        <Cloud x={loop(f, 100, 0.25, -700, 2700)} y={180} s={1.0} />
        <Cloud x={loop(f, 1200, 0.2, -700, 2700)} y={120} s={0.8} />
        <Sky time={time} f={f} />
      </g>
      {/* the open sea, a headland and a far sail */}
      <g transform={T(0.22)}>
        <path d="M -3000 600 L -1200 600 Q -900 560 -700 572 Q -500 560 -380 600 Z" fill="#b9bfa0" />
        <rect x={-3000} y={600} width={8000} height={1400} fill="#7fa9a6" />
        <path d="M -3000 604 L 5000 604" stroke="#6b9592" strokeWidth={5} />
        <Dhow x={loop(f, 2500, -0.35, -700, 2800)} y={612} s={0.16} f={f} />
      </g>
      {/* the town on the shore */}
      <g transform={T(0.4)}>
        <path d="M -3000 640 Q -1400 628 -200 636 Q 400 630 980 646 L 1100 700 L -3000 700 Z" fill="#e3cfa2" stroke="#9c8a6c" strokeWidth={2} />
        {Array.from({ length: 22 }, (_, i) => {
          const x = -760 + i * 76 + rnd(i) * 20, w = 56 + rnd(i + 3) * 30, h = 40 + rnd(i + 7) * 46;
          return <TownHouse key={i} x={x} y={650 - rnd(i + 11) * 8} w={w} h={h} i={i} tower={i % 4 === 1} />;
        })}
        {/* the round fort tower */}
        <g transform="translate(860 652)">
          <path d="M -46 0 L -40 -150 L 40 -150 L 46 0 Z" fill="#e2cfa8" stroke="#9c8a6c" strokeWidth={2.5} />
          {[-36, -18, 0, 18].map((sx, k) => <rect key={k} x={sx} y={-164} width={12} height={16} fill="#e2cfa8" stroke="#9c8a6c" strokeWidth={2} />)}
          <rect x={-6} y={-110} width={12} height={26} rx={6} fill="#6e5440" />
        </g>
        {[-520, 40, 520].map((x, k) => <Palm key={k} x={x} y={652} s={0.42} f={f} i={k} />)}
        {[0, 1, 2].map((k) => (
          <Bird key={k} x={loop(f, k * 340 - 400, 1.8 + k * 0.3, -1100, 2900)} y={330 + k * 40 + Math.sin(f / 18 + k) * 14} f={f} s={1.1 - k * 0.2} seed={k * 3} />
        ))}
      </g>
      {/* the harbour water and the dhow at anchor */}
      <g transform={T(0.62)}>
        <rect x={-3500} y={690} width={9000} height={1700} fill="#86b0ab" />
        {/* each ripple drifts and fades out before it wraps back 260 units (a wrap in plain view is a pop) */}
        {Array.from({ length: 40 }, (_, k) => {
          const ph = (f * 0.8 + k * 53) % 260;
          return <path key={k} d={`M ${-1800 + (k % 20) * 260 + ph} ${720 + Math.floor(k / 20) * 60 + (k % 3) * 14} q 20 -8 40 0 q 20 8 40 0`} stroke="#c8ddd6" strokeWidth={4} fill="none" strokeLinecap="round" opacity={0.85 * Math.min(1, ph / 40, (260 - ph) / 40)} />;
        })}
        <Dhow x={1380} y={784} s={0.62} f={f} sail={false} />
        <Dhow x={-300} y={770} s={0.4} f={f + 40} />
      </g>
      {/* the stone quay (the stage) */}
      <g transform={T(1)}>
        <path d="M -3500 838 L 5500 838 L 5500 2400 L -3500 2400 Z" fill="#b39a6e" stroke={INK} strokeWidth={5} />
        <path d="M -3500 838 L 5500 838 L 5500 866 L -3500 866 Z" fill="#cdb48a" stroke={INK} strokeWidth={4} />
        {Array.from({ length: 60 }, (_, k) => {
          const row = k % 3, x = -1600 + Math.floor(k / 3) * 220 + (row % 2) * 110;
          return <rect key={k} x={x} y={880 + row * 60} width={210} height={54} fill="none" stroke="#927b55" strokeWidth={3} />;
        })}
        {[200, 1500, 2300].map((x, k) => (
          <g key={k} transform={`translate(${x} 840)`}>
            <path d="M -18 0 L -18 -46 Q 0 -60 18 -46 L 18 0 Z" fill="#6b4a2a" stroke={INK} strokeWidth={4} />
          </g>
        ))}
        <path d="M 1500 802 Q 1460 830 1420 840" stroke="#c9a45a" strokeWidth={6} fill="none" />
        {stage}
      </g>
      {/* the near planks, in front */}
      <g transform={T(1.12)}>
        <path d="M -3500 946 L 5500 946 L 5500 2400 L -3500 2400 Z" fill="#a8815a" stroke={INK} strokeWidth={5} />
        {Array.from({ length: 14 }, (_, k) => (
          <path key={k} d={`M -3500 ${980 + k * 46} L 5500 ${980 + k * 46}`} stroke="#80613f" strokeWidth={3} />
        ))}
        {Array.from({ length: 60 }, (_, k) => (
          <circle key={`n${k}`} cx={-1600 + (k % 30) * 150 + (Math.floor(k / 30) % 2) * 70} cy={964 + Math.floor(k / 30) * 92} r={4} fill="#5a412a" />
        ))}
        <g transform={`translate(160 ${1010})`}>
          <path d="M -50 0 Q -60 -60 -50 -120 L 50 -120 Q 60 -60 50 0 Z" fill="#8a5a3c" stroke={INK} strokeWidth={4} />
          <path d="M -56 -30 L 56 -30 M -56 -90 L 56 -90" stroke="#6b5440" strokeWidth={8} />
        </g>
        <g transform={`translate(1640 ${1004})`}>
          {[0, 1, 2, 3].map((k) => <ellipse key={k} cx={0} cy={-k * 6} rx={70 - k * 12} ry={22 - k * 3} fill="none" stroke="#c9a45a" strokeWidth={9} />)}
          {[0, 1, 2, 3].map((k) => <ellipse key={`o${k}`} cx={0} cy={-k * 6} rx={70 - k * 12} ry={22 - k * 3} fill="none" stroke={INK} strokeWidth={2} opacity={0.4} />)}
        </g>
        <g transform={`translate(1900 ${990})`} opacity={0.9}>
          {Array.from({ length: 6 }, (_, k) => <path key={k} d={`M ${-90 + k * 30} 0 L ${-60 + k * 30} -70`} stroke="#6b5440" strokeWidth={2.5} />)}
          {Array.from({ length: 6 }, (_, k) => <path key={`b${k}`} d={`M ${-60 + k * 30} 0 L ${-90 + k * 30} -70`} stroke="#6b5440" strokeWidth={2.5} />)}
        </g>
        {front}
      </g>
    </svg>
  );
};
