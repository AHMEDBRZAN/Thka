// The camera for each shot, from its name and who it frames. It never stands still: every shot pushes in a little
// and floats, a follow shot leads whoever moves, and a crash shakes it. Cuts are hard, on the narration.
import type { ShotT } from "./lib/story";
import { Cam, W, aim, clamp, mix, smooth, toScreen, zoomFor } from "./lib/util";
import { SETS } from "./sets/info";
import { figAt, headOf, type Fig } from "./rig/acts";

const BODY = 560; // a grown-up's height in a person's own units

export const camFor = (st: ShotT, figs: Fig[], f: number, vw: number, vh: number): Cam => {
  const shot = st.shot;
  const info = SETS[shot.set];
  const u = clamp((f - st.from) / Math.max(1, st.to - st.from), 0, 1);
  const portrait = vh > vw;
  const on = Array.isArray(shot.on) ? shot.on : shot.on ? [shot.on] : [];
  const subj = figs.filter((g) => on.includes(g.id));
  const s0 = subj[0] ?? figs[0];
  // a frame-steady centre for a person: their feet's x, the middle of the body (not the bobbing head)
  const body = (g: Fig) => ({ x: g.x, y: g.y - BODY * g.s * (g.look.kid ? 0.6 : 0.5) });
  // a phone's frame cuts a face where its edge crosses it, or where the face sits in the right-hand column that holds
  // the like and comment buttons (from 86 % of the width); judged on the people at the shot's middle, so a framing is
  // chosen once and never jumps inside a shot
  const all = figs.map((g) => g.t);
  const mid = Math.round((st.from + st.to) / 2);
  const atMid = (g: Fig) => figAt(g.t, mid, all);
  const headBox = (cm: Cam, g: Fig) => {
    const h = headOf(g);
    const [hx] = toScreen(cm, g.p, h.x, h.y, vw, vh);
    const rr = h.r * (1 + (cm.z - 1) * g.p) * 1.15;
    return { l: hx - rr, r: hx + rr };
  };
  const cutOff = (cm: Cam, g: Fig) => {
    const e = headBox(cm, g);
    return e.r > 0 && e.l < vw && (e.l < 0 || e.r > vw * 0.86);
  };
  let c: Cam = { ...info.wide };
  switch (shot.cam) {
    case "wide": {
      c = { ...info.wide };
      if (portrait) {
        // the phone frame: the same world, closer, on whoever the shot is about, and never so far that they are a
        // speck (on a phone a wide shot can leave someone a few pixels tall)
        const z = s0 ? Math.max(info.wide.z, zoomFor(BODY * s0.s, s0.p, 0.24 * vh)) : info.wide.z;
        const lead = s0 && s0.t.x1 !== s0.t.x0 ? smooth(clamp((f - s0.t.moveFrom) / 24, 0, 1)) * s0.t.facing * vw * 0.1 : 0;
        c = s0 ? aim(s0.x, s0.y - BODY * s0.s * 0.5, s0.p, z, vw / 2 - lead, vh * 0.56, vw, vh) : { ...info.wide };
      } else if (s0) {
        c.cx = mix(info.wide.cx, s0.x, 0.2);
        // someone who flies or runs across a wide shot: once they set off, the camera eases (over 24 frames) into
        // panning with them, a third of the way off centre, so the room is in front of them (otherwise a flyer
        // leaves the frame at the end of the flight or, held at the frame's edge, flies with no room ahead)
        if (s0.t.x1 !== s0.t.x0) {
          const k = smooth(clamp((f - s0.t.moveFrom) / 24, 0, 1));
          c.cx = mix(c.cx, aim(s0.x, body(s0).y, s0.p, c.z, vw * (0.5 - s0.t.facing * 0.16), vh / 2, vw, vh).cx, k);
        }
        // and nobody leaves the frame's middle 64 %
        const [px] = toScreen(c, s0.p, s0.x, body(s0).y, vw, vh);
        const lo = vw * 0.18, hi = vw * 0.82;
        if (px < lo || px > hi) c.cx = aim(s0.x, body(s0).y, s0.p, c.z, clamp(px, lo, hi), vh / 2, vw, vh).cx;
      }
      break;
    }
    case "medium": {
      if (!s0) break;
      if (s0.t.act === "crash") {
        // someone on the ground: frame the landing spot, low in the middle, with room for the dust
        const z = zoomFor(BODY * s0.s, s0.p, (portrait ? 0.3 : 0.6) * vh);
        // on a phone the camera eases, from just before the landing, to the middle of the body as it will lie, head
        // included (aimed at the landing spot, the head ran off the frame's edge, under the phone's buttons)
        const lying = headOf(figAt(s0.t, s0.t.hit + 4, [s0.t])).x;
        const down = portrait ? smooth(clamp((f - s0.t.hit + 8) / 14, 0, 1)) : 0;
        const x = mix(s0.t.x0, (s0.t.x0 + lying) / 2, down);
        c = aim(x, s0.y - BODY * s0.s * 0.2, s0.p, z, vw * (portrait ? 0.46 : 0.5), vh * 0.62, vw, vh);
        break;
      }
      const z = zoomFor(BODY * s0.s, s0.p, (portrait ? 0.36 : 0.62) * vh);
      const b = body(s0);
      c = aim(b.x, b.y - BODY * s0.s * 0.12, s0.p, z, vw / 2 - s0.face * vw * (portrait ? 0 : 0.08), vh * 0.5, vw, vh);
      if (portrait) {
        // on a phone, a neighbour whose face this frame would cut comes into the frame with them; anyone the wider
        // frame then cuts is pushed out past the nearer edge, or framed too when pushing them out would cut someone
        const near = figs.filter((g) => g !== s0 && Math.abs(g.p - s0.p) < 0.05);
        const bm = body(atMid(s0));
        const plain = aim(bm.x, bm.y - BODY * s0.s * 0.12, s0.p, z, vw / 2, vh * 0.5, vw, vh);
        const ins = [s0, ...near.filter((g) => cutOff(plain, atMid(g)))];
        if (ins.length > 1) {
          const frameOf = (at: (g: Fig) => Fig, dx: number) => {
            const xs = ins.map((g) => headOf(at(g)).x);
            const span = Math.max(...xs) - Math.min(...xs) + BODY * s0.s * 0.9;
            const zz = Math.min(z, zoomFor(span, s0.p, 0.78 * vw));
            return aim((Math.max(...xs) + Math.min(...xs)) / 2, body(at(s0)).y - BODY * s0.s * 0.12, s0.p, zz, vw * 0.46 + dx, vh * 0.5, vw, vh);
          };
          const clear = (cm: Cam) => ins.every((g) => { const e = headBox(cm, atMid(g)); return e.l >= vw * 0.03 && e.r <= vw * 0.86; });
          let dx = 0;
          for (let k = 0; k < 4; k++) {
            const cm = frameOf(atMid, dx);
            const g = near.find((q) => !ins.includes(q) && cutOff(cm, atMid(q)));
            if (!g) break;
            const e = headBox(cm, atMid(g));
            const dx2 = dx + (e.l + e.r < vw ? -(e.r + 12) : vw - e.l + 12);
            if (clear(frameOf(atMid, dx2))) dx = dx2;
            else ins.push(g);
          }
          c = frameOf((g) => g, dx);
        }
      }
      break;
    }
    case "close": {
      if (!s0) break;
      const z = zoomFor(BODY * s0.s, s0.p, (portrait ? 0.55 : 0.95) * vh);
      // steady on the body, so the head's bob and lean move inside the frame (on the ground: on the head itself)
      const still = (g: Fig) => (g.t.act === "crash" ? headOf(g) : headOf({ ...g, pose: { ...g.pose, bob: 0, lean: 0 } }));
      const sx = vw / 2 - s0.face * vw * (portrait ? 0 : 0.1);
      // someone beside them whose face the frame's edge would cut in half (a phone's narrow frame): frame both faces
      const k = 1 + (z - 1) * s0.p, h0 = still(s0);
      const cut = figs
        .filter((g) => g !== s0 && Math.abs(g.p - s0.p) < 0.05)
        .map((g) => ({ g, x: sx + (still(g).x - h0.x) * k, r: 125 * g.s * k }))
        .filter(({ x, r }) => (x - r < 0 && x + r > 0) || (x - r < vw && x + r > vw))
        .sort((m, n) => Math.abs(m.x - sx) - Math.abs(n.x - sx));
      const s1 = subj[1] ?? cut[0]?.g;
      if (s1) {
        // two faces: both heads in the frame (on a phone one of them was cut in half at the edge)
        const a = still(s0), b = still(s1);
        const p = Math.max(s0.p, s1.p), s = Math.max(s0.s, s1.s);
        const zFit = zoomFor(Math.abs(a.x - b.x) + BODY * s * 0.5, p, (portrait ? 0.8 : 0.8) * vw);
        c = aim((a.x + b.x) / 2, (a.y + b.y) / 2, p, Math.min(z, zFit), vw * (portrait ? 0.46 : 0.5), vh * 0.4, vw, vh);
        break;
      }
      c = aim(h0.x, h0.y, s0.p, z, sx, vh * 0.4, vw, vh);
      break;
    }
    case "two": {
      const a = subj[0] ?? figs[0], b = subj[1] ?? figs[1];
      if (!a) break;
      if (!b) {
        const z = zoomFor(BODY * a.s, a.p, (portrait ? 0.4 : 0.7) * vh);
        c = aim(body(a).x, body(a).y, a.p, z, vw / 2, vh * 0.52, vw, vh);
        break;
      }
      // both in frame: size to the gap between them (in the nearer one's layer)
      const p = Math.max(a.p, b.p), s = Math.max(a.s, b.s);
      const gap = Math.abs(a.x - b.x) + BODY * s * 0.9;
      const zFit = zoomFor(gap, p, (portrait ? 0.8 : 0.78) * vw);
      const zH = zoomFor(BODY * s, p, (portrait ? 0.4 : 0.75) * vh);
      // two on the ground on a slope: tall enough for the higher head and the lower feet, at the shot's end zoom
      const onGround = [a, b].every((g) => !["fly", "crash", "jump"].includes(g.t.act));
      const zEnd2 = (1 + (portrait ? 0.03 : 0.012) * ((st.to - st.from) / 30) + 0.025) * (shot.push !== undefined ? 1.12 : 1);
      const tall2 = Math.max(a.y, b.y) - Math.min(headOf(a).y - headOf(a).r * 1.2, headOf(b).y - headOf(b).r * 1.2);
      const zT = onGround && !portrait ? zoomFor(tall2 * 1.08, p, (0.86 * vh) / zEnd2) : Infinity;
      const z = Math.min(zFit, zH, zT);
      c = aim((a.x + b.x) / 2, (body(a).y + body(b).y) / 2, p, z, vw * (portrait ? 0.46 : 0.5), vh * 0.52, vw, vh);
      break;
    }
    case "group": {
      const gs = subj.length ? subj : figs;
      if (!gs.length) break;
      const p = Math.max(...gs.map((g) => g.p)), s = Math.max(...gs.map((g) => g.s));
      // the zoom the shot ends on (its push, the eased 2.5 %, a phone's float and a punch-in): the group is fitted so
      // it still fits then (fitted at the start zoom, a phone's crowd drifted into the like column by the shot's end)
      const zEnd = (1 + (portrait ? 0.03 : 0.012) * ((st.to - st.from) / 30) + 0.025) * (portrait ? 1.025 : 1) * (shot.push !== undefined ? 1.12 : 1);
      if (portrait) {
        // on a phone every face sits between 7 % and 83 % of the width (the right edge holds the like and comment
        // buttons), measured on the heads at the shot's middle, so the frame holds still while they laugh or jump
        const hs = gs.map((g) => { const m = atMid(g), h = headOf(m); return { l: h.x - h.r * 1.3, r: h.x + h.r * 1.3, y: body(m).y }; });
        const l = Math.min(...hs.map((h) => h.l)), r = Math.max(...hs.map((h) => h.r));
        const ys = hs.map((h) => h.y);
        const z = Math.min(zoomFor(r - l, p, (0.76 * vw) / zEnd), zoomFor(BODY * s, p, 0.4 * vh));
        c = aim((l + r) / 2, (Math.max(...ys) + Math.min(...ys)) / 2, p, z, vw * 0.45, vh * 0.52, vw, vh);
        break;
      }
      // framed on where everyone starts and ends (on the live spots, a walker re-zoomed the shot as he went), tall
      // enough for the highest head and the lowest feet of the front row (fitted to one body's height, a group on a
      // slope lost the lowest one's shins)
      const ends = gs.flatMap((g) => [figAt(g.t, st.from, all), figAt(g.t, st.to - 1, all)]);
      const xs = ends.map((g) => g.x), ys = ends.map((g) => body(g).y);
      const row = ends.filter((g) => g.p === p);
      const tall = Math.max(...row.map((g) => g.y)) - Math.min(...row.map((g) => headOf(g).y - headOf(g).r * 1.2));
      const span = Math.max(...xs) - Math.min(...xs) + BODY * s * 1.1;
      const z = Math.min(zoomFor(span, p, 0.86 * vw), zoomFor(BODY * s, p, 0.7 * vh), zoomFor(tall * 1.08, p, (0.86 * vh) / zEnd));
      c = aim((Math.max(...xs) + Math.min(...xs)) / 2, (Math.max(...ys) + Math.min(...ys)) / 2, p, z, vw / 2, vh * 0.52, vw, vh);
      break;
    }
    case "follow": {
      if (!s0) break;
      const moving = s0.t.x1 !== s0.t.x0;
      const z = zoomFor(BODY * s0.s, s0.p, (portrait ? 0.25 : 0.5) * vh);
      // ease from the start spot into the move over 12 frames, so the take-off isn't a jump cut
      const lead = moving ? smooth(clamp((f - s0.t.moveFrom) / 12, 0, 1)) * s0.t.facing * vw * (portrait ? 0.1 : 0.16) : 0;
      // a take-off: the flyer leaves the ground first, then the camera rises with him (rising with him from the first
      // frame, the world dropped away while he held still on screen)
      const y0 = s0.t.act === "fly" && s0.t.air === undefined ? figAt(s0.t, s0.t.moveFrom - 1, [s0.t]).y : s0.y;
      const fy = mix(y0, s0.y, smooth(clamp((f - s0.t.moveFrom - 3) / 12, 0, 1)));
      c = aim(s0.x, fy - BODY * s0.s * 0.55, s0.p, z, vw / 2 - lead, vh * 0.52, vw, vh);
      break;
    }
    case "place": {
      const name = typeof shot.on === "string" ? shot.on : "";
      const pl = info.places[name] ?? info.wide;
      c = { ...pl };
      if (portrait) c = { ...pl, z: pl.z * 1.15 };
      break;
    }
  }
  if (shot.thumb && s0) { const h = headOf(s0); return aim(h.x, h.y, s0.p, zoomFor(BODY * s0.s, s0.p, 1.22 * vh), vw * (0.5 - 0.24 * shot.thumb), vh * 0.42, vw, vh); }
  // every shot pushes in a little, at 1.2 % a second (the channel's page-camera rule) plus an eased 2.5 %, so it
  // never slows to a stop at a shot's ends (otherwise a wide shot on a phone looks still) …
  // (3 % a second on a phone: at 1.2 % its wide and group shots read as still)
  const pushWord = shot.push !== undefined ? st.words[shot.push] : undefined;
  // in a crash shot it waits for the landing (on the shot's first word, T09's «وطاح» punched in on bare ground while
  // the faller was still diving in from off the frame)
  // (the shot's own subject's landing when it falls, else the first faller's)
  const fallers = figs.filter((g) => g.impact !== undefined);
  const landing = (fallers.find((g) => subj.includes(g)) ?? fallers[0])?.impact;
  const punchF = pushWord ? (landing !== undefined ? Math.max(pushWord.f, landing) : pushWord.f) : undefined;
  // the punch takes 9 frames and ends by 2 frames before the cut: a late one is quicker (down to 4 frames), or none
  const punchLen = punchF !== undefined ? Math.min(9, st.to - 2 - (punchF - 2)) : 0;
  const punch = punchF !== undefined && punchLen >= 4 ? 0.12 * smooth(clamp((f - punchF + 2) / punchLen, 0, 1)) : 0;
  const before = { ...c, z: c.z * (1 + (portrait ? 0.03 : 0.012) * ((f - st.from) / 30) + 0.025 * smooth(u)) };
  c = { ...before, z: before.z * (1 + punch) };
  // a punch-in on one person zooms about their face: it stays where it was and grows (zoomed about the frame's middle,
  // a wide shot's small figure slid aside while the set swelled behind him)
  const anchor = subj.length === 1 ? subj[0] : figs.length === 1 ? figs[0] : undefined;
  if (punch > 0 && anchor) {
    const h = headOf(anchor);
    const [sx, sy] = toScreen(before, anchor.p, h.x, h.y, vw, vh);
    c = aim(h.x, h.y, anchor.p, c.z, sx, sy, vw, vh);
  }
  // … and floats over a slow steady pan (10 px a second, the other way each shot), so the float's turns never leave
  // the frame still: at its slowest the camera still moves about 2 px a second
  const t = (f - st.from) / 30, seed = st.i * 1.7, dir = st.i % 2 ? 1 : -1;
  c = { cx: c.cx + (dir * 10 * t + Math.sin(t / 1.3 + seed) * 7 + Math.sin(t / 0.7 + seed * 2) * 2) / c.z, cy: c.cy + (Math.cos(t / 1.7 + seed) * 5) / c.z, z: c.z };
  // never past the painted set
  // (a phone's tall frame may show more sky and more ground than the bounds: every set is painted far past them up
  // and down, and without that room a crowd could never fit a phone's width, nor sit in the middle of its height)
  const by = portrait ? [info.bounds.y[0] - 300, info.bounds.y[1] + 600] : info.bounds.y;
  const zMin = Math.max(vw / (info.bounds.x[1] - info.bounds.x[0]), vh / (by[1] - by[0]));
  const z = Math.max(c.z, zMin);
  const hw = vw / 2 / z, hh = vh / 2 / z;
  // a camera that runs into the set's edge slows into it over its last stretch (a hard stop braked a pan from 25 px a
  // frame to 1 in two frames)
  const cx = soft(c.cx, info.bounds.x[0] + hw, Math.max(info.bounds.x[0] + hw, info.bounds.x[1] - hw), 80 / z);
  const cy = soft(c.cy, by[0] + hh, Math.max(by[0] + hh, by[1] - hh), 60 / z);
  c = { cx, cy, z };
  // a Short's camera floats the way the hit Shorts' does: a slow glide up and down (about 30 px a second, turning
  // every 1.2 s) and a gentle sway, never a fine tremble; a 2.5 % push so the float never shows past the painted set
  if (!portrait && shot.cam !== "close") c = { ...c, cy: c.cy + 62 / c.z }; // الأقدام فوق الترجمة
  if (portrait) {
    const sx = Math.sin(f * 0.05 + seed) * 4;
    const sy = Math.sin((f * 2 * Math.PI) / 72 + seed * 2) * 17;
    c = { cx: c.cx + sx / c.z, cy: c.cy + sy / c.z, z: c.z * 1.025 };
  }
  // a crash (or the shot's fx "shake") jolts it for a quarter second, on the same landing the punch-in waits for
  const hitF = landing ?? (shot.fx?.includes("shake") ? Math.min(...figs.map((g) => g.t.hit), st.from + 6) : undefined);
  if (hitF !== undefined && (shot.fx?.includes("shake") || fallers.length > 0)) {
    const e = f >= hitF ? Math.exp(-(f - hitF) / 4) : 0;
    c = { ...c, cx: c.cx + (Math.sin(f * 2.7) * 14 * e) / c.z, cy: c.cy + (Math.cos(f * 3.1) * 10 * e) / c.z };
  }
  return c;
};

/** clamp v to [lo, hi], easing into each end over the last m units (a smooth stop, never a hard one) */
const soft = (v: number, lo: number, hi: number, m: number) => {
  if (hi - lo < 2 * m) return clamp(v, lo, hi);
  if (v > hi - m) return hi - m * Math.exp(-(v - (hi - m)) / m);
  if (v < lo + m) return lo + m * Math.exp(-(lo + m - v) / m);
  return v;
};

export const WORLD_W = W;
