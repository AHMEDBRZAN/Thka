// One frame of the episode: find the shot, act out the cast, place the camera, draw the set with everyone in their
// layer, then the labels: the place-and-time cartouche, the name scroll, the line beside whoever says it.
import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { plainText, type ShotT, type Story } from "./lib/story";
import { SouqSet } from "./sets/souq";
import { HallSet } from "./sets/hall";
import { Light } from "./sets/light";
import { GLOWS, Thing } from "./things";
import { ramp } from "./lib/util";
import { toScreen, zoomAt } from "./lib/util";
import { buildTracks, figAt, headOf, type Fig } from "./rig/acts";
import { Person } from "./rig/Person";
import { camFor } from "./camera";
import { CitySet } from "./sets/city";
import { DesertSet } from "./sets/desert";
import { SeaSet } from "./sets/sea";
import { SETS } from "./sets/info";
import { Cartouche, CrashBits, Defs, PaperGrain, Say, Scroll, Stamp } from "./labels";
import { LandingBird } from "./sets/common";

const SET_OF = { city: CitySet, desert: DesertSet, sea: SeaSet, souq: SouqSet, hall: HallSet };

/** where a shot's slip pops in: 2 frames before its line's first word; on a video's very first shot, a line that
 * opens it is up from frame 0 (the hook: a muted viewer reads it at once, and no caption flickers before it) */
const slipStart = (st: ShotT) => {
  const k = st.shot.line?.from ?? 0;
  const at = Math.round((st.words[k]?.f ?? st.from) - 2);
  return st.i === 0 && k === 0 ? Math.min(at, st.from) : at;
};

/** who is drawn in front: the nearer layer, then, inside a row, whoever stands lower on the screen. It is fixed for
 * the whole shot, so a walker climbing a slope past someone, or a jumper, never pops from in front to behind. A walker
 * counts where they start, unless they stop beside someone: then where they stop (counted from the start, a walker who
 * came down a slope to stand beside someone stayed behind them, a fifth of his face behind a shoulder) */
const depthsOf = (figs: Fig[]) => {
  const d = new Map<string, number>();
  for (const g of figs) {
    const ground = SETS[g.t.set].areas[g.t.area].ground;
    const walks = (g.t.act === "walk" || g.t.act === "run") && g.t.x1 !== g.t.x0;
    const stopsBy = walks && figs.some((o) => o !== g && o.p === g.p && Math.abs(o.t.x1 - g.t.x1) < 300 * g.s);
    d.set(g.id, ground(stopsBy ? g.t.x1 : g.t.x0));
  }
  return d;
};
const drawCast = (figs: Fig[], f: number) => {
  const dep = depthsOf(figs);
  return [...figs]
    .sort((a, b) => a.p - b.p || (dep.get(a.id) ?? 0) - (dep.get(b.id) ?? 0))
    .map((g) => (
      <g key={g.id}>
        {g.bits !== undefined ? <CrashBits x={g.x} y={g.y} f={f} at={g.bits} k={g.s / 0.5} feathers={!!g.look.wings} dust={false} />
          : g.impact !== undefined ? <CrashBits x={g.x} y={g.y} f={f} at={g.impact} k={g.s / 0.5} feathers={!!g.look.wings} /> : null}
        <Person x={g.x} y={g.y} s={g.s} face={g.face} look={g.look} pose={g.pose} />
      </g>
    ));
};

export const StoryVideo: React.FC<{ story: Story; shots: ShotT[] }> = ({ story, shots }) => {
  const f = useCurrentFrame();
  const { width: vw, height: vh } = useVideoConfig();
  const tracks = useMemo(() => buildTracks(story, shots), [story, shots]);
  const found = shots.findIndex((s) => f >= s.from && f < s.to);
  const idx = found >= 0 ? found : f >= shots[shots.length - 1].to ? shots.length - 1 : 0;
  const st = shots[idx];
  const shot = st.shot;
  const ts = tracks[idx];
  const figs = ts.map((t) => figAt(t, f, ts));
  const cam = camFor(st, figs, f, vw, vh);
  const Set = SET_OF[shot.set];
  // fx birds: three birds come in to land on the stage ground, tails fanned
  const info = SETS[shot.set];
  const ground = (Object.values(info.areas).find((a) => a.p === 1) ?? Object.values(info.areas)[0]).ground;
  const bx = shot.cam === "place" ? (info.places[String(shot.on)] ?? info.wide).cx : figs[0]?.x ?? info.wide.cx;
  const birds = shot.fx?.includes("birds")
    ? [0, 1, 2].map((i) => {
        // on a phone they land closer together, left of the middle: the third one came down under the like button.
        // The first is already flying in at the cut, and on a phone they come in from nearer (from the shot's start,
        // a phone's place shot showed bare ground for 0.6 s), and they land through the line, 14 frames apart
        const x = vh > vw ? bx - 170 + i * 110 : bx - 170 + i * 160;
        return <LandingBird key={`b${i}`} x={x} y={ground(x)} f={f} at={st.from - 16 + i * 14} s={0.62 - i * 0.06} dir={1} seed={i} reach={vh > vw ? 360 : 520} />;
      })
    : null;
  const stage = figs.filter((g) => g.p <= 1);
  const front = figs.filter((g) => g.p > 1);
  const portrait = vh > vw;
  // labels
  const k = portrait ? 0.9 : 1;
  const place = shot.place ? plainText(shot.place) : "";
  const placeW = Math.round(place.length * 50 * k * 0.5 + 150);
  const who = shot.name ? story.cast[shot.name] : undefined;
  const line = shot.line;
  let say: React.ReactNode = null;
  if (line) {
    const g = figs.find((q) => q.id === line.who);
    const text = plainText(line.text ?? shot.say);
    const from = slipStart(st);
    const size = portrait ? 50 : 52;
    if (g) {
      const h = headOf(g);
      const [hx, hy] = toScreen(cam, g.p, h.x, h.y, vw, vh);
      const r = h.r * zoomAt(cam, g.p);
      // a turban (its tail reaches 1.32 head radii out) or a scarf is wider than the head: the slip starts past it
      const brim = g.look.hat === "turban" ? 1.36 : g.look.hat === "scarf" ? 1.15 : 0.85;
      // the slip goes on the side of the head with more room, and never wider than that room (otherwise, on a
      // phone, a slip runs off the edge when its 260-px minimum is wider than the space left). Side and size are
      // chosen once for the shot, where the slip appears, and the room is the smaller of that moment and the shot's
      // end: chosen per frame, a phone's slip jumped to the other side mid-line as the camera drifted (seen at 30 fps).
      // A slip never covers a face: the room on a side also stops at any other head level with the speaker's.
      const roomAt = (ff: number) => {
        const gs = ts.map((t) => figAt(t, ff, ts));
        const gg = gs.find((q) => q.id === line.who);
        if (!gg) return null;
        const cm = camFor(st, gs, ff, vw, vh);
        const hh = headOf(gg);
        const [x, y] = toScreen(cm, gg.p, hh.x, hh.y, vw, vh);
        const rr = hh.r * zoomAt(cm, gg.p);
        let R = vw - (x + rr * brim) - 40, L = x - rr * brim - 40, top = y - rr * 1.15;
        for (const o of gs) {
          if (o.id === line.who) continue;
          const ho = headOf(o);
          const [ox, oy] = toScreen(cm, o.p, ho.x, ho.y, vw, vh);
          const orr = ho.r * zoomAt(cm, o.p);
          if (ox < -orr || ox > vw + orr || Math.abs(oy - y) > (rr + orr) * 1.7) continue;
          const gap = Math.abs(ox - x) - rr * brim - orr * 1.2 - 24;
          if (ox > x) R = Math.min(R, gap);
          else L = Math.min(L, gap);
          top = Math.min(top, oy - orr * 1.25);
        }
        return { R, L, top, x, r: rr };
      };
      const fRef = Math.min(Math.max(from, st.from), st.to - 1);
      const a0 = roomAt(fRef) ?? { R: vw - (hx + r * brim) - 40, L: hx - r * brim - 40, top: hy - r * 1.15, x: hx, r };
      const a1 = roomAt(st.to - 1) ?? a0;
      const am = roomAt(Math.round((fRef + st.to - 1) / 2)) ?? a0;
      const ends = [a0, am, a1];
      // (from all three moments: with only the first and the last, a neighbour close by mid-shot went unseen)
      const minR = Math.min(...ends.map((q) => q.R)), minL = Math.min(...ends.map((q) => q.L));
      let side: 1 | -1 = minR >= minL ? 1 : -1;
      let room = side > 0 ? minR : minL;
      // no room beside the head on either side (a neighbour close by, or a phone's close-up): the slip goes above the
      // head, its tail just over the turban, widening towards the side with more of the frame. Side, width, size and
      // height are all chosen once for the shot, from where the head is when the slip appears and at the shot's
      // middle and end; only the tail's tip follows the head (chosen per frame, a phone's slip jumped to the other
      // side mid-line twice in T09's demo Short, as the camera's drift carried the head across the middle)
      const longest = Math.max(...text.split(/\s+/).map((w) => w.length * size * 0.56)) + 70; // a word wider than the slip was cut
      const over = room < Math.max(portrait && text.split(/\s+/).length > 3 ? 350 : 240, longest * 1.12);
      if (over) {
        side = vw - a0.x >= a0.x ? 1 : -1;
        room = Math.min(...ends.map((q) => (side > 0 ? vw - (q.x + side * 0.3 * q.r) - 40 : q.x + side * 0.3 * q.r - 40)));
      }
      const tipX = over ? hx + side * 0.3 * r : hx + side * r * brim;
      // the slip's top stays below a phone's top bar (YouTube's search and menu icons: about 7 % of its height)
      const minTop = portrait ? 0.145 * vh : 0.13 * vh; // تحت علامة القناة
      // the pop-in overshoots by about 11 % (it grows from the tail's corner): the slip's room allows for it, and so
      // does its height against the top bar (a slip resting at 8 % poked to 6.6 % of a phone's height as it popped)
      const POP = 1.12;
      const maxW = Math.max(160, Math.min(portrait ? 900 : 620, room / POP));
      // lines counted the way the slip wraps them: whole words, greedily, inside its text width (the width less its
      // 64 px of padding). Counted from the letters alone, T09's boast was taken for 4 lines and drawn in 6, and its
      // first word ran off the top of the frame
      const linesAt = (sz: number) => {
        const inner = Math.max(40, maxW - 64);
        let n = 1, cur = 0;
        for (const w of text.split(/\s+/).filter(Boolean)) {
          const ww = w.length * sz * 0.52;
          if (cur > 0 && cur + sz * 0.26 + ww > inner) {
            n++;
            cur = ww;
          } else cur += (cur > 0 ? sz * 0.26 : 0) + ww;
        }
        return n;
      };
      // the slip's height: its lines and 30 px of padding; its bottom edge sits 34 px above the tail's tip
      const tallAt = (sz: number) => linesAt(sz) * sz * 1.35 + 30;
      let fit = room < 260 ? Math.max(0.75, room / 260) : 1;
      const headTop = Math.min(...ends.map((q) => q.top)) - 6;
      // above the head and still too tall to clear the top bar: a smaller letter, down to 70 %
      while (over && fit > 0.7 && headTop - 34 - tallAt(size * fit) * POP < minTop) fit -= 0.05;
      const tall = tallAt(size * fit) * POP;
      const tipY = over ? Math.max(headTop, minTop + 34 + tall) : Math.max(hy - r * 0.55, minTop + 34 + tall);
      say = <Say text={text} f={f} a={from} b={st.to - 2} x={tipX} y={tipY} vw={vw} vh={vh} side={side} size={Math.round(size * fit)} maxW={maxW} />;
    } else {
      // whoever says it isn't in the shot: the slip sits low in the middle, tail down
      say = <Say text={text} f={f} a={from} b={st.to - 2} x={vw * 0.5 - 200} y={vh * 0.86} vw={vw} vh={vh} side={1} size={size} maxW={portrait ? 900 : 760} />;
    }
  }
  // أضواء الليل: مصابيح المكان وما يحمله أحدهم من نور
  const glows = figs.filter((g) => g.t.hold && GLOWS.has(g.t.hold)).map((g) => ({ p: g.p, x: g.x + g.face * 100 * g.s, y: g.y - 150 * g.s, r: 330 * g.s * 1.25 }));
  const near = Object.values(info.areas).find((a) => a.p > 1)!;
  const ground1 = (shot.things ?? []).map((q, i) => {
    const u = q.at === undefined ? 1 : ramp(f, q.at, q.at + 7);
    return u > 0 ? <Thing key={i} n={q.n} x={q.x} y={near.ground(q.x) - 6} s={q.s * (0.6 + 0.4 * u)} ground /> : null;
  });
  return (
    <AbsoluteFill style={{ background: SETS[shot.set].bg, overflow: "hidden" }}>
      <Defs />
      <Set variant={shot.variant} f={f} cam={cam} vw={vw} vh={vh} time={shot.time} stage={<>{birds}{drawCast(stage, f)}</>} front={<>{ground1}{drawCast(front, f)}</>} />
      <Light time={shot.time} lamps={[...(info.lamps ?? []), ...glows]} cam={cam} f={f} vw={vw} vh={vh} inside={info.inside} />
      {place ? <Cartouche text={place} f={f} at={st.from + 6} x={portrait ? (vw - placeW) / 2 : 70} y={portrait ? 290 : vw < vh * 1.3 ? 176 : 56} size={50 * k} /> : null}
      {who?.name ? <Scroll name={plainText(who.name)} sub={who.sub ? plainText(who.sub) : who.sub} f={f} at={st.from + 8} x={portrait ? 140 : 110} y={portrait ? (place ? 420 : 300) : place ? (vw < vh * 1.3 ? 290 : 170) : vw < vh * 1.3 ? 180 : 80} k={portrait ? 0.95 : 1} /> : null}
      {say}
      {st.i === 0 && story.stamp ? <Stamp text={plainText(story.stamp)} f={f} at={st.from + 14} x={vw - 60} y={portrait ? 428 : vw < vh * 1.3 ? 330 : 196} k={portrait ? 1.1 : 1} /> : null}
      <PaperGrain vw={vw} vh={vh} />
    </AbsoluteFill>
  );
};
