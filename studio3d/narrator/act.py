"""أداء الراوي وغرفته. يرسم إطارات الجسم b_ ومربعات الفم m_ التي يركّبها الاستوديو مع الكلام.
g++ -Ofast -march=native -fopenmp narrator.cpp -o /tmp/narr ; python act.py out [أرقام الإطارات] ; الإطار نحو دقيقة على معالجين. لا يحتاج Blender ولا كرت شاشة."""
import json, math, os, pathlib, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
KEYS = "YAW PIT ROL LEAN TW GX GY LID BRU BRI MW MU MD MC OPEN LX LY LZ LFX LFY LFZ LNX LNY LNZ RX RY RZ RFX RFY RFZ RNX RNY RNZ CURL_L CURL_R GLOW SQ BREATH BOOK POINT_R HX HZ WIND WPH".split()
BASE = dict(YAW=0, PIT=.09, ROL=0, LEAN=0, TW=0, GX=0, GY=-.03, LID=.93, BRU=.3, BRI=.1, MW=.25, MU=0, MD=0, MC=.44, OPEN=0, CURL_L=.25, CURL_R=.25, GLOW=.12, SQ=.6, BREATH=0, BOOK=0, POINT_R=0, HX=0, HZ=0, WIND=0, WPH=0)
W, H = 864, 1536; WIDE = 2732  # المقاس الطولي هو وسط المشهد العريض نفسه
SAY = {"A": dict(MW=.185, MU=.045, MD=.150, MC=.14), "E": dict(MW=.225, MU=.035, MD=.070, MC=.24), "O": dict(MW=.105, MU=.052, MD=.092, MC=0), "S": dict(MW=.190, MU=.026, MD=.034, MC=.20)}
# أوضاع الكفين: الرسغ، اتجاه الأصابع، باطن الكف، انثناء الأصابع. تُكتب لليمين وتُعكس لليسار
HAND = {"rest": ((.80, -2.80, 1.05), (-.25, -.15, 1), (0, -1, 0), .25), "open": ((.93, -2.20, 1.15), (.35, .75, .55), (-.35, .25, .9), .32), "wide": ((1.10, -2.05, 1.05), (.55, .70, .45), (-.35, .35, .85), .22), "near": ((.52, -2.10, 1.35), (-.25, .85, .45), (-.95, .1, .35), .38),
        "heart": ((.34, -2.02, .98), (-.95, .30, .15), (-.1, .1, -1), .30), "up": ((.92, -1.62, 1.05), (.10, 1, .10), (-.45, .0, .9), .22), "hush": ((.32, -1.30, 1.62), (-.16, 1, .04), (-.9, 0, -.45), .4), "page": ((.62, -2.70, 1.25), (-.55, -.05, .85), (0, -1, .1), .30)}


def hands(l, r):
    """يمزج وضعين لكل كف: (من، إلى، النسبة)."""
    out = {}
    for s, (a, b, u) in (("L", l), ("R", r)):
        A, B = HAND[a], HAND[b]; u = u * u * (3 - 2 * u); sg = -1 if s == "L" else 1; arc = .10 * math.sin(math.pi * u)
        for k, i in (("", 0), ("F", 1), ("N", 2)):
            for n, ax in enumerate("XYZ"): out[s + k + ax] = (A[i][n] + (B[i][n] - A[i][n]) * u) * (sg if ax == "X" else 1) + (arc if k == "" and ax == "Z" else 0)
        out["CURL_" + s] = A[3] + (B[3] - A[3]) * u
        if s == "R": out["POINT_R"] = (a == "hush") * (1 - u) + (b == "hush") * u
    return out


def track(T, f):
    i = max(n for n in range(len(T)) if T[n][0] <= f); a = T[i]; b = T[min(i + 1, len(T) - 1)]; return a[1], b[1], 0 if a is b else (f - a[0]) / (b[0] - a[0])
def wave(f, L, *K):
    """منحنى ناعم يمر بقيم متباعدة بالتساوي ويعود إلى أوله."""
    n = len(K); x = f / L * n; i = int(x) % n; u = x - int(x); p, a, b, q = (K[(i + d) % n] for d in (-1, 0, 1, 2)); return a + .5 * u * (b - p + u * (2 * p - 5 * a + 4 * b - q + u * (3 * (a - b) + q - p)))
def blink(f, *at): return min([1] + [{0: .06, -1: .45, 1: .5}.get(f - a, 1) for a in at])


TALK, DEEP = 40, 24  # حلقة الحديث، ثم حلقة السرّ
def _pose(n):
    """إطار من 1 إلى 64. كل حلقة تعود إلى أولها."""
    if n <= TALK:
        f = n - 1; L = TALK; g = hands(track([(0, "rest"), (5, "rest"), (10, "open"), (16, "wide"), (21, "open"), (26, "rest"), (40, "rest")], f), track([(0, "rest"), (4, "rest"), (9, "open"), (15, "wide"), (21, "near"), (25, "heart"), (31, "heart"), (37, "rest"), (40, "rest")], f)); b = blink(f, 7, 29)
        return {**BASE, **g, "YAW": wave(f, L, 0, .15, .03, -.15, -.04), "PIT": wave(f, L, .09, .14, .06, .12, .07, .13), "ROL": wave(f, L, .02, -.07, .01, .08, .02), "GX": wave(f, L, 0, -.05, 0, .06, 0), "LID": .93 * b, "BRU": wave(f, L, .25, .75, .35, .15, .6), "BRI": wave(f, L, .1, .3, .1, .4, .1), "BREATH": wave(f, L, 0, 1, 0, 1), "TW": wave(f, L, 0, .25, 0, -.25), "LEAN": wave(f, L, .05, .2, .1, .15)}
    f = n - 1 - TALK; L = DEEP; g = hands(track([(0, "page"), (24, "page")], f), track([(0, "page"), (3, "page"), (9, "hush"), (16, "hush"), (21, "page"), (24, "page")], f)); b = blink(f, 4, 19)
    return {**BASE, **g, "YAW": wave(f, L, -.05, -.12, -.10, .02), "PIT": wave(f, L, .17, .20, .15, .19), "ROL": wave(f, L, .03, .07, .06, .01), "LID": (.90 + wave(f, L, 0, .05, .06, 0)) * b, "BRU": wave(f, L, .15, .7, .8, .3), "BRI": wave(f, L, .7, .9, .8, .6), "LEAN": wave(f, L, .75, .95, .95, .8), "BREATH": wave(f, L, 0, 1), "GLOW": wave(f, L, .75, .95, .85, .9), "MC": .34, "MW": .21, "SQ": .25, "TW": wave(f, L, 0, .2)}


_HAIR = {}
def sway(n):
    """الشعر يتأخر عن الرأس ثم يلحقه ويهدأ: نابض مخمّد يُحسب على الحلقة كلها حتى تعود إلى أولها بلا قفزة."""
    a, L = (1, TALK) if n <= TALK else (TALK + 1, DEEP)
    if a not in _HAIR:
        T = [_pose(a + i) for i in range(L)]; K = 8; N = L * K; at = lambda k: np.array([np.interp(np.arange(N) / K, np.arange(L + 1), [p[k] for p in T] + [T[0][k]])])[0]
        X = at("YAW") * 1.0 + at("ROL") * -.9 + at("TW") * .10; Z = at("PIT") * 1.0 - at("LEAN") * .35; out = []
        for M, rest in ((X, at("ROL") * .10), (Z, at("PIT") * -.05)):
            M = np.convolve(np.tile(M, 3), np.ones(9) / 9, "same")[N:2 * N]; acc = np.roll(M, -1) + np.roll(M, 1) - 2 * M; x = v = 0; dt = 1 / (12 * K); w = 9.5; R = []
            for i in range(N * 5): v += (-w * w * (x - rest[i % N]) - 2 * .22 * w * v - 1.15 * acc[i % N] / dt ** 2) * dt; x += v * dt; R.append(x)
            out.append(np.array(R[-N:])[::K])
        _HAIR[a] = out
    X, Z = _HAIR[a]; return {"HX": float(np.clip(3 * X[n - a], -.16, .16)), "HZ": float(np.clip(2.4 * Z[n - a], -.10, .10)), "WIND": .022, "WPH": 2 * math.pi * 2 * (n - a) / L}
def pose(n): return {**_pose(n), **sway(n)}


def draw(jobs, S, exe="/tmp/narr"):
    """[(معاملات، قص)] ← صور خطية بأربع قنوات."""
    t = pathlib.Path(os.environ.get("TMPDIR", "/tmp")); s = "".join(f"{t}/nr{os.getpid()}_{i}.bin {w} {H} {' '.join(map(str, c))} {S} " + " ".join(f"{p[k]:.5f}" for k in KEYS) + "\n" for i, (p, c, w) in enumerate(jobs))
    subprocess.run([exe], input=s, text=True, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); out = []
    for i, (_, c, _) in enumerate(jobs): f = t / f"nr{os.getpid()}_{i}.bin"; out.append(np.fromfile(f, "f4").reshape(c[3] - c[1], c[2] - c[0], 4)); f.unlink()
    return out


def room():
    """غرفة الحكايات ليلاً، مضبّبة خلفه: رفوف كتب، نافذة وهلال، وحبل أضواء. بالضوء الخطي."""
    R = random.Random(7); im = Image.new("RGB", (WIDE, H), (17, 13, 34)); d = ImageDraw.Draw(im); y = np.linspace(0, 1, H)[:, None, None]
    for x0, x1 in ((-40, 760), (1985, WIDE + 40)):  # رفّان على الجانبين
        d.rectangle((x0, 0, x1, H), fill=(30, 18, 26))
        for r in range(7):
            b = 150 + r * 196; d.rectangle((x0, b, x1, b + 22), fill=(74, 44, 34)); x = x0 + 14
            while x < x1 - 30:
                w = R.randint(20, 46); h = R.randint(104, 162); c = R.choice([(120, 52, 48), (58, 74, 112), (150, 104, 48), (66, 96, 78), (108, 66, 112), (164, 132, 92), (54, 46, 86)])
                if R.random() < .10: x += R.randint(40, 90); continue
                d.rectangle((x, b - h, x + w - 3, b), fill=c); d.rectangle((x + 4, b - h + 18, x + w - 7, b - h + 25), fill=tuple(min(255, q + 60) for q in c)); x += w
    X0, X1, Y0, Y1 = 1395, 1850, 60, 760; sky = np.asarray(im).copy(); g = np.linspace(0, 1, Y1 - Y0)[:, None, None]; sky[Y0:Y1, X0:X1] = np.array([30, 38, 92]) * (1 - g) + np.array([92, 84, 150]) * g; im = Image.fromarray(sky); d = ImageDraw.Draw(im)
    for _ in range(46): x, q, r = R.randint(X0, X1), R.randint(Y0, Y1), R.choice([2, 2, 3, 4]); d.ellipse((x - r, q - r, x + r, q + r), fill=(255, 246, 220))
    d.ellipse((1690, 150, 1800, 260), fill=(255, 238, 190)); d.ellipse((1662, 136, 1766, 240), fill=(40, 47, 102))
    for x in (X0, (X0 + X1) // 2, X1): d.rectangle((x - 11, Y0, x + 11, Y1), fill=(70, 44, 40))
    for q in (Y0, (Y0 + Y1) // 2, Y1): d.rectangle((X0, q - 11, X1, q + 11), fill=(70, 44, 40))
    a = (np.asarray(im.filter(ImageFilter.GaussianBlur(11)), "f4") / 255) ** 2.2; x = np.arange(WIDE)[None, :, None]; yy = np.arange(H)[:, None, None]
    lamp = np.exp(-(((x - 965) / 620.) ** 2 + ((yy - 1130) / 560.) ** 2)); a = a * (.42 + 1.7 * lamp * np.array([1.25, .86, .52], "f4")) + lamp * np.array([.050, .024, .008], "f4"); a *= 1 - .35 * np.exp(-(((x - WIDE / 2) / 330.) ** 2 + ((yy - 520) / 420.) ** 2)); moon = np.exp(-(((x - 1735) / 150.) ** 2 + ((yy - 205) / 150.) ** 2)); a += moon * np.array([.05, .045, .06], "f4")
    b = Image.new("RGB", (WIDE, H)); d = ImageDraw.Draw(b)  # أضواء صغيرة خارج التركيز
    for i in range(23): x9 = 40 + i * 122; q = 46 + 58 * math.sin(math.pi * ((i % 6) / 6)) + R.randint(-8, 8); r = 19; d.ellipse((x9 - r, q - r, x9 + r, q + r), fill=(150, 92, 34))
    return a.astype("f4") + ((np.asarray(b.filter(ImageFilter.GaussianBlur(3)), "f4") / 255) ** 2.2) * .9


def halo(p):
    """وهج الفانوس، ووهج الكتاب حين يبدأ السر. ثابت المكان، فيُضاف فوق كل إطار."""
    x = np.arange(WIDE, dtype="f4")[None, :, None]; y = np.arange(H, dtype="f4")[:, None, None]; g = lambda cx, cy, r: np.exp(-np.sqrt((x - cx) ** 2 + (y - cy) ** 2 + 60) / r)
    return g(954, 1212, 74) * np.array([.62, .30, .085], "f4") + np.exp(-(((x - WIDE / 2) / 300.) ** 2 + ((y - 1240) / 190.) ** 2)) * np.array([.26, .165, .06], "f4") * p["GLOW"]


def tone(c): l = (c * np.array([.25, .65, .1], "f4")).sum(-1, keepdims=True); c = np.maximum(l + (c - l) * .88, 0); c = (c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14); return Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255 + .5).astype("u1"))


def main(out, frames, S=4):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); BG = room(); X = (WIDE - W) // 2; BOX = out / "box.json"
    def flat(a, p, x, y): h, w = a.shape[:2]; return tone(a[..., :3] + (1 - a[..., 3:]) * BG[y:y + h, x:x + w] + halo(p)[y:y + h, x:x + w])
    if not (out / "wide.jpg").exists(): p = pose(1); flat(draw([(p, (0, 0, WIDE, H), WIDE)], S)[0], p, 0, 0).save(out / "wide.jpg", quality=90)
    for n in frames:
        if (out / f"m_{n:03}_S.jpg").exists(): continue
        p = pose(n); y0 = 150; a = draw([(p, (0, y0, W, 1170), W)], S)[0]; low = draw([(p, (0, 1130, W, H), W)], max(1, S - 1))[0]; k = np.linspace(0, 1, 40, dtype="f4")[:, None, None]; full = np.zeros((H, W, 4), "f4"); full[y0:1170] = a; full[1170:] = low[40:]; full[1130:1170] = full[1130:1170] * (1 - k) + low[:40] * k; flat(full, p, X, 0).save(out / f"b_{n:03}.jpg", quality=91)
        c = mouth_at(p); b = (c[0] - 92, c[1] - 74, c[0] + 92, c[1] + 86); L = draw([({**p, **m, "OPEN": 1}, b, W) for m in SAY.values()], S + 2)
        for k, q in zip(SAY, L): flat(q, p, X + b[0], b[1]).save(out / f"m_{n:03}_{k}.jpg", quality=92)
        box = json.loads(BOX.read_text()) if BOX.exists() else {}; box[str(n)] = list(b); BOX.write_text(json.dumps(box)); print(n, flush=True)


def mouth_at(p):
    """موضع الفم على الشاشة: يكرر حساب الرأس والكاميرا في narrator.cpp."""
    a, b, c, d, e, f = (g(p[k]) for k in ("YAW", "PIT", "ROL") for g in (math.cos, math.sin)); x, y, z = 0, -.47 + .98, .95 + .12
    x, y = x * e - y * f, x * f + y * e; y, z = y * c - z * d, y * d + z * c; x, z = x * a + z * b, -x * b + z * a; B = np.array([p["TW"] * .12, p["BREATH"] * .018 - p["LEAN"] * .05, p["LEAN"] * .42]) * 1.35
    q = np.array([x, y - .98, z - .12]) + B - np.array([0, 1.15, 11.4]); F = np.array([0, -2.08, -11.25]); F /= np.linalg.norm(F); R = np.cross(F, [0, 1, 0]); R /= np.linalg.norm(R); U = np.cross(R, F); k = 3.62 / (q @ F); return round((q @ R * k * H + W) / 2), round((H - q @ U * k * H) / 2)


if __name__ == "__main__": main(sys.argv[1], [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else range(1, TALK + DEEP + 1), int(sys.argv[3]) if len(sys.argv) > 3 else 4)
