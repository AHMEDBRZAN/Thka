// What the engine needs to know about each set: its areas (rows people stand in, each a layer of the parallax with its
// own ground line and size), named marks, the camera's wide view, named places for cam "place", and how far the
// camera may go. Coordinates are in the stage layer (p = 1) unless an area says otherwise.
import type { SetName } from "../lib/story";
import type { Cam } from "../lib/util";
import type { Lamp } from "./light";

export type Area = {
  p: number; // the layer's depth: 1 is the stage, 1.12 the near field in front of it
  s: number; // how big a grown-up is drawn here
  ground: (x: number) => number; // where the feet are
  slots: number[]; // where people stand when the story gives no x, in order
};

export type SetInfo = {
  areas: Record<string, Area>;
  first: string; // the area people stand in when the story names none
  marks: Record<string, { area: string; x: number }>;
  wide: Cam;
  places: Record<string, Cam>;
  bounds: { x: [number, number]; y: [number, number] }; // what the camera may show, in stage units
  lamps?: Lamp[]; // warm lights at night (الاستوديو)
  inside?: boolean;
  mid: number; // where the middle of the frame stands in the first area
  bg: string; // behind everything (the sky's colour at the horizon)
};

const flat = (y: number) => () => y;

export const SETS: Record<SetName, SetInfo> = {
  // a hill outside an old walled city by a river (drawn as Córdoba: the old bridge, the long roofs of the great mosque
  // seen from afar, olive and cypress trees). The hill is on the stage; the field in front holds a crowd in two rows.
  city: {
    areas: {
      hill: { p: 1, s: 0.46, ground: (x) => 650 + Math.max(0, 1300 - x) * 0.55 + Math.max(0, x - 1560) * 0.5, slots: [1430, 1340, 1520] },
      field: { p: 1.12, s: 0.62, ground: flat(1020), slots: [440, 630, 820, 230, 40, -160, -400] },
      back: { p: 1.12, s: 0.5, ground: flat(966), slots: [330, 525, 720, 140, -60] },
    },
    first: "field",
    marks: {
      hill: { area: "hill", x: 1430 },
      edge: { area: "hill", x: 1530 },
      path: { area: "hill", x: 1330 },
      field: { area: "field", x: 440 },
      middle: { area: "field", x: 630 },
      right: { area: "field", x: 820 },
      left: { area: "field", x: 230 },
      landing: { area: "field", x: -400 },
      back: { area: "back", x: 525 },
    },
    wide: { cx: 960, cy: 560, z: 1 },
    places: {
      city: { cx: 860, cy: 560, z: 1.75 },
      bridge: { cx: 470, cy: 650, z: 2.3 },
      river: { cx: 700, cy: 640, z: 1.45 },
      hill: { cx: 1430, cy: 610, z: 2.1 },
      sky: { cx: 700, cy: 330, z: 1.3 },
    },
    bounds: { x: [-1150, 2350], y: [-250, 1260] },
    mid: 530,
    bg: "#f2d3a0",
  },
  // dunes with a caravan crossing far away, an oasis with palms and a well, and a camp in front: a tent and a fire
  desert: {
    areas: {
      // a hill rises at the crest (x 1500), so "from the top of the hill" shows one
      dune: { p: 1, s: 0.46, ground: (x) => 812 + Math.sin(x / 300) * 16 - 150 * Math.exp(-(((x - 1500) / 280) ** 2)), slots: [1100, 900, 1300, 700, 1500] },
      camp: { p: 1.12, s: 0.62, ground: flat(1020), slots: [760, 960, 560, 1160, 360, 1360] },
      back: { p: 1.12, s: 0.5, ground: flat(968), slots: [860, 660, 1060, 460] },
    },
    first: "camp",
    marks: {
      dune: { area: "dune", x: 1100 },
      crest: { area: "dune", x: 1500 },
      oasis: { area: "dune", x: 760 },
      camp: { area: "camp", x: 1250 }, // by the pot and the fire: at 760 a medium shot showed bare sand
      tent: { area: "camp", x: 330 },
      fire: { area: "camp", x: 1420 },
      back: { area: "back", x: 860 },
    },
    wide: { cx: 960, cy: 560, z: 1 },
    places: {
      caravan: { cx: 1260, cy: 520, z: 2.2 },
      oasis: { cx: 470, cy: 650, z: 1.9 },
      fire: { cx: 1520, cy: 860, z: 2.4 },
      tent: { cx: 160, cy: 820, z: 1.9 },
      sky: { cx: 960, cy: 330, z: 1.2 },
    },
    bounds: { x: [-700, 2600], y: [-250, 1260] },
    mid: 860,
    lamps: [{ p: 1.12, x: 1610, y: 930, r: 420 }],
    bg: "#f4d8a8",
  },
  // a harbour: the open sea with a far sail, a white town and a fort tower on the shore, a dhow at anchor, and the
  // quay people stand on; in front, the near planks with rope, a barrel and nets
  sea: {
    areas: {
      quay: { p: 1, s: 0.46, ground: flat(838), slots: [1000, 820, 1180, 640, 1360] },
      dock: { p: 1.12, s: 0.62, ground: flat(1020), slots: [760, 960, 560, 1160, 360] },
      back: { p: 1.12, s: 0.5, ground: flat(968), slots: [860, 660, 1060] },
    },
    first: "dock",
    marks: {
      quay: { area: "quay", x: 1000 },
      boat: { area: "quay", x: 1360 },
      town: { area: "quay", x: 640 },
      dock: { area: "dock", x: 760 },
      barrel: { area: "dock", x: 360 },
      back: { area: "back", x: 860 },
    },
    wide: { cx: 960, cy: 560, z: 1 },
    places: {
      ship: { cx: 1350, cy: 600, z: 2.0 },
      town: { cx: 420, cy: 560, z: 2.0 },
      horizon: { cx: 1500, cy: 520, z: 1.6 },
      sky: { cx: 960, cy: 330, z: 1.2 },
    },
    bounds: { x: [-700, 2600], y: [-250, 1260] },
    mid: 860,
    bg: "#e9dcc0",
  },
  // سوق بغداد: شارع بين البيوت والدكاكين (إضافة استوديو ألف)
  souq: {
    areas: {
      street: { p: 1, s: 0.46, ground: flat(884), slots: [900, 720, 1080, 540, 1260] },
      lane: { p: 1.12, s: 0.62, ground: flat(1024), slots: [760, 960, 560, 1160, 360] },
      back: { p: 1.12, s: 0.5, ground: flat(972), slots: [860, 660, 1060] },
    },
    first: "lane",
    marks: { street: { area: "street", x: 900 }, lane: { area: "lane", x: 760 }, back: { area: "back", x: 860 } },
    wide: { cx: 900, cy: 560, z: 1 },
    places: { market: { cx: 900, cy: 660, z: 1.5 }, domes: { cx: 960, cy: 460, z: 1.7 }, sky: { cx: 960, cy: 330, z: 1.2 } },
    bounds: { x: [-700, 2600], y: [-250, 1260] },
    mid: 860,
    lamps: Array.from({ length: 15 }, (_, k) => ({ p: 0.72, x: -1750 + k * 372, y: 606, r: 250 })),
    bg: "#f3dcae",
  },
  // مجلس، مكتبة، غرفة (إضافة استوديو ألف)
  hall: {
    areas: {
      floor: { p: 1, s: 0.46, ground: flat(884), slots: [900, 720, 1080] },
      rug: { p: 1.12, s: 0.62, ground: flat(1050), slots: [760, 960, 560, 1160, 360] },
      back: { p: 1.12, s: 0.5, ground: flat(985), slots: [860, 660, 1060] },
    },
    first: "rug",
    marks: { floor: { area: "floor", x: 900 }, rug: { area: "rug", x: 760 }, back: { area: "back", x: 860 } },
    wide: { cx: 900, cy: 580, z: 1 },
    places: { shelves: { cx: 960, cy: 520, z: 1.6 }, sky: { cx: 960, cy: 400, z: 1.3 } },
    bounds: { x: [-700, 2600], y: [-250, 1260] },
    mid: 860,
    inside: true,
    lamps: Array.from({ length: 9 }, (_, k) => ({ p: 0.7, x: -1250 + k * 560, y: 296, r: 330 })),
    bg: "#e3c594",
  },
};

/** an x and an area from a mark, a number, or nothing (the area's next free slot) */
export const resolveSpot = (set: SetName, at: string | number | undefined, area: string | undefined, slot: number) => {
  const info = SETS[set];
  if (typeof at === "string" && info.marks[at]) return { area: info.marks[at].area, x: info.marks[at].x };
  const ar = area && info.areas[area] ? area : info.first;
  if (typeof at === "number") return { area: ar, x: at };
  const sl = info.areas[ar].slots;
  return { area: ar, x: sl[slot % sl.length] + Math.floor(slot / sl.length) * 60 };
};
