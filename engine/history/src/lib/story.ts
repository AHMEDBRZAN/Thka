/**
 * The two files behind every episode, in public/stories/<name>/:
 *   story.json  what happens: the cast, and one shot per narration line (set, camera, who does what, whose line it is)
 *   words.json  when each word is said: from the narration by scripts/align.py, or an even pace by scripts/pace.py
 * This file reads them and turns them into a timeline: frames per shot, the frame each word lands on.
 */
import { FPS } from "./util";

export type SetName = "city" | "desert" | "sea" | "souq" | "hall";
export type Kind = "man" | "woman" | "boy" | "girl" | "old" | "oldwoman";
export type Mood =
  | "neutral" | "happy" | "proud" | "laugh" | "shocked" | "scared" | "sad" | "angry" | "determined" | "sly" | "dazed" | "shout" | "asleep";
export type ActName =
  | "stand" | "talk" | "point" | "laugh" | "shock" | "scared" | "cheer" | "think" | "shrug" | "angry" | "sad" | "wave"
  | "walk" | "run" | "flap" | "jump" | "fly" | "crash" | "sit" | "offer" | "raise" | "read";
export type CamName = "wide" | "medium" | "close" | "two" | "group" | "follow" | "place";

export type CastDef = {
  kind?: Kind; // man by default
  skin?: "light" | "warm" | "tan" | "brown" | "deep" | "dark";
  robe?: string; // a colour name (see ROBES in rig/looks.ts) or "#rrggbb"
  hat?: "turban" | "cap" | "scarf" | "none" | "crown" | "helmet";
  hatColor?: string;
  beard?: "full" | "short" | "none";
  name?: string; // the name scroll: «عباس بن فرناس»
  sub?: string; // … and the line under it: «مخترع من قرطبة»
  wings?: boolean; // feather wings tied along the arms
  seed?: number; // changes when they blink
};

export type Act = {
  at?: string | number; // a mark of the set («hill», «field», «landing»…) or an x in the area
  area?: string; // the area (row) to stand in when "at" is a number or missing
  to?: string | number; // walk, run, fly: where they stop
  face?: "left" | "right";
  do?: ActName;
  hold?: string; // أداة باليد (الاستوديو)
  low?: boolean; // كان جالساً قبل هذه اللقطة
  s0?: number; // لحظة الحركة بالإطارات
  s1?: number;
  hit?: number; // the word (0-based, in this shot's line) the key moment lands on
  mood?: Mood; // the held face for the shot …
  then?: Mood; // … and the face it changes to on the hit word (a face changes on a beat, never per syllable)
  look?: string; // "left" | "right" | "up" | "down" | "camera" | a cast id
  aim?: string; // point: "up" | "left" | "right" | a cast id
  wings?: boolean; // feather wings on for this shot (or off): the cast's "wings" is only the default
};

export type Line = {
  who: string; // the cast id whose line it is: the words stand beside their head
  text?: string; // what the slip shows (default: the shot's say, without tashkeel)
  from?: number; // the word it appears on (default 0)
};

export type Shot = {
  say: string; // the narration line said over this shot (one narrator voices everyone)
  voice?: string; // what the voice reads, when it differs (tashkeel on a risky word); never shown
  set: SetName;
  time?: "day" | "dusk" | "night" | "dawn" | "storm";
  variant?: string; // اسم المكان الأصلي: يفرّق بين القصر والمكتبة والبيت، وبين بغداد والبلدة
  thumb?: 1 | -1; // صورة مصغّرة: الوجه كبير في جهة والعنوان في الأخرى
  things?: { n: string; x: number; s: number; at?: number }[]; // أشياء على الأرض
  cam: CamName;
  on?: string | string[]; // who the camera frames (a cast id, two ids, several), or a place (cam place)
  cast?: Record<string, Act>;
  line?: Line;
  place?: string; // the place-and-time cartouche: «قرطبة · القرن التاسع»
  name?: string; // a cast id: their name scroll unrolls
  fx?: ("shake" | "birds")[]; // shake: the camera jolts on the hit · birds: three birds land, tails fanned (how birds brake)
  hold?: number; // seconds to stay on the shot after its line (pace.py only)
  breaks?: number[]; // a Short's captions: the words (0-based) where a new caption starts, when the automatic breaks split a phrase
  push?: number; // the word (0-based) where the camera punches in: a reveal, the twist
};

export type Story = {
  title: string;
  music?: { file: string; volume?: number };
  // a red stamp on the first shot, for honesty about what is acted: «حوار تمثيلي» (the people's words are imagined)
  stamp?: string;
  // a Short shows the narration word by word, big, in the lower middle (the hit Shorts' captions); false turns it off.
  // Long episodes never have them: there the spoken lines stand on slips and the narration is heard.
  captions?: boolean;
  cast: Record<string, CastDef>;
  shots: Shot[];
};

export type WordT = { w: string; s: number; e: number; shot: number; k: number };
export type Timing = { how?: string; audio?: string | null; end?: number; words: WordT[] };
export type StoryProps = { name: string; story?: Story; timing?: Timing; page?: number }; // page: the check sheets' page

export const wordsOf = (say: string) => say.split(/\s+/).filter(Boolean);
const MARKS = /[ؐ-ًؚ-ٰٟۖ-ۭـ]/g;
/** what the screen may show: never tashkeel */
export const plainText = (s: string) => s.replace(MARKS, "");

// A Short's caption chunks (scripts/check.py --captions prints the same): 2-3 words, up to 5 and 20 letters, broken
// where a phrase ends: never after a word that leads into the next (من، في، على، بن، ما…), never inside a cast
// member's name, a comparative («بأكثر») kept with its «من», and a new chunk preferably starting on a preposition.
// A shot's "breaks" overrides it (when a verb and its object, or a noun and its adjective, still come apart).
const NO_END = new Set(["من", "في", "على", "عن", "بن", "ابن", "بنت", "إن", "ان", "أن", "اللي", "إلى", "الى", "مع", "عند", "يا", "لما", "لو", "إذا", "اذا", "ما", "لا", "لم", "لن", "قد", "قبل", "بعد", "فوق", "تحت", "بين", "حول", "خلف", "أمام", "قدام", "ورا", "لين", "حتى"]);
const WEAK_END = /(أكثر|اكثر|أقل|اقل)$/;
const DEF = /^(و|ف|ب|ك)?ال|^لل/;
// «من» is not among them: it belongs to the word before it («ماتت من الضحك», «قريب من», «ثوب من ريش»)
const STARTS = new Set(["في", "على", "عن", "فوق", "تحت", "مع", "عند", "بعد", "قبل", "إلى", "الى"]);
// a clause starts on these: the best place for a new caption
const CONJ = new Set(["اللي", "لين", "لما", "عشان", "لأن", "لان", "إذا", "اذا", "لو", "حتى"]);
// a word a caption never ends on, alone or after و/ف («ومن», «وما»)
const noEnd = (w: string) => NO_END.has(w) || (w.length > 2 && (w[0] === "و" || w[0] === "ف") && NO_END.has(w.slice(1)));
export const captionChunks = (words: string[], names: string[][], breaks?: number[]): number[][] => {
  const n = words.length;
  if (!n) return [];
  if (breaks && breaks.length) {
    const cuts = [0, ...breaks.filter((b) => b > 0 && b < n).sort((a, b) => a - b), n];
    return cuts.slice(0, -1).map((a, i) => Array.from({ length: cuts[i + 1] - a }, (_, k) => a + k)).filter((c) => c.length);
  }
  // a name too long for one caption (over 5 words or 20 letters) can't be kept whole: it breaks at its spaces
  const fits = (nm: string[]) => nm.length <= 5 && nm.reduce((s, w) => s + w.length, 0) + nm.length - 1 <= 20;
  return chunkBy(words, names) ?? chunkBy(words, names.filter(fits)) ?? chunkBy(words, []) ?? words.map((_, k) => [k]);
};
const chunkBy = (words: string[], names: string[][]): number[][] | null => {
  const n = words.length;
  const inside = new Set<number>(); // a break before these words would split a name
  for (const nm of names) {
    if (nm.length < 2) continue;
    for (let i = 0; i + nm.length <= n; i++) if (nm.every((w, k) => words[i + k] === w)) for (let k = 1; k < nm.length; k++) inside.add(i + k);
  }
  // by the number of words: two to four read best; one word or five only when it keeps a phrase whole. Every caption
  // costs 1.5 more, so two that keep their phrases beat three short ones (tested on 10 splits two reviewers marked)
  const SHAPE = [0, 1, 0, 0, 0.3, 1];
  const cost = (a: number, b: number) => {
    const m = b - a, len = words.slice(a, b).reduce((s, w) => s + w.length, 0) + m - 1;
    if (m > 5 || (len > 20 && m > 1)) return Infinity;
    let c = 1.5 + SHAPE[m] + Math.max(0, len - 15) * 0.1;
    if (b < n && noEnd(words[b - 1])) c += 6;
    if (b < n && WEAK_END.test(words[b - 1])) c += 6;
    // two definite words in a row are a noun and its adjective («الأقمار الصناعية»): keep them together
    if (b < n && DEF.test(words[b - 1]) && words[b].startsWith("ال")) c += 4;
    if (b < n && words[b] === "من") c += 1.5;
    // a verb and the noun after it («ينزل | الأفق»)
    if (b < n && words[b].startsWith("ال") && !DEF.test(words[b - 1]) && !STARTS.has(words[b - 1])) c += 0.8;
    // a new caption best starts a clause, a place («فوق التل») or «و…» (and…)
    if (a > 0 && CONJ.has(words[a])) c -= 1.5;
    else if (a > 0 && STARTS.has(words[a])) c -= 0.2;
    else if (a > 0 && words[a].length >= 3 && words[a].startsWith("و")) c -= 0.15;
    return c;
  };
  const best: number[] = [0], from: number[] = [0];
  for (let b = 1; b <= n; b++) {
    best[b] = Infinity;
    if (inside.has(b) && b < n) continue;
    for (let a = 0; a < b; a++) {
      if (a > 0 && inside.has(a)) continue;
      const v = best[a] + cost(a, b);
      if (v < best[b]) { best[b] = v; from[b] = a; }
    }
  }
  if (best[n] === Infinity) return null;
  const out: number[][] = [];
  for (let b = n; b > 0; b = from[b]) out.unshift(Array.from({ length: b - from[b] }, (_, k) => from[b] + k));
  return out;
};

/** frames of every shot, and its words in frames */
export type ShotT = { i: number; from: number; to: number; words: { w: string; f: number; e: number }[]; shot: Shot };

export const TAIL = 0.7; // the end, after the last word (plus the last shot's hold): the hit Short ends 0.7 s after its last word
export const shotsOf = (story: Story, timing: Timing): ShotT[] => {
  const n = story.shots.length;
  const byShot: { w: string; f: number; e: number }[][] = Array.from({ length: n }, () => []);
  for (const w of timing.words) byShot[w.shot]?.push({ w: w.w, f: w.s * FPS, e: w.e * FPS });
  const starts = byShot.map((ws, i) => (i === 0 ? 0 : ws.length ? Math.round(ws[0].f - 4) : -1));
  // a shot with no words (a silent beat) sits between its neighbours
  for (let i = 1; i < n; i++) if (starts[i] < 0) starts[i] = starts[i - 1] + Math.round((story.shots[i].hold ?? 1.2) * FPS);
  // the tail runs from the last word (the recording's own silence after it is not counted twice), never cutting the
  // recording short
  const lastWord = timing.words.length ? Math.max(...timing.words.map((w) => w.e)) * FPS : 0;
  const audioEnd = (timing.end ?? 0) * FPS;
  // the narration sets the cuts: a shot runs until the next line starts; the last one keeps its hold after the last word
  const out: ShotT[] = [];
  for (let i = 0; i < n; i++) {
    const to = i < n - 1 ? starts[i + 1] : Math.round(Math.max(lastWord + (TAIL + (story.shots[i].hold ?? 0)) * FPS, audioEnd));
    out.push({ i, from: starts[i], to: Math.max(to, starts[i] + 12), words: byShot[i], shot: story.shots[i] });
  }
  return out;
};

