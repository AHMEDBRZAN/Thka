// From a cast entry in story.json to a drawn look: skin, robe and hat colours by name, and what each kind wears by
// default (a man a cap and a short beard, an old man a white turban and a white beard, a woman a scarf, a child bare
// hair). Any colour can also be given as "#rrggbb".
import type { CastDef } from "../lib/story";
import type { Look } from "./Person";

export const SKINS: Record<string, string> = {
  light: "#e3b48e",
  warm: "#d39a6c",
  tan: "#c98b5e",
  brown: "#b07650",
  deep: "#9c6844",
  dark: "#7a4e33",
};

// robe colour → [robe, trim]
export const ROBES: Record<string, [string, string]> = {
  cream: ["#efe3c8", "#c98a2c"],
  white: ["#f4efe4", "#8a6a3c"],
  sand: ["#d9c08a", "#b4452f"],
  camel: ["#c9b38a", "#8a3b2a"],
  brown: ["#8a5a3c", "#3f6f6a"],
  teal: ["#3f6f6a", "#d9b25a"],
  olive: ["#5f7a5a", "#d9b25a"],
  indigo: ["#4f5d82", "#d9b25a"],
  slate: ["#6f7f9a", "#c4704c"],
  rust: ["#a5533a", "#efe3c8"],
  maroon: ["#7a2f2f", "#d9b25a"],
  charcoal: ["#4a3f38", "#c98a2c"],
};

export const HATS: Record<string, string> = {
  white: "#f6f0e2",
  cream: "#efe3c8",
  sand: "#d9c08a",
  teal: "#3f6f6a",
  green: "#3f6150",
  indigo: "#4f5d82",
  rust: "#c4704c",
  maroon: "#7a2f2f",
  brown: "#8a3b2a",
  black: "#3a302a",
};

const ROBE_ORDER = ["teal", "rust", "sand", "indigo", "olive", "brown", "slate", "camel", "maroon", "cream"];
const SKIN_ORDER = ["tan", "brown", "warm", "deep", "light", "dark"];

const pick = (v: string | undefined, table: Record<string, string>, fallback: string) =>
  v && v.startsWith("#") ? v : v && table[v] ? table[v] : fallback;

export const lookOf = (c: CastDef, i: number): Look => {
  const kind = c.kind ?? "man";
  const woman = kind === "woman" || kind === "girl" || kind === "oldwoman";
  const kid = kind === "boy" || kind === "girl";
  const old = kind === "old" || kind === "oldwoman";
  const robeName = c.robe ?? ROBE_ORDER[i % ROBE_ORDER.length];
  const [robe, trim] = robeName.startsWith("#") ? [robeName, "#c98a2c"] : ROBES[robeName] ?? ROBES.cream;
  const hat = c.hat ?? (woman ? "scarf" : kid ? "none" : old ? "turban" : "cap");
  const hatDefault = hat === "turban" ? HATS.white : hat === "scarf" ? [HATS.rust, HATS.green, HATS.indigo, HATS.maroon][i % 4] : [HATS.teal, HATS.maroon, HATS.brown][i % 3];
  // a scarf or cap takes any hat colour or any robe colour by name
  const hatC = pick(c.hatColor, { ...Object.fromEntries(Object.entries(ROBES).map(([k, v]) => [k, v[0]])), ...HATS }, hatDefault);
  if (c.hat === "none" && woman && !kid) return { ...lookOf({ ...c, hat: "scarf" }, i) };
  const beardKind = c.beard ?? (woman || kid ? "none" : old ? "full" : "short");
  const hairC = old ? "#f3efe6" : "#2a1e16";
  return {
    skin: pick(c.skin, SKINS, SKINS[SKIN_ORDER[i % SKIN_ORDER.length]]),
    robe,
    trim,
    hat,
    hatC,
    hatC2: hat === "turban" ? "#dcd0b4" : "#e8dcc0",
    beard: beardKind === "none" ? undefined : beardKind === "short" ? "#2a1e16" : hairC,
    beardKind: beardKind === "short" ? "short" : "full",
    brows: hairC,
    hair: "#2e221a",
    old,
    woman,
    kid,
    wings: !!c.wings,
  };
};
