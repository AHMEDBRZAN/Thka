// A cut-out cartoon person: a big round head, a face that acts by held poses (the hit history cartoons never lip-sync:
// a face is swapped on a beat, never moved word by word), tapered robe sleeves with real hands, and 3/4 turns.
// Children are the same parts with a smaller body and a bigger head. Wings (feathers tied along the arms) are an
// option for a flying story. Local units: origin at the feet, y up is negative, about 560 units tall; the scene
// places a person with translate + scale.
import React from "react";
import { INK, ikNat, mix } from "../lib/util";
import { Thing } from "../things";

export type Look = {
  skin: string;
  robe: string;
  trim: string;
  hat: "turban" | "cap" | "scarf" | "none" | "crown" | "helmet";
  hatC: string;
  hatC2?: string;
  beard?: string;
  beardKind?: "full" | "short";
  brows: string;
  hair?: string;
  old?: boolean;
  woman?: boolean;
  kid?: boolean;
  wings?: boolean;
  cheek?: string;
};

// held mouths: each is a face pose, swapped on a beat, never per syllable
export type MouthShape = "X" | "SMILE" | "GRIN" | "LAUGH" | "O" | "OPEN" | "AA" | "FROWN" | "GRIT" | "WOBBLE";
export type Hand = "open" | "fist" | "point";

export type Pose = {
  lh?: [number, number]; // hand targets, local units (adult body)
  rh?: [number, number];
  elbowL?: "out" | "down";
  elbowR?: "out" | "down";
  elL?: [number, number]; // an explicit elbow: the forearm then points at the camera and looks shorter
  elR?: [number, number];
  handL?: Hand;
  handR?: Hand;
  lean?: number; // degrees, around the feet
  bob?: number; // upper body up/down
  tilt?: number; // head, degrees
  turn?: number; // -0.8..0.8: the head and chest turn toward screen-left (−) / screen-right (+)
  look?: [number, number]; // pupils, -1..1
  blink?: number; // 0..1
  brow?: number; // -1 angry · 0 · 1 surprised
  worry?: number; // 0..1: inner brow ends up (scared, sad)
  squint?: number; // 0..1 (laughing)
  lid?: number; // 0..1: the upper lids come down (sad, sly, dazed, determined, angry)
  shut?: number; // 0..1: past 0.5 the eyes are shut in sleep, drawn as a downward arc
  lidTilt?: number; // degrees: + the outer corners droop (sad), - the inner ones (angry)
  mouth?: MouthShape;
  wing?: number; // 0 folded · 1 spread
  behind?: -1 | 1; // this arm (-1 left, 1 right) is drawn behind the body: the trailing arm of a walk or a run
  sit?: number; // 0..1: sitting on the ground, knees out (الاستوديو)
  hold?: string; // in the right hand
  footL?: [number, number];
  footR?: [number, number];
};

const MOUTH_IN = "#5a2018";
const TONGUE = "#d66a5c";
const TEETH = "#fffdf6";

export const Mouth: React.FC<{ v: MouthShape; x: number; y: number; k?: number }> = ({ v, x, y, k = 1 }) => {
  const t = `translate(${x} ${y}) scale(${k})`;
  const line = (d: string, w = 5) => <path d={d} stroke={INK} strokeWidth={w} fill="none" strokeLinecap="round" strokeLinejoin="round" />;
  const hole = (d: string) => <path d={d} fill={MOUTH_IN} stroke={INK} strokeWidth={4.5} strokeLinejoin="round" />;
  switch (v) {
    case "SMILE":
      return <g transform={t}>{line("M -28 -5 Q 0 17 28 -5", 5.5)}{line("M -31 -8 q 4 2 5 6", 3.5)}{line("M 31 -8 q -4 2 -5 6", 3.5)}</g>;
    case "GRIN":
      return (
        <g transform={t}>
          {hole("M -32 -8 Q 0 -2 32 -8 Q 26 24 0 28 Q -26 24 -32 -8 Z")}
          <path d="M -27 -7 Q 0 -2 27 -7 L 24 2 Q 0 6 -24 2 Z" fill={TEETH} />
          <path d="M -12 21 Q 0 13 12 21 Q 0 26 -12 21 Z" fill={TONGUE} />
        </g>
      );
    case "LAUGH":
      return (
        <g transform={t}>
          {hole("M -36 -10 Q 0 -4 36 -10 Q 28 38 0 43 Q -28 38 -36 -10 Z")}
          <path d="M -18 33 Q 0 20 18 33 Q 0 41 -18 33 Z" fill={TONGUE} />
          <path d="M -30 -9 Q 0 -4 30 -9 L 28 -1 Q 0 3 -28 -1 Z" fill={TEETH} />
        </g>
      );
    case "O":
      return (
        <g transform={t}>
          <ellipse cx="0" cy="8" rx="16" ry="21" fill={MOUTH_IN} stroke={INK} strokeWidth={4.5} />
          <path d="M -8 21 Q 0 15 8 21 Q 0 26 -8 21 Z" fill={TONGUE} />
        </g>
      );
    case "OPEN":
      // a talking mouth, held while the narrator says this person's line
      return (
        <g transform={t}>
          {hole("M -24 -6 Q 0 -10 24 -6 Q 20 20 0 24 Q -20 20 -24 -6 Z")}
          <path d="M -11 17 Q 0 10 11 17 Q 0 22 -11 17 Z" fill={TONGUE} />
        </g>
      );
    case "AA":
      return (
        <g transform={t}>
          {hole("M -30 -10 Q 0 -18 30 -10 Q 27 33 0 39 Q -27 33 -30 -10 Z")}
          <path d="M -16 30 Q 0 17 16 30 Q 0 37 -16 30 Z" fill={TONGUE} />
          <path d="M -24 -11 Q 0 -16 24 -11 L 22 -3 Q 0 -7 -22 -3 Z" fill={TEETH} />
        </g>
      );
    case "FROWN":
      return <g transform={t}>{line("M -24 8 Q 0 -8 24 8", 5.5)}</g>;
    case "GRIT":
      return (
        <g transform={t}>
          <path d="M -30 -6 Q 0 -10 30 -6 Q 28 12 0 13 Q -28 12 -30 -6 Z" fill={TEETH} stroke={INK} strokeWidth={4.5} strokeLinejoin="round" />
          {line("M -28 3 Q 0 1 28 3", 3)}
          {[-16, -5, 6, 17].map((xx) => <path key={xx} d={`M ${xx} -8 L ${xx} 12`} stroke={INK} strokeWidth={2.5} />)}
        </g>
      );
    case "WOBBLE":
      return <g transform={t}>{line("M -26 2 q 6.5 -7 13 0 q 6.5 7 13 0 q 6.5 -7 13 0 q 6.5 7 13 0", 5)}</g>;
    default:
      return <g transform={t}>{line("M -21 0 Q 0 5 21 0", 5)}</g>;
  }
};

// the flap beat: a fast down-stroke (ease-in), a slower recovery up (ease-out); 1 = wings up, -1 = wings down
export const flapWave = (p: number) => {
  const q = ((p % 1) + 1) % 1;
  if (q < 0.38) {
    const u = q / 0.38;
    return 1 - 2 * u * u;
  }
  const u = (q - 0.38) / 0.62;
  return -1 + 2 * (1 - (1 - u) * (1 - u));
};

// a bird's wing tied along the arm (shoulder → elbow → hand). Folded, the feathers hang down in a neat cape behind
// the arm; spread, they fan out from it, longest past the hand.
const Wing: React.FC<{ s: [number, number]; e: [number, number]; h: [number, number]; side: -1 | 1; spread: number }> = ({ s, e, h, side, spread }) => {
  const l1 = Math.hypot(e[0] - s[0], e[1] - s[1]) || 1, l2 = Math.hypot(h[0] - e[0], h[1] - e[1]) || 1;
  const at = (t: number) => {
    const along = t * (l1 + l2);
    return along < l1
      ? [s[0] + ((e[0] - s[0]) * along) / l1, s[1] + ((e[1] - s[1]) * along) / l1, (e[0] - s[0]) / l1, (e[1] - s[1]) / l1]
      : [e[0] + ((h[0] - e[0]) * (along - l1)) / l2, e[1] + ((h[1] - e[1]) * (along - l1)) / l2, (h[0] - e[0]) / l2, (h[1] - e[1]) / l2];
  };
  const dirAt = (t: number, dx: number, dy: number) => {
    const p1: [number, number] = [-dy, dx], p2: [number, number] = [dy, -dx];
    const sc = (p: [number, number]) => p[1] + 0.6 * p[0] * side;
    const p = sc(p1) > sc(p2) ? p1 : p2;
    const k = Math.pow(t, 2.2) * 0.85;
    let fx = p[0] * (1 - k) + dx * k, fy = p[1] * (1 - k) + dy * k;
    const fold: [number, number] = [0.16 * side + 0.08 * t * side, 1];
    const w = Math.min(1, spread * 1.25);
    fx = mix(fold[0], fx, w);
    fy = mix(fold[1], fy, w);
    const n = Math.hypot(fx, fy) || 1;
    return [fx / n, fy / n];
  };
  const feather = (key: string, t: number, L: number, wid: number, fill: string) => {
    const [ax, ay, dx, dy] = at(t);
    const [fx, fy] = dirAt(t, dx, dy);
    const cx = ax + (fx * L) / 2, cy = ay + (fy * L) / 2;
    const ang = (Math.atan2(fy, fx) * 180) / Math.PI;
    return (
      <g key={key} transform={`translate(${cx} ${cy}) rotate(${ang})`}>
        <path d={`M ${-L / 2} 0 Q ${-L / 4} ${-wid} ${L / 2} ${-wid * 0.15} Q ${-L / 4} ${wid * 1.05} ${-L / 2} 0 Z`} fill={fill} stroke={INK} strokeWidth={3.2} strokeLinejoin="round" />
        <path d={`M ${-L / 2} 0 L ${L * 0.4} ${-wid * 0.08}`} stroke="#7d5f40" strokeWidth={2} />
      </g>
    );
  };
  const flight: React.ReactNode[] = [], coverts: React.ReactNode[] = [];
  const NF = 13;
  for (let i = 0; i < NF; i++) {
    const t = 0.06 + (i / (NF - 1)) * 0.94;
    const L = mix(mix(84, 170, Math.pow(t, 1.1)), mix(110, 250, Math.pow(t, 1.4)), spread);
    const outer = i >= NF - 5;
    flight.push(feather(`f${i}`, t, L, L * (outer ? 0.14 : 0.17), outer ? (i % 2 ? "#9a7550" : "#7f5f3f") : i % 2 ? "#efe6d2" : "#ddc9a6"));
  }
  const NC = 9;
  for (let i = 0; i < NC; i++) {
    const t = 0.04 + (i / (NC - 1)) * 0.9;
    const L = mix(58, 96, t) * (0.75 + 0.25 * spread);
    coverts.push(feather(`c${i}`, t, L, L * 0.26, i % 2 ? "#f7f0e0" : "#eadcc0"));
  }
  return (
    <g>
      {flight.reverse()}
      {coverts}
      <path d={`M ${s[0]} ${s[1]} L ${e[0]} ${e[1]} L ${h[0]} ${h[1]}`} stroke="#6b4a2a" strokeWidth={9} fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </g>
  );
};

// a tapered robe sleeve: upper arm + forearm as two pieces and a round elbow (a sharp bend can't fold it inside out)
const quad = (A: [number, number], B: [number, number], wa: number, wb: number) => {
  const dx = B[0] - A[0], dy = B[1] - A[1], n = Math.hypot(dx, dy) || 1;
  const nx = -dy / n, ny = dx / n;
  return `M ${A[0] + nx * wa} ${A[1] + ny * wa} L ${B[0] + nx * wb} ${B[1] + ny * wb} L ${B[0] - nx * wb} ${B[1] - ny * wb} L ${A[0] - nx * wa} ${A[1] - ny * wa} Z`;
};
const Sleeve: React.FC<{ S: [number, number]; E: [number, number]; Hh: [number, number]; fill: string }> = ({ S, E, Hh, fill }) => {
  const up = quad(S, E, 18, 15), fo = quad(E, Hh, 15, 21);
  const pieces = (st: boolean) => (
    <g fill={fill} stroke={st ? INK : "none"} strokeWidth={st ? 10 : 0} strokeLinejoin="round">
      <circle cx={S[0]} cy={S[1]} r={18} />
      <path d={up} />
      <circle cx={E[0]} cy={E[1]} r={15} />
      <path d={fo} />
    </g>
  );
  return (
    <g>
      {pieces(true)}
      {pieces(false)}
    </g>
  );
};

const HandShape: React.FC<{ x: number; y: number; ang: number; kind: Hand; skin: string; side: -1 | 1 }> = ({ x, y, ang, kind, skin, side }) => {
  const st = { fill: skin, stroke: INK, strokeWidth: 4.5, strokeLinejoin: "round" as const };
  return (
    <g transform={`translate(${x} ${y}) rotate(${ang})`}>
      {kind === "point" ? (
        <>
          <rect x={10} y={-6} width={40} height={13} rx={6.5} {...st} />
          <ellipse cx={4} cy={2} rx={20} ry={17} {...st} />
          <path d={`M 2 ${-8 * side} q 8 ${-8 * side} 16 ${-6 * side}`} stroke={INK} strokeWidth={3.5} fill="none" strokeLinecap="round" />
        </>
      ) : kind === "fist" ? (
        <>
          <circle cx={6} cy={0} r={18} {...st} />
          <path d="M 14 -9 L 14 9" stroke={INK} strokeWidth={3} strokeLinecap="round" />
        </>
      ) : (
        <>
          <ellipse cx={10} cy={0} rx={22} ry={16} {...st} />
          <ellipse cx={8} cy={-15 * side} rx={11} ry={7} transform={`rotate(${-28 * side} 8 ${-15 * side})`} {...st} />
          <path d="M 22 -6 L 30 -6 M 22 1 L 31 1 M 22 8 L 29 8" stroke={INK} strokeWidth={2.6} strokeLinecap="round" opacity={0.6} />
        </>
      )}
    </g>
  );
};

/** a child's body is this much of an adult's, and the head this much (so the head looks bigger on the body) */
export const KID_BODY = 0.72, KID_HEAD = 0.9;
/** where the head's centre is, in local units (for the line slips and the cameras) */
export const headLocal = (L: Look, pose: Pose): [number, number] => {
  const bk = L.kid ? KID_BODY : 1, hk = L.kid ? KID_HEAD : 1;
  const bob = pose.bob ?? 0;
  return [(pose.turn ?? 0) * 54 * hk, (-300 + bob) * bk - 98 * hk];
};
export const HEAD_R = 100;

export const Person: React.FC<{ x: number; y: number; s: number; face?: 1 | -1; look: Look; pose: Pose; shadow?: boolean }> = ({ x, y, s, face = 1, look: L, pose: P, shadow = true }) => {
  const sit = P.sit ?? 0;
  const lean = P.lean ?? 0, bob = (P.bob ?? 0) + sit * 118, tilt = P.tilt ?? 0;
  const turn = Math.max(-0.8, Math.min(0.8, P.turn ?? 0));
  const at = Math.abs(turn), ts = turn >= 0 ? 1 : -1;
  const woman = !!L.woman;
  const bk = L.kid ? KID_BODY : 1, hk = L.kid ? KID_HEAD : 1;
  const hy = -398;
  const hrx = woman ? 84 : 92, hry = woman ? 96 : 100;
  // 3/4: the chest turns too; the shoulder on the turn's side moves in, the other one out
  const sh = (sd: -1 | 1): [number, number] => [sd * 62 * (1 - 0.22 * at * (sd === ts ? 1 : -0.4)) + turn * 10, -276 + bob];
  const SL = sh(-1), SR = sh(1);
  const lt = P.lh ?? [-94, -98], rt = P.rh ?? [94, -98];
  const A = P.elL ? { ex: P.elL[0], ey: P.elL[1] + bob * 0.7, hx: lt[0], hy: lt[1] + bob * 0.5 } : ikNat(SL[0], SL[1], lt[0], lt[1] + bob * 0.5, 98, 92, -1, P.elbowL ?? "out");
  const B = P.elR ? { ex: P.elR[0], ey: P.elR[1] + bob * 0.7, hx: rt[0], hy: rt[1] + bob * 0.5 } : ikNat(SR[0], SR[1], rt[0], rt[1] + bob * 0.5, 98, 92, 1, P.elbowR ?? "out");
  const tx = turn * 54;
  const blink = P.blink ?? 0, squint = P.squint ?? 0, brow = P.brow ?? 0, worry = P.worry ?? 0;
  const [lx, ly] = P.look ?? [0, 0];
  const eyeRy = 26 * (1 - blink * 0.92) * (1 - squint * 0.55);
  const yB = -44 - Math.max(0, brow) * 14;
  const hw = (yy: number) => 64 + ((98 - 64) * (yy + 292)) / 258;
  const fl = P.footL ?? [-36, 0], fr = P.footR ?? [36, 0];
  const dx = turn * 30; // the robe's front line follows the turn
  const arm = (S: [number, number], K: { ex: number; ey: number; hx: number; hy: number }, side: -1 | 1, kind: Hand) => {
    const ang = (Math.atan2(K.hy - K.ey, K.hx - K.ex) * 180) / Math.PI;
    return (
      <g>
        {side === 1 && P.hold ? <Thing n={P.hold} x={K.hx + (P.hold === "openbook" ? -34 : 8)} y={K.hy - (P.hold === "openbook" ? 22 : 0)} s={P.hold === "openbook" ? 1.55 : 1.15} /> : null}
        <HandShape x={K.hx} y={K.hy} ang={ang} kind={kind} skin={L.skin} side={side} />
        <Sleeve S={S} E={[K.ex, K.ey]} Hh={[K.hx, K.hy]} fill={L.robe} />
      </g>
    );
  };
  // the ear you still see in a 3/4 turn sits toward the back of the head; the far one hides
  const ears = at < 0.25 ? [-1, 1] : [-ts];
  const earX = (sd: number) => sd * (hrx - 2 - (sd === -ts ? at * 26 : 0));
  return (
    <g transform={`translate(${x} ${y}) scale(${s * face} ${s})`} filter={shadow ? "url(#cut)" : undefined}>
      <g transform={`rotate(${lean} 0 0) scale(${1 - 0.1 * at} 1)`}>
        <g transform={`scale(${bk})`}>
          {L.wings ? (
            <>
              <Wing s={SL} e={[A.ex, A.ey]} h={[A.hx, A.hy]} side={-1} spread={P.wing ?? 0} />
              <Wing s={SR} e={[B.ex, B.ey]} h={[B.hx, B.hy]} side={1} spread={P.wing ?? 0} />
            </>
          ) : null}
          {/* a walk's or a run's trailing arm goes behind the robe: drawn in front, its forearm crossed the chest and
              the run read as folded arms */}
          {P.behind === -1 ? arm(SL, A, -1, P.handL ?? "open") : P.behind === 1 ? arm(SR, B, 1, P.handR ?? "open") : null}
          {sit > 0.5 ? null : [fl, fr].map((ft, i) => {
            const d = `M ${ft[0] * 0.62} ${-62 + bob} L ${ft[0]} ${ft[1] - 14}`;
            return (
              <g key={`leg${i}`}>
                <path d={d} stroke={INK} strokeWidth={32} strokeLinecap="round" />
                <path d={d} stroke="#ece2cc" strokeWidth={24} strokeLinecap="round" />
              </g>
            );
          })}
          {sit > 0.5 ? null : <><ellipse cx={fl[0]} cy={fl[1] - 8} rx={30} ry={12} fill="#6b4a2a" stroke={INK} strokeWidth={4} />
          <ellipse cx={fr[0]} cy={fr[1] - 8} rx={30} ry={12} fill="#6b4a2a" stroke={INK} strokeWidth={4} /></>}
          <g transform={`translate(0 ${bob})`}>
            <path
              d={sit > 0 ? `M -64 -292 C -82 -230 -94 ${-150 - sit * 20} ${-100 - sit * 6} ${-34 - sit * 130} Q ${-100 - sit * 74} ${-34 - sit * 100} ${-100 - sit * 66} ${-34 - sit * 84} Q 0 ${-20 - sit * 84} ${100 + sit * 66} ${-34 - sit * 84} Q ${100 + sit * 74} ${-34 - sit * 100} ${100 + sit * 6} ${-34 - sit * 130} C 94 ${-150 - sit * 20} 82 -230 64 -292 Q 30 -306 0 -300 Q -30 -306 -64 -292 Z` : "M -64 -292 C -82 -230 -98 -120 -100 -34 Q 0 -20 100 -34 C 98 -120 82 -230 64 -292 Q 30 -306 0 -300 Q -30 -306 -64 -292 Z"}
              fill={L.robe}
              stroke={INK}
              strokeWidth={6}
              strokeLinejoin="round"
            />
            {sit > 0.5 ? null : <path d={`M ${-30 + dx} -150 Q ${-36 + dx} -90 ${-42 + dx} -40 M ${26 + dx} -120 Q ${30 + dx} -80 ${34 + dx} -40`} stroke={INK} strokeWidth={3} opacity={0.28} fill="none" strokeLinecap="round" />}
            <path d={`M ${-hw(-188)} -188 L ${hw(-188)} -188 L ${hw(-164)} -164 L ${-hw(-164)} -164 Z`} fill={L.trim} stroke={INK} strokeWidth={4} strokeLinejoin="round" />
            {woman ? (
              <path d={`M ${-20 + dx} -296 L ${dx} -250 L ${20 + dx} -296`} stroke={INK} strokeWidth={3} fill="none" opacity={0.35} />
            ) : (
              <path d={`M ${-16 + dx} -298 Q ${dx} -270 ${16 + dx} -298 M ${dx} -284 L ${dx * 1.2} -200`} stroke={INK} strokeWidth={4} fill="none" opacity={0.45} />
            )}
          </g>
          {/* الجالس متربّع: ركبتان على الجانبين، وساقان متقاطعتان أمامه، فلا يبدو مقطوعاً */}
          {sit > 0.5 ? (
            <g opacity={Math.min(1, (sit - 0.5) * 6)}>
              <path d="M -96 -70 Q -178 -66 -176 -24 Q -172 2 -110 0 L 8 -2 Q 20 -30 -20 -40 Z" fill={L.robe} stroke={INK} strokeWidth={5.5} strokeLinejoin="round" />
              <path d="M 96 -70 Q 178 -66 176 -24 Q 172 2 110 0 L -8 -2 Q -20 -30 20 -40 Z" fill={L.robe} stroke={INK} strokeWidth={5.5} strokeLinejoin="round" />
              <path d="M -120 -40 Q -80 -30 -46 -30 M 120 -40 Q 80 -30 46 -30" stroke={INK} strokeWidth={3} opacity={0.35} fill="none" strokeLinecap="round" />
              <ellipse cx={-44} cy={-6} rx={36} ry={13} fill="#6b4a2a" stroke={INK} strokeWidth={4} transform="rotate(8 -44 -6)" />
              <ellipse cx={46} cy={-2} rx={36} ry={13} fill="#7a5632" stroke={INK} strokeWidth={4} transform="rotate(-8 46 -2)" />
            </g>
          ) : null}
        </g>
        {/* the head sits on the neck; a child's head is bigger for the body */}
        <g transform={`translate(0 ${(-300 + bob) * bk}) scale(${hk}) translate(0 300)`}>
          <g transform={`rotate(${tilt} 0 -300)`}>
            <rect x={-20 + dx * 0.5} y={-318} width={40} height={30} fill={L.skin} stroke={INK} strokeWidth={4} />
            {L.hat === "scarf" ? (
              <path d={`M -112 ${hy - 10} Q -118 ${hy - 132} 0 ${hy - 138} Q 118 ${hy - 132} 112 ${hy - 10} Q 120 ${hy + 64} 100 ${hy + 112} L -100 ${hy + 112} Q -120 ${hy + 64} -112 ${hy - 10} Z`} fill={L.hatC} stroke={INK} strokeWidth={6} strokeLinejoin="round" />
            ) : (
              ears.map((sd) => <ellipse key={sd} cx={earX(sd)} cy={hy + 6} rx={13} ry={19} fill={L.skin} stroke={INK} strokeWidth={4.5} />)
            )}
            <ellipse cx={0} cy={hy} rx={hrx} ry={hry} fill={L.skin} stroke={INK} strokeWidth={6} />
            {L.hat === "turban" ? (
              <g transform={`translate(0 ${hy})`}>
                <path d="M -102 -40 Q -112 -146 0 -152 Q 112 -146 102 -40 Q 0 -76 -102 -40 Z" fill={L.hatC} stroke={INK} strokeWidth={6} strokeLinejoin="round" />
                <path d={`M -95 -66 Q ${tx} -106 95 -68 M -80 -102 Q ${tx} -132 82 -104`} stroke={L.hatC2 ?? "#d8ccb0"} strokeWidth={5} fill="none" strokeLinecap="round" />
                <g transform={`scale(${-ts} 1)`}>
                  <path d="M 92 -54 q 40 18 32 84 q -10 -30 -42 -50" fill={L.hatC} stroke={INK} strokeWidth={4.5} strokeLinejoin="round" />
                </g>
              </g>
            ) : L.hat === "cap" ? (
              <g transform={`translate(0 ${hy})`}>
                <path d="M -88 -44 Q -86 -120 0 -126 Q 86 -120 88 -44 Q 0 -64 -88 -44 Z" fill={L.hatC} stroke={INK} strokeWidth={6} strokeLinejoin="round" />
                <path d="M -86 -54 Q 0 -74 86 -54" stroke={L.hatC2 ?? "#fff"} strokeWidth={6} fill="none" strokeDasharray="10 9" />
              </g>
            ) : L.hat === "scarf" ? (
              <path d={`M -90 ${hy - 2} Q -96 ${hy - 116} 0 ${hy - 122} Q 96 ${hy - 116} 90 ${hy - 2} Q 82 ${hy - 64} 0 ${hy - 70} Q -82 ${hy - 64} -90 ${hy - 2} Z`} fill={L.hatC} stroke={INK} strokeWidth={5} strokeLinejoin="round" />
            ) : (
              <path d={`M -90 ${hy - 26} Q -92 ${hy - 110} 0 ${hy - 116} Q 92 ${hy - 110} 90 ${hy - 26} Q 60 ${hy - 70} 0 ${hy - 72} Q -60 ${hy - 70} -90 ${hy - 26} Z`} fill={L.hair ?? "#2e221a"} stroke={INK} strokeWidth={5} strokeLinejoin="round" />
            )}
            {L.hat === "crown" ? <g transform={`translate(${tx * 0.3} ${hy - 84})`}><path d="M -66 0 L -76 -66 L -38 -32 L 0 -86 L 38 -32 L 76 -66 L 66 0 Q 0 14 -66 0 Z" fill="#e0b13f" stroke={INK} strokeWidth={5.5} strokeLinejoin="round" /><circle cx={0} cy={-22} r={9} fill={L.hatC} stroke={INK} strokeWidth={3} /></g>
              : L.hat === "helmet" ? <g transform={`translate(0 ${hy})`}><path d="M -96 -34 Q -96 -122 0 -140 Q 96 -122 96 -34 Q 0 -62 -96 -34 Z" fill="#b9bdb6" stroke={INK} strokeWidth={6} strokeLinejoin="round" /><path d="M 0 -140 L 0 -178" stroke={INK} strokeWidth={9} strokeLinecap="round" /><path d="M -92 -48 Q 0 -78 92 -48" stroke="#c98a2c" strokeWidth={9} fill="none" /></g> : null}
            {/* face */}
            <g transform={`translate(0 ${hy})`}>
              <circle cx={tx - 52 * (1 - 0.3 * at)} cy={32} r={16} fill={L.cheek ?? "#d9826a"} opacity={0.35} />
              <circle cx={tx + 52 * (1 - 0.3 * at)} cy={32} r={16} fill={L.cheek ?? "#d9826a"} opacity={0.35} />
              {L.beard && L.beardKind !== "short" ? (
                <path d={`M ${-86 + tx * 0.4} 2 Q ${-84 + tx * 0.5} 98 ${-36 + tx * 0.7} 130 Q ${tx * 0.8} 150 ${36 + tx * 0.7} 130 Q ${84 + tx * 0.5} 98 ${86 + tx * 0.4} 2 Q ${74 + tx} 50 ${40 + tx} 54 Q ${tx} 60 ${-40 + tx} 54 Q ${-74 + tx} 50 ${-86 + tx * 0.4} 2 Z`} fill={L.beard} stroke={INK} strokeWidth={4.5} strokeLinejoin="round" />
              ) : null}
              {L.beard && L.beardKind === "short" ? (
                <path d={`M -84 10 Q ${-80 + tx * 0.5} 98 ${tx * 0.7} 114 Q ${80 + tx * 0.5} 98 84 10 Q ${60 + tx} 72 ${tx} 80 Q ${-60 + tx} 72 -84 10 Z`} fill={L.beard} opacity={0.5} />
              ) : null}
              {[-1, 1].map((sd) => {
                const far = at > 0.15 && sd === -ts;
                const k = far ? 1 - 0.32 * at : 1 + 0.06 * at;
                const ex = tx + sd * 33 * (1 - 0.18 * at), ey = -6;
                const yIn = yB + Math.max(0, -brow) * 13 - worry * 12, yOut = yB - Math.max(0, -brow) * 4 + worry * 6, yMid = yB - 9 - Math.max(0, brow) * 4;
                return (
                  <g key={sd}>
                    {(P.shut ?? 0) > 0.5 ? (
                      <path d={`M ${ex - 19 * k} ${ey - 4} Q ${ex} ${ey + 12} ${ex + 19 * k} ${ey - 4}`} stroke={INK} strokeWidth={6} fill="none" strokeLinecap="round" />
                    ) : squint > 0.6 ? (
                      <path d={`M ${ex - 19 * k} ${ey + 6} Q ${ex} ${ey - 16} ${ex + 19 * k} ${ey + 6}`} stroke={INK} strokeWidth={6} fill="none" strokeLinecap="round" />
                    ) : (
                      <>
                        <ellipse cx={ex} cy={ey} rx={21 * k} ry={Math.max(2.5, eyeRy * (far ? 0.95 : 1))} fill="#fffdf6" stroke={INK} strokeWidth={4.5} />
                        {blink < 0.6 ? <circle cx={ex + (lx * 9 + turn * 6) * k} cy={ey + ly * 10 * (1 - squint * 0.5)} r={(woman ? 9 : 9.5) * Math.min(1, k + 0.1)} fill={INK} /> : null}
                        {(P.lid ?? 0) > 0.04 && blink < 0.6 ? (() => {
                          const ry = Math.max(2.5, eyeRy), rx = 21 * k, R = rx + 7;
                          const slope = Math.tan(((P.lidTilt ?? 0) * Math.PI) / 180) * sd;
                          const yAt = (xx: number) => ey - ry + (P.lid ?? 0) * 2 * ry + slope * (xx - ex);
                          const half = rx * Math.sqrt(Math.max(0, 1 - Math.pow((yAt(ex) - ey) / ry, 2)));
                          return (
                            <>
                              <path d={`M ${ex - R} ${ey - ry - 9} L ${ex + R} ${ey - ry - 9} L ${ex + R} ${yAt(ex + R)} L ${ex - R} ${yAt(ex - R)} Z`} fill={L.skin} />
                              <path d={`M ${ex - half - 3} ${yAt(ex - half)} Q ${ex} ${yAt(ex) - 4} ${ex + half + 3} ${yAt(ex + half)}`} stroke={INK} strokeWidth={5} fill="none" strokeLinecap="round" />
                            </>
                          );
                        })() : null}
                      </>
                    )}
                    {L.old ? <path d={`M ${ex - 15 * k} ${ey + 25} q ${15 * k} 8 ${30 * k} 0`} stroke={INK} strokeWidth={2.5} opacity={0.45} fill="none" /> : null}
                    <path d={`M ${tx + sd * 14 * k} ${yIn} Q ${tx + sd * 33 * k} ${yMid} ${tx + sd * 54 * k} ${yOut}`} stroke={INK} strokeWidth={L.old ? 15 : 9} fill="none" strokeLinecap="round" />
                    {L.old ? <path d={`M ${tx + sd * 14 * k} ${yIn} Q ${tx + sd * 33 * k} ${yMid} ${tx + sd * 54 * k} ${yOut}`} stroke={L.brows} strokeWidth={9} fill="none" strokeLinecap="round" /> : null}
                  </g>
                );
              })}
              {/* the nose points the way the head turns */}
              <path d={`M ${tx + 3 * ts} 6 Q ${tx + (22 + at * 10) * ts} 27 ${tx - 2 * ts} 33`} stroke={INK} strokeWidth={5} fill="none" strokeLinecap="round" />
              {L.beard ? (
                <path d={`M ${tx - 42} 48 Q ${tx - 22} 30 ${tx} 41 Q ${tx + 22} 30 ${tx + 42} 48 Q ${tx + 22} 44 ${tx} 51 Q ${tx - 22} 44 ${tx - 42} 48 Z`} fill={L.beardKind === "short" ? "#2a1e16" : L.beard} stroke={INK} strokeWidth={3.5} strokeLinejoin="round" />
              ) : null}
              <Mouth v={P.mouth ?? "X"} x={tx * 1.08} y={woman ? 58 : 70} k={(woman ? 1.02 : 1.1) * (1 - 0.12 * at)} />
            </g>
          </g>
        </g>
        {/* the shoulders already carry the bob (sh()), so the arms take no second bob: the sleeves stay on the robe's
            shoulders in a crouch, and the wings stay tied to the arms */}
        <g transform={`scale(${bk})`}>
          {P.behind === -1 ? null : arm(SL, A, -1, P.handL ?? "open")}
          {P.behind === 1 ? null : arm(SR, B, 1, P.handR ?? "open")}
        </g>
      </g>
    </g>
  );
};
