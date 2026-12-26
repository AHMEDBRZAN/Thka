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
HAND = {"rest": ((.80, -2.76, 1.02), (-.30, -.06, 1), (0, -1, -.06), .20), "open": ((.86, -2.22, 1.12), (.22, .80, .55), (-.42, .20, .88), .30),
        "heart": ((.34, -2.02, .98), (-.95, .30, .15), (-.1, .1, -1), .30), "hush": ((.37, -1.31, 1.62), (-.16, 1, .04), (-.35, 0, .93), .4)}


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


# مكتبة الأداء: كل مقطع يبدأ وينتهي بوضعية السكون نفسها، فيتصل أي مقطع بأي مقطع بلا قفزة.
# الاسم: (دخول، ثبات، خروج) بعدد الإطارات. الدخول والخروج 24 في الثانية، والثبات والسكون إطار لكل نبضتين
SEGS = {"idle1": (0, 20, 0), "idle2": (0, 20, 0), "open": (18, 11, 20), "heart": (17, 11, 19), "hush": (20, 13, 21)}
def starts():
    a, out = 1, {}
    for k, v in SEGS.items(): out[k] = a; a += sum(v)
    return out
def ticks(k): i, h, o = SEGS[k]; return [*range(i), *(i + 2 * n for n in range(h)), *(i + 2 * h + n for n in range(o))]
LAST = sum(sum(v) for v in SEGS.values())
EXTRA = {LAST + 1 + j: ("idle1", t) for j, t in enumerate(range(17, 29, 2))}  # الرمشة سريعة، فأوضاعها الوسطى تُرسم ولا تُقدَّر
def jerk(u): u = min(1, max(0, u)); return u * u * u * (10 + u * (6 * u - 15))  # تسارع ثم تباطؤ كحركة الإنسان
def blink(t, *at):
    """الجفن يغلق في ثلاث نبضات ويفتح في خمس."""
    return min([1] + [max(0, min(1, (a - t) / 3.4)) if t < a else max(0, min(1, (t - a - 1) / 5.2)) for a in at]) * .97 + .03


def _at(k, t):
    """الوضعية بعد t نبضة (24 في الثانية) من بداية المقطع."""
    i, h, o = SEGS[k]; T = i + 2 * h + o; u = t / T; s = math.sin(math.pi * u) ** 2; s2 = math.sin(2 * math.pi * u) * math.sin(math.pi * u); p = {**BASE, "LEAN": .06, "BREATH": s, "LID": .93}
    if k.startswith("idle"): d = 1 if k == "idle1" else -1; return {**p, **hands(("rest", "rest", 0), ("rest", "rest", 0)), "YAW": .12 * d * s, "ROL": -.05 * d * s, "PIT": .09 + .035 * s2, "GX": -.04 * d * s, "BRU": .3 + .32 * s, "BRI": .1 + .15 * s, "TW": .22 * d * s, "LEAN": .06 + .10 * s, "LID": .93 * (blink(t, 21) if d > 0 else 1)}
    e = lambda d=0: jerk((t - d) / (i - d)) if t < i else 1 - jerk((t - i - 2 * h) / (o - 2 + d * .5)) if t > i + 2 * h else 1; w = e(); beat = math.sin(math.pi * min(1, max(0, (t - i) / (2 * h)))) ** 2
    if k == "open": g = hands(("rest", "open", e(3)), ("rest", "open", w)); g["LY"] += .07 * beat; g["RY"] += .09 * beat; g["LX"] -= .05 * beat; g["RX"] += .06 * beat; q = {"YAW": .06 * w - .10 * beat, "ROL": .05 * beat, "PIT": .09 - .02 * w + .03 * s2, "BRU": .3 + .5 * w, "BRI": .1 + .2 * w, "TW": .15 * beat, "LEAN": .06 + .14 * w}
    elif k == "heart": g = hands(("rest", "rest", 0), ("rest", "heart", w)); g["RZ"] += .012 * beat; q = {"YAW": -.09 * w, "ROL": .06 * w, "PIT": .09 + .05 * w + .02 * s2, "BRU": .3 + .3 * w, "BRI": .1 + .55 * w, "LEAN": .06 + .16 * w, "SQ": .6 + .2 * w}
    else: g = hands(("rest", "rest", 0), ("rest", "hush", w)); q = {"YAW": -.10 * w, "ROL": .06 * w + .015 * s2, "PIT": .09 + .09 * w, "BRU": .3 + .35 * w, "BRI": .1 + .65 * w, "LEAN": .06 + .80 * w, "GLOW": .12 + .75 * w, "MC": .44 - .10 * w, "MW": .25 - .035 * w, "SQ": .6 - .3 * w}
    return {**p, **g, **q, "LID": .93 * blink(t, int(i * .55))}


_HAIR = {}
def sway(k, t):
    """الشعر يتأخر عن الرأس ثم يلحقه ويهدأ: نابض مخمّد، ساكن في أول المقطع وآخره."""
    if k not in _HAIR:
        T = ticks(k)[-1] + 3; K = 4; N = T * K; P = [_at(k, n / K) for n in range(N)]; at = lambda q: np.array([p[q] for p in P]); X = at("YAW") - .9 * at("ROL") + .10 * at("TW"); Z = at("PIT") - .35 * at("LEAN"); out = []
        for M, rest in ((X, .10 * (at("ROL") - P[0]["ROL"])), (Z, -.05 * (at("PIT") - P[0]["PIT"]))):
            acc = np.gradient(np.gradient(np.convolve(np.pad(M, 6, "edge"), np.ones(13) / 13, "valid"))) * (24 * K) ** 2; x = v = 0; dt = 1 / (24 * K); w = 9.0; R = []
            for n in range(N): v += (-w * w * (x - rest[n]) - .5 * w * v - 1.1 * acc[n]) * dt; x += v * dt; R.append(x * min(1, (N - n) / (12 * K)))
            out.append(np.array(R))
        _HAIR[k] = (K, *out)
    K, X, Z = _HAIR[k]; n = int(t * K); return {"HX": float(np.clip(2.2 * X[n], -.15, .15)), "HZ": float(np.clip(1.6 * Z[n], -.10, .10)), "WIND": .020 * math.sin(math.pi * t / (ticks(k)[-1] + 2)), "WPH": t * .30}
def pose(n):
    """إطار من 1 إلى LAST، ثم أوضاع الرمشة."""
    if n in EXTRA: return {**_at(*EXTRA[n]), **sway(*EXTRA[n])}
    k = [k for k, a in starts().items() if a <= n][-1]; t = ticks(k)[n - starts()[k]]; return {**_at(k, t), **sway(k, t)}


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
        c = mouth_at(p); b = (c[0] - 104, c[1] - 84, c[0] + 104, c[1] + 96); L = draw([({**p, **m, "OPEN": 1}, b, W) for m in SAY.values()], S)
        for k, q in zip(SAY, L): flat(q, p, X + b[0], b[1]).save(out / f"m_{n:03}_{k}.jpg", quality=92)
        box = json.loads(BOX.read_text()) if BOX.exists() else {}; box[str(n)] = list(b); BOX.write_text(json.dumps(box)); print(n, flush=True)


AWAKE = [n for n in [*range(1, sum(SEGS["idle1"]) + 1), *EXTRA] if pose(n)["LID"] < .92]  # السكون الأول بلا رمشة: يُستعمل حين تكون الرمشة قريبة
def eyes(src, out, frames=None, S=2):
    """يعيد رسم منطقة العينين وحدها فوق إطارات مرسومة (تعديل الجفن أو الحاجب لا يستحق رسم الجسم كله)، ويصنع نسخة a_ المفتوحة العين."""
    src, out = pathlib.Path(src), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); BG = room(); X = (WIDE - W) // 2
    for n in frames or range(1, LAST + len(EXTRA) + 1):
        for k in ("b", "a") if n in AWAKE else ("b",):
            if (out / f"{k}_{n:03}.jpg").exists(): continue
            p = pose(n); p["LID"] = .93 if k == "a" else p["LID"]; c = mouth_at(p, (0, .22, .90)); x0, y0 = max(0, c[0] - 280), c[1] - 165; w, h = min(W, c[0] + 280) - x0, 270; a = draw([(p, (x0, y0, x0 + w, y0 + h), W)], S)[0]
            m = Image.new("L", (w, h)); ImageDraw.Draw(m).rectangle((12, 12, w - 13, h - 13), fill=255); b = Image.open(src / f"b_{n:03}.jpg").convert("RGB")
            b.paste(tone(a[..., :3] + (1 - a[..., 3:]) * BG[y0:y0 + h, X + x0:X + x0 + w] + halo(p)[y0:y0 + h, X + x0:X + x0 + w]), (x0, y0), m.filter(ImageFilter.GaussianBlur(5))); b.save(out / f"{k}_{n:03}.jpg", quality=93)
        print(n, flush=True)


def mouth_at(p, at=(0, -.47, .95)):
    """موضع الفم على الشاشة: يكرر حساب الرأس والكاميرا في narrator.cpp."""
    a, b, c, d, e, f = (g(p[k]) for k in ("YAW", "PIT", "ROL") for g in (math.cos, math.sin)); x, y, z = at[0], at[1] + .98, at[2] + .12
    x, y = x * e - y * f, x * f + y * e; y, z = y * c - z * d, y * d + z * c; x, z = x * a + z * b, -x * b + z * a; B = np.array([p["TW"] * .12, p["BREATH"] * .018 - p["LEAN"] * .05, p["LEAN"] * .42]) * 1.35
    q = np.array([x, y - .98, z - .12]) + B - np.array([0, 1.15, 11.4]); F = np.array([0, -2.08, -11.25]); F /= np.linalg.norm(F); R = np.cross(F, [0, 1, 0]); R /= np.linalg.norm(R); U = np.cross(R, F); k = 3.62 / (q @ F); return round((q @ R * k * H + W) / 2), round((H - q @ U * k * H) / 2)


if __name__ == "__main__": main(sys.argv[1], [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else range(1, LAST + len(EXTRA) + 1), int(sys.argv[3]) if len(sys.argv) > 3 else 4)
