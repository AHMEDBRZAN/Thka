"""التعليق الصوتي ومزامنة الكلمات: صوتك أنت، أو صوت آلي مجاني، أو نص على الشاشة فقط."""
from __future__ import annotations
import asyncio, base64, difflib, io, json, pathlib, re, subprocess, tempfile, wave
import numpy as np
from . import config, net
from .net import ApiError, COOL

SR = 48000
VOICES = {"ar-IQ-BasselNeural": "عراقي — باسل", "ar-IQ-RanaNeural": "عراقية — رنا", "ar-SA-HamedNeural": "سعودي — حامد", "ar-SA-ZariyahNeural": "سعودية — زارية",
          "ar-EG-ShakirNeural": "مصري — شاكر", "ar-EG-SalmaNeural": "مصرية — سلمى", "ar-SY-LaithNeural": "سوري — ليث", "ar-SY-AmanyNeural": "سورية — أماني",
          "ar-JO-TaimNeural": "أردني — تيم", "ar-JO-SanaNeural": "أردنية — سناء", "ar-AE-HamdanNeural": "إماراتي — حمدان", "ar-KW-FahedNeural": "كويتي — فهد"}
GEMINI = {"m": "Charon", "f": "Kore"}
DIAC = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u0640]")


def norm(w):
    w = DIAC.sub("", w).translate(str.maketrans("أإآٱىةؤئ", "اااايهوي"))
    return re.sub(r"[^\w]+", "", w).lower()


def words_of(text): return [w for w in re.split(r"\s+", text.strip()) if norm(w)] if text else []


def decode(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    if r.returncode or not r.stdout: raise ApiError(f"تعذّرت قراءة الصوت: {r.stderr.decode('utf8', 'ignore')[-160:]}", fatal=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def envelope(x, rate=60):
    h = SR // rate; n = len(x) // h
    if n < 1: return np.zeros(1)
    e = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)); return e


def trim(x):
    """يقص الصمت من الطرفين مع هامش صغير."""
    e = envelope(x, 100); th = max(e.max() * .03, 1e-4); on = np.flatnonzero(e > th)
    if not len(on): return x, 0
    a = max(0, on[0] - 5) * SR // 100; b = min(len(x), (on[-1] + 12) * SR // 100); return x[a:b], a / SR


def spread(ws, x):
    """توقيت تقديري بلا تعرّف كلام: وزن بحسب طول الكلمة على الأجزاء المسموعة فقط."""
    if not ws: return []
    e = envelope(x, 100); act = (e > max(e.max() * .05, 1e-4)).astype(float) + .04; cum = np.concatenate([[0], np.cumsum(act)]); cum /= cum[-1]
    w = np.array([len(norm(q)) + 1.6 + (2.2 if re.search(r"[.،؛:!؟?…]$", q) else 0) for q in ws], float); pos = np.concatenate([[0], np.cumsum(w) / w.sum()])
    t = np.interp(pos, cum, np.arange(len(cum)) / 100); return [[float(t[i]), float(t[i + 1])] for i in range(len(ws))]


def align(ws, heard, dur):
    """يطابق كلمات النص مع ما سُمع، ويملأ ما لم يُطابَق بالتناسب."""
    A, B = [norm(w) for w in ws], [norm(h["w"]) for h in heard]; T = [None] * len(ws)
    for a, b, n in difflib.SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks():
        for i in range(n): T[a + i] = [heard[b + i]["a"], heard[b + i]["b"]]
    for i, q in enumerate(A):
        if T[i] is None:
            lo = max((T[j][1] for j in range(i) if T[j]), default=0); hi = next((T[j][0] for j in range(i + 1, len(ws)) if T[j]), dur)
            c = [j for j, h in enumerate(heard) if lo - .01 <= h["a"] < hi and difflib.SequenceMatcher(None, q, B[j]).ratio() > .6]
            if c: T[i] = [heard[c[0]]["a"], heard[c[0]]["b"]]
    hit = sum(t is not None for t in T) / max(1, len(T)); i = 0
    while i < len(T):
        if T[i] is None:
            j = i
            while j < len(T) and T[j] is None: j += 1
            lo = T[i - 1][1] if i else max(0, (T[j][0] if j < len(T) else dur) - .35 * (j - i)); hi = T[j][0] if j < len(T) else min(dur, lo + .4 * (j - i)); st = max(.05, (hi - lo) / (j - i))
            for k in range(i, j): T[k] = [lo + (k - i) * st, lo + (k - i + 1) * st]
            i = j
        else: i += 1
    for i in range(1, len(T)): T[i][0] = max(T[i][0], T[i - 1][0] + .03); T[i][1] = max(T[i][1], T[i][0] + .03)
    return T, hit


async def _edge(text, voice, rate, pitch):
    import edge_tts
    kw = {"rate": rate, "pitch": pitch}
    try: c = edge_tts.Communicate(text, voice, boundary="WordBoundary", **kw)
    except TypeError: c = edge_tts.Communicate(text, voice, **kw)
    au, ws = bytearray(), []
    async for ch in c.stream():
        if ch["type"] == "audio": au += ch["data"]
        elif ch["type"] == "WordBoundary": ws.append({"w": ch["text"], "a": ch["offset"] / 1e7, "b": (ch["offset"] + ch["duration"]) / 1e7})
    return bytes(au), ws


def edge(text, voice, rate="+0%", pitch="+0Hz"):
    try: import edge_tts  # noqa: F401
    except ImportError: raise ApiError("edge-tts غير مثبت: python -m pip install edge-tts", fatal=True)
    for i in range(3):
        try: au, ws = asyncio.run(asyncio.wait_for(_edge(text, voice, rate, pitch), 60))
        except Exception as e:
            if i == 2: raise ApiError(f"edge-tts: {type(e).__name__}. حدّث المكتبة: python -m pip install -U edge-tts")
            continue
        if au: break
    else: raise ApiError("edge-tts: لم يصل صوت")
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f: f.write(au)
    try: x = decode(f.name)
    finally: pathlib.Path(f.name).unlink(missing_ok=True)
    return x, ws


def gemini(text, gender="m", style="راوٍ عربي دافئ وواضح"):
    if not config.key("gemini"): raise ApiError("لا يوجد مفتاح Gemini", fatal=True)
    err = None
    for m in ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"):
        try:
            r = net.call("POST", f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", "صوت Gemini", headers={"x-goog-api-key": config.key("gemini")}, timeout=150, max_wait=40,
                         json={"contents": [{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": style}}]}],
                               "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": GEMINI.get(gender, "Charon")}}}}).json()
            d = r["candidates"][0]["content"]["parts"][0]["inlineData"]; raw = base64.b64decode(d["data"])
            if raw[:4] != b"RIFF":
                b = io.BytesIO(); w = wave.open(b, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(raw); w.close(); raw = b.getvalue()
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f: f.write(raw)
            try: return decode(f.name), []
            finally: pathlib.Path(f.name).unlink(missing_ok=True)
        except (ApiError, KeyError, IndexError, TypeError) as e: err = e
    raise ApiError(f"صوت Gemini: {err}")


def transcribe(path, lang="ar"):
    """تفريغ مع توقيت كل كلمة عبر Groq Whisper."""
    if not config.key("groq"): raise ApiError("أضف مفتاح Groq المجاني لمزامنة دقيقة", fatal=True)
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "a.mp3"; subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", "-b:a", "48k", str(f)], check=True)
        if f.stat().st_size > 24e6: raise ApiError("الصوت أطول من ساعة تقريباً؛ قسّمه", fatal=True)
        data = f.read_bytes()
    r = net.call("POST", "https://api.groq.com/openai/v1/audio/transcriptions", "Groq Whisper", headers={"Authorization": "Bearer " + config.key("groq")}, timeout=240,
                 files={"file": ("a.mp3", data, "audio/mpeg")}, data=[("model", "whisper-large-v3-turbo"), ("language", lang), ("response_format", "verbose_json"), ("timestamp_granularities[]", "word")]).json()
    return r.get("text", ""), [{"w": w["word"], "a": w["start"], "b": w["end"]} for w in r.get("words") or []]


def silent(text):
    """بلا صوت: سرعة قراءة مريحة."""
    ws, t, out = words_of(text), 0., []
    for w in ws:
        d = .20 + .042 * len(norm(w)) + (.30 if re.search(r"[.!؟?…]$", w) else .14 if re.search(r"[،؛:]$", w) else 0); out.append([t, t + d]); t += d
    return out, t


def speak(text, out, *, engine="auto", name="ar-IQ-BasselNeural", rate="+0%", gender="m", pitch="+0Hz", log=print):
    """يعيد {file, dur, words:[[a,b]...], engine}. لا يوقف العمل أبداً: آخر حل نص بلا صوت."""
    ws = words_of(text)
    if not ws: return {"file": None, "dur": 0, "words": [], "engine": "none"}
    order = {"auto": ["edge", "gemini"], "edge": ["edge", "gemini"], "gemini": ["gemini", "edge"], "none": []}.get(engine, [])
    for e in order:
        if not COOL.ready("tts:" + e): continue
        try: x, heard = edge(text, name, rate, pitch) if e == "edge" else gemini(text, gender)
        except ApiError as er: log(str(er)); COOL.fail("tts:" + e, er); continue
        y, off = trim(x)
        for h in heard: h["a"] -= off; h["b"] -= off
        d = len(y) / SR
        if d < .15 * len(ws) ** .5 or np.abs(y).max() < .01: log(f"{e}: صوت فارغ"); continue
        T = align(ws, heard, d)[0] if heard else spread(ws, y)
        save(out, y); return {"file": str(out), "dur": d, "words": T, "engine": e}
    T, d = silent(text); return {"file": None, "dur": d, "words": T, "engine": "caption"}


def save(path, x):
    x = np.clip(x, -1, 1); w = wave.open(str(path), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes()); w.close()


def split_recording(path, lines, folder, log=print):
    """تسجيل واحد لكل الفيديو: يُقسم على المشاهد حسب النص."""
    x = decode(path); dur = len(x) / SR; W = [words_of(l) for l in lines]; flat = [w for l in W for w in l]
    if not flat: raise ApiError("لا يوجد نص لمطابقة التسجيل معه", fatal=True)
    try:
        _, heard = transcribe(path); T, hit = align(flat, heard, dur)
        log(f"مزامنة التسجيل: طابقت {hit:.0%} من الكلمات")
        if hit < .35: log("تنبيه: التسجيل لا يشبه النص المكتوب كثيراً؛ راجع النص")
    except ApiError as e: log(f"{e} — سأقدّر التوقيت من وقفات الصوت"); T = spread(flat, x)
    e = envelope(x, 100); out, i = [], 0; cut = [0.]
    for l in W[:-1]:
        i += len(l)
        if i >= len(T) or i == 0: cut.append(cut[-1]); continue
        a, b = max(cut[-1], T[i - 1][1] - .25), T[i][0] + .25; k = slice(int(a * 100), max(int(a * 100) + 1, int(b * 100))); cut.append((k.start + int(np.argmin(e[k])) if len(e[k]) else int(T[i][0] * 100)) / 100)
    cut.append(dur); i = 0
    for n, l in enumerate(W):
        if not l: out.append({"file": None, "dur": 0, "words": [], "engine": "none"}); continue
        y, off = trim(x[int(cut[n] * SR):int(cut[n + 1] * SR)]); o = cut[n] + off; d = len(y) / SR; f = pathlib.Path(folder) / f"v{n:03}.wav"; save(f, y)
        out.append({"file": str(f), "dur": d, "words": [[max(0, a - o), min(d, max(.03, b - o))] for a, b in T[i:i + len(l)]], "engine": "user"}); i += len(l)
    return out
