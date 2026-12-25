"""التعليق الصوتي ومزامنة الكلمات: صوتك أنت، أو صوت آلي مجاني، أو نص على الشاشة فقط."""
from __future__ import annotations
import asyncio, base64, difflib, hashlib, io, json, pathlib, re, subprocess, tempfile, time, wave
import numpy as np
from . import config, net, voices
from .net import ApiError, COOL

SR = 48000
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


def _even(ws, x):
    """يوزّع الكلمات على الأجزاء المسموعة بحسب طولها."""
    e = envelope(x, 100); act = (e > max(e.max() * .05, 1e-4)).astype(float) + .04; cum = np.concatenate([[0], np.cumsum(act)]); cum /= cum[-1]
    w = np.array([len(norm(q)) + 1.6 for q in ws], float); pos = np.concatenate([[0], np.cumsum(w) / w.sum()])
    t = np.interp(pos, cum, np.arange(len(cum)) / 100); return [[float(t[i]), float(t[i + 1])] for i in range(len(ws))]


def bursts(x, gap=.12):
    """مقاطع الكلام بين الوقفات: [(بداية، نهاية)] بالثواني."""
    e = envelope(x, 100); on = np.flatnonzero(e > max(e.max() * .05, 1e-4))
    if not len(on): return []
    cut = np.flatnonzero(np.diff(on) > gap * 100); a = np.concatenate([[on[0]], on[cut + 1]]); b = np.concatenate([on[cut], [on[-1]]]) + 1
    return [(i / 100, j / 100) for i, j in zip(a, b) if j - i > 4]


def spread(ws, x):
    """توقيت بلا تعرّف كلام: الوقفات المسموعة تقابل علامات الترقيم، ثم تتوزع كلمات كل جملة داخل مقطعها."""
    if not ws: return []
    P, k = [], 0
    for i, w in enumerate(ws):
        if i == len(ws) - 1 or re.search(r"[.،؛:!؟?…]+[\"»”)]*$", w): P.append((k, i + 1)); k = i + 1
    B = bursts(x); n, m = len(P), len(B)
    if n < 2 or m < 2 or n * m > 250000: return _even(ws, x)
    L = [sum(len(norm(w)) + 1.6 for w in ws[a:b]) for a, b in P]; r = sum(b - a for a, b in B) / sum(L); full = [bool(re.search(r"[.!؟?…]", ws[b - 1][-2:])) for _, b in P]
    best = {(0, 0): (0., None)}
    for i in range(n):
        for j in range(m):
            if (i, j) not in best: continue
            c0 = best[i, j][0]
            for u, v in [(1, 1), (2, 1), (3, 1), (4, 1), (1, 2), (1, 3), (1, 4)]:  # جمل في مقطع واحد، أو جملة على مقاطع
                if i + u > n or j + v > m: continue
                d = B[j + v - 1][1] - B[j][0]; c = c0 + (d - r * sum(L[i:i + u])) ** 2 / max(d, .3) + .35 * sum(full[i:i + u - 1]) + 1.5 * sum(B[q + 1][0] - B[q][1] for q in range(j, j + v - 1))
                if c < best.get((i + u, j + v), (1e18,))[0]: best[i + u, j + v] = (c, (i, j))
    if (n, m) not in best: return _even(ws, x)
    q, T = (n, m), []
    while q != (0, 0):
        i, j = best[q][1]; a, b = B[j][0], B[q[1] - 1][1]; T = [[a + s, min(b, a + t)] for s, t in _even(ws[P[i][0]:P[q[0] - 1][1]], x[int(a * SR):int(b * SR)])] + T; q = (i, j)
    return T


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


def _wav(raw, rate=24000):
    """صوت وصل كـ WAV أو كعينات خام."""
    if raw[:4] != b"RIFF" and raw[:3] != b"ID3" and raw[:2] not in (b"\xff\xfb", b"\xff\xf3"):
        b = io.BytesIO(); w = wave.open(b, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(raw); w.close(); raw = b.getvalue()
    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f: f.write(raw)
    try: return decode(f.name)
    finally: pathlib.Path(f.name).unlink(missing_ok=True)


def gemini(text, name="Charon", style="راوٍ عربي دافئ وواضح"):
    """طريقتان رسميتان للطلب نفسه: إن رُفضت الأولى جُرّبت الثانية."""
    if not config.key("gemini"): raise ApiError("لا يوجد مفتاح Gemini", fatal=True)
    base, h, err = "https://generativelanguage.googleapis.com/v1beta/", {"x-goog-api-key": config.key("gemini")}, None
    for m in ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"):
        for way in (0, 1):
            try:
                if way == 0:
                    r = net.call("POST", f"{base}models/{m}:generateContent", "صوت Gemini", headers=h, timeout=150, max_wait=40, json={"contents": [{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": style}}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": name}}}}).json(); d = r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
                else:
                    r = net.call("POST", f"{base}interactions", "صوت Gemini", headers=h, timeout=150, max_wait=40, json={"model": m, "input": [{"type": "user_input", "content": [{"type": "text", "text": text, "annotations": [{"type": "speech_metadata", "style": style}]}]}], "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": name}]}}).json(); d = _audio(r)
                return _wav(base64.b64decode(d)), []
            except (ApiError, KeyError, IndexError, TypeError, ValueError) as e:
                err = e
                if isinstance(e, ApiError) and getattr(e, "status", 0) == 429: break  # الحد لا يتغير بتغيير الطريقة
    raise err if isinstance(err, ApiError) else ApiError(f"صوت Gemini: رد غير مفهوم ({type(err).__name__})")


def _audio(r):
    if isinstance(r.get("output_audio"), dict): return r["output_audio"]["data"]
    for o in r.get("outputs") or r.get("steps") or []:
        for c in [o] + (o.get("content") if isinstance(o.get("content"), list) else []):
            if isinstance(c, dict) and c.get("type") == "audio" and c.get("data"): return c["data"]
    raise KeyError("audio")


def pieces(text, n=190):
    """جمل لا تتجاوز الحد، تُقطع عند الوقف ثم عند الكلمة."""
    out, cur = [], ""
    for w in text.split():
        if cur and len(cur) + 1 + len(w) > n:
            k = max((m.end() for m in re.finditer(r"[.!؟?،؛:…]\s", cur + " ")), default=0); k = k if k > n * .4 else len(cur); out.append(cur[:k].strip()); cur = (cur[k:].strip() + " " + w).strip()
        else: cur = (cur + " " + w).strip()
    return [x for x in out + [cur] if x]


BEAT = {"at": 0.}
def paced(gap=6.2):
    """عشرة طلبات في الدقيقة هو الحد: ننتظر بدل أن نُرفض."""
    w = BEAT["at"] + gap - time.monotonic()
    if w > 0: net.nap(w)
    BEAT["at"] = time.monotonic()


def orpheus(text, name="sultan", style=""):
    if not config.key("groq"): raise ApiError("لا يوجد مفتاح Groq", fatal=True)
    X = []
    for t in pieces(text):
        paced()
        try: r = net.call("POST", "https://api.groq.com/openai/v1/audio/speech", "صوت Orpheus", headers={"Authorization": "Bearer " + config.key("groq")}, timeout=120, max_wait=40, json={"model": "canopylabs/orpheus-arabic-saudi", "input": t, "voice": name, "response_format": "wav"})
        except ApiError as e:
            if "terms" in str(e).lower(): raise ApiError("صوت Orpheus يحتاج موافقتك مرة واحدة: افتح console.groq.com/playground?model=canopylabs/orpheus-arabic-saudi ووافق على الشروط", fatal=True)
            raise
        y = trim(_wav(r.content))[0]; X += [y, np.zeros(int(SR * .16), np.float32)]
    return np.concatenate(X[:-1]), []


def hamsa(text, name="Lyali", style="", dialect="iraqi"):
    if not config.key("hamsa"): raise ApiError("لا يوجد مفتاح همسة", fatal=True)
    d = {"iraqi": "irq", "gulf": "ksa", "egyptian": "egy", "levantine": "syr", "msa": "msa"}.get(dialect, "irq")
    r = net.call("POST", "https://api.tryhamsa.com/v1/realtime/tts", "همسة", headers={"Authorization": "Token " + config.key("hamsa")}, timeout=120, json={"text": text[:2000], "speaker": name, "dialect": d, "languageId": "ar", "mulaw": False}); return _wav(r.content), []


def eleven(text, name, style=""):
    if not config.key("eleven"): raise ApiError("لا يوجد مفتاح ElevenLabs", fatal=True)
    r = net.call("POST", f"https://api.elevenlabs.io/v1/text-to-speech/{name}", "ElevenLabs", headers={"xi-api-key": config.key("eleven")}, timeout=150, params={"output_format": "mp3_44100_128"}, json={"text": text, "model_id": "eleven_multilingual_v2"}); return _wav(r.content), []


def hear_cloudflare(data, lang="ar"):
    """سمّاعة احتياطية حين ينشغل Groq: النموذج نفسه عند Cloudflare."""
    r = net.call("POST", f"https://api.cloudflare.com/client/v4/accounts/{config.key('cloudflare_account')}/ai/run/@cf/openai/whisper-large-v3-turbo", "Cloudflare Whisper", headers={"Authorization": "Bearer " + config.key("cloudflare")}, timeout=150, tries=2, json={"audio": base64.b64encode(data).decode(), "language": lang, "task": "transcribe"}).json(); r = r.get("result") or r
    return r.get("text", ""), [{"w": w.get("word", ""), "a": float(w["start"]), "b": float(w["end"])} for s in r.get("segments") or [] for w in s.get("words") or []]


EAR = {"at": 0.}
def ears(): return [k for k, on in (("groq", config.key("groq") and COOL.ready("sync")), ("cloudflare", config.key("cloudflare") and config.key("cloudflare_account") and COOL.ready("sync:cf"))) if on]


def hear(path):
    """يسمع مقطعاً بأول سمّاعة جاهزة: [(كلمة، بداية، نهاية)]. يعيد None إن لم تتوفر واحدة."""
    for k in ears():
        try:
            if k == "groq":
                w = EAR["at"] + 3.1 - time.monotonic(); w > 0 and net.nap(w); EAR["at"] = time.monotonic(); return transcribe(path)[1]  # عشرون طلباً في الدقيقة
            with tempfile.TemporaryDirectory() as d:
                f = pathlib.Path(d) / "a.mp3"; subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", "-b:a", "48k", str(f)], check=True); return hear_cloudflare(f.read_bytes())[1]
        except (ApiError, KeyError, ValueError, TypeError, subprocess.SubprocessError) as er: COOL.fail("sync" if k == "groq" else "sync:cf", er if isinstance(er, ApiError) else ApiError(str(er)))
    return None


NUM = re.compile(r"\d")
def loose(w):
    """صورة الكلمة للأذن: ما تتشابه كتابته ولا يختلف نطقه لا يُعد خطأ."""
    w = re.sub(r"^(و|ف)(?=\w{3})", "", norm(w)); return re.sub(r"[اويه]$", "", w).replace("ا", "")


def misread(text, heard):
    """الكلمات التي قالها الصوت الآلي غير ما كُتب. لا يُتهم إلا ما سُمع جاراه صحيحين، فالسمّاعة تخطئ أيضاً."""
    ws = words_of(text); A, B = [norm(w) for w in ws], [norm(h["w"]) for h in heard]; B = [b for b in B if b]; bad = []
    if len(A) < 3 or not B: return []
    for op, i, j, k, l in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op == "equal" or op == "insert" or j - i > 2: continue
        got = "".join(B[k:l])
        for n in range(i, j):
            if len(A[n]) < 3 or NUM.search(A[n]) or NUM.search(got): continue
            r = max([difflib.SequenceMatcher(None, loose(ws[n]), loose(b)).ratio() for b in B[k:l]] + [difflib.SequenceMatcher(None, "".join(loose(x) for x in ws[i:j]), "".join(loose(b) for b in B[k:l])).ratio()] or [0])
            if r < .8: bad.append(n)
    return bad if len(bad) <= max(2, len(A) * .3) else []  # أكثر الجملة مختلف: السمّاعة هي المخطئة


def _shape(text, bad, how):
    """يكتب الكلمات المغلوطة بتشكيل يحسم نطقها، والبقية كما هي."""
    from . import tashkeel
    ws = words_of(text); T = dict(enumerate(b for _, b in tashkeel.words(text))) if tashkeel.ready() else {}
    if how == 2 or not T:
        from . import llm
        try:
            j = llm.ask("أنت مدقق نطق عربي. أعد JSON فقط.", f"صوت آلي أخطأ في نطق هذه الكلمات داخل الجملة. الجملة: «{text}». الكلمات: {', '.join(ws[n] for n in bad)}. اكتب كل كلمة بتشكيلها الكامل الصحيح في هذا السياق، بحروفها نفسها دون تغيير. الشكل: {{\"words\":{{\"الكلمة\":\"الكلمة مشكولة\"}}}}", js=True, light=True, temp=0, total=45)
            for n in bad:
                v = next((str(v) for k, v in (j.get("words") or {}).items() if norm(k) == norm(ws[n])), "")
                if v and norm(v) == norm(ws[n]) and DIAC.search(v): T[n] = v
        except (ApiError, AttributeError): pass
    out = [T.get(n, w) if n in bad else w for n, w in enumerate(ws)]
    return " ".join(out) if out != ws else ""


def proofhear(v, text, make, log=print, most=2):
    """يسمع التسجيل، ويعيد قول الجملة حين ينطق كلمة خطأ. يبقى الأفضل، وما صح نطقه يُحفظ لكل الفيديوهات القادمة. يعيد (الصوت، النص المنطوق، الكلمات المصححة، ما بقي)."""
    from . import memory
    h = v.pop("heard", None) or hear(v["file"]); bad = misread(text, h or [])
    if not bad: return v, text, [], []
    ws = words_of(text); first = [ws[n] for n in bad]; best = (len(bad), v, text, bad)
    for how in range(1, most + 1):
        t = _shape(text, best[3], how)
        if not t or t == best[2]: continue
        try: v2 = make(t)
        except ApiError as er: log(str(er)); break
        h = v2.pop("heard", None) or hear(v2["file"])
        if h is None: break
        b2 = misread(t, h)
        if len(b2) < best[0]: best = (len(b2), v2, t, b2)
        if not best[0]: break
    fixed = [w for n, w in zip(bad, first) if n not in best[3]]
    if best[1] is not v and fixed:
        T = words_of(best[2]); memory.spell(" ".join(ws[n] for n in bad if n not in best[3]), " ".join(T[n] for n in bad if n not in best[3]))
        log("نطق خاطئ صححته قبل التركيب: " + "، ".join(T[n] for n in bad if n not in best[3]))
    return best[1], best[2], fixed, [ws[n] for n in best[3]]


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


def one(text, out, name, *, rate="+0%", pitch="+0Hz", style="", dialect="msa", semi=0, log=print):
    """سطر واحد بصوت محدد. يرفع خطأ إن فشل، ليقرر من يناديه."""
    ws = words_of(text); e = voices.engine_of(name); n = voices.raw(name)
    if e == "edge": x, heard = edge(text, name, rate, pitch)
    elif e == "gemini": x, heard = gemini(text, n, style or "راوٍ عربي دافئ وواضح")
    elif e == "hamsa": x, heard = hamsa(text, n, style, dialect)
    elif e in ("orpheus", "eleven"): x, heard = {"orpheus": orpheus, "eleven": eleven}[e](text, n, style)
    else: raise ApiError(f"صوت غير معروف: {name}", fatal=True)
    y, off = trim(x)
    if e != "edge" and re.fullmatch(r"[+-]\d{1,2}%", rate) and int(rate[:-1]): y = tempo(y, 1 + int(rate[:-1]) / 100)
    for h in heard: h["a"] -= off; h["b"] -= off
    if semi: y = tune(y, semi)
    d = len(y) / SR
    if d < .15 * len(ws) ** .5 or np.abs(y).max() < .01: raise ApiError(f"{e}: صوت فارغ")
    save(out, y); T = align(ws, heard, d)[0] if heard else None
    hd = None
    if T is None and config.key("groq") and COOL.ready("sync"):  # توقيت حقيقي لكل كلمة بدل التقدير
        try:
            hd = transcribe(out)[1]; t9, hit = align(ws, [dict(h) for h in hd], d)
            if hit >= .5: T = t9
        except ApiError as er: COOL.fail("sync", er)
    return {"file": str(out), "dur": d, "words": T or spread(ws, y), "engine": e, "voice": name, **({"heard": hd} if hd else {})}


def tempo(x, k):
    with tempfile.TemporaryDirectory() as d:
        a, b = pathlib.Path(d) / "a.wav", pathlib.Path(d) / "b.wav"; save(a, x); r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(a), "-af", f"atempo={k:.3f}", str(b)]); return decode(b) if r.returncode == 0 else x


def tune(x, semi):
    """يغيّر طبقة الصوت دون سرعته، ليختلف صوت شخصيتين يقرؤهما القارئ نفسه."""
    k = 2 ** (semi / 12)
    with tempfile.TemporaryDirectory() as d:
        a, b = pathlib.Path(d) / "a.wav", pathlib.Path(d) / "b.wav"; save(a, x); r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(a), "-af", f"asetrate={int(SR * k)},aresample={SR},atempo={1 / k:.4f}", str(b)]); return decode(b) if r.returncode == 0 else x


def caption(text): T, d = silent(text); return {"file": None, "dur": d if T else 0, "words": T, "engine": "caption" if T else "none"}


def speak(text, out, *, engine="auto", name="auto", rate="+0%", gender=None, pitch="+0Hz", style="", dialect="msa", log=print):
    """يعيد {file, dur, words:[[a,b]...], engine}. لا يوقف العمل أبداً: آخر حل نص بلا صوت."""
    if not words_of(text): return caption(text)
    for e in voices.chain(name, engine):
        if not COOL.ready("tts:" + e): continue
        n = name if name in voices.table(e) else voices.narrator(e, name) if gender is None else voices.narrator(e, voices.BEST["edge"][gender])
        try: return one(text, out, n, rate=rate, pitch=pitch, style=style, dialect=dialect, log=log)
        except ApiError as er: log(str(er)); COOL.fail("tts:" + e, er)
    return caption(text)


def film(lines, folder, *, want="auto", engine="auto", rate="+0%", chars=(), dialect="msa", mood=None, log=print, tick=None):
    """كل أسطر الفيديو بخدمة واحدة من أوله إلى آخره. إن نفد حدها في المنتصف أعيد الفيديو كله بالتالية، فلا يتبدل صوت الراوي."""
    from . import cast, memory
    folder = pathlib.Path(folder); C = {c["id"]: c for c in chars}; best = []; check = dialect == "msa" and config.settings()["hear"]["auto"]; fixed, left, n9 = 0, [], 0
    for e in voices.chain(want, engine):
        if not COOL.ready("tts:" + e): continue
        nar = voices.narrator(e, want); who = voices.cast(e, chars, nar); ton = voices.tints(who, nar, chars); out = []
        for i, l in enumerate(lines):
            if tick: tick(i, e)
            t = memory.voiced(l["text"], l.get("marks"))  # ما صُحح نطقه مرة يُنطق صحيحاً دائماً
            if not words_of(t): out.append(caption(t)); continue
            c = C.get(l.get("speaker")); nm = who[c["id"]] if c else nar; look = cast.as_look(c) if c else None
            st = voices.style(dialect, emotion=l.get("emotion"), mood=mood, look=look, narrator=not c, first=i == 0); sm = ton[c["id"]] if c else 0; rt = voices.pace(rate, l.get("emotion")) if c and e != "gemini" else rate
            key = hashlib.sha1(json.dumps([t, nm, rt, st if e == "gemini" else sm if e == "edge" else [sm, dialect] if e == "hamsa" else sm or ""] + ([l["take"]] if l.get("take") else []), ensure_ascii=False).encode()).hexdigest()[:14]; f = folder / f"v_{key}.wav"; v = config.read_json(folder / f"v_{key}.json")
            if not v or not f.exists():
                make = lambda t9, f=f, nm=nm, rt=rt, st=st, sm=sm: one(t9, f.with_name(f"{f.stem}_{hashlib.sha1(t9.encode()).hexdigest()[:6]}.wav"), nm, rate=rt, style=st, dialect=dialect, semi=sm, log=log)
                try: v = one(t, f, nm, rate=rt, style=st, dialect=dialect, semi=sm, log=log)
                except ApiError as er: log(f"{voices.INFO[e][0]}: {er}"); COOL.fail("tts:" + e, er); break
                if check and ears() and len(words_of(t)) > 2:
                    try: v, _, ok, no = proofhear(v, t, make, log); fixed += len(ok); left += no; n9 += 1
                    except ApiError as er: log(str(er))
                config.write_json(folder / f"v_{key}.json", v)
            out.append(v)
        if len(out) == len(lines) and n9: log(f"سمعت {n9} جملة بعد تسجيلها: صححت نطق {fixed} كلمة" + (f"، وبقيت تحتاج أذنك: {'، '.join(dict.fromkeys(left))}"[:160] if left else ""))
        if len(out) == len(lines): log(f"الصوت: {voices.INFO[e][0]} — {voices.every().get(nar, nar)}" ); said = {l.get("speaker") for l in lines}; [log("صوت " + C[i].get("name", i) + ": " + voices.every().get(v, v)) for i, v in who.items() if i in said]; return out
        if len([v for v in out if v["file"]]) > len([v for v in best if v["file"]]): best = out
        log("سأسجل الفيديو كله بصوت آخر حتى لا يتبدل الصوت في المنتصف")
    return best + [caption(l["text"]) for l in lines[len(best):]]


def save(path, x):
    x = np.clip(x, -1, 1); w = wave.open(str(path), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes()); w.close()


def tighten(y, words, most=.75, keep=.5):
    """يقصّر الوقفات الطويلة في تسجيلك إلى وقفة طبيعية، ويحرّك توقيت الكلمات معها. الصوت نفسه لا يتغير."""
    e = envelope(y, 100); th = max(np.percentile(e, 95) * .06, 1e-4); q = np.concatenate([[0], (e <= th).astype(int), [0]]); d = np.diff(q); cuts = []
    for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
        if a == 0 or b >= len(e) or b - a <= most * 100: continue
        m, h = (a + b) / 200, (b - a) / 200 - keep / 2; cuts.append((m - h, m + h))
    if not cuts: return y, words, 0.
    f = int(.01 * SR); up = np.linspace(0, 1, f, dtype=np.float32); out = y[:int(cuts[0][0] * SR)].copy()
    for i, (a, b) in enumerate(cuts):
        z = y[int(b * SR) - f:int(cuts[i + 1][0] * SR) if i + 1 < len(cuts) else len(y)].copy(); out[-f:] = out[-f:] * (1 - up) + z[:f] * up; out = np.concatenate([out, z[f:]])
    def at(t): return t - sum(max(0, min(t, b) - a) for a, b in cuts)
    return out, [[at(a), max(at(a) + .03, at(b))] for a, b in words], sum(b - a for a, b in cuts)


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
    cut.append(dur); i = 0; gone = 0.
    for n, l in enumerate(W):
        if not l: out.append({"file": None, "dur": 0, "words": [], "engine": "none"}); continue
        y, off = trim(x[int(cut[n] * SR):int(cut[n + 1] * SR)]); o = cut[n] + off; ws, d = [[a - o, b - o] for a, b in T[i:i + len(l)]], len(y) / SR; y, ws, g = tighten(y, [[max(0, a), min(d, max(.03, b))] for a, b in ws]); gone += g; d = len(y) / SR; f = pathlib.Path(folder) / f"v{n:03}.wav"; save(f, y)
        out.append({"file": str(f), "dur": d, "words": [[min(a, d), min(d, b)] for a, b in ws], "engine": "user"}); i += len(l)
    if gone > 1: log(f"قصّرت وقفات طويلة في تسجيلك: {gone:.0f} ثانية. صوتك نفسه لم يتغير")
    return out
