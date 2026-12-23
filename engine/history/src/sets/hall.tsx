// مجلس أو مكتبة أو غرفة قديمة: جدار بأقواس، رفوف كتب، نوافذ مشبّكة تُرى منها السماء، قناديل معلّقة، سجاد ووسائد. (إضافة استوديو ألف)
import React from "react";
import { INK, camT, rnd } from "../lib/util";
import type { SetProps } from "./city";
const L = { stroke: INK, strokeLinejoin: "round" as const };
const arch = (x: number, y: number, w: number, h: number) => `M ${x} ${y} L ${x} ${y - h * 0.62} Q ${x} ${y - h * 0.88} ${x + w / 2} ${y - h} Q ${x + w} ${y - h * 0.88} ${x + w} ${y - h * 0.62} L ${x + w} ${y} Z`;
const OUT: Record<string, [string, string]> = { day: ["#a9d0d4", "#f6e3b4"], dusk: ["#8a5f8a", "#ffb070"], night: ["#1f2b5c", "#3f4f8a"], dawn: ["#a9bcd4", "#ffdcae"], storm: ["#6d7a80", "#a9b0ac"] };
const BOOKS = ["#7a2f2f", "#3f6f6a", "#c98a2c", "#4f5d82", "#8a5a3c", "#5f7a5a", "#a5533a"];
export const HallSet: React.FC<SetProps> = ({ f, cam, vw, vh, stage, front, time = "day", variant }) => {
  const royal = variant === "palace", home = variant === "room";
  const T = (p: number) => camT(cam, p, vw, vh), [a, b] = OUT[time];
  return (
    <svg width={vw} height={vh} viewBox={`0 0 ${vw} ${vh}`} style={{ position: "absolute", inset: 0 }}>
      <defs><linearGradient id="hall-out" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={a} /><stop offset="1" stopColor={b} /></linearGradient></defs>
      <g transform={T(0.7)}>
        <rect x={-3500} y={-1800} width={9000} height={2620} fill={royal ? "#c98f6a" : home ? "#d8b98c" : "#e3c594"} />
        <rect x={-3500} y={640} width={9000} height={190} fill={royal ? "#7a2f2f" : home ? "#b98f5e" : "#3f7f86"} {...L} strokeWidth={4} />
        {Array.from({ length: 110 }, (_, k) => home ? null : <path key={k} d={`M ${-3400 + k * 80} 736 l 30 -40 l 30 40 l -30 40 Z`} fill={k % 2 ? "#e8cf96" : "#7fb0a8"} stroke="#2f5f66" strokeWidth={2} />)}
        <path d="M -3500 150 L 5500 150" stroke="#b08a52" strokeWidth={22} /><path d="M -3500 126 L 5500 126" stroke="#7a5a30" strokeWidth={6} />
        {Array.from({ length: 13 }, (_, k) => {
          const x = -1900 + k * 420;
          if (k % 2 && royal) return (
            <g key={k}>
              <path d={`M ${x - 10} 640 L ${x - 10} 170 L ${x + 290} 170 L ${x + 290} 640 Q ${x + 200} 610 ${x + 140} 640 Q ${x + 80} 610 ${x - 10} 640 Z`} fill="#3f6f6a" {...L} strokeWidth={6} />
              {[30, 90, 190, 250].map((q) => <path key={q} d={`M ${x + q} 176 Q ${x + q - 16} 400 ${x + q + 4} 618`} stroke="#2d524e" strokeWidth={6} fill="none" />)}
              <path d={`M ${x - 22} 170 q 40 74 81 0 q 40 74 81 0 q 40 74 81 0 q 40 74 81 0 Z`} fill="#d9b25a" {...L} strokeWidth={5} />
              <circle cx={x + 140} cy={410} r={46} fill="#d9b25a" {...L} strokeWidth={5} /><path d={`M ${x + 140} 372 l 11 26 l 28 2 l -21 19 l 7 28 l -25 -15 l -25 15 l 7 -28 l -21 -19 l 28 -2 Z`} fill="#7a2f2f" />
            </g>
          );
          if (k % 2 && home) return (
            <g key={k}>
              <path d={`M ${x} 420 L ${x + 280} 420`} stroke="#6b4428" strokeWidth={20} /><path d={`M ${x + 30} 430 l 0 34 M ${x + 250} 430 l 0 34`} stroke="#6b4428" strokeWidth={12} />
              {[40, 118, 200].map((q, j) => <path key={q} d={`M ${x + q} 410 q -${22 + j * 4} -40 4 -${66 + j * 12} l ${36} 0 q ${26 + j * 4} ${26 + j * 12} 4 ${66 + j * 12} Z`} fill={["#b5663f", "#c98a2c", "#8a5a3c"][j]} {...L} strokeWidth={4} />)}
              <path d={`M ${x + 60} 470 q 70 90 150 0`} stroke="#c9a45a" strokeWidth={6} fill="none" />{[0, 1, 2, 3].map((q) => <path key={`o${q}`} d={`M ${x + 82 + q * 34} ${494 + (q % 3 ? 14 : 0)} q -13 22 0 34 q 13 -12 0 -34 Z`} fill="#a5533a" {...L} strokeWidth={3} />)}
            </g>
          );
          return k % 2 ? (
            <g key={k}>
              <path d={arch(x, 620, 280, 400)} fill="#6b4428" {...L} strokeWidth={6} />
              {[0, 1, 2].map((r) => <g key={r}><path d={`M ${x + 14} ${612 - r * 96} l 252 0`} stroke="#c79c5e" strokeWidth={9} />{Array.from({ length: r === 2 ? 8 : 11 }, (_, j) => { const w = 13 + rnd(k * 50 + r * 12 + j) * 9, h = 52 + rnd(k * 70 + r * 9 + j) * 26; return <rect key={j} x={x + (r === 2 ? 48 : 22) + j * 22} y={607 - r * 96 - h} width={w} height={h} fill={BOOKS[(k + r * 3 + j) % 7]} {...L} strokeWidth={2.5} />; })}</g>)}
            </g>
          ) : (
            <g key={k}>
              <path d={arch(x, 600, 250, 380)} fill="url(#hall-out)" {...L} strokeWidth={7} />
              {time === "night" ? [0, 1, 2, 3, 4, 5].map((s) => <circle key={s} cx={x + 40 + rnd(k * 9 + s) * 170} cy={300 + rnd(k * 11 + s + 30) * 210} r={3} fill="#fff8dc" opacity={0.6 + 0.4 * Math.sin(f / 18 + s)} />) : null}
              {[1, 2, 3, 4].map((q) => <path key={q} d={`M ${x + q * 50} 600 L ${x + q * 50} ${258 + Math.abs(q - 2.5) * 26}`} stroke="#7a4f30" strokeWidth={6} />)}{[1, 2, 3, 4].map((q) => <path key={`h${q}`} d={`M ${x} ${600 - q * 58} L ${x + 250} ${600 - q * 58}`} stroke="#7a4f30" strokeWidth={6} />)}
            </g>
          );
        })}
        {Array.from({ length: 9 }, (_, k) => { const x = -1250 + k * 560, s = Math.sin(f / 30 + k) * 5; return <g key={k}><path d={`M ${x} -900 L ${x + s} 250`} stroke={INK} strokeWidth={4} /><path d={`M ${x + s - 20} 250 l 40 0 l 16 52 l -36 34 l -36 -34 Z`} fill="#ffd56e" {...L} strokeWidth={4} /><path d={`M ${x + s - 20} 250 l 40 0 l -8 -16 l -24 0 Z`} fill="#b8812c" {...L} strokeWidth={3} /></g>; })}
      </g>
      <g transform={T(1)}>
        <path d="M -3500 838 L 5500 838 L 5500 2400 L -3500 2400 Z" fill="#b98a55" stroke={INK} strokeWidth={5} />
        {Array.from({ length: 24 }, (_, k) => <path key={k} d={`M ${-2600 + k * 300} 840 l -60 140`} stroke="#966b3c" strokeWidth={3} />)}
        {stage}
      </g>
      <g transform={T(1.12)}>
        <path d="M -3500 946 L 5500 946 L 5500 2400 L -3500 2400 Z" fill={royal ? "#274f63" : home ? "#a9743f" : "#8f2f2b"} stroke={INK} strokeWidth={5} />
        <path d="M -3500 962 L 5500 962 M -3500 1210 L 5500 1210" stroke="#e8cf96" strokeWidth={8} />
        {Array.from({ length: 60 }, (_, k) => <g key={k} transform={`translate(${-2600 + k * 130} 1086)`}><path d="M 0 -84 L 52 0 L 0 84 L -52 0 Z" fill={k % 2 ? "#274f63" : "#a5533a"} stroke="#e8cf96" strokeWidth={5} /><path d="M 0 -34 L 22 0 L 0 34 L -22 0 Z" fill="#e8cf96" /></g>)}
        {[-60, 1640].map((x, k) => <g key={k} transform={`translate(${x} 1010)`}><path d="M -120 0 Q -130 -70 -100 -76 L 100 -76 Q 130 -70 120 0 Z" fill={k ? "#3f6f6a" : "#4f5d82"} {...L} strokeWidth={5} /><path d="M -108 -38 L 108 -38" stroke="#e8cf96" strokeWidth={7} strokeDasharray="14 10" /></g>)}
        {front}
      </g>
    </svg>
  );
};
