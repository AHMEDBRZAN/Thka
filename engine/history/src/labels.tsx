// What sits on top of the picture: the place-and-time cartouche, the name scroll, the line beside whoever says it, the
// paper grain, and the dust and feathers of a crash. Hand-made paper and ink, never glossy (no glows, no gradients
// as decoration, no icons).
import React from "react";
import { Easing, interpolate } from "remotion";
import { DISPLAY, INK, RED, SANS, clamp, rnd } from "./lib/util";

export const Defs: React.FC = () => (
  <svg width="0" height="0" style={{ position: "absolute" }}>
    <defs>
      {/* the paper cut-out shadow (not a glow): a short, soft, offset shadow under each piece */}
      <filter id="cut" x="-25%" y="-25%" width="150%" height="150%">
        <feDropShadow dx="4" dy="6" stdDeviation="2" floodColor="#3b2410" floodOpacity="0.3" />
      </filter>
    </defs>
  </svg>
);

// paper grain over the whole frame and a soft edge, like a print on warm paper
export const PaperGrain: React.FC<{ vw: number; vh: number; amount?: number }> = ({ vw, vh, amount = 0.1 }) => (
  <>
    <svg width={vw} height={vh} style={{ position: "absolute", inset: 0, opacity: amount, mixBlendMode: "multiply", pointerEvents: "none" }}>
      <filter id="grain">
        <feTurbulence type="fractalNoise" baseFrequency="0.72" numOctaves="3" seed="5" />
        <feColorMatrix type="saturate" values="0" />
      </filter>
      <rect width={vw} height={vh} filter="url(#grain)" />
    </svg>
    <div style={{ position: "absolute", inset: 0, background: "radial-gradient(ellipse at 50% 52%, transparent 62%, rgba(70,40,12,0.26) 100%)", pointerEvents: "none" }} />
  </>
);

// place and time: a manuscript cartouche (pointed ends, an ink rule and a red rule), inked in from the right like
// writing
export const Cartouche: React.FC<{ text: string; f: number; at: number; x: number; y: number; size?: number }> = ({ text, f, at, x, y, size = 50 }) => {
  if (f < at) return null;
  const k = interpolate(f, [at, at + 14], [0, 1], { extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
  const w = Math.round(text.length * size * 0.5 + 150), h = Math.round(size * 1.75);
  const d = `M 18 ${h / 2} L 52 6 L ${w - 52} 6 L ${w - 18} ${h / 2} L ${w - 52} ${h - 6} L 52 ${h - 6} Z`;
  const d2 = `M 34 ${h / 2} L 60 16 L ${w - 60} 16 L ${w - 34} ${h / 2} L ${w - 60} ${h - 16} L 60 ${h - 16} Z`;
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, height: h, clipPath: `inset(0 0 0 ${(1 - k) * 100}%)` }}>
      <svg width={w} height={h} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        <path d={d} fill="#f3e4c2" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
        <path d={d2} fill="none" stroke={RED} strokeWidth={3} strokeLinejoin="round" />
        <circle cx={10} cy={h / 2} r={6} fill={RED} />
        <circle cx={w - 10} cy={h / 2} r={6} fill={RED} />
      </svg>
      <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: DISPLAY, fontSize: size, color: INK, direction: "rtl", whiteSpace: "nowrap", paddingBottom: size * 0.12 }}>
        {text}
      </div>
    </div>
  );
};

// a parchment scroll with a name, unrolling from its middle
export const Scroll: React.FC<{ name: string; sub?: string; f: number; at: number; x: number; y: number; rot?: number; k?: number }> = ({ name, sub, f, at, x, y, rot = -2, k: size = 1 }) => {
  const k = interpolate(f, [at, at + 12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  if (k <= 0) return null;
  const roll = (left: boolean) => (
    <div style={{ position: "absolute", top: -10, bottom: -10, [left ? "left" : "right"]: -22, width: 30, borderRadius: 14, background: "#d7b67c", border: `3px solid ${INK}`, boxShadow: "inset -7px 0 0 #b48e57" } as React.CSSProperties} />
  );
  return (
    <div style={{ position: "absolute", left: x, top: y, transform: `rotate(${rot}deg) scale(${size})`, transformOrigin: "0 0" }}>
      <div style={{ position: "relative", background: "#f1dfb7", border: `3px solid ${INK}`, borderLeft: "none", borderRight: "none", padding: "10px 46px 14px", fontFamily: DISPLAY, color: INK, direction: "rtl", textAlign: "center", clipPath: `inset(0 ${(1 - k) * 50}% 0 ${(1 - k) * 50}%)`, boxShadow: "inset 0 0 26px rgba(150,100,40,0.35)" }}>
        <div style={{ fontSize: 58, lineHeight: 1.2, whiteSpace: "nowrap" }}>{name}</div>
        {sub ? <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 30, color: "#5b3a22", whiteSpace: "nowrap" }}>{sub}</div> : null}
        <div style={{ position: "absolute", left: 30, right: 30, bottom: 6, height: 3, background: RED, opacity: 0.7 }} />
      </div>
      {k > 0.95 ? roll(true) : null}
      {k > 0.95 ? roll(false) : null}
    </div>
  );
};

// the line beside whoever says it (the narrator voices it; the words stand next to the speaker). Ink words on a torn
// paper slip with a paper tail toward the speaker. (x, y) is the tail's tip; side 1 puts the slip to the right of it,
// -1 to the left. Long lines wrap inside maxW instead of running off the frame.
export const Say: React.FC<{ text: string; f: number; a: number; b: number; x: number; y: number; vw: number; vh: number; side?: -1 | 1; size?: number; rot?: number; maxW?: number }> = ({ text, f, a, b, x, y, vw, vh, side = 1, size = 52, rot = -1.5, maxW = 620 }) => {
  if (f < a || f > b) return null;
  const k = interpolate(f, [a, a + 7], [0, 1], { extrapolateRight: "clamp", easing: Easing.out(Easing.back(1.8)) });
  const o = clamp((b - f) / 5, 0, 1);
  const pos: React.CSSProperties = side > 0 ? { left: x + 10 } : { right: vw - x + 10 };
  return (
    <div style={{ position: "absolute", ...pos, bottom: vh - y + 34, maxWidth: maxW, transform: `rotate(${rot}deg) scale(${k})`, transformOrigin: side > 0 ? "0% 100%" : "100% 100%", opacity: o }}>
      <div style={{ position: "relative", ...({ textWrap: "balance" } as React.CSSProperties), background: "#fbf4e4", padding: "12px 32px 18px", fontFamily: SANS, fontWeight: 800, fontSize: size, lineHeight: 1.35, color: INK, direction: "rtl", textAlign: "right", boxShadow: "0 6px 0 rgba(59,36,16,0.22)", clipPath: "polygon(0 4%, 3% 0, 22% 3%, 41% 0, 63% 2%, 84% 0, 100% 3%, 99% 52%, 100% 97%, 79% 100%, 58% 97%, 36% 100%, 15% 97%, 0 100%, 1% 48%)" }}>
        {text}
      </div>
      <svg width="60" height="46" style={{ position: "absolute", [side > 0 ? "left" : "right"]: -10, bottom: -40, transform: side > 0 ? "none" : "scaleX(-1)" } as React.CSSProperties}>
        <path d="M 22 0 L 52 0 L 0 44 Z" fill="#fbf4e4" />
        <path d="M 52 0 L 0 44" stroke="rgba(59,36,16,0.35)" strokeWidth="3" />
      </svg>
    </div>
  );
};

// a dust puff and loose feathers where someone lands hard (paper-cut: flat discs with a thin ink edge). In the
// lander's layer units; k is their size.
export const CrashBits: React.FC<{ x: number; y: number; f: number; at: number; k: number; feathers: boolean; dust?: boolean }> = ({ x, y, f, at, k, feathers, dust = true }) => {
  if (f < at) return null;
  const t = (f - at) / 30;
  // a solid paper dust cloud: every puff's ink outline first, then every fill on top, so the cloud has one outline
  // (no see-through bubbles); the puffs grow, then shrink away
  const shrink = clamp(1 - (t - 0.7) / 0.6, 0, 1);
  const pf = Array.from({ length: 7 }, (_, i) => {
    const a = Math.PI * (0.05 + (i / 6) * 0.9);
    const r = (40 + t * 160 * (0.6 + rnd(i + 3) * 0.6)) * k;
    return { cx: x - Math.cos(a) * r, cy: y - 10 * k - Math.sin(a) * r * 0.45, r: (34 + t * 40) * k * shrink };
  }).filter((q) => q.r > 1);
  const puffs = (
    <g>
      {pf.map((q, i) => <circle key={`o${i}`} cx={q.cx} cy={q.cy} r={q.r + 4 * k} fill={INK} />)}
      {pf.map((q, i) => <circle key={`i${i}`} cx={q.cx} cy={q.cy} r={q.r} fill={i % 2 ? "#eadcb6" : "#e4d3a6"} />)}
    </g>
  );
  const fs = feathers
    ? Array.from({ length: 9 }, (_, i) => {
        const vx = (rnd(i + 11) - 0.5) * 520, vy = -260 - rnd(i + 17) * 260;
        const floor = 30 - i * 3;
        // it lands when -120 + vy t + 300 t² reaches the floor; from then on it lies still, settling flat in 0.15 s
        // (so they don't keep sliding and spinning on the ground)
        const tl = (-vy + Math.sqrt(vy * vy + 1200 * (120 + floor))) / 600;
        const tt = Math.min(t, tl);
        const xx = x + (vx * Math.min(tt, 1.2) * 0.8 + Math.sin(tt * 4 + i) * 30 * tt) * k;
        const yy = Math.min(y + (-120 + vy * tt + 300 * tt * tt) * k, y + floor * k);
        const spin = (rnd(i + 23) - 0.5) * 360 + tt * 220 * (i % 2 ? 1 : -1);
        const flat = Math.round(spin / 180) * 180 + (rnd(i + 29) - 0.5) * 24;
        const rot = t <= tl ? spin : spin + (flat - spin) * clamp((t - tl) / 0.15, 0, 1);
        return (
          <g key={`f${i}`} transform={`translate(${xx} ${yy}) rotate(${rot}) scale(${k})`}>
            <path d="M -38 0 Q -10 -12 38 -2 Q -10 12 -38 0 Z" fill={i % 3 ? "#efe6d2" : "#9a7550"} stroke={INK} strokeWidth={2.5} />
          </g>
        );
      })
    : [];
  return (
    <g>
      {dust ? puffs : null}
      {fs}
    </g>
  );
};

/** a red ink stamp, pressed on (a quick scale-down), for one honest word on the first shot: «حوار تمثيلي». x is its
 * right edge, y its middle. */
export const Stamp: React.FC<{ text: string; f: number; at: number; x: number; y: number; k?: number }> = ({ text, f, at, x, y, k = 1 }) => {
  if (f < at) return null;
  const u = clamp((f - at) / 5, 0, 1);
  const sc = 1.6 - 0.6 * (1 - Math.pow(1 - u, 3));
  const size = Math.round(34 * k), w = Math.round(text.length * size * 0.56 + 44 * k), h = Math.round(size * 1.75);
  return (
    <div style={{ position: "absolute", left: x - w, top: y - h / 2, width: w, height: h, transform: `rotate(-5deg) scale(${sc})`, opacity: 0.95 * u }}>
      <svg width={w} height={h} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        <rect x={2} y={2} width={w - 4} height={h - 4} rx={6 * k} fill="#f6e8c9" stroke={RED} strokeWidth={4 * k} />
        <rect x={9 * k} y={9 * k} width={w - 18 * k} height={h - 18 * k} rx={4 * k} fill="none" stroke={RED} strokeWidth={2 * k} />
      </svg>
      <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: DISPLAY, fontSize: size, color: RED, direction: "rtl", whiteSpace: "nowrap", paddingBottom: size * 0.1 }}>
        {text}
      </div>
    </div>
  );
};

// a Short's word-by-word captions (the hit Shorts' grammar), in our colours: cream letters with a thick ink edge.
// A chunk of up to three words; each word pops in on the frame it is said. Drawn twice, the ink edge under the
// letters, so joined Arabic letters keep clean joins.
export const Captions: React.FC<{ words: { w: string; f: number }[]; f: number; vw: number; vh: number; size: number; y: number }> = ({ words, f, vw, vh, size, y }) => {
  if (!words.length) return null;
  const chars = words.reduce((n, w) => n + w.w.length, 0) + words.length - 1;
  // a line stays inside the middle 64 % of the width (the phone's like and comment buttons sit on the right, from 86 %;
  // at 68 % the widest caption's ink edge came within a few pixels of them)
  const fit = Math.min(1, (vw * 0.64) / (chars * size * 0.42));
  const z = Math.round(size * fit);
  const row = (edge: boolean) => (
    <div style={{ position: "absolute", left: 0, right: 0, top: vh * y - z * 0.7, display: "flex", justifyContent: "center", gap: z * 0.26, direction: "rtl", fontFamily: DISPLAY, fontSize: z, lineHeight: 1.2, whiteSpace: "nowrap" }}>
      {words.map((w, i) => {
        const k = interpolate(f, [w.f, w.f + 5], [0.62, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.back(2.2)) });
        const o = f < w.f ? 0 : 1;
        return (
          <span key={i} style={{ display: "inline-block", transform: `scale(${k})`, opacity: o, color: edge ? INK : "#fbf4e4", WebkitTextStroke: edge ? `${Math.round(z * 0.16)}px ${INK}` : undefined, textShadow: edge ? `0 ${Math.round(z * 0.07)}px 0 rgba(43,27,18,0.35)` : undefined }}>
            {w.w}
          </span>
        );
      })}
    </div>
  );
  return (
    <>
      {row(true)}
      {row(false)}
    </>
  );
};
