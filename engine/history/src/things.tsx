// أدوات تُمسك باليد أو توضع على الأرض: حبر بني وألوان مسطحة مثل بقية الرسم. الأصل (0,0) موضع القبضة. (إضافة استوديو ألف)
import React from "react";
import { INK } from "./lib/util";
const K = { stroke: INK, strokeWidth: 4, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
const D: Record<string, () => React.ReactNode> = {
  book: () => <><path d="M -46 -58 L 40 -66 L 48 6 L -40 14 Z" fill="#7a2f2f" {...K} /><path d="M -40 14 L 48 6 L 50 16 L -36 25 Z" fill="#f3e6c6" {...K} /><path d="M -30 -46 L 28 -52 L 33 -8 L -25 -2 Z" fill="none" stroke="#d9b25a" strokeWidth={4} /></>,
  openbook: () => <><path d="M 0 -10 Q -38 -34 -78 -18 L -78 36 Q -38 18 0 42 Q 38 18 78 36 L 78 -18 Q 38 -34 0 -10 Z" fill="#f7ecd2" {...K} /><path d="M 0 -10 L 0 42 M -62 -4 Q -38 -14 -14 2 M -62 12 Q -38 2 -14 18 M 62 -4 Q 38 -14 14 2 M 62 12 Q 38 2 14 18" stroke="#8a6a4a" strokeWidth={3} fill="none" /></>,
  scroll: () => <><path d="M -30 -80 L 34 -80 L 34 34 L -30 34 Z" fill="#f3e4c2" {...K} /><path d="M -18 -58 L 22 -58 M -18 -40 L 22 -40 M -18 -22 L 14 -22 M -18 -4 L 22 -4" stroke="#8a6a4a" strokeWidth={4} /><rect x={-42} y={-92} width={88} height={18} rx={9} fill="#d7b67c" {...K} /><rect x={-42} y={28} width={88} height={18} rx={9} fill="#d7b67c" {...K} /></>,
  lantern: () => <><path d="M 0 0 L 0 22" {...K} fill="none" /><path d="M -14 22 L 14 22 L 30 46 L -30 46 Z" fill="#b8812c" {...K} /><path d="M -28 46 L 28 46 L 22 106 L -22 106 Z" fill="#ffe08a" {...K} /><path d="M -10 46 L -8 106 M 10 46 L 8 106" {...K} strokeWidth={3} /><path d="M -28 106 L 28 106 L 22 120 L -22 120 Z" fill="#b8812c" {...K} /></>,
  candle: () => <><path d="M -12 -60 L 12 -60 L 12 8 L -12 8 Z" fill="#f6eeda" {...K} /><path d="M 0 -62 Q -15 -80 0 -106 Q 15 -80 0 -62 Z" fill="#ffc34d" {...K} strokeWidth={3} /><ellipse cx={0} cy={10} rx={32} ry={9} fill="#c98a2c" {...K} /></>,
  key: () => <><circle cx={0} cy={-6} r={18} fill="none" stroke={INK} strokeWidth={17} /><circle cx={0} cy={-6} r={18} fill="none" stroke="#d3a53f" strokeWidth={9} /><path d="M 0 14 L 0 78 M 0 58 L 18 58 M 0 74 L 14 74" stroke={INK} strokeWidth={17} fill="none" strokeLinecap="round" /><path d="M 0 14 L 0 78 M 0 58 L 18 58 M 0 74 L 14 74" stroke="#d3a53f" strokeWidth={9} fill="none" strokeLinecap="round" /></>,
  coin: () => <><circle cx={0} cy={-12} r={27} fill="#e0b13f" {...K} /><circle cx={0} cy={-12} r={17} fill="none" stroke="#a87a1e" strokeWidth={4} /></>,
  sword: () => <><path d="M -8 -20 Q -2 -120 44 -176 Q 30 -100 10 -20 Z" fill="#dfe3df" {...K} /><path d="M -30 -20 L 32 -20 L 32 -8 L -30 -8 Z" fill="#c98a2c" {...K} /><path d="M -7 -8 L 7 -8 L 5 32 L -5 32 Z" fill="#6b4a2a" {...K} /></>,
  cup: () => <><path d="M -28 -48 L 28 -48 Q 26 0 0 4 Q -26 0 -28 -48 Z" fill="#c9793f" {...K} /><ellipse cx={0} cy={-48} rx={28} ry={8} fill="#6b3a22" {...K} /></>,
  bread: () => <><ellipse cx={0} cy={-14} rx={48} ry={28} fill="#d99a4e" {...K} /><path d="M -24 -24 L -12 -6 M -2 -30 L 8 -8 M 20 -26 L 28 -10" stroke="#8a5426" strokeWidth={4} strokeLinecap="round" /></>,
  flower: () => <><path d="M 0 26 Q -6 -20 0 -58" stroke="#5f7a3a" strokeWidth={8} fill="none" />{[0, 72, 144, 216, 288].map((a) => <ellipse key={a} cx={0} cy={-90} rx={15} ry={20} fill="#c4506a" {...K} strokeWidth={3} transform={`rotate(${a} 0 -70)`} />)}<circle cx={0} cy={-70} r={11} fill="#f0b13d" {...K} strokeWidth={3} /></>,
  crystal: () => <><path d="M -26 -30 L 0 -74 L 26 -30 L 0 14 Z" fill="#8fd0cf" {...K} /><path d="M -26 -30 L 26 -30 M 0 -74 L -8 -30 L 0 14" {...K} strokeWidth={3} fill="none" /></>,
  shell: () => <><path d="M -52 -10 Q -46 -62 0 -64 Q 46 -62 52 -10 Q 0 18 -52 -10 Z" fill="#e6cdbb" {...K} /><path d="M 0 -62 L 0 4 M -26 -56 L -18 0 M 26 -56 L 18 0" stroke="#a58474" strokeWidth={3} /><circle cx={0} cy={-6} r={13} fill="#fffaf0" {...K} strokeWidth={3} /></>,
  crown: () => <><path d="M -48 6 L -54 -50 L -24 -22 L 0 -62 L 24 -22 L 54 -50 L 48 6 Z" fill="#e0b13f" {...K} /><circle cx={0} cy={-8} r={8} fill="#b3261e" {...K} strokeWidth={3} /></>,
  map: () => <><path d="M -66 -50 L -22 -62 L 22 -50 L 66 -62 L 66 26 L 22 38 L -22 26 L -66 38 Z" fill="#ecd7a4" {...K} /><path d="M -22 -62 L -22 26 M 22 -50 L 22 38" stroke="#a5834f" strokeWidth={3} /><path d="M -48 14 Q -20 -30 6 -10 T 46 -34" stroke="#b3261e" strokeWidth={5} strokeDasharray="9 8" fill="none" /></>,
  pen: () => <path d="M -6 30 Q -14 -40 40 -104 Q 42 -40 6 30 Z" fill="#f4efe4" {...K} />,
  bag: () => <><path d="M -40 26 Q -64 -34 -18 -56 L 18 -56 Q 64 -34 40 26 Z" fill="#b08a52" {...K} /><path d="M -22 -56 L 22 -56" stroke="#7a2f2f" strokeWidth={9} strokeLinecap="round" /></>,
  chest: () => <><path d="M -92 0 L -92 -62 L 92 -62 L 92 0 Z" fill="#8a5a3c" {...K} /><path d="M -92 -62 Q -88 -118 0 -118 Q 88 -118 92 -62 Z" fill="#9c6844" {...K} /><path d="M -52 0 L -52 -112 M 52 0 L 52 -112" stroke="#d3a53f" strokeWidth={9} /><rect x={-15} y={-78} width={30} height={32} rx={5} fill="#d3a53f" {...K} /></>,
  jar: () => <><path d="M -30 0 Q -76 -60 -32 -122 L 32 -122 Q 76 -60 30 0 Z" fill="#b5663f" {...K} /><path d="M -38 -122 L 38 -122 L 34 -138 L -34 -138 Z" fill="#c97a4f" {...K} /><path d="M -50 -62 Q 0 -46 50 -62" stroke="#f3e4c2" strokeWidth={6} fill="none" /></>,
  boat: () => <><path d="M -150 -50 L 150 -50 Q 120 4 70 4 L -90 4 Q -140 -8 -150 -50 Z" fill="#8a5a3c" {...K} /><path d="M 0 -50 L 0 -230" stroke="#6b4a2a" strokeWidth={10} /><path d="M 8 -224 Q 120 -150 122 -72 L 8 -72 Z" fill="#f1e6cc" {...K} /></>,
};
export const ALIAS: Record<string, string> = { lamp: "lantern", bulb: "candle", box: "bag", necklace: "shell", potion: "cup", ball: "coin", clock: "coin", oven: "jar", well: "jar", cradle: "chest", gears: "coin", rocket: "boat", star: "crystal", heart: "flower", paper: "scroll", letter: "scroll" };
export const thing = (n?: string) => (n && (D[n] ? n : ALIAS[n]) ? (D[n] ? n : ALIAS[n]) : undefined);
export const GLOWS = new Set(["lantern", "candle"]);
/** ارتفاع ما تحت نقطة القبضة، ليقف الشيء على الأرض لا فيها */
const BASE: Record<string, number> = { book: 25, openbook: 42, scroll: 46, lantern: 120, candle: 19, key: 82, sword: 32, cup: 4, flower: 26, map: 38, pen: 30, bag: 26 };
export const Thing: React.FC<{ n: string; x: number; y: number; s?: number; flip?: boolean; ground?: boolean }> = ({ n, x, y, s = 1, flip, ground }) => {
  const k = thing(n);
  return k ? <g transform={`translate(${x} ${ground ? y - (BASE[k] ?? 0) * s : y}) scale(${flip ? -s : s} ${s})`}>{D[k]()}</g> : null;
};
