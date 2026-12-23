// الجسر بين فيلم الاستوديو (board.compile) ومحرّك «كرتون التاريخ»: كل مشهد قصة يصير لقطات، وكل حركة في وقتها. (استوديو ألف)
import React from "react";
import { createRoot } from "react-dom/client";
import { flushSync } from "react-dom";
import { Ctx } from "remotion";
import { StoryVideo } from "./src/Scene";
import type { Act, ActName, CamName, CastDef, Kind, Mood, SetName, Shot, ShotT, Story } from "./src/lib/story";
import { fontsReady } from "./src/lib/util";
import { SETS } from "./src/sets/info";
import { buildTracks, figAt, headOf } from "./src/rig/acts";
import { camFor } from "./src/camera";
import { toScreen, zoomAt } from "./src/lib/util";
import { thing } from "./src/things";

const PLACE: Record<string, SetName> = {};
const put = (s: SetName, v: string) => v.split(" ").forEach((k) => (PLACE[k] = s));
put("souq", "city village alley station stage"); put("city", "forest mountains snow"); put("desert", "desert cave space void spaceship"); put("sea", "shore sea underwater"); put("hall", "room office library classroom lab palace");
const DO: Record<string, ActName> = { walk: "walk", enter: "walk", exit: "walk", sneak: "walk", run: "run", flee: "run", dash: "run", talk: "talk", wave: "wave", salute: "wave", point: "point", think: "think", cheer: "cheer", clap: "cheer", dance: "cheer", power: "cheer", jump: "jump", fly: "jump", float: "jump", sit: "sit", kneel: "sit", bow: "sit", pray: "sit", sleep: "sit", write: "read", read: "read", scared: "scared", shake: "scared", laugh: "laugh", cry: "sad", sigh: "sad", facepalm: "sad", hold: "raise", raise: "raise", give: "offer", hug: "offer", push: "offer", shrug: "shrug", fight: "angry", punch: "angry", kick: "angry", dig: "angry", roar: "angry", fall: "shock", stumble: "shock", dodge: "shock" };
const MOOD: Record<string, Mood> = { neutral: "neutral", happy: "happy", sad: "sad", cry: "sad", angry: "angry", scared: "scared", surprised: "shocked", curious: "neutral", tired: "dazed", determined: "determined", proud: "proud", shy: "happy", smug: "sly", worried: "scared" };
const SKIN: Record<string, CastDef["skin"]> = { light: "warm", medium: "tan", tan: "brown", brown: "deep", dark: "dark" };
const MOVES = ["walk", "run"];
const light = (h: string) => { const n = parseInt(h.slice(1), 16); return ((n >> 16) + ((n >> 8) & 255) + (n & 255)) / 3; };

const castOf = (c: any): CastDef => {
  const l = c.look ?? {}, f = c.voice === "f", kid = (l.scale ?? 1) < 0.85, white = l.hair && light(l.hair) > 165, old = !kid && (l.beard === "long" && white || white);
  const kind: Kind = kid ? (f ? "girl" : "boy") : old ? (f ? "oldwoman" : "old") : f ? "woman" : "man";
  const hat = l.hat === "crown" ? "crown" : l.hat === "helmet" || l.hat === "warrior" ? "helmet" : f && !kid ? "scarf" : ["turban", "ghutra"].includes(l.hat) ? "turban" : ["cap", "tarboosh"].includes(l.hat) ? "cap" : l.hat === "hijab" ? "scarf" : "none";
  return { kind, skin: SKIN[l.skin] ?? "tan", robe: l.top ?? undefined, hat, hatColor: hat === "crown" ? "#b3261e" : l.hatColor, beard: f || kid ? "none" : l.beard === "long" ? "full" : l.beard === "none" || !l.beard ? (old ? "full" : "none") : "short", name: c.name };
};

type Seg = { a: number; b: number; cam: any; cut: boolean };
const same = (a: Shot, b: Shot) => a.cam === b.cam && String(a.on) === String(b.on);

/** مشهد واحد ← لقطات: تُقسم عند تبديل الكاميرا، وعند حركة ثانية مهمة، ولا تبقى لقطة أكثر من خمس ثوانٍ تقريباً */
const shotsFor = (s: any, film: any, seen: Set<string>, n0: number, last0?: Shot): ShotT[] => {
  const set = PLACE[s.set?.name] ?? "souq", info = SETS[set], S = s.start, D = s.dur, E = S + D, X = (x: number) => info.mid + (x - 50) * 12.6;
  const caps = (film.captions ?? []).filter((c: any) => c.a >= S - 0.2 && c.a < E - 0.05);
  const ws: { w: string; f: number; e: number }[] = [];
  caps.forEach((c: any) => c.w.forEach((w: string, i: number) => ws.push({ w, f: c.s[i] * 30, e: (c.s[i + 1] ?? c.b) * 30 })));
  const A: any[] = s.actors ?? [];
  // المقاطع
  const cuts = new Set<number>([0]);
  const far = (t: number, d = 1.6) => t > d && t < D - d && [...cuts].every((c) => Math.abs(c - t) >= d);
  (s.camera ?? []).slice(1).forEach((c: any) => far(c.a, 1.4) && cuts.add(c.a));
  if (!s.calm || D > 7) A.forEach((a) => (a.actions ?? []).filter((z: any) => !["talk", "nod", "look", "turn"].includes(z.do)).sort((p: any, q: any) => p.a - q.a).slice(1).forEach((z: any) => far(z.a, 1.8) && cuts.add(z.a)));
  for (let g = 0; g < 9; g++) {
    const L = [...cuts].sort((p, q) => p - q), k = L.findIndex((c, i) => (L[i + 1] ?? D) - c > 5.4);
    if (k < 0) break;
    const m = (L[k] + (L[k + 1] ?? D)) / 2, near = caps.map((c: any) => c.a - S).filter((t: number) => far(t)).sort((p: number, q: number) => Math.abs(p - m) - Math.abs(q - m))[0];
    cuts.add(near !== undefined && Math.abs(near - m) < 1.6 ? near : m);
  }
  const L = [...cuts].sort((p, q) => p - q), done = new Set<any>(), moving = (a: any, t0: number, t1: number) => (a.actions ?? []).find((z: any) => !done.has(z) && ["walk", "run", "flee", "dash", "sneak", "enter", "exit"].includes(z.do) && z.a < t1 - 0.2 && (z.b ?? D) > t0 + 0.2);
  const at: Record<string, number> = {}, low: Record<string, boolean> = {};
  A.forEach((a) => (at[a.id] = a.x));
  const speech = s.speaker && s.speaker !== "narrator" && A.some((a) => a.id === s.speaker) && ws.length > 0 && ws.length <= 9;
  s.slip = !!speech;
  if (speech) s.noCaptions = true;
  const out: ShotT[] = [];
  L.forEach((t0, k) => {
    const c0 = [...(s.camera ?? [])].reverse().find((q: any) => (q.a ?? 0) <= t0 + 0.05) ?? { shot: "wide" }, t1 = L[k + 1] ?? D, f0 = (S + t0) * 30, f1 = (S + t1) * 30, cast: Record<string, Act> = {};
    A.forEach((a) => {
      const acts: any[] = a.actions ?? [], mv = moving(a, t0, t1), hold = thing(a.carry);
      let x0 = at[a.id], act: Act = { at: X(x0), do: "stand", mood: MOOD[a.emotion] ?? "neutral", hold };
      const live = acts.filter((z) => z.a < t1 - 0.25 && (z.b ?? D) > t0 + 0.25);
      const best = mv ?? live.filter((z) => DO[z.do] && z.do !== "talk").sort((p, q) => Math.min(t1, q.b) - Math.max(t0, q.a) - (Math.min(t1, p.b) - Math.max(t0, p.a)))[0];
      if (mv) {
        const from = mv.do === "enter" && mv.a >= t0 - 0.05 ? (mv.from === "right" ? 116 : -16) : x0, to = mv.do === "exit" ? (mv.side === "left" ? -18 : 118) : mv.to ?? (mv.do === "enter" ? a.x : x0);
        const m0 = Math.max(t0, mv.a), dist = Math.abs(X(to) - X(from)), run = DO[mv.do] === "run", m1 = Math.min(t1 - 0.15, Math.max(mv.b ?? 0, m0 + dist / (run ? 300 : 165)));
        // لا يركض من يمشي: إن طال الطريق على اللقطة أكمله في اللقطة التالية
        const cap = ((t1 - 0.15 - m0) * 190) / 12.6, d = to - from; let go = !run && mv.do !== "exit" && Math.abs(d) > cap ? from + Math.sign(d) * cap : to;
        const near = A.filter((q) => q.id !== a.id && !moving(q, t0, t1)).map((q) => at[q.id]).find((q) => Math.abs(q - go) < 17); // لا يقف فوق غيره
        if (go === to && near !== undefined && mv.do !== "exit") { const side = near === go ? Math.sign(from - go) || -1 : Math.sign(go - near); go = near + side * 17; if (go > 108 || go < -8) go = near - side * 17; }
        if (!(Math.abs(d) > cap && !run && mv.do !== "exit")) done.add(mv);
        act = { ...act, at: X(from), to: X(go), do: dist < 30 ? "stand" : DO[mv.do], s0: (S + m0) * 30, s1: (S + Math.max(m0 + 0.4, m1)) * 30 };
        at[a.id] = go; low[a.id] = false;
      } else if (best) {
        act = { ...act, do: DO[best.do], hold: thing(best.prop) ?? hold, s0: Math.max(f0 + 3, (S + best.a) * 30) };
        if (best.do === "sleep") act.mood = "asleep";
        if (best.emotion && MOOD[best.emotion]) act.then = MOOD[best.emotion];
        if (act.do === "point") act.aim = best.dir === "up" ? "up" : undefined;
        if (act.do === "read" && !act.hold) act.hold = best.do === "write" ? "scroll" : "openbook";
        if (act.do === "sit") { if (best.a < t0 || low[a.id]) act.low = true; low[a.id] = true; }
      }
      if (low[a.id] && act.do !== "sit") act.low = true;
      if (!best && a.speaks) act.do = "talk";
      if (["laugh", "cheer", "scared", "angry", "sad", "shock"].includes(act.do!) && (!a.emotion || a.emotion === "neutral")) delete act.mood;
      act.face = MOVES.includes(act.do!) ? undefined : a.dir === "left" ? "left" : "right";
      if (A.length > 1 && !c0.thumb && !MOVES.includes(act.do!)) { const o = A.filter((q) => q.id !== a.id).sort((p, q) => Math.abs(at[p.id] - at[a.id]) - Math.abs(at[q.id] - at[a.id]))[0]; act.face = at[o.id] >= at[a.id] ? "right" : "left"; }
      cast[a.id] = act;
    });
    // الكاميرا
    const c = c0, ids = A.map((a) => a.id), walker = A.find((a) => MOVES.includes(cast[a.id].do!) && (!speech || a.id === s.speaker)), who = ids.includes(c.target) ? c.target : speech || ids.includes(s.speaker) ? s.speaker : ids[0];
    let cam: CamName = c.thumb ? "medium" : c.shot === "wide" ? (ids.length > 2 ? "group" : "wide") : c.shot === "medium" ? "medium" : "close", on: any = who ? [who] : undefined;
    if (ids.length > 2 && !speech && (s.camera ?? []).length < 2 && k === 0) cam = "group";
    if (!ids.length) { cam = "place"; on = Object.keys(info.places)[(n0 + k) % Object.keys(info.places).length]; }
    else if (walker && cam !== "close" && !c.thumb) { cam = "follow"; on = [walker.id]; }
    if (cam === "group") on = ids;
    let shot: Shot = { say: "", set, variant: s.set?.name, time: s.set?.time ?? "day", cam, on, cast };
    // ولا لقطتان متشابهتان متتاليتان، ولو بين مشهدين
    const prev = out[out.length - 1]?.shot ?? last0;
    if (prev && (same(prev, shot) || (!k && !speech && prev.cam === shot.cam && ids.length > 1)) && ids.length) {
      const alt: [CamName, any][] = ids.length > 2 ? [["group", ids], ["two", [who, ids.find((i) => i !== who)]], ["close", [who]]] : ids.length > 1 ? [["two", [who, ids.find((i) => i !== who)]], ["close", [who]], ["medium", [ids.find((i) => i !== who)]]] : [["close", [who]], ["medium", [who]], ["wide", [who]]];
      const p = alt.find(([m, o]) => !same(prev, { ...shot, cam: m, on: o }))!;
      if (!walker) shot = { ...shot, cam: p[0], on: p[1] }; else shot.cam = prev.cam === "follow" ? "medium" : "follow";
    }
    if (k === 0 && s.text) shot.place = s.text;
    // اسم الشخصية في أول ظهور لها وهي في الإطار وحدها
    const nm = film.characters?.[who]?.name;
    if (who && !s.text && !speech && !seen.has(who) && nm && nm !== who && ["medium", "close", "wide", "follow"].includes(shot.cam)) { shot.name = who; seen.add(who); }
    if (speech) { shot.line = { who: s.speaker, text: ws.map((w) => w.w).join(" "), from: 0 }; }
    if (film.thumb) { shot.thumb = film.thumb.side === "left" ? -1 : 1; shot.time = "day"; delete shot.name; }
    shot.things = (s.props ?? []).filter((p: any) => thing(p.name) && !["star", "bulb"].includes(p.name)).map((p: any) => ({ n: p.name, x: X(p.x), s: ["chest", "boat"].includes(thing(p.name)!) ? 1.1 : 1.25, at: p.a ? (S + p.a) * 30 : undefined }));
    if ((s.shakes ?? []).some((q: number) => q >= t0 && q < t1)) shot.fx = ["shake"];
    const near = ws.filter((w) => w.f >= f0 - 6 && w.f < f1 - 3), list = speech ? ws : near;
    out.push({ i: n0 + k, from: Math.round(f0), to: Math.round(f1), words: list, shot });
  });
  return out;
};

/** لا وجه مقصوص بحافة الإطار: إن قُصّ وجه جُرّبت لقطة تجمع الكل، ثم اثنين، ثم المتكلم وحده */
const cutsFace = (st: ShotT, ts: any[]) => [0.12, 0.5, 0.92].some((u) => { const f = st.from + (st.to - st.from) * u, fs = ts.map((t) => figAt(t, f, ts)), cam = camFor(st, fs, f, W, Hh); return fs.some((g) => { const h = headOf(g), [x] = toScreen(cam, g.p, h.x, h.y, W, Hh), r = h.r * zoomAt(cam, g.p); return (x - r * 1.05 < 0 && x + r * 0.55 > 0) || (x + r * 1.05 > W && x - r * 0.55 < W); }); });
const frame_ = () => { const tr = buildTracks(story, shots); shots.forEach((st, i) => { const s = st.shot, ids = tr[i].map((t) => t.id); if (s.thumb || ids.length < 2 || tr[i].some((t) => t.x0 < SETS[s.set].mid - 760 || t.x1 < SETS[s.set].mid - 760 || t.x0 > SETS[s.set].mid + 760 || t.x1 > SETS[s.set].mid + 760) || !cutsFace(st, tr[i])) return; const old = { cam: s.cam, on: s.on }, who = (Array.isArray(s.on) ? s.on[0] : s.on) ?? ids[0], o = ids.find((q) => q !== who)!;
  for (const [cam, on] of [["group", ids], ["two", [who, o]], ["medium", [who]], ["close", [who]]] as [CamName, string[]][]) { s.cam = cam; s.on = on; if (!cutsFace(st, tr[i])) return; } s.cam = old.cam; s.on = old.on; }); };
let story: Story, shots: ShotT[] = [], root: any, W = 0, Hh = 0;
const G = window as any;
G.histBoot = async (film: any, el: HTMLElement) => {
  await fontsReady(); await document.fonts.ready;
  W = film.w; Hh = film.h; const seen = new Set<string>(); shots = [];
  // المحرك مرسوم لإطار ارتفاعه 1080 أو عرضه 1080: نرسم به ثم نكبّر أو نصغّر
  const k = Math.min(film.w, film.h) / 1080; W = Math.round(film.w / k); Hh = Math.round(film.h / k);
  el.style.cssText = `position:absolute;left:0;top:0;width:${W}px;height:${Hh}px;transform:scale(${k});transform-origin:0 0;overflow:hidden`;
  const cast: Record<string, CastDef> = {}; Object.values(film.characters ?? {}).forEach((c: any) => (cast[c.id] = castOf(c)));
  story = { title: "", cast, shots: [] };
  for (const s of film.scenes) if (s.type === "story") { s._n = shots.length; shots.push(...shotsFor(s, film, seen, shots.length, shots[shots.length - 1]?.shot)); }
  if (film.scenes.some((s: any) => s.slip) && !film.thumb) story.stamp = "حوار تمثيلي";
  frame_();
  root = createRoot(el);
};
G.histDraw = (T: number) => flushSync(() => root.render(<Ctx.Provider value={{ frame: T * 30, fps: 30, width: W, height: Hh, durationInFrames: 1e6 }}><StoryVideo story={story} shots={shots} /></Ctx.Provider>));
/** لمدقق «كرتون التاريخ» في بايثون: كل لقطة، ومن فيها، وأين رأسه من الإطار */
G.histProbe = () => { const tr = buildTracks(story, shots); return shots.map((st, i) => { const f = (st.from + st.to) / 2, fs = tr[i].map((t) => figAt(t, f, tr[i])), cam = camFor(st, fs, f, W, Hh); return { a: st.from / 30, b: st.to / 30, set: st.shot.set, cam: st.shot.cam, on: st.shot.on, slip: st.shot.line?.text ?? null, cut: cutsFace(st, tr[i]), acts: Object.fromEntries(tr[i].map((t) => [t.id, t.act])), heads: Object.fromEntries(fs.map((g) => { const h = headOf(g), [x, y] = toScreen(cam, g.p, h.x, h.y, W, Hh); return [g.id, [x / W, y / Hh, (h.r * zoomAt(cam, g.p)) / Hh]]; })) }; }); };
/** لمدقق الكتابة: كل نص مرسوم في طبقة الصفحة، بمكانه على الشاشة */
G.histTexts = () => { const out: any[] = [], o = root ? document.getElementById("hist") : null; if (!o || o.style.display === "none") return out; const k = Math.min((G as any).innerWidth, (G as any).innerHeight) / 1080, seen = new Set<string>();
  o.querySelectorAll("div").forEach((d) => { const s = [...d.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(" ").trim(); if (!s) return; const R = document.createRange(); R.selectNodeContents(d); const q = [...d.childNodes].find((n) => n.nodeType === 3)!; R.selectNode(q); const r = R.getBoundingClientRect(), p = (d.closest("[style*='max-width']") as HTMLElement) ?? d, b = p.getBoundingClientRect();
    out.push({ s, g: "label", a: +getComputedStyle(p).opacity, z: parseFloat(getComputedStyle(d).fontSize) * k, x0: r.left, x1: r.right, y0: r.top + r.height * 0.1, y1: r.bottom - r.height * 0.1, cut: d.scrollWidth > d.clientWidth + 6 || r.left < b.left - 6 || r.right > b.right + 6 }); });
  return out; };
/** وقع الأقدام */
G.histSteps = () => { const out: [number, number][] = [], tr = buildTracks(story, shots); shots.forEach((_, i) => tr[i].forEach((t) => { if (MOVES.includes(t.act) && Math.abs(t.x1 - t.x0) > 20) { const n = Math.max(1, Math.round(Math.abs(t.x1 - t.x0) / (t.act === "run" ? 195 : 138))); for (let k = 0; k < n; k++) out.push([+((t.moveFrom + ((k + 0.5) / n) * (t.moveTo - t.moveFrom)) / 30).toFixed(3), 0]); } })); return out.sort((a, b) => a[0] - b[0]); };
