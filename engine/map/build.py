"""يبني engine/world.json من Natural Earth (ملك عام): حدود الدول والمدن بأسمائها العربية.
python engine/map/build.py <مجلد geojson>. لا يحتاجه الاستوديو عند التشغيل."""
import json, math, pathlib, sys
G = pathlib.Path(sys.argv[1]); TOL = .055
FIX = {"US": "الولايات المتحدة", "GB": "بريطانيا", "SA": "السعودية", "AE": "الإمارات", "CN": "الصين", "CD": "الكونغو الديمقراطية", "CG": "الكونغو", "CF": "أفريقيا الوسطى", "IE": "أيرلندا", "KP": "كوريا الشمالية", "KR": "كوريا الجنوبية", "MK": "مقدونيا الشمالية", "CZ": "التشيك", "FR": "فرنسا", "PS": "فلسطين", "BA": "البوسنة والهرسك", "RU": "روسيا", "OM": "عُمان", "NL": "هولندا", "TR": "تركيا", "MM": "ميانمار"}
def rdp(P, e):
    if len(P) < 3: return P
    keep = {0, len(P) - 1}; st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop(); (x0, y0), (x1, y1) = P[a], P[b]; dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); m, k = 0, None
        for i in range(a + 1, b):
            x, y = P[i]; d = abs(dy * (x - x0) - dx * (y - y0)) / L if L > 1e-9 else math.hypot(x - x0, y - y0)
            if d > m: m, k = d, i
        if m > e: keep.add(k); st += [(a, k), (k, b)]
    return [P[i] for i in sorted(keep)]
area = lambda R: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(R, R[1:] + R[:1]))) / 2
C = []
for f in json.loads((G / "ne_50m_admin_0_countries.geojson").read_text("utf8"))["features"]:
    p, g = f["properties"], f["geometry"]; iso = p["ISO_A2_EH"] if p["ISO_A2_EH"] != "-99" else p["ADM0_A3"]
    if p["NAME"] == "Antarctica" or iso == "AU" and p["NAME"] != "Australia": continue
    R = [q[0] for q in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]])]; R.sort(key=area, reverse=True); big = area(R[0])
    R = [r for i, r in enumerate(R) if i == 0 or area(r) > max(.004, big * .0004)]; out = []
    for r in R:
        s = rdp([tuple(x[:2]) for x in r], TOL if area(r) > .6 else TOL / 4)
        if len(s) > 3: out.append([round(v * 100) for x in s for v in x])
    M = [r for r in R if area(r) > big * .12]; xs = [x[0] for r in M for x in r]; ys = [x[1] for r in M for x in r]
    C.append({"i": iso, "a": FIX.get(iso) or (p["NAME_AR"] or p["NAME"]).strip(), "e": p["NAME"], "c": p["CONTINENT"], "s": p["SUBREGION"], "p": [round(p["LABEL_X"], 2), round(p["LABEL_Y"], 2)], "b": [round(v, 2) for v in (min(xs), min(ys), max(xs), max(ys))], "r": out})
T = []
for f in json.loads((G / "ne_50m_populated_places.geojson").read_text("utf8"))["features"]:
    p = f["properties"]
    if p.get("NAME_AR"): T.append([p["NAME_AR"].strip(), p["NAME"], round(p["LONGITUDE"], 2), round(p["LATITUDE"], 2), p["ISO_A2"]])
o = pathlib.Path(__file__).parents[1] / "world.json"; o.write_text(json.dumps({"countries": C, "cities": T}, ensure_ascii=False, separators=(",", ":")), "utf8"); print(len(C), len(T), o.stat().st_size // 1024, "KB")
