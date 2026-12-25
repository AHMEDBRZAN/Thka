"""للمطوّر: يصنع engine/beasts/*.webp من مكتبة المجسمات. python tools/beasts/bake.py SRC [look|kind...]
SRC مجلد فيه nk (github.com/nrknithin/html-anime) و three (github.com/mrdoob/three.js، الوسم r188)."""
import base64, io, json, math, mimetypes, os, pathlib, sys
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parents[2]; SRC = pathlib.Path(sys.argv[1]); OUT = R / "engine/beasts"; OUT.mkdir(exist_ok=True); A = sys.argv[2:]
SPEC = json.loads((pathlib.Path(__file__).parent / "spec.json").read_text("utf8"))
def route(r):
    p = r.request.url.split("http://bake.test", 1)[1].split("?")[0]; f = SRC / p[5:] if p.startswith("/src/") else R / p[6:]
    r.fulfill(status=200, body=f.read_bytes(), content_type={".js": "text/javascript"}.get(f.suffix, mimetypes.guess_type(f.name)[0] or "application/octet-stream")) if f.is_file() else r.fulfill(status=404, body="")
def img(u): return Image.open(io.BytesIO(base64.b64decode(u.split(",")[1]))).convert("RGBA")
SIZE = 600; N = 20
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("ALF_BROWSER"), args=["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]); g = b.new_page(); g.on("pageerror", lambda e: print("ERR", e)); g.route("**/*", route)
    J = json.loads((OUT / "beasts.json").read_text()) if (OUT / "beasts.json").exists() else {}; LOOK = []
    for k, q in SPEC.items():
        if A and A != ["look"] and k not in A: continue
        g.goto("http://bake.test/thka/tools/beasts/bake.html"); g.wait_for_function("window.OK", timeout=20000)
        T = g.evaluate("([i,q])=>load(i,q)", [q["id"], q]); C = q["clips"]; W, H, S, ox, oy = g.evaluate("([c,n,s])=>setup(c,n,s)", [sorted(set(C.values())), N, q.get("size", SIZE)]); base = C.get("idle") or C.get("walk") or C.get("swim") or C.get("fly")
        if A == ["look"]: LOOK.append((k, img(g.evaluate("([k,t])=>shot(k,t)", [base, 0])))); print(k, W, H, {x: round(y, 2) for x, y in T.items()}); continue
        P = [g.evaluate("([k,x,y])=>nearest(k,0,x,y)", [base, q[z][0] * W, q[z][1] * H]) for z in ("eye", "mouth", "eye2") if z in q]; M = {"w": W, "h": H, "ox": round(ox / W, 4), "oy": round(oy / H, 4), "tall": q["tall"], "clips": {}, "er": q.get("er", .03), "pts": [z for z in ("eye", "mouth", "eye2") if z in q]}; row = 0; F = []
        for c, src in C.items():
            n = 1 if c == "sleep" or T[src] < .02 else N; one = c == "sleep"; long = c in ("idle", "eat", "sit", "howl") and T[src] > 2.4; span = 2.2 if long else T[src]; tr = []
            for i in range(n):
                t = T[src] * .985 if one else span * i / n; F.append(img(g.evaluate("([k,t])=>shot(k,t)", [src, t]))); XY = g.evaluate("([k,t,p])=>track(k,t,p)", [src, t, P]) if P else []; tr.append([round(z, 4) for p, (x, y) in zip(P, XY) for z in ((x + p["dx"]) / W, (y + p["dy"]) / H)])
            v = g.evaluate("([k,n])=>speed(k,n)", [src, 24]) if c in ("walk", "run") else 0; M["clips"][c] = {"i": len(F) - n, "n": n, "dur": round(span, 3), **({"pp": 1} if long else {}), "step": round(v * T[src] / H, 3), "p": tr}
        B = F[0].getbbox(); M["hi"] = round((M["oy"] * H - B[1]) / H, 4); cols = 10; X = Image.new("RGBA", (W * cols, H * math.ceil(len(F) / cols))); [X.paste(f, (W * (i % cols), H * (i // cols))) for i, f in enumerate(F)]; X.save(OUT / f"{k}.webp", quality=78, method=6, alpha_quality=90); M["cols"] = cols; J[k] = M; print(k, W, H, len(F), (OUT / f"{k}.webp").stat().st_size // 1024, "KB", {c: z["step"] for c, z in M["clips"].items() if z["step"]})
    if LOOK:
        S9 = Image.new("RGB", (480 * 6, 400 * math.ceil(len(LOOK) / 6)), "#dfe6ec"); d = ImageDraw.Draw(S9)
        for i, (k, m) in enumerate(LOOK):
            x, y = 480 * (i % 6) + 10, 400 * (i // 6) + 24; S9.paste(m, (x, y), m); d.text((x, y - 18), k, fill="black"); W, H = m.size
            for u in range(0, 11): d.line([(x + W * u / 10, y), (x + W * u / 10, y + H)], fill="#c33" if u == 5 else "#999"); d.line([(x, y + H * u / 10), (x + W, y + H * u / 10)], fill="#c33" if u == 5 else "#999")
        S9.save("/tmp/look.jpg", quality=90)
    else: (OUT / "beasts.json").write_text(json.dumps(J, separators=(",", ":")))
