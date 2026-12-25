"""موسيقى ومؤثرات تُولَّد بالكود (ملكك، بلا حقوق لأحد)، ثم مكساج بمستوى يوتيوب ‎-14 LUFS."""
from __future__ import annotations
import json, pathlib, re, subprocess, wave, zlib
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from .voice import SR, decode

T = lambda d: np.arange(int(SR * d)) / SR
hz = lambda k: 440 * 2 ** ((k - 69) / 12)
def flt(x, a, b=None, kind="bandpass"): return sosfilt(butter(2, [a, b] if kind == "bandpass" else a, kind, fs=SR, output="sos"), x)

MOODS = {  # سرعة، سلم، تتابع، كثافة النبض، سطوع
    "mystery": (84, [0, 2, 3, 5, 7, 8, 11], [0, 5, 3, 4], .35, 900), "epic": (104, [0, 2, 3, 5, 7, 8, 10], [0, 5, 2, 6], .9, 1700),
    "happy": (116, [0, 2, 4, 5, 7, 9, 11], [0, 4, 5, 3], .7, 2200), "calm": (76, [0, 2, 4, 5, 7, 9, 11], [0, 3, 5, 4], .15, 1200),
    "sad": (68, [0, 2, 3, 5, 7, 8, 10], [0, 5, 3, 4], .0, 800), "tense": (96, [0, 1, 3, 5, 7, 8, 11], [0, 1, 0, 5], .6, 800),
    "wonder": (92, [0, 2, 4, 6, 7, 9, 11], [0, 1, 4, 0], .3, 2000), "action": (132, [0, 2, 3, 5, 7, 8, 10], [0, 6, 5, 4], 1., 1800),
    "oriental": (90, [0, 1, 4, 5, 7, 8, 10], [0, 1, 0, 6], .6, 1400)}


def _pad(ks, d, lp, rng):
    t = T(d); x = np.zeros(len(t))
    for k in ks:
        for q in (-.004, .0035): x += 2 * ((hz(k) * (1 + q) * t + rng.random()) % 1) - 1
    a = min(.9, d / 3); return flt(x, lp, kind="lowpass") * np.minimum(1, t / a) * np.minimum(1, (d - t) / a) / len(ks)


def _pluck(k, d=1.3):
    t = T(d); f = hz(k); return sum(np.sin(2 * np.pi * f * n * t) * np.exp(-t * (2.6 + n * 2.2)) / n ** 1.2 for n in range(1, 6)) * np.minimum(1, t / .003)


def key(seed):
    """درجة مقام الموسيقى: عليها تُضبط المؤثرات فلا تتنافر معها."""
    return 50 + int(np.random.default_rng(seed).integers(-4, 4))


# ناعم ومضبوط على المقام: طريقة Resolui motion-sound
TONAL = ("pop", "tick", "whoosh", "bell", "success")
PENTA = {True: (0, 2, 4, 7, 9), False: (0, 3, 5, 7, 10)}
def soft(n, i, mood, seed):
    """صوت الظهور والنقر والجرس والنجاح والانتقال. كل ظهور جديد في المشهد أعلى درجة من سابقه."""
    from . import softkit as k
    sc = PENTA[MOODS.get(mood, MOODS["mystery"])[1][2] == 4 and mood != "oriental"]; r = key(seed) + 12; f = lambda j: hz(r + sc[j % 5] + 12 * (j // 5)); k.seed(seed + i)
    def lay(*q):
        o = np.zeros(int(SR * max(a + len(x) / SR for x, _, a in q)) + 1)
        for x, g, a in q: x = (x.mean(1) if x.ndim > 1 else x) * np.minimum(1, np.arange(len(x))[::-1] / (SR * .05)); j = int(a * SR); o[j:j + len(x)] += x * g
        return o
    if n == "pop": return lay((k.pop(f(i % 8 + 2)), .5, 0), (k.detent(f(i % 8 + 2)), .32, 0), (k.bell(f(i % 8 + 7), .9), .07, .03))
    if n == "tick": return lay((k.detent(f(i % 5 + 5), dur=.25), .4, 0))
    if n == "whoosh": return lay((k.whoosh(.6, 380, 2600, .72), .5, 0))
    if n == "bell": return lay((k.chord([f(0), f(2), f(3)], 2.6), .34, 0), (k.bloom(f(0) / 2, 2.4), .22, 0), (k.bell(f(7), 1.6), .06, .12))
    if n == "success": return lay(*[(k.detent(f(j + 2)), .28, j * .11) for j in range(3)], (k.chord([f(5), f(7), f(8)], 2.), .34, .33), (k.tock(f(0)), .3, .33))
    return None


def music(mood, dur, seed=0, arc=None):
    bpm, scale, prog, drum, lp = MOODS.get(mood, MOODS["mystery"]); rng = np.random.default_rng(seed); beat = 60 / bpm; bar = beat * 4; N = int(SR * (dur + 3)); out = np.zeros((N, 2)); root = 50 + int(rng.integers(-4, 4))
    deg = lambda i: root + scale[i % 7] + 12 * (i // 7)
    def add(x, t, g, p=0.):
        i = int(t * SR); x = x[:max(0, N - i)]
        if len(x): out[i:i + len(x), 0] += x * g * np.cos((p + 1) * np.pi / 4); out[i:i + len(x), 1] += x * g * np.sin((p + 1) * np.pi / 4)
    pl = {}; pat = rng.permutation([0, 2, 4, 7, 4, 2, 9, 7])[:8]; mot = rng.integers(0, 7, 4); n = int(np.ceil(dur / bar))
    for b in range(n):
        c = prog[b % len(prog)]; t0 = b * bar; lv = np.interp((b + .5) / n, [0, .15, .55, .8, 1], arc or [.55, .7, .85, 1, .6])
        add(_pad([deg(c) - 12, deg(c + 2), deg(c + 4), deg(c + 6) if mood in ("wonder", "mystery") else deg(c + 7)], bar + .9, lp * (.7 + .5 * lv), rng), t0, .17 * lv)
        add(_pluck(deg(c) - 24, 1.8), t0, .26 * lv)
        if b >= 1:
            for i in range(8):
                if rng.random() > .25 + .3 * (1 - lv): k = deg(c + int(pat[i])); pl.setdefault(k, _pluck(k)); add(pl[k], t0 + i * beat / 2, .10 * lv, .5 * (-1) ** i)
        if b % 4 >= 2 and b >= 2:
            for i, m in enumerate(mot): k = deg(c + int(m) + 7); add(_pluck(k, 2), t0 + i * beat, .085 * lv, -.2)
        if drum and b >= 2:
            for i in range(4):
                t = T(.35)
                if i % 2 == 0: add(np.sin(2 * np.pi * (50 * t + 5 * (1 - np.exp(-t / .035)))) * np.exp(-t / .11), t0 + i * beat, .34 * drum * lv)
                else: add(flt(rng.normal(size=int(SR * .2)), 900, 5000) * np.exp(-T(.2) / .045), t0 + i * beat, .10 * drum * lv)
                if drum > .5: add(flt(rng.normal(size=int(SR * .06)), 6000, 12000) * np.exp(-T(.06) / .012), t0 + (i + .5) * beat, .06 * drum * lv, .3)
    ir = rng.normal(size=(int(SR * 1.8), 2)) * np.exp(-T(1.8) / .45)[:, None]; ir /= np.sqrt((ir ** 2).sum(0)); w = np.stack([fftconvolve(out[:, j], ir[:, j])[:N] for j in (0, 1)], 1)
    out = (out + .22 * w)[:int(SR * dur)]; f = min(2.5, dur / 4); t = T(dur)[:len(out)]; out *= (np.minimum(1, t / .4) * np.minimum(1, (dur - t) / f))[:, None]; return out / max(1e-6, np.sqrt((out ** 2).mean())) * .11, beat


def _sfx(n, rng):
    nz = lambda d: rng.normal(size=int(SR * d)); s = np.sin; e = np.exp; p2 = 2 * np.pi
    if n == "whoosh": t = T(.55); return flt(nz(.55), 350, 4200) * s(np.pi * t / .55) ** 2 * .5
    if n == "pop": t = T(.14); return s(p2 * (420 * t + 900 * t * t)) * e(-t / .03) * .6
    if n == "hit": t = T(1.2); return np.tanh(2 * (s(p2 * (52 * t + 5 * (1 - e(-t / .04)))) * e(-t / .22) + flt(nz(1.2), 80, 1800) * e(-t / .05) * .6)) * .8
    if n == "knock":
        t = T(.4); k = s(p2 * (118 * t + 2.2 * (1 - e(-t / .012)))) * e(-t / .055) + .5 * flt(nz(.4), 300, 2600) * e(-t / .012); o = np.zeros(int(SR * 1.3))
        for i in range(3): a = int(i * .42 * SR); o[a:a + len(k)] += k[:len(o) - a]
        return o * .8
    if n == "door": t = T(.9); f = np.interp(t / .9, [0, .3, .6, 1], [210, 330, 250, 390]); ph = np.cumsum(f) / SR; g = np.maximum(0, s(p2 * np.cumsum(np.interp(t / .9, [0, .5, 1], [22, 38, 26])) / SR)) ** 6; return flt((2 * (ph % 1) - 1) * g, 350, 2600) * 1.2
    if n == "thunder": t = T(3); return np.tanh(3 * flt(nz(3), 40, 260) * (e(-t / .9) + .6 * e(-((t - .8) / .3) ** 2))) * .7
    if n == "bell": t = T(3); return sum(g * s(p2 * f * t) * e(-t / q) for f, g, q in ((523, 1, 1), (1046, .5, .7), (1568, .3, .4))) * .3
    if n == "magic": o = np.zeros(int(SR * 1.8)); [o.__setitem__(slice(int(i * .07 * SR), int(i * .07 * SR) + int(SR * .9)), o[int(i * .07 * SR):int(i * .07 * SR) + int(SR * .9)] + (lambda t: s(p2 * hz(74 + [0, 4, 7, 11, 12, 16, 19, 23][i]) * t) * e(-t / .25))(T(.9)) * .22) for i in range(8)]; return o
    if n == "splash": t = T(.9); return flt(nz(.9), 500, 5000) * e(-t / .2) * .5
    if n == "sword": t = T(.7); return (sum(s(p2 * f * t) for f in (2100, 3170, 4630)) / 3 * e(-t / .18) + flt(nz(.7), 3000, 9000) * e(-t / .03)) * .35
    if n == "tick": t = T(.06); return s(p2 * 1900 * t) * e(-t / .005) * .5
    if n == "type": o = np.zeros(int(SR * 1.2)); k = flt(nz(.03), 1500, 7000) * e(-T(.03) / .006); [o.__setitem__(slice(a, a + len(k)), o[a:a + len(k)] + k * .5) for a in (int(i * .13 * SR + rng.random() * 1500) for i in range(8))]; return o
    if n == "heartbeat": o = np.zeros(int(SR * 1.8)); t = T(.4); k = s(p2 * (46 * t + 2 * (1 - e(-t / .03)))) * e(-t / .09); [o.__setitem__(slice(int(a * SR), int(a * SR) + len(k)), o[int(a * SR):int(a * SR) + len(k)] + k) for a in (0, .25, 1, 1.25)]; return o
    if n == "riser": t = T(1.6); return flt(nz(1.6), 600, 6000) * (t / 1.6) ** 3 * .5 + s(p2 * (200 * t + 260 * t * t)) * (t / 1.6) ** 2 * .12
    if n == "success": return np.concatenate([_note(k, .13) for k in (72, 76, 79)] + [_note(84, .7)]) * .35
    if n == "fail": return np.concatenate([_note(k, .2) for k in (67, 63)] + [_note(58, .7)]) * .35
    if n == "roar": t = T(1.3); return np.tanh(2.5 * flt((2 * ((70 + 20 * s(p2 * 1.2 * t)) * t % 1) - 1) + nz(1.3) * .7, 90, 1100) * s(np.pi * t / 1.3) ** .7) * .55
    if n == "step": t = T(.22); return (flt(nz(.22), 90, 520) * e(-t / .035) * 1.2 + flt(nz(.22), 1200, 4200) * e(-t / .012) * .16) * .55
    if n == "gallop":  # أربع حوافر لكل خطوة: ثلاث متتابعة ثم وقفة، تقترب ثم تبتعد
        o = np.zeros(int(SR * 3.2)); u = T(.12); a = 0.
        while a < 2.9:
            for j, g in ((0, 1.), (.095, .8), (.19, .95)):
                k = int((a + j + rng.random() * .008) * SR); h = (s(p2 * (170 - 40 * g) * u) * e(-u / .018) + flt(rng.normal(size=len(u)), 500, 2600) * e(-u / .009) * .55) * g * (.35 + .65 * s(np.pi * min(1, (a + .25) / 3.1))); o[k:k + len(u)] += h[:len(o) - k]
            a += .40
        return o * .75
    if n == "train":  # أربع دقات بخار لكل دورة
        t = T(4.2); g = np.zeros(len(t)); k = 0.
        while k < 4: j = int(k * SR); u = T(.16); g[j:j + len(u)] += (np.exp(-u / .05) * (1.25 if round(k / .21) % 4 == 0 else .8))[:len(g) - j]; k += .21
        return flt(rng.normal(size=len(t)), 160, 1500) * g * np.minimum(1, t / .5) * np.minimum(1, (4.2 - t) / .9) * .5
    if n == "glass": t = T(1.1); return flt(nz(1.1), 3000, 14000) * np.exp(-t * 9) * .5 + sum(s(p2 * f * t) * np.exp(-t * r) for f, r in ((2900, 7), (4300, 10), (6100, 13))) * .12
    if n == "gear": t = T(1.4); return flt(nz(1.4), 1500, 7000) * np.exp(-((t * 9) % 1) * 11) * np.minimum(1, (1.4 - t) / .3) * .5
    if n == "stone": t = T(1.8); return flt(nz(1.8), 60, 520) * np.sin(np.pi * t / 1.8) * (.7 + .3 * s(p2 * 13 * t)) * .7
    if n == "paper": t = T(.5); return flt(nz(.5), 1800, 9000) * np.sin(np.pi * t / .5) ** 2 * (.6 + .4 * s(p2 * 21 * t)) * .32
    if n == "shutter": t = T(.3); return flt(nz(.3), 1500, 9000) * (np.exp(-t * 90) + .8 * np.where(t > .11, np.exp(-(t - .11) * 70), 0)) * .6
    if n == "marker": t = T(.55); return flt(nz(.55), 2200, 6500) * np.sin(np.pi * t / .55) * (.75 + .25 * s(p2 * 9 * t)) * .22
    if n == "glitch": t = T(.45); return np.sign(s(p2 * 180 * (1 + np.floor(t * 28) % 5) * t)) * ((np.floor(t * 40) % 3) > 0) * np.minimum(1, (.45 - t) / .05) * .12
    if n == "shimmer": t = T(1.6); return sum(s(p2 * f * t + i) * np.exp(-np.maximum(0, t - i * .09) * 3.2) * (t > i * .09) for i, f in enumerate((2093, 2637, 3136, 3951, 4699))) * np.minimum(1, (1.6 - t) / .3) * .05
    if n == "whistle":
        t = T(1.5); return sum(np.sin(2 * np.pi * f * (1 + .004 * np.sin(2 * np.pi * 6 * t)) * t) for f in (587, 698, 880)) * np.minimum(1, t / .08) * np.minimum(1, (1.5 - t) / .5) * .09
    return None
def _note(k, d): t = T(d); return (np.sin(2 * np.pi * hz(k) * t) + .3 * np.sin(4 * np.pi * hz(k) * t)) * np.minimum(1, t / .004) * np.exp(-t / (d * .6))
SFX = "whoosh pop hit knock door thunder bell magic splash sword tick type heartbeat riser success fail roar step train whistle gallop glass gear stone paper shutter marker glitch shimmer".split()


def ambience(kind, d, rng):
    n = rng.normal(size=int(SR * d)); t = T(d)
    if kind == "rain": return flt(n, 900, 9000) * .05
    if kind == "wind": return flt(n, 120, 520) * (.6 + .4 * np.sin(2 * np.pi * .13 * t)) * .11
    if kind == "sea": return flt(n, 200, 2200) * (.35 + .65 * np.sin(2 * np.pi * .11 * t) ** 2) * .07
    if kind == "fire": return (flt(n, 100, 700) * .03 + flt(n * (rng.random(len(n)) > .9994), 800, 6000) * 1.1)
    if kind == "night": return np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 17 * t) > .3) * (np.sin(2 * np.pi * .55 * t) > 0) * .007
    if kind == "city": return flt(n, 60, 420) * .05
    return np.zeros(len(n))


def beats(path):
    """إيقاع موسيقاك: librosa إن وُجدت، وإلا كاشف بسيط."""
    x = decode(path)[:SR * 240]
    try:
        import librosa
        y = librosa.resample(x, orig_sr=SR, target_sr=22050); _, f = librosa.beat.beat_track(y=y, sr=22050); return [float(v) for v in librosa.frames_to_time(f, sr=22050)], "librosa"
    except Exception: pass
    h = SR // 100; n = len(x) // h; e = np.log1p(60 * np.sqrt((flt(x, 30, 200)[:n * h].reshape(n, h) ** 2).mean(1))); o = np.maximum(0, np.diff(e, prepend=e[0])); o -= o.mean()
    ac = np.correlate(o, o, "full")[n - 1:]; L = 35 + int(np.argmax(ac[35:100])); ph = int(np.argmax([o[k::L].sum() for k in range(L)])); return [(ph + i * L) / 100 for i in range((n - ph) // L)], "داخلي"


def mix(film, voices, out, *, mood="mystery", track=None, steps=(), seed=0, music_db=0., log=print):
    dur = film["dur"]; N = int(SR * dur); V, M, X = np.zeros((N, 2)), np.zeros((N, 2)), np.zeros((N, 2)); rng = np.random.default_rng(seed)
    def put(b, x, t, g=1., p=0.):
        i = int(t * SR)
        if x is None or i >= N or i < 0: return
        x = x[:N - i]; b[i:i + len(x), 0] += x * g * np.cos((p + 1) * np.pi / 4) * 1.41; b[i:i + len(x), 1] += x * g * np.sin((p + 1) * np.pi / 4) * 1.41
    for v in voices:
        if v.get("file"):
            x = decode(v["file"]); r = np.sqrt((x[np.abs(x) > .01] ** 2).mean()) if (np.abs(x) > .01).any() else 1; put(V, flt(x, 70, kind="highpass") * min(8, .16 / max(r, 1e-3)), v["start"])
    if track:
        m = decode(track); reps = int(np.ceil(N / max(1, len(m)))); m = np.tile(m, reps)[:N]; m = m / max(1e-4, np.sqrt((m ** 2).mean())) * .10; f = int(SR * 2); m[:f] *= np.linspace(0, 1, f)[:len(m)]; m[-f:] *= np.linspace(1, 0, f)[-len(m):]; M += m[:, None]
    elif mood != "none": m, _ = music(mood, dur, seed); M[:len(m)] += m[:N]
    from . import sounds
    cache = {}; kit = sounds.Kit(log)
    def fx(n, find=""):
        k = (n, find)
        if k not in cache: r = kit.hit(n, find); cache[k] = r if r is not None else _sfx(n, rng) if n else None
        return cache[k]
    near = -9.
    for s in film["scenes"]:
        up = 0
        for q in sorted(s.get("sfx", []), key=lambda q: q["a"]):
            n9 = q["name"]; t9 = s["start"] + q["a"]; g9 = q.get("gain", .55) * (.55 if t9 - near < .08 else 1); near = t9  # صوتان متلاصقان: الثاني أخفض
            if n9 in TONAL and not q.get("find"):
                k = (n9, up, "~"); up += n9 in ("pop", "tick")
                if k not in cache: cache[k] = soft(n9, k[1], mood, seed)
                put(X, cache[k], t9, g9)
            else: put(X, fx(n9, q.get("find", "")), t9, g9)
        am = {"rain": "rain", "snow": "wind", "lightning": "rain", "fog": "wind"}; k = next((am[f["name"]] for f in s.get("fx", []) if f["name"] in am), None)
        st = s.get("set") or {}
        if s["type"] == "story" and not k: k = "fire" if any(p["name"] == "fire" for p in s.get("props", [])) else {"sea": "sea", "shore": "sea", "desert": "wind", "mountains": "wind", "snow": "wind", "city": "city"}.get(st.get("name")) or ("night" if st.get("time") == "night" and st.get("name") in ("village", "forest") else None)
        if k: r = kit.bed(k, s["dur"]); a = r if r is not None else ambience(k, s["dur"], rng); f = min(len(a) // 3, int(SR * .4)); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f); put(X, a, s["start"], .8)
    for t, p in steps: put(X, fx("step"), t, .20 * rng.uniform(.8, 1.1), p)
    h = SR // 100; n = N // h; e = np.sqrt((V[:n * h].mean(1).reshape(n, h) ** 2).mean(1)) if n else np.zeros(1); on = (e > .012).astype(float); k = np.ones(35) / 35; g = np.convolve(np.pad(on, 17, mode="edge"), k, "valid")[:len(on)]; hasv = on.any()
    duck = 1 - .68 * np.interp(np.arange(N) / h, np.arange(len(g)), np.clip(g * 1.6, 0, 1)); base = 10 ** (music_db / 20) * (.75 if hasv else 1.)
    y = np.tanh((V + M * (duck * base)[:, None] + X * (.55 + .45 * duck)[:, None]) * .9)
    raw = pathlib.Path(out).with_suffix(".raw.wav"); w = wave.open(str(raw), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes()); w.close(); master(raw, out); raw.unlink()
    return {"voice": bool(hasv), "sounds": kit.credits}


def loudness(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True, encoding="utf8", errors="ignore").stderr
    m = re.findall(r"\{[^{}]+\}", r); return json.loads(m[-1]) if m else {}


def master(src, out):
    m = loudness(src); f = "loudnorm=I=-14:TP=-1.5:LRA=11"
    if m and float(m["input_i"]) > -70: f += f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", f, "-ar", str(SR), "-c:a", "aac", "-b:a", "192k", str(out)], check=True)
