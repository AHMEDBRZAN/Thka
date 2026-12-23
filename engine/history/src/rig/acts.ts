// What each person does in a shot, as a pose for every frame. A shot's cast is turned into tracks once (where they
// stand, which way they face, the frame their key moment lands on), then figAt() gives the drawing for any frame.
// The hits' way: faces are held poses that change on a beat (the hit word), never a mouth that follows the words;
// reactions snap fast and settle long; nobody is ever frozen (breath, blinks, a camera that drifts).
import type { ActName, Mood, ShotT, Story } from "../lib/story";
import { wordsOf } from "../lib/story";
import { back, clamp, mix, ramp, rnd, smooth, snap } from "../lib/util";
import { SETS, resolveSpot } from "../sets/info";
import { lookOf } from "./looks";
import { flapWave, headLocal, type Look, type MouthShape, type Pose } from "./Person";

// lid: how far the upper lids come down (0 open … 1 shut); lidTilt: degrees, + droops the outer corners (sad), - the
// inner ones (angry)
type FaceSet = { mouth: MouthShape; talk: MouthShape; brow?: number; worry?: number; squint?: number; tilt?: number; lookY?: number; lid?: number; lidTilt?: number; shut?: number };
export const MOODS: Record<Mood, FaceSet> = {
  neutral: { mouth: "X", talk: "OPEN" },
  happy: { mouth: "SMILE", talk: "GRIN", brow: 0.2 },
  proud: { mouth: "GRIN", talk: "GRIN", brow: 0.35, tilt: -4, lid: 0.22, lidTilt: -4 },
  laugh: { mouth: "LAUGH", talk: "LAUGH", brow: 0.5, squint: 0.9, tilt: 6 },
  shocked: { mouth: "O", talk: "AA", brow: 1 },
  scared: { mouth: "WOBBLE", talk: "AA", brow: 0.6, worry: 0.9 },
  sad: { mouth: "FROWN", talk: "OPEN", worry: 0.7, lookY: 0.5, tilt: 5, lid: 0.34, lidTilt: 16 },
  angry: { mouth: "GRIT", talk: "AA", brow: -0.9, lid: 0.3, lidTilt: -20 },
  determined: { mouth: "X", talk: "OPEN", brow: -0.5, lid: 0.3, lidTilt: -10 },
  sly: { mouth: "SMILE", talk: "GRIN", brow: -0.3, squint: 0.2, lid: 0.48, lidTilt: 0 },
  dazed: { mouth: "WOBBLE", talk: "WOBBLE", brow: 0.4, worry: 0.8, squint: 0.2, lid: 0.46, lidTilt: 6 },
  shout: { mouth: "AA", talk: "AA", brow: 0.8 },
  asleep: { mouth: "X", talk: "X", brow: -0.1, tilt: 12, lookY: 0.4, shut: 1 },
};

// these acts were drawn heading screen-left (the flight, the crash): they are mirrored for the other way
const AUTHORED_LEFT: ActName[] = ["flap", "fly", "crash"];
export const ACT_NAMES: ActName[] = ["stand", "talk", "point", "laugh", "shock", "scared", "cheer", "think", "shrug", "angry", "sad", "wave", "walk", "run", "flap", "jump", "fly", "crash", "sit", "offer", "raise", "read"];

export type Track = {
  id: string;
  /** a crash we cut back to: its feathers are still coming down from this frame (no dust) */
  bits?: number;
  look: Look;
  seed: number;
  act: ActName;
  mood: Mood;
  then?: Mood;
  area: string;
  p: number;
  s: number;
  x0: number;
  x1: number;
  facing: 1 | -1; // which way they face, or travel (walk, run, fly, crash)
  set: keyof typeof SETS;
  hit: number;
  from: number;
  to: number;
  beats: number[]; // the frames the shot's words start on
  talkFrom: number; // their line on screen: the mouth is a held talking mouth from here …
  talkTo: number; // … to here
  lookAt?: string;
  lookDir?: string;
  aim?: string;
  moveFrom: number;
  moveTo: number;
  air?: number; // a flight that goes on from the last shot: the height it was at (no crouch, no hop)
  slide: number; // a crash slides this far after the impact (0 when the crash happened in an earlier shot)
  hold?: string;
  low?: boolean;
  moodFromAct: boolean; // the face comes from the act (no "mood" given): it shows on their hit, not before
};

// reactions in a crowd land one after another, not all on the same frame (frames after the shot's default hit)
const REACT: ActName[] = ["laugh", "shock", "scared", "cheer", "angry", "sad", "shrug", "wave", "jump", "think", "point"];
const STAGGER = [0, 4, 2, 7, 3, 6, 1, 5];

const blinkAt = (f: number, seed: number) => {
  const t = (f + seed * 37) % 97;
  return t < 5 ? Math.sin((t / 5) * Math.PI) : 0;
};

/** every shot's tracks, each person carrying on from where the last shot left them in that set */
export const buildTracks = (story: Story, shots: ShotT[]): Track[][] => {
  const where = new Map<string, { area: string; x: number; facing: 1 | -1; air?: number; act?: ActName }>();
  const ids = Object.keys(story.cast);
  return shots.map((st) => {
    const shot = st.shot;
    const info = SETS[shot.set];
    const cast = shot.cast ?? {};
    const names = Object.keys(cast);
    const nWords = wordsOf(shot.say).length;
    const wordF = (k: number) => {
      const w = st.words[clamp(k, 0, Math.max(0, st.words.length - 1))];
      return w ? Math.round(w.f) : st.from;
    };
    const used: Record<string, number> = {};
    const pos = names.map((id) => {
      const a = cast[id];
      const prev = where.get(`${shot.set}|${id}`);
      let spot: { area: string; x: number };
      if (a.at !== undefined || a.area) {
        const ar = typeof a.at === "string" && info.marks[a.at] ? info.marks[a.at].area : a.area ?? prev?.area ?? info.first;
        spot = resolveSpot(shot.set, a.at, ar, used[ar] ?? 0);
      } else if (prev) spot = { area: prev.area, x: prev.x };
      else spot = resolveSpot(shot.set, undefined, info.first, used[info.first] ?? 0);
      used[spot.area] = (used[spot.area] ?? 0) + 1;
      return { id, a, spot, prev };
    });
    const speaker = shot.line?.who;
    const lastWordEnd = st.words.length ? Math.round(st.words[st.words.length - 1].e) : st.to;
    let nReact = 0;
    return pos.map(({ id, a, spot, prev }) => {
      const act: ActName = a.do ?? "stand";
      const stagger = a.hit === undefined && REACT.includes(act) && names.length > 1 ? STAGGER[nReact++ % STAGGER.length] : 0;
      const area = info.areas[spot.area];
      const x0 = spot.x;
      // where they go
      let x1 = x0;
      if (a.to !== undefined) x1 = typeof a.to === "number" ? a.to : info.marks[a.to]?.x ?? x0;
      // which way they face: given, or the way they travel, or toward the speaker / the look target / the nearest
      // other person, or the way they faced before
      const target = (tid?: string) => pos.find((q) => q.id === tid && q.id !== id);
      const others = pos.filter((q) => q.id !== id);
      const near = others.sort((m, n) => Math.abs(m.spot.x - x0) - Math.abs(n.spot.x - x0))[0];
      const towards = target(a.look) ?? target(a.aim) ?? (speaker !== id ? target(speaker) : undefined) ?? near;
      let facing: 1 | -1 = a.face ? (a.face === "right" ? 1 : -1) : towards ? (towards.spot.x >= x0 ? 1 : -1) : prev?.facing ?? 1;
      if (["walk", "run", "fly"].includes(act) && x1 !== x0) facing = x1 > x0 ? 1 : -1;
      if (act === "crash" && !a.face) facing = prev?.facing ?? -1;
      const goingOn = act === "fly" && prev?.act === "fly" && prev.air !== undefined && a.at === undefined;
      const defHit = act === "fly" ? (goingOn ? st.from : st.from + 28) : act === "crash" ? st.from + 16 : st.from + 6;
      // hit -1: the moment happened before this shot (a crash we cut back to: they are already sitting up)
      const hit = a.s0 !== undefined ? a.s0 : a.hit !== undefined ? (a.hit < 0 ? st.from - 90 : Math.max(st.from, wordF(a.hit))) : defHit + stagger;
      // the slip's speaker talks while their line is up; in a shot with no slip, whoever is told to "talk" talks over
      // the narration (so a talk with no line doesn't keep the mouth shut)
      const talking = speaker === id || (act === "talk" && !shot.line);
      const lineFrom = shot.line?.from ?? 0;
      // walking speed in area units a frame; a flight takes the rest of the shot
      const speed = act === "run" ? 10 : 4.2;
      // a flight that goes on from the last shot moves from the cut (held until its first word, it then jumped to
      // full speed, and on a phone the ground lurched with it); every flight goes on through the cut, never stopping
      // on screen
      const moveFrom = a.s0 !== undefined && act !== "fly" ? a.s0 : act === "fly" ? (goingOn ? st.from : hit) : a.hit !== undefined ? hit : st.from + 4;
      // a walk or a run arrives by the shot's end (stopped partway, a walker stood in front of someone's face, and
      // the next shots started from there): a long walk in a short shot hurries; the steps follow the distance
      const moveTo = a.s1 !== undefined && act !== "fly" ? a.s1 : act === "fly" ? Math.max(hit + 40, st.to + 10) : Math.min(moveFrom + Math.abs(x1 - x0) / speed, Math.max(moveFrom + 12, st.to - 6));
      // a walk that must go much faster than a walk to arrive breaks into a run
      const gait: ActName = act === "walk" && Math.abs(x1 - x0) / Math.max(1, moveTo - moveFrom) > 7 ? "run" : act;
      const slide = act === "crash" && hit >= st.from ? 34 * (area.s / 0.5) : 0;
      const look0 = lookOf(story.cast[id] ?? {}, Math.max(0, ids.indexOf(id)));
      const tr: Track = {
        id,
        bits: act === "crash" && a.hit !== undefined && a.hit < 0 ? st.from - 28 : undefined,
        // wings are worn per shot: the act's "wings" (or the cast's, by default)
        look: a.wings === undefined ? look0 : { ...look0, wings: a.wings },
        seed: story.cast[id]?.seed ?? ids.indexOf(id) * 7 + 3,
        act: gait,
        mood: a.mood ?? (act === "laugh" ? "laugh" : act === "shock" ? "shocked" : act === "scared" ? "scared" : act === "angry" ? "angry" : act === "sad" ? "sad" : act === "cheer" ? "happy" : act === "crash" ? "dazed" : "neutral"),
        then: a.then,
        area: spot.area,
        p: area.p,
        s: area.s,
        x0,
        x1,
        facing,
        set: shot.set,
        hit,
        from: st.from,
        to: st.to,
        beats: st.words.map((w) => Math.round(w.f)),
        talkFrom: talking ? wordF(lineFrom) - 2 : Infinity,
        talkTo: talking ? lastWordEnd + 4 : -Infinity,
        lookAt: a.look && cast[a.look] ? a.look : talking ? undefined : speaker && cast[speaker] ? speaker : undefined,
        lookDir: a.look && !cast[a.look] ? a.look : undefined,
        aim: a.aim,
        moveFrom,
        moveTo,
        air: goingOn ? prev?.air : undefined,
        slide,
        hold: a.hold,
        low: a.low,
        moodFromAct: a.mood === undefined,
      };
      const end = placeAt(tr, st.to);
      where.set(`${shot.set}|${id}`, { area: spot.area, x: act === "crash" ? x0 + facing * slide : end[0], facing, air: act === "fly" ? end[1] : undefined, act });
      return tr;
    });
  });
};

export type Fig = { id: string; x: number; y: number; p: number; s: number; face: 1 | -1; look: Look; pose: Pose; t: Track; impact?: number; bits?: number };

/** where a track is at frame f (in its area's layer), before the pose's own offsets */
const placeAt = (t: Track, f: number): [number, number] => {
  const ground = SETS[t.set].areas[t.area].ground;
  if (t.act === "walk" || t.act === "run") {
    const u = t.moveTo > t.moveFrom ? clamp((f - t.moveFrom) / (t.moveTo - t.moveFrom), 0, 1) : 1;
    // ease in and out of the walk: a quadratic start and stop joined to a steady middle, with no step in place or in
    // speed (the middle ran at u while the ease ended at 0.05: every walk jumped 5 % of its way twice, and a follow
    // shot, locked to the walker, lurched the whole stage)
    const e = (u < 0.1 ? 5 * u * u : u > 0.9 ? 0.9 - 5 * (1 - u) * (1 - u) : u - 0.05) / 0.9;
    const x = mix(t.x0, t.x1, clamp(e, 0, 1));
    return [x, ground(x)];
  }
  if (t.act === "fly") {
    const k = t.s / 0.46;
    const u = clamp((f - t.moveFrom) / Math.max(1, t.moveTo - t.moveFrom), 0, 1);
    if (t.air !== undefined) return [mix(t.x0, t.x1, u), t.air + Math.pow(u, 1.6) * 110 * k];
    // a take-off eases in over the first fifth of the flight, then glides on at a steady speed
    const x = mix(t.x0, t.x1, (u < 0.2 ? 2.5 * u * u : u - 0.1) / 0.9);
    const y = ground(t.x0) - Math.sin(Math.min(1, u * 3) * Math.PI * 0.5) * 120 * k + Math.pow(u, 1.6) * 150 * k;
    return [x, f < t.moveFrom ? ground(t.x0) : y];
  }
  if (t.act === "crash") {
    const k = t.s / 0.5, y0 = ground(t.x0);
    if (f < t.hit) {
      const u = ramp(f, t.hit - 18, t.hit, (q) => q * q);
      return [mix(t.x0 - t.facing * 550 * k, t.x0, u), mix(y0 - 380 * k, y0, u)];
    }
    return [t.x0 + t.facing * ramp(f, t.hit, t.hit + 8) * t.slide, y0];
  }
  return [t.x0, ground(t.x0)];
};

/** how the face looks for this mood, talking or not */
const faceOf = (t: Track, f: number): Pose => {
  const waiting = t.moodFromAct && f < t.hit && REACT.includes(t.act);
  const mood = waiting ? "neutral" : f >= t.hit && t.then ? t.then : t.mood;
  const m = MOODS[mood];
  // a full beard hides a closed smile: a happy old man grins (test A: «happy» read as neutral under a white beard)
  const grin = mood === "happy" && !!t.look.beard && t.look.beardKind !== "short";
  const talking = f >= t.talkFrom && f <= t.talkTo;
  return { mouth: talking ? m.talk : grin ? "GRIN" : m.mouth, brow: m.brow ?? 0, worry: m.worry ?? 0, squint: m.squint ?? 0, tilt: m.tilt ?? 0, look: [0.55, m.lookY ?? 0], blink: blinkAt(f, t.seed), lid: m.lid ?? 0, lidTilt: m.lidTilt ?? 0, shut: m.shut ?? 0 };
};

// an arm at rest (straight down), for easing into a pose with a given elbow
const REST = { lh: [-94, -98] as [number, number], rh: [94, -98] as [number, number], elL: [-82, -187] as [number, number], elR: [82, -187] as [number, number] };
const mix2 = (a: [number, number], b: [number, number], u: number): [number, number] => [mix(a[0], b[0], u), mix(a[1], b[1], u)];
// a pose part way to another: numbers and points are mixed, the rest (hands, mouth) switch at the half
const blendPose = (a: Pose, b: Pose, u: number): Pose => {
  const A = a as Record<string, unknown>, B = b as Record<string, unknown>;
  const out: Record<string, unknown> = { ...(u < 0.5 ? A : B) };
  for (const k of new Set([...Object.keys(A), ...Object.keys(B)])) {
    const va = A[k], vb = B[k];
    if (typeof va === "number" && typeof vb === "number") out[k] = mix(va, vb, u);
    else if (Array.isArray(va) && Array.isArray(vb) && typeof va[0] === "number" && typeof vb[0] === "number") out[k] = mix2(va as [number, number], vb as [number, number], u);
  }
  return out as Pose;
};

export const figAt = (t: Track, f: number, all: Track[]): Fig => {
  const [x, y] = placeAt(t, f);
  const base = faceOf(t, f);
  const breath = Math.sin((f + t.seed * 20) / 24) * 2;
  let pose: Pose = { ...base, turn: 0.35, bob: breath };
  let dx = 0;
  const H = t.hit;
  // pupils toward whoever they look at; up if that head is far above
  const other = t.lookAt ? all.find((o) => o.id === t.lookAt) : undefined;
  if (other) {
    const [ox, oy] = placeAt(other, f);
    const up = clamp((oy - other.s * 400 - (y - t.s * 400)) / 420, -0.9, 0.9);
    pose.look = [0.6, up];
  }
  switch (t.act) {
    case "talk": {
      // hands at the chest, elbows by the sides (the forearms come toward the camera); a small beat on every word, the
      // right hand on one word and the left on the next. Each hand eases back from its own last beat, so a hand never
      // drops in one frame when the other one takes the next word
      const past = t.beats.filter((b) => b <= f);
      const env = (b: number | undefined) => {
        if (b === undefined || f - b > 60) return 0;
        const k = f - b;
        return Math.sin(Math.min(k / 4, 1) * (Math.PI / 2)) * Math.exp(-k / 11);
      };
      const aR = env(past.filter((_, i) => i % 2 === 0).pop()), aL = env(past.filter((_, i) => i % 2 === 1).pop());
      const amp = Math.max(aR, aL);
      pose = {
        ...pose,
        lh: [-118 - aL * 18, -226 - aL * 30],
        elL: [-102, -180 - aL * 12],
        rh: [124 + aR * 18, -236 - aR * 30],
        elR: [106, -184 - aR * 12],
        tilt: (pose.tilt ?? 0) + amp * 3,
        bob: breath - amp * 3,
      };
      break;
    }
    case "point": {
      const u = back((f - H) / 7);
      const tgt = t.aim && all.find((o) => o.id === t.aim);
      let hand: [number, number] = [230, -300];
      if (t.aim === "up") {
        // up with the back arm, near vertical and beside the head: the front arm reached across whoever they face
        const wagU = f > H + 8 ? Math.round(Math.sin(f / 7)) * 14 : 0;
        pose = { ...pose, lh: [mix(-94, -176, u), mix(-98, -486 + wagU, u)], handL: "point", look: [0.25, -0.85], turn: 0.3 };
        break;
      }
      else if (tgt) {
        const [ox, oy] = placeAt(tgt, f);
        const high = y - t.s * 300 - (oy - tgt.s * 300);
        hand = high > 160 ? [170, -440] : [230, -300];
        if ((ox - x) * t.facing < 0) hand = [hand[0], hand[1]]; // they face the target already
      }
      const wag = f > H + 8 ? Math.round(Math.sin(f / 7)) * 14 : 0;
      pose = { ...pose, rh: [mix(94, hand[0], u), mix(-98, hand[1] + wag, u)], handR: "point", look: [0.8, t.aim === "up" ? -0.8 : pose.look?.[1] ?? 0], turn: 0.5 };
      break;
    }
    case "laugh": {
      // the laugh bursts out on the hit (a crowd's hits are staggered); before it, they just stand
      const u = smooth((f - H + 1) / 4);
      if (u <= 0) break;
      const bounce = Math.abs(Math.sin((f - H) / 3 + t.seed)) * u;
      pose = t.look.woman
        ? // a hand over the mouth: the elbow stays below the shoulder on its own side, the forearm comes up toward the
          // camera (foreshortened), so it never crosses the body
          { ...pose, rh: mix2(REST.rh, [26, -334], u), elR: mix2(REST.elR, [68, -246], u), handR: "fist", lh: mix2(REST.lh, [-44, -168], u), squint: 0.9, mouth: "LAUGH", bob: -bounce * 8, tilt: -6 * u, turn: 0.2 }
        : { ...pose, lh: mix2(REST.lh, [-34, -156 + bounce * 6], u), rh: mix2(REST.rh, [34, -150 + bounce * 6], u), squint: 0.9, mouth: "LAUGH", bob: -bounce * 10, tilt: 7 * u, lean: -3 * u };
      break;
    }
    case "shock": {
      const u = snap((f - H) / 4);
      const hop = f >= H ? Math.sin(clamp((f - H) / 10, 0, 1) * Math.PI) : 0;
      dx = -16 * u;
      pose = { ...pose, lh: [mix(-94, -132, u), mix(-98, -352, u)], rh: [mix(94, 132, u), mix(-98, -352, u)], brow: mix(base.brow ?? 0, 1, u), mouth: f >= H ? (base.mouth === "X" ? "O" : base.mouth) : base.mouth, lean: -6 * u, bob: breath - hop * 18, look: [0.4, -0.2] };
      break;
    }
    case "scared": {
      const shake = Math.sin(f * 2.1) * 1.6;
      pose = { ...pose, lh: [-30, -226], rh: [32, -232], elL: [-72, -178], elR: [74, -182], handL: "fist", handR: "fist", lean: -5, bob: 6 + shake, worry: 1, brow: 0.6, turn: 0.2 };
      dx = shake;
      break;
    }
    case "cheer": {
      const u = snap((f - H) / 5);
      const hop = Math.abs(Math.sin((f - H) / 5)) * (f >= H ? 1 : 0);
      pose = { ...pose, lh: [mix(-94, -262, u), mix(-98, -340, u)], rh: [mix(94, 262, u), mix(-98, -340, u)], mouth: f >= H ? "LAUGH" : base.mouth, squint: 0.4 * u, bob: -hop * 16, turn: 0.2 };
      break;
    }
    case "think": {
      pose = { ...pose, rh: [26, -284], elR: [40, -192], handR: "fist", lh: [22, -186], elL: [-70, -182], look: [0.3, -0.7], brow: 0.5, tilt: -4 + Math.sin(f / 20) * 1.5, turn: 0.25 };
      break;
    }
    case "shrug": {
      const u = smooth((f - H) / 6) * (1 - smooth((f - H - 40) / 10));
      pose = { ...pose, lh: [mix(-94, -190, u), mix(-98, -200, u)], rh: [mix(94, 190, u), mix(-98, -200, u)], brow: mix(base.brow ?? 0, 0.9, u), tilt: 7 * u, bob: breath - 8 * u, mouth: base.mouth === "X" ? "FROWN" : base.mouth, look: [0.3, 0] };
      break;
    }
    case "angry": {
      const u = back((f - H) / 6);
      pose = { ...pose, lh: [-112, -112], rh: [mix(112, 160, u), mix(-112, -390 + Math.round(Math.sin(f / 4)) * 12, u)], handL: "fist", handR: "fist", lean: 5, brow: -1 };
      break;
    }
    case "sad": {
      pose = { ...pose, lh: [-44, -112], rh: [44, -110], lean: 4, bob: 12, look: [0.2, 0.7] };
      break;
    }
    case "wave": {
      const u = smooth((f - H) / 6);
      pose = { ...pose, rh: [mix(94, 205 + Math.sin((f - H) / 3) * 28, u), mix(-98, -370, u)], mouth: base.mouth === "X" ? "SMILE" : base.mouth };
      break;
    }
    case "walk":
    case "run": {
      const run = t.act === "run";
      const moving = f >= t.moveFrom && f <= t.moveTo;
      // the gait eases in over 5 frames and out over 6 once they arrive (then they just stand: no bent arms left over)
      // (it rises into the move: falling from 1 before it, the arms stood bent through the whole wait, dropped, then
      // snapped back as the walk began; the swing, the lift and the lean fade with it, never switched in one frame)
      const g = moving ? 1 : f < t.moveFrom ? ramp(f, t.moveFrom - 5, t.moveFrom) : 1 - ramp(f, t.moveTo, t.moveTo + 6);
      const ph = ((x - t.x0) * t.facing) / (run ? 62 : 44);
      const sw = Math.sin(ph) * g;
      const lift = Math.abs(Math.cos(ph)) * g;
      // arms swing against the legs: the upper arm from the shoulder, the forearm bent forward
      const armAt = (side: -1 | 1, ph1: number): { e: [number, number]; h: [number, number] } => {
        const raw = (ph1 * (run ? 52 : 24) * Math.PI) / 180; // upper arm, from straight down (+ = forward)
        // toward the body the swing is cut to 40 %, so an elbow never crosses the chest (otherwise the run's
        // back-swing folds both arms over it)
        const th = side * raw < 0 ? raw * 0.4 : raw;
        const bend = ((run ? 92 : 22) + Math.max(0, ph1) * (run ? 18 : 16)) * (Math.PI / 180);
        const sx = side * 60, sy = -276;
        const e: [number, number] = [sx + 96 * Math.sin(th), sy + 96 * Math.cos(th)];
        return { e, h: [e[0] + 90 * Math.sin(th + bend), e[1] + 90 * Math.cos(th + bend)] };
      };
      const R = armAt(1, sw), Lf = armAt(-1, -sw);
      pose = {
        ...pose,
        lh: mix2(REST.lh, Lf.h, g),
        elL: mix2(REST.elL, Lf.e, g),
        rh: mix2(REST.rh, R.h, g),
        elR: mix2(REST.elR, R.e, g),
        footL: [-36 + sw * (run ? 60 : 36), -Math.max(0, sw) * (run ? 30 : 14)],
        footR: [36 - sw * (run ? 60 : 36), -Math.max(0, -sw) * (run ? 30 : 14)],
        bob: breath - lift * (run ? 12 : 5),
        lean: (run ? 10 : 3) * g,
        turn: mix(0.2, 0.45, g),
        // +x is forward here, so the left arm trails: behind the robe its forward swing hides, and its back swing shows
        // a hand behind the back, the way a runner reads from the side. Set for the whole shot: no layer pop mid-move.
        behind: -1,
      };
      break;
    }
    case "jump": {
      const c = smooth((f - (H - 12)) / 12) * (f < H ? 1 : 0);
      const up = f >= H ? Math.sin(clamp((f - H) / 16, 0, 1) * Math.PI) : 0;
      pose = { ...pose, lh: [mix(-94, -262, up), mix(-98 + c * 30, -340, up)], rh: [mix(94, 262, up), mix(-98 + c * 30, -340, up)], bob: c * 26, mouth: up > 0 ? "GRIN" : base.mouth };
      return { id: t.id, x: x + dx * t.s, y: y - up * 110 * t.s, p: t.p, s: t.s, face: t.facing, look: t.look, pose, t };
    }
    case "flap": {
      // trying the wings: up, beats, then half open (drawn heading left)
      const k = ramp(f, t.from + 8, t.from + 20);
      const beat = f > t.from + 20 ? flapWave((f - t.from - 20) / 30) : 1;
      const yy = mix(-130, -280, k) + (1 - beat) * 46 * k;
      pose = { ...base, lh: [mix(-96, -250, k), yy], rh: [mix(96, 250, k), yy + 6], wing: k * 0.9, turn: -0.4, look: [-0.6, 0.5], brow: Math.max(0.4, base.brow ?? 0), lean: -2, bob: (1 - beat) * 4 * k };
      break;
    }
    case "fly": {
      if (f < t.moveFrom && t.air === undefined) {
        // ready on the edge: a crouch (anticipation), wings up
        const c = ramp(f, t.moveFrom - 26, t.moveFrom);
        pose = { ...base, lh: [-250, -300 - c * 30], rh: [250, -300 - c * 30], wing: 1, turn: -0.5, look: [-0.8, 0.2], brow: 0.7, worry: 0.3 * c, bob: c * 26, lean: -c * 8, mouth: c > 0.5 ? "GRIT" : base.mouth };
        break;
      }
      // the glide: wings beat, then hold; legs trail behind
      const g = f - t.moveFrom;
      const crouch: Pose = { ...base, lh: [-250, -330], rh: [250, -330], wing: 1, turn: -0.5, look: [-0.8, 0.2], brow: 0.7, worry: 0.3, bob: 26, lean: -8 };
      // the wings beat, then settle into the glide over 14 frames (switched at frame 70, they snapped against the stroke)
      const w = mix(flapWave(g / 18), 0.6 + Math.sin(g / 10) * 0.08, smooth(clamp((g - 58) / 14, 0, 1)));
      const yy = -250 - w * 60;
      const late = clamp((g - 90) / 10, 0, 1);
      pose = { ...base, lh: [-262, yy], rh: [262, yy + 4], wing: 1, turn: -0.55, look: [-0.7, 0.55], brow: 1, worry: late * 0.7, lean: -16, bob: -w * 8, mouth: f <= t.talkTo && f >= t.talkFrom ? base.mouth : g < 40 ? "O" : g < 90 ? "GRIN" : "WOBBLE", footL: [-60, 10], footR: [-20, 18] };
      // the leap: from the crouch into the glide over 4 frames (a one-frame swap read as a dropped frame)
      if (t.air === undefined && g < 4) pose = blendPose(crouch, pose, (g + 1) / 5);
      break;
    }
    case "crash": {
      // the dive, the landing on his back, then he sits up holding his back (drawn heading left)
      if (f < H) {
        const w = flapWave((f - (H - 18)) / 6);
        // the landing is a one-frame smash onto his back (with the dust and the shake): tipping him back in the air
        // passes through upright, and an upright frame on the ground reads as him standing
        pose = { ...base, lh: [-262, -250 - w * 70], rh: [262, -246 - w * 70], wing: 1, turn: -0.5, look: [-0.4, 0.9], brow: 1, worry: 0.9, blink: 0, lean: -34, mouth: "AA", footL: [-50, 12], footR: [-14, 20] };
      } else if (f < H + 32) {
        pose = { ...base, lh: [-230, -200], rh: [220, -190], wing: 0.6, turn: 0, look: [Math.sin(f / 4) * 0.5, Math.cos(f / 4) * 0.5], brow: 0.4, worry: 0.8, squint: 0.35, lean: mix(40, 72, ramp(f, H, H + 10, (q) => 1 - (1 - q) * (1 - q))), mouth: "WOBBLE" };
      } else {
        const up = ramp(f, H + 32, H + 44);
        const talking = f >= t.talkFrom && f <= t.talkTo;
        pose = {
          ...base,
          lh: [-230 + up * 120, -200 + up * 90],
          rh: [mix(220, 104, up), mix(-190, -132, up)],
          wing: mix(0.6, 0.15, up),
          turn: mix(0, -0.2, up),
          look: f > H + 46 ? [0, 0] : [-0.4, 0.3],
          brow: 0.5,
          worry: 1,
          squint: 0.3,
          lean: mix(72, 24, up),
          bob: up * 30,
          mouth: talking ? "WOBBLE" : f > H + 46 ? "WOBBLE" : "GRIT",
        };
      }
      return { id: t.id, x, y, p: t.p, s: t.s, face: (-t.facing) as 1 | -1, look: t.look, pose, t, impact: H, bits: t.bits };
    }
    // إضافات الاستوديو: يجلس، يمد يده بشيء، يرفعه، يقرأ
    case "sit":
    case "read": {
      const u = t.low ? 1 : t.act === "read" ? 0 : smooth((f - H) / 12);
      pose = { ...pose, sit: u, bob: breath, lh: mix2(REST.lh, [-128, -150], u), rh: mix2(REST.rh, [128, -150], u), turn: 0.3 };
      if (t.act === "read") { const r = smooth((f - H) / 9); pose = { ...pose, rh: mix2(REST.rh, [40, -196], r), lh: mix2(REST.lh, [-52, -188], r), elR: mix2(REST.elR, [96, -176], r), elL: mix2(REST.elL, [-96, -170], r), look: [0.3, 0.75], tilt: 5 * r, turn: 0.15 }; }
      break;
    }
    case "offer": {
      const u = back((f - H) / 9);
      pose = { ...pose, rh: mix2(REST.rh, [196, -226], u), turn: 0.45, lean: 2 * u };
      break;
    }
    case "raise": {
      const u = back((f - H) / 9);
      pose = { ...pose, rh: mix2(REST.rh, [150, -430], u), look: [0.5, -0.7], turn: 0.4 };
      break;
    }
    default:
      break;
  }
  if (t.hold) {
    // الأداة ظاهرة أمام الصدر حين تكون اليد حرة
    pose = { ...pose, hold: t.hold };
    if (["stand", "sad", "wave", "shrug", "sit"].includes(t.act) || (t.act === "think")) pose = { ...pose, rh: [96, -206], elR: [104, -160], handR: "fist" };
    else if (t.act === "walk") pose = { ...pose, rh: [110, -196], elR: [100, -150], handR: "fist" };
    else if (t.act === "talk") pose = { ...pose, handR: "fist" };
  }
  if (t.low && t.act !== "sit" && t.act !== "walk" && t.act !== "run") pose = { ...pose, sit: 1 };
  // where they look, when the story says
  if (t.lookDir === "camera") pose = { ...pose, turn: 0, look: [0, 0] };
  else if (t.lookDir === "up") pose = { ...pose, look: [0.4, -0.85] };
  else if (t.lookDir === "down") pose = { ...pose, look: [0.3, 0.7] };
  else if (t.lookDir === "left" || t.lookDir === "right") {
    const dir = t.lookDir === "right" ? 1 : -1;
    if (dir !== t.facing) pose = { ...pose, turn: -0.3, look: [-0.8, pose.look?.[1] ?? 0] };
  }
  const face = AUTHORED_LEFT.includes(t.act) ? ((-t.facing) as 1 | -1) : t.facing;
  return { id: t.id, x: x + dx * t.s * t.facing, y, p: t.p, s: t.s, face, look: t.look, pose, t };
};

/** the head's centre in its layer's units, and its radius */
export const headOf = (g: Fig): { x: number; y: number; r: number } => {
  const [hx, hy] = headLocal(g.look, g.pose);
  const a = ((g.pose.lean ?? 0) * Math.PI) / 180;
  const k = 1 - 0.1 * Math.abs(g.pose.turn ?? 0);
  const lx = hx * k * Math.cos(a) - hy * Math.sin(a), ly = hx * k * Math.sin(a) + hy * Math.cos(a);
  return { x: g.x + lx * g.s * g.face, y: g.y + ly * g.s, r: 100 * g.s * (g.look.kid ? 0.9 : 1) };
};

/** a fly's or a crash's loose bits, for the scene to draw */
export const crashSeed = (t: Track) => rnd(t.seed);
