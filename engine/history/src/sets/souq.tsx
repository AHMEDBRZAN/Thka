// سوق بغداد القديمة: نخيل وقباب ومنائر بعيدة، ثم صف بيوت من الطابوق بأقواس وشناشيل خشبية، ثم الدكاكين، ثم الشارع المبلّط. (إضافة استوديو ألف)
import React from "react";
import { INK, camT, rnd } from "../lib/util";
import { Bird, Cloud, Palm, loop } from "./common";
import type { SetProps } from "./city";
import { Sky } from "./light";
const L = { stroke: INK, strokeLinejoin: "round" as const };
const arch = (x: number, y: number, w: number, h: number) => `M ${x} ${y} L ${x} ${y - h * 0.58} Q ${x} ${y - h * 0.86} ${x + w / 2} ${y - h} Q ${x + w} ${y - h * 0.86} ${x + w} ${y - h * 0.58} L ${x + w} ${y} Z`;
const Bricks: React.FC<{ x: number; y: number; w: number; h: number; i: number }> = ({ x, y, w, h, i }) => (
  <g stroke="#a47a4c" strokeWidth={2.4} opacity={0.6}>{Array.from({ length: 13 }, (_, k) => { const a = x + 12 + rnd(i * 13 + k) * (w - 60), b = y - 16 - rnd(i * 17 + k + 50) * (h - 32); return <path key={k} d={`M ${a} ${b} l 26 0 M ${a + 13} ${b + 10} l 26 0`} />; })}</g>
);
const Shanasheel: React.FC<{ x: number; y: number; w: number; i: number }> = ({ x, y, w, i }) => {
  const h = 124, c = i % 2 ? "#7a4f30" : "#8a5c38";
  return (
    <g>
      <path d={`M ${x + 14} ${y + 26} L ${x} ${y} L ${x + w} ${y} L ${x + w - 14} ${y + 26} Z`} fill="#5f3d25" {...L} strokeWidth={4} />
      <rect x={x} y={y - h} width={w} height={h} fill={c} {...L} strokeWidth={4} />
      {[0, 1, 2].map((k) => { const q = w / 3, X = x + k * q + 8; return <g key={k}><path d={arch(X, y - 34, q - 16, 72)} fill="#f0c56a" {...L} strokeWidth={3} /><path d={`M ${X} ${y - 60} L ${X + q - 16} ${y - 60} M ${X + (q - 16) / 2} ${y - 34} L ${X + (q - 16) / 2} ${y - 104}`} stroke={c} strokeWidth={5} /></g>; })}
      <path d={`M ${x} ${y - 28} L ${x + w} ${y - 28}`} stroke="#4a2e1b" strokeWidth={4} />{Array.from({ length: 7 }, (_, k) => <path key={k} d={`M ${x + 8 + (k * (w - 16)) / 6} ${y - 26} l 0 24`} stroke="#4a2e1b" strokeWidth={3} />)}
      <path d={`M ${x - 12} ${y - h} L ${x + w + 12} ${y - h} L ${x + w} ${y - h - 20} L ${x} ${y - h - 20} Z`} fill="#6b4428" {...L} strokeWidth={4} />
    </g>
  );
};
const CLOTH = [["#a5533a", "#f0e2c2"], ["#3f6f6a", "#f0e2c2"], ["#c98a2c", "#7a2f2f"], ["#4f5d82", "#e9d29a"]];
// نهر يمرّ خلف الدكاكين، وقارب صغير عليه
const River: React.FC<{ f: number }> = ({ f }) => (
  <g>
    <rect x={-3500} y={690} width={9000} height={130} fill="#8fb7ae" /><path d="M -3500 690 L 5500 690" stroke="#5f8f88" strokeWidth={5} />
    {Array.from({ length: 40 }, (_, k) => { const ph = (f * 0.7 + k * 41) % 200; return <path key={k} d={`M ${-2600 + k * 200 + ph} ${712 + (k % 4) * 22} q 18 -8 36 0 q 18 8 36 0`} stroke="#d2e6dc" strokeWidth={5} fill="none" strokeLinecap="round" opacity={0.85 * Math.min(1, ph / 30, (200 - ph) / 30)} />; })}
    {[-700, 640, 1500].map((x, k) => <g key={k} transform={`translate(${x + Math.sin(f / 60 + k) * 26} ${742 + Math.sin(f / 19 + k) * 3})`}><path d="M -96 -26 Q 0 6 96 -26 Q 70 22 0 22 Q -70 22 -96 -26 Z" fill="#7a4f30" {...L} strokeWidth={4} /><path d="M 0 -4 L 0 -120" stroke="#5f3d25" strokeWidth={7} /><path d="M 5 -116 Q 66 -74 70 -22 L 5 -22 Z" fill="#f1e6cc" {...L} strokeWidth={3} /></g>)}
  </g>
);
const Mud: React.FC<{ x: number; i: number }> = ({ x, i }) => {
  const w = 230, h = 150 + rnd(i + 3) * 60, y = 812, [a, b] = CLOTH[i % 4];
  return (
    <g>
      <path d={`M ${x} ${y} L ${x + 8} ${y - h} L ${x + w - 8} ${y - h} L ${x + w} ${y} Z`} fill={i % 2 ? "#cfa26a" : "#dbb47e"} {...L} strokeWidth={4} />
      {[0, 1, 2, 3].map((k) => <path key={k} d={`M ${x + 34 + k * 54} ${y - h + 18} l 0 14`} stroke="#6b4428" strokeWidth={9} strokeLinecap="round" />)}
      <path d={arch(x + 26, y, 70, 100)} fill="#4a3426" {...L} strokeWidth={4} /><path d={`M ${x + 118} ${y - 88} l 100 0 l 10 34 l -118 0 Z`} fill={a} {...L} strokeWidth={3} /><path d={`M ${x + 142} ${y - 88} l 24 0 l 2 34 l -30 0 Z M ${x + 192} ${y - 88} l 24 0 l 8 34 l -30 0 Z`} fill={b} />
      {[0, 1].map((k) => <g key={k}><path d={`M ${x + 124 + k * 48} ${y} l 5 -26 l 34 0 l 5 26 Z`} fill="#9c7140" {...L} strokeWidth={3} /><path d={`M ${x + 128 + k * 48} ${y - 26} q 19 -26 38 0 Z`} fill={["#d9b25a", "#a9b8b4"][(k + i) % 2]} {...L} strokeWidth={3} /></g>)}
    </g>
  );
};
const House: React.FC<{ x: number; i: number }> = ({ x, i }) => {
  const w = 330, h = 330 + rnd(i) * 90, y = 800, c = ["#dcb784", "#d2a873", "#e2c090"][i % 3], [a, b] = CLOTH[i % 4];
  return (
    <g>
      <rect x={x} y={y - h} width={w} height={h} fill={c} {...L} strokeWidth={4} /><Bricks x={x} y={y} w={w} h={h} i={i} />
      <path d={`M ${x - 5} ${y - h} L ${x + w + 5} ${y - h}`} stroke="#9a6c3f" strokeWidth={12} />
      {i % 3 !== 1 ? <Shanasheel x={x + 60} y={y - 190} w={210} i={i} /> : [60, 200].map((d) => <g key={d}><path d={arch(x + d, y - 200, 74, 104)} fill="#6e5440" {...L} strokeWidth={4} /><path d={`M ${x + d + 37} ${y - 200} l 0 -100 M ${x + d} ${y - 240} l 74 0`} stroke="#b98d57" strokeWidth={4} /></g>)}
      <path d={arch(x + 46, y, w - 92, 150)} fill="#4a3426" {...L} strokeWidth={5} />
      {/* بضاعة الدكان ومظلته */}
      {[0, 1, 2, 3].map((k) => <g key={k}><path d={`M ${x + 62 + k * 54} ${y} l 6 -30 l 38 0 l 6 30 Z`} fill="#9c7140" {...L} strokeWidth={3} /><path d={`M ${x + 66 + k * 54} ${y - 30} q 21 -${26 + (k % 2) * 8} 42 0 Z`} fill={["#c8602f", "#d9a53a", "#7f8f45", "#a33d31"][(k + i) % 4]} {...L} strokeWidth={3} /></g>)}
      {[0, 1, 2, 3, 4, 5].map((k) => <path key={k} d={`M ${x + 26 + k * 46} ${y - 148} l 46 0 l 4 42 q -25 18 -50 0 Z`} fill={k % 2 ? a : b} {...L} strokeWidth={3} />)}
    </g>
  );
};
export const SouqSet: React.FC<SetProps> = ({ f, cam, vw, vh, stage, front, time, variant }) => {
  const town = variant === "village";
  const T = (p: number) => camT(cam, p, vw, vh);
  return (
    <svg width={vw} height={vh} viewBox={`0 0 ${vw} ${vh}`} style={{ position: "absolute", inset: 0 }}>
      <defs><linearGradient id="sky-souq" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#9fc4cb" /><stop offset="1" stopColor="#f3dcae" /></linearGradient></defs>
      <g transform={T(0.08)}>
        <rect x={-2400} y={-1400} width={6600} height={2060} fill="url(#sky-souq)" /><rect x={-2400} y={655} width={6600} height={1400} fill="#f3dcae" />
        <circle cx={1220} cy={210} r={70} fill="#fff4d2" opacity={0.95} />
        <Cloud x={loop(f, 100, 0.22, -700, 2700)} y={170} s={1} /><Cloud x={loop(f, 1300, 0.2, -700, 2700)} y={110} s={0.8} /><Sky time={time} f={f} />
      </g>
      <g transform={T(0.3)}>
        {Array.from({ length: 40 }, (_, k) => { const x = -1900 + k * 145 + rnd(k) * 40, h = 70 + rnd(k + 9) * 90; return <rect key={k} x={x} y={690 - h} width={120} height={h + 40} fill={k % 2 ? "#e6caa0" : "#dcbd90"} stroke="#b2935f" strokeWidth={2} />; })}
        {(town ? [] : [-900, 260, 1000, 1900]).map((x, k) => <g key={k} transform={`translate(${x} 640)`}><rect x={-80} y={-70} width={160} height={110} fill="#e0c397" stroke="#a5834f" strokeWidth={3} /><path d="M -74 -70 Q -96 -150 0 -196 Q 96 -150 74 -70 Z" fill={k % 2 ? "#4f8f94" : "#4b7fa0"} stroke="#35606e" strokeWidth={3} /><path d="M 0 -196 l 0 -34" stroke="#c98a2c" strokeWidth={6} />
          <path d="M 128 40 L 132 -250 L 164 -250 L 168 40 Z" fill="#e3c08a" stroke="#a5834f" strokeWidth={3} /><rect x={120} y={-206} width={56} height={14} fill="#c79c5e" stroke="#a5834f" strokeWidth={2} /><path d="M 130 -250 Q 148 -300 166 -250 Z" fill="#4f8f94" stroke="#35606e" strokeWidth={3} /></g>)}
        {[-1200, -500, 0, 620, 1420, 2300].map((x, k) => <Palm key={k} x={x} y={660} s={1.05} f={f} i={k} />)}
        {[0, 1, 2, 3].map((k) => <Bird key={k} x={loop(f, k * 90 + 300, 1.7, -1100, 2900)} y={300 + (k % 2) * 26 + Math.sin(f / 20 + k) * 10} f={f} s={0.9} seed={k * 3} />)}
      </g>
      <g transform={T(0.72)}>
        <rect x={-3500} y={796} width={9000} height={1500} fill="#c9a676" />
        {town ? <><River f={f} />{Array.from({ length: 13 }, (_, k) => <Palm key={k} x={-1900 + k * 330 + rnd(k) * 60} y={816} s={1.7 + rnd(k + 5) * 0.4} f={f} i={k} />)}{Array.from({ length: 12 }, (_, k) => <Mud key={k} x={-1960 + k * 420} i={k} />)}</> : null}
        {(town ? [] : Array.from({ length: 16 })).map((_, k) => <House key={k} x={-2100 + k * 372} i={k} />)}
        {(town ? [] : Array.from({ length: 15 })).map((_, k) => { const x = -1750 + k * 372; return <g key={k}><path d={`M ${x - 40} 560 Q ${x} 590 ${x + 44} 560`} stroke={INK} strokeWidth={3} fill="none" /><path d={`M ${x - 13} 582 l 26 0 l 8 36 l -21 18 l -21 -18 Z`} fill="#ffd56e" {...L} strokeWidth={3} /></g>; })}
      </g>
      <g transform={T(1)}>
        <path d="M -3500 850 L 5500 850 L 5500 2400 L -3500 2400 Z" fill="#d9ba87" stroke={INK} strokeWidth={4} />
        {Array.from({ length: 72 }, (_, k) => <rect key={k} x={-1700 + Math.floor(k / 2) * 150 + (k % 2) * 75} y={866 + (k % 2) * 44} width={142} height={38} fill="none" stroke="#b8935c" strokeWidth={3} />)}
        {[-420, 1880].map((x, k) => <g key={k} transform={`translate(${x} 862)`}><path d="M -110 0 L -104 -60 L 104 -60 L 110 0 Z" fill="#8a5c38" {...L} strokeWidth={4} />{[-72, -24, 24, 72].map((q, j) => <path key={j} d={`M ${q - 22} -60 q 0 -44 22 -46 q 22 2 22 46 Z`} fill={["#c98a2c", "#b5663f", "#d9b25a", "#a5733a"][j]} {...L} strokeWidth={3} />)}</g>)}
        {stage}
      </g>
      <g transform={T(1.12)}>
        <path d="M -3500 946 L 5500 946 L 5500 2400 L -3500 2400 Z" fill="#e6c994" stroke={INK} strokeWidth={5} />
        {Array.from({ length: 260 }, (_, k) => { const r = k % 10; return <rect key={k} x={-1900 + Math.floor(k / 10) * 190 + (r % 2) * 95} y={962 + r * 62} width={180} height={54} fill="none" stroke="#c6a067" strokeWidth={3} />; })}
        <g transform="translate(-180 1010)"><path d="M -44 0 Q -96 -80 -40 -170 L 40 -170 Q 96 -80 44 0 Z" fill="#b5663f" {...L} strokeWidth={5} /><path d="M -50 -170 L 50 -170 L 44 -192 L -44 -192 Z" fill="#c97a4f" {...L} strokeWidth={4} /></g>
        <g transform="translate(1660 1008)">{[-62, 0, 62].map((q, k) => <g key={k}><path d={`M ${q - 34} 0 q -10 -70 34 -80 q 44 10 34 80 Z`} fill="#c7a56b" {...L} strokeWidth={4} /><path d={`M ${q - 28} -56 q 28 -${34 - k * 6} 56 0 Z`} fill={["#c8602f", "#d9a53a", "#7f8f45"][k]} {...L} strokeWidth={3} /></g>)}</g>
        {front}
      </g>
    </svg>
  );
};
