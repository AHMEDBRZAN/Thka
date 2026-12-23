// وقت اليوم: سماء تُرسم فوق سماء النهار، وطبقة لون فوق المشهد كله، وأضواء دافئة تظهر في الليل. (إضافة استوديو ألف)
import React from "react";
import { Cam, rnd, toScreen, zoomAt } from "../lib/util";
export type Time = "day" | "dusk" | "night" | "dawn" | "storm";
export type Lamp = { p: number; x: number; y: number; r: number };
const SKY: Record<Exclude<Time, "day">, [string, string, string]> = {
  dusk: ["#80608f", "#e88d5f", "#ffc37d"], night: ["#31417f", "#6272b0", "#98a3cf"], dawn: ["#8fa9c9", "#ecc6b4", "#ffe0ac"], storm: ["#5d6b73", "#8d989a", "#b7bdb6"] };
export const TINT: Record<Time, string | null> = { day: null, dusk: "#ffd0ae", night: "#6271bd", dawn: "#f3dfe6", storm: "#a3b0b8" };
export const Sky: React.FC<{ time?: Time; f: number }> = ({ time = "day", f }) => {
  if (time === "day") return null;
  const [a, b, c] = SKY[time], id = `sky-${time}`;
  return (
    <g>
      <defs><linearGradient id={id} x1="0" y1="0" x2="0" y2="1"><stop offset="0.35" stopColor={a} /><stop offset="0.8" stopColor={b} /><stop offset="1" stopColor={c} /></linearGradient></defs>
      <rect x={-2400} y={-1400} width={6600} height={2060} fill={`url(#${id})`} />
      <rect x={-2400} y={655} width={6600} height={1400} fill={c} />
      {time === "night" ? (
        <>
          {Array.from({ length: 130 }, (_, k) => <circle key={k} cx={-500 + rnd(k) * 2900} cy={-300 + rnd(k + 400) * 850} r={1.6 + rnd(k + 800) * 3} fill="#fffbe6" opacity={0.55 + 0.4 * Math.sin(f / 22 + k * 1.7)} />)}
          <path d="M 1240 150 A 78 78 0 1 0 1300 286 A 62 62 0 1 1 1240 150 Z" fill="#fff6d6" stroke="#cfc49a" strokeWidth={3} />
        </>
      ) : time === "storm" ? null : <circle cx={1220} cy={time === "dusk" ? 520 : 500} r={92} fill={time === "dusk" ? "#ffe2a0" : "#fff3cf"} opacity={0.95} />}
    </g>
  );
};
/** اللون فوق الصورة، ثم وهج المصابيح */
export const Light: React.FC<{ time?: Time; lamps: Lamp[]; cam: Cam; f: number; vw: number; vh: number; inside?: boolean }> = ({ time = "day", lamps, cam, f, vw, vh, inside }) => {
  const t = inside && time !== "day" ? (time === "night" ? "#a08fb0" : "#f0d8c4") : TINT[time];
  const lit = time === "night" || (time === "dusk" || inside ? 1 : 0);
  return (
    <>
      {t ? <div style={{ position: "absolute", inset: 0, background: t, mixBlendMode: "multiply" }} /> : null}
      {lit ? lamps.map((l, i) => {
        const [x, y] = toScreen(cam, l.p, l.x, l.y, vw, vh), r = l.r * zoomAt(cam, l.p) * (1 + 0.04 * Math.sin(f / 3 + i) + 0.03 * Math.sin(f / 5.3 + i * 2));
        return x < -r || x > vw + r || y < -r || y > vh + r ? null : <div key={i} style={{ position: "absolute", left: x - r, top: y - r, width: 2 * r, height: 2 * r, mixBlendMode: "screen", opacity: (l.p < 1 ? 0.62 : 0.72) * (time === "night" ? 0.75 : 0.4), background: "radial-gradient(circle, rgba(255,190,96,.95) 0%, rgba(255,150,60,.42) 34%, rgba(255,130,40,0) 70%)" }} />;
      }) : null}
    </>
  );
};
