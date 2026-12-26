"""الصور الحيّة: صورة ثابتة يصير صاحبها حياً. يرمش ويتنفس ويميل رأسه، وفمه يتبع كلماته حين يتكلم.
العقل يحدد مكان العينين والفم مرة واحدة، والباقي ليٌّ موضعي للصورة نفسها: بلا كرت شاشة ولا خدمة ولا رصيد."""
from __future__ import annotations
import json, math, pathlib, subprocess, zlib
import numpy as np
from PIL import Image
from . import config, film3d, llm
from .net import ApiError

OPEN = {"A": 1., "E": .55, "O": .75, "S": .22, None: 0.}  # كم ينفتح الفم لكل حرف
ROUND = {"O": .62, "A": .92, "S": 1.05, "E": 1.08}


def check(j):
    out = []
    for f in (j.get("faces") if isinstance(j, dict) else None) or []:
        try:
            E = [[float(z) for z in e[:2]] for e in f["eyes"]][:2]; m = [float(z) for z in f["mouth"][:2]]; w = float(f.get("mouth_width") or 0); ew, eh = float(f.get("eye_width") or 0), float(f.get("eye_height") or 0)
            if len(E) != 2 or not all(0 <= z <= 1000 for p in (*E, m) for z in p): continue
            E.sort(); out.append({"eyes": E, "mouth": m, "w": w, "ew": ew, "eh": eh, "speaks": f.get("speaks") is True})
        except (KeyError, TypeError, ValueError, IndexError): continue
    return {"faces": out[:4]}


def find(path, who="", log=lambda m: None):
    """وجوه الصورة: العينان والفم، ومن المتكلم. يُسأل العقل مرة ويُحفظ الجواب بجانب الصورة."""
    path = pathlib.Path(path); k = path.with_name(f"{path.stem}_face_{zlib.crc32(who.encode()):08x}.json"); old = config.read_json(k)
    if old: return old["faces"]
    if not llm.available(): return []
    im = Image.open(path).convert("RGB"); W, H = im.size; im.thumbnail((1024, 1024)); import io; b = io.BytesIO(); im.save(b, "JPEG", quality=90)
    try: j = llm.ask("You locate faces in a picture precisely. JSON only.", 'Find every clearly visible human or animal face that is large enough to animate (at least 6% of the image height, both eyes visible). Coordinates 0-1000 of image width (x) and height (y). eyes = centers of the two pupils. mouth = center of the line between the lips. mouth_width in the same units of x. eye_width = width of one eye opening in x units, eye_height = height of the visible eye opening between the lids in y units.' + (f' The person speaking now is: {who}. Set speaks:true on that face only.' if who else "") + ' Return {"faces":[{"eyes":[[x,y],[x,y]],"mouth":[x,y],"mouth_width":n,"eye_width":n,"eye_height":n,"speaks":false}]}. No suitable face? {"faces":[]}', js=True, temp=0, images=[("image/jpeg", b.getvalue())], check=check, log=log)
    except ApiError as e: log(f"الصور الحيّة: لم أحدد الوجوه ({str(e)[:80]})"); return []
    F = []
    for f in j["faces"]:
        E = [[x * W / 1000, y * H / 1000] for x, y in f["eyes"]]; m = [f["mouth"][0] * W / 1000, f["mouth"][1] * H / 1000]; d = math.dist(*E); mid = np.mean(E, 0)
        if not .03 * W < d < .5 * W or not .45 * d < math.dist(mid, m) < 2.2 * d: continue  # نسب ليست لوجه مواجه: لا نلوي صورة سليمة
        w = f["w"] * W / 1000; F.append({"eyes": E, "mouth": m, "w": min(1.2 * d, max(.45 * d, w or .8 * d)) / 2, "ew": min(.75 * d, max(.25 * d, f["ew"] * W / 1000 or .42 * d)) / 2, "eh": min(.55 * d, max(.10 * d, f["eh"] * H / 1000 or .24 * d)) / 2, "speaks": f["speaks"]})
    config.write_json(k, {"faces": F}); return F


def _pick(a, y, x):
    """قراءة الصورة عند إحداثيات كسرية (خطّي)."""
    h, w = a.shape[:2]; y = np.clip(y, 0, h - 1.001); x = np.clip(x, 0, w - 1.001); i, j = y.astype(np.int32), x.astype(np.int32); v, u = (y - i)[..., None], (x - j)[..., None]
    return (a[i, j] * (1 - u) + a[i, j + 1] * u) * (1 - v) + (a[i + 1, j] * (1 - u) + a[i + 1, j + 1] * u) * v


class Face:
    """وجه واحد: شبكة الإحداثيات حوله، مرتبة على ميله، ومساحة تأثيره."""
    def __init__(s, img, f, seed):
        s.f, s.seed = f, seed; h, w = img.shape[:2]; E = np.array(f["eyes"], float); s.d = d = np.linalg.norm(E[1] - E[0]); s.c = c = E.mean(0); ax = (E[1] - E[0]) / d; ay = np.array([-ax[1], ax[0]]); m = np.array(f["mouth"], float)
        if (m - c) @ ay < 0: ax, ay = -ax, -ay
        s.x0, s.x1 = int(max(0, c[0] - 2.2 * d)), int(min(w, c[0] + 2.2 * d)); s.y0, s.y1 = int(max(0, c[1] - 2.0 * d)), int(min(h, c[1] + 3.9 * d)); Y, X = np.mgrid[s.y0:s.y1, s.x0:s.x1].astype(np.float32); s.X, s.Y = X, Y
        P, Q = X - c[0], Y - c[1]; s.ax, s.ay = ax, ay; s.head = np.exp(-((P / (1.45 * d)) ** 2 + ((Q - .35 * d) / (1.75 * d)) ** 2) ** 2).astype(np.float32); edge = np.minimum.reduce([X - s.x0, s.x1 - 1 - X, Y - s.y0, s.y1 - 1 - Y]); s.edge = np.clip(edge / (.35 * d), 0, 1); s.head *= s.edge
        s.chest = np.exp(-((P / (2.0 * d)) ** 2 + ((Q - 2.8 * d) / (.9 * d)) ** 2)).astype(np.float32) * s.edge
        M, N = X - m[0], Y - m[1]; s.mx, s.my = M * ax[0] + N * ax[1], M * ay[0] + N * ay[1]; s.eye = [((X - e[0]) * ax[0] + (Y - e[1]) * ax[1], (X - e[0]) * ay[0] + (Y - e[1]) * ay[1]) for e in E]
        q = lambda p: img[int(min(h - 1, max(0, p[1]))), int(min(w - 1, max(0, p[0])))]; s.ew, s.eh = f.get("ew", .21 * d) * 1.28, f.get("eh", .12 * d) * 1.24
        mean = lambda p, k=max(2, int(.05 * d)): img[max(0, int(p[1]) - k):int(p[1]) + k + 1, max(0, int(p[0]) - k):int(p[0]) + k + 1].reshape(-1, 3); s.lid = [np.median(mean(e - ay * (s.eh * 1.32 + .04 * d)), 0) if len(mean(e - ay * (s.eh * 1.32 + .04 * d))) else q(e) for e in E]
        s.dark = np.minimum(q(m) * .28, 60) + np.array([24, 4, 6]); r = np.random.default_rng(seed); s.blinks = np.cumsum(r.uniform(2.1, 4.6, 40)) - 1.2

    def draw(s, img, t, k, amt):
        """t الثانية، k شكل الفم، amt انفتاحه بعد التنعيم."""
        d, X, Y = s.d, s.X, s.Y; a = s.seed % 7; dx = .020 * d * math.sin(t * 1.05 + a) + .010 * d * math.sin(t * 2.3 + a); dy = .012 * d * math.sin(t * .85 + a * 2) + .018 * d * amt * math.sin(t * 7); rot = .012 * math.sin(t * .8 + a)
        P, Q = X - s.c[0], Y - s.c[1] - 1.6 * d; hx = (dx - rot * Q) * s.head; hy = (dy + rot * P) * s.head; br = .018 * d * math.sin(t * 1.5 + a) * s.chest; sx, sy = X - hx, Y - hy + br
        near = lambda U, V, a, b: np.exp(-((U / a) ** 2 + (V / b) ** 2) ** 2); mx, my = s.mx - dx, s.my - dy; w = s.f["w"] * ROUND.get(k, 1); op = amt * .50 * s.f["w"] * 1.25; gap = None
        if op > .4:
            pr = np.sqrt(np.clip(1 - (mx / w) ** 2, 0, 1)); top, bot = -op * .22 * pr, op * .95 * pr; low = my > 0; fall = np.where(low, np.clip(1 - (my - bot) / (1.05 * d), 0, 1) ** 1.6, np.clip(1 + (my - top) / (.30 * d), 0, 1) ** 2) * near(mx, np.zeros_like(my), 1.9 * w, 1); shift = np.where(low, bot, top) * fall; sx = sx - shift * s.ay[0]; sy = sy - shift * s.ay[1]; gap = np.clip((my - top) / 1.2, 0, 1) * np.clip((bot - my) / 1.2, 0, 1) * (pr > 0)
        o = _pick(img, sy, sx)
        if gap is not None:
            ins = np.broadcast_to(s.dark, o.shape).copy(); T = np.clip((top + op * .34 - my) / 1.5, 0, 1) * (np.abs(mx) < w * .78) * (op > .16 * s.f["w"]); ins = ins * (1 - T[..., None]) + np.array([232, 224, 212]) * T[..., None]; G = np.clip((my - bot + op * .42) / (op * .3), 0, 1) * (np.abs(mx) < w * .7); ins = ins * (1 - .7 * G[..., None]) + np.array([168, 72, 70]) * .7 * G[..., None]; o = o * (1 - gap[..., None]) + ins * gap[..., None]
        z = min((abs(t - b) for b in s.blinks), default=9); c = max(0., 1 - z / .11)
        if c > 0:
            for (u, v), col in zip(s.eye, s.lid):
                u, v = (u - dx) / s.ew, (v - dy) / s.eh; S = np.sqrt(np.clip(1 - u * u, 0, 1)); lim = S * (2 * c * .96 - 1); R = np.clip((1 - u * u) * 9, 0, 1) * np.clip((v + S) * s.eh / 1.5 + 1, 0, 1); cov = R * np.clip((lim - v) * s.eh / 1.2, 0, 1); shade = col * (1.03 - .12 * np.clip(v + 1, 0, 2))[..., None]; o = o * (1 - cov[..., None]) + shade * cov[..., None]
                ln = R * np.exp(-((v - lim) * s.eh / (.022 * d)) ** 2) * min(1, c * 1.5) * .8; o = o * (1 - ln[..., None]) + col * .14 * ln[..., None]
        return o


def film(path, faces, say, words, secs, out, size, talk=False, move=0, seed=0, fps=24):
    """الصورة ← مقطع. move يختار حركة الكاميرا: اقتراب، ابتعاد، انزلاق."""
    W, H = size; im = Image.open(path).convert("RGB"); r = max(W / im.width, H / im.height) * 1.06; im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS) if abs(r - 1) > .02 else im; r = im.width / Image.open(path).width; base = np.asarray(im, np.float32); h, w = base.shape[:2]
    F = [Face(base, {**f, "eyes": [[x * r, y * r] for x, y in f["eyes"]], "mouth": [z * r for z in f["mouth"]], "w": f["w"] * r}, seed + n * 31) for n, f in enumerate(faces)]; who = next((n for n, f in enumerate(faces) if f.get("speaks")), 0 if len(faces) == 1 else None) if talk else None
    M = film3d.mouths(say, words, secs) if talk else []; n = max(1, round(secs * fps)); A = np.array([OPEN[M[min(len(M) - 1, int(i / fps * film3d.BEAT))]] if M else 0 for i in range(n)]); A = np.convolve(np.pad(A, 2, "edge"), [.1, .2, .4, .2, .1], "valid"); tmp = out.with_suffix(".part.mp4"); base8 = base.astype(np.uint8)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "15", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(tmp)], stdin=subprocess.PIPE); z0 = min(w / W, h / H); fx, fy = np.mean([f.c for f in F], 0) if F else (w / 2, h * .45)
    try:
        for i in range(n):
            t = i / fps; u = t / max(1, secs); e = u * u * (3 - 2 * u); b = base8
            if F:
                b = base8.copy()
                for q, f in enumerate(F): b[f.y0:f.y1, f.x0:f.x1] = np.clip(f.draw(base, t, M[min(len(M) - 1, int(t * film3d.BEAT))] if q == who and M else None, float(A[i]) if q == who else 0.), 0, 255)
            z = z0 * {0: 1 - .10 * e, 1: .90 + .10 * e}.get(move % 4, .93); cw, ch = W * z, H * z; k = {2: e, 3: 1 - e}.get(move % 4, .5); cx = (w - cw) * k + cw / 2 if move % 4 > 1 else w / 2 + (fx - w / 2) * (1 - z / z0) * 4; cy = h / 2 + (fy - h / 2) * .25; cx = min(w - cw / 2, max(cw / 2, cx)); cy = min(h - ch / 2, max(ch / 2, cy))
            p.stdin.write(Image.fromarray(b).resize((W, H), Image.BICUBIC, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)).tobytes())
    finally: p.stdin.close(); bad = p.wait()
    if bad: raise subprocess.CalledProcessError(bad, "ffmpeg")
    tmp.replace(out); return out


def wake(b, V, w, imgs, clip, size, log=lambda m: None):
    """يحيي صور المشاهد التي فيها وجه واضح. ما لا وجه فيه يبقى بحركة الكاميرا."""
    N = {c["id"]: c["name"] for c in b.get("characters") or []}; n = 0; from . import inputs
    for i, s in enumerate(b["scenes"]):
        if s["type"] != "image" or s.get("tell") or s.get("reel") or i not in imgs: continue
        f = w / pathlib.Path(imgs[i]).name; sp = s.get("speaker") or "narrator"; who = "" if sp == "narrator" else N.get(sp, sp); F = find(f, who + (f" ({b['sheet'][:400]})" if who and b.get("sheet") else ""), log)
        if not F: continue
        T = V[i].get("words") or []; secs = round(max(V[i]["dur"] + 1.0, s.get("hold") or 0, 2.6), 1); o = w / f"live_{i}_{zlib.crc32(json.dumps([f.name, s.get('narration'), T, secs, size, who]).encode()):08x}.mp4"
        if not o.exists(): film(f, F, s.get("narration"), T, secs, o, size, bool(who), i, i * 13 + 5)
        clip(s, i, o); n += 1
    return n
