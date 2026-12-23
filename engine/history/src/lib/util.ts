// Small helpers every part of the engine shares. Everything on screen is a pure function of the frame.
import { continueRender, delayRender, Easing, interpolate, staticFile } from "remotion";
import { useEffect, useState } from "react";

// the sets are painted in a 1920 x 1080 world; a Short (1080 x 1920) looks at the same world through a narrower frame
export const W = 1920;
export const H = 1080;
export const FPS = 30;

export const INK = "#2b1b12"; // dark brown ink, never black
export const PAPER = "#f4e9d4";
export const RED = "#b3261e";
export const DISPLAY = "CartoonDisplay"; // Lalezar (OFL): place, name and title labels
export const SANS = "CartoonSans"; // Noto Sans Arabic (OFL): the spoken lines

export type V2 = [number, number];

export const rnd = (i: number) => {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};
export const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
export const mix = (a: number, b: number, t: number) => a + (b - a) * t;
/** Arabic-Indic digits for anything written on screen */
export const ar = (s: string | number) => String(s).replace(/\d/g, (d) => "٠١٢٣٤٥٦٧٨٩"[+d]);
export const ramp = (f: number, a: number, b: number, ease = Easing.inOut(Easing.cubic)) =>
  b <= a ? (f >= b ? 1 : 0) : interpolate(f, [a, b], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
export const smooth = (u: number) => {
  const t = clamp(u, 0, 1);
  return t * t * (3 - 2 * t);
};
/** fast in, long settle: reactions */
export const snap = (u: number) => 1 - Math.pow(1 - clamp(u, 0, 1), 4);
/** overshoot: a hand that snaps out */
export const back = (u: number) => {
  const t = clamp(u, 0, 1), c1 = 1.9, c3 = c1 + 1;
  return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
};

// two-bone IK: shoulder → target; returns the elbow and the (reach-clamped) hand
export const ik = (sx: number, sy: number, tx: number, ty: number, l1: number, l2: number, bend: 1 | -1) => {
  const dx = tx - sx, dy = ty - sy;
  const d = clamp(Math.hypot(dx, dy), 1, l1 + l2 - 0.5);
  const a = Math.atan2(dy, dx);
  const b = Math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1));
  const e = a + bend * b;
  return { ex: sx + l1 * Math.cos(e), ey: sy + l1 * Math.sin(e), hx: sx + d * Math.cos(a), hy: sy + d * Math.sin(a) };
};
// the natural elbow: elbows bend AWAY from the body. Of the two solutions, the one further out; when both are about
// as far out, the lower one. pref "down" takes the lower one whatever (a hand to the chin or the mouth).
export const ikNat = (sx: number, sy: number, tx: number, ty: number, l1: number, l2: number, side: -1 | 1, pref: "out" | "down" = "out") => {
  const a = ik(sx, sy, tx, ty, l1, l2, 1), b = ik(sx, sy, tx, ty, l1, l2, -1);
  if (pref === "down") return a.ey >= b.ey ? a : b;
  const out = (k: { ex: number }) => (k.ex - sx) * side;
  if (Math.abs(out(a) - out(b)) > 8) return out(a) > out(b) ? a : b;
  return a.ey >= b.ey ? a : b;
};

// ---- the camera, with parallax ----
// A set is painted in layers. A layer with depth p moves p times as much as the stage (p = 1); far layers (p < 1) move
// less, the near field (p > 1) more. The camera is where the stage's centre of view is (cx, cy) and its zoom z.
export type Cam = { cx: number; cy: number; z: number };
const layerZ = (c: Cam, p: number) => 1 + (c.z - 1) * p;
const layerC = (c: Cam, p: number): V2 => [W / 2 + (c.cx - W / 2) * p, H / 2 + (c.cy - H / 2) * p];
/** the SVG transform for a layer of depth p, in a frame of vw x vh */
export const camT = (c: Cam, p: number, vw: number, vh: number) => {
  const z = layerZ(c, p), [x, y] = layerC(c, p);
  return `translate(${vw / 2} ${vh / 2}) scale(${z}) translate(${-x} ${-y})`;
};
/** where a point of a layer lands on the screen */
export const toScreen = (c: Cam, p: number, x: number, y: number, vw: number, vh: number): V2 => {
  const z = layerZ(c, p), [lx, ly] = layerC(c, p);
  return [vw / 2 + (x - lx) * z, vh / 2 + (y - ly) * z];
};
export const zoomAt = layerZ;
/** the camera that puts point (x, y) of layer p at screen point (sx, sy) with the stage zoom z */
export const aim = (x: number, y: number, p: number, z: number, sx: number, sy: number, vw: number, vh: number): Cam => {
  const zp = 1 + (z - 1) * p;
  const lx = x - (sx - vw / 2) / zp, ly = y - (sy - vh / 2) / zp;
  return { cx: W / 2 + (lx - W / 2) / p, cy: H / 2 + (ly - H / 2) / p, z };
};
/** the stage zoom that makes something h units tall in layer p fill px pixels */
export const zoomFor = (h: number, p: number, px: number) => 1 + (px / h - 1) / p;

// ---- fonts ----
let fontsP: Promise<void> | null = null;
const loadFonts = () =>
  (fontsP ??= Promise.all([
    new FontFace(DISPLAY, "url(/engine/Lalezar.ttf)").load(),
    new FontFace(SANS, "url(/fonts/bold.ttf)").load(),
  ]).then((fs) => fs.forEach((f) => document.fonts.add(f))));

/** holds the render until both fonts are ready; returns true once they are */
export const fontsReady = loadFonts;
export const useFonts = () => {
  const [handle] = useState(() => delayRender("fonts"));
  const [ok, setOk] = useState(false);
  useEffect(() => {
    loadFonts().then(() => {
      setOk(true);
      continueRender(handle);
    });
  }, [handle]);
  return ok;
};
