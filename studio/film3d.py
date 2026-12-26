"""الراوي المجسّم: شخصية القناة. يحكي أمام الكاميرا في أول الفيديو وآخره، أو طوال الفيديو في الوضع ثلاثي الأبعاد.
إطاراته مرسومة مسبقاً (studio3d/narrator)، فيركّبها أي جهاز بلا كرت شاشة: الجسم، وفوقه مربع الفم حسب الحرف المنطوق، ثم حركة الكاميرا."""
from __future__ import annotations
import functools, json, math, re, shutil, subprocess, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import config
from .voice import words_of

SRC = config.ROOT / "studio3d/show/film1.mp4"
TALK = config.ROOT / "studio3d/show/narrator"  # body.mp4 كل الأوضاع متتالية، و m_000_A.jpg مربع الفم لكل وضع وشكل، و box.json مكانه وحدود المقاطع، و tall.jpg و wide.jpg الغرفة
LEAD, BEAT = .35, 12  # الصوت يبدأ بعد أول المشهد بهذا القدر، والرسم 12 إطاراً في الثانية
TALKS = {"talk": "full", "talk_near": "near", "talk_deep": "deep"}
WATCH = (0, .28, .72, .72)  # قصّ أقرب: يسار، أعلى، عرض، ارتفاع
SHOTS = {"watch_wide": (0, 7.8, None, False), "watch_near": (3.6, 7.8, None, False), "watch_low": (0, 4.2, WATCH, False)}  # الاسم: (بداية، نهاية، القص، يُعكس)
SWAP = {"story", "image", "closeup", "hero"}  # ما يُرسم كرتوناً يصير لقطة مجسّمة، والبطاقات والمجسمات تبقى
TIME = re.compile(r"(?<![\u0621-\u064a])(?:و|ف|ب|ل|ك)?(?:ال|لل)?(?:ساع(?:ة|ات|تين|ت[يهك]\w*)|وقت\w*|زمن\w*|زمان\w*|دقيقة|دقائق|ثانية|ثوان\w*|عقارب\w*|عقرب\w*|تاريخ\w*|قديم\w*|سنة|سنوات|سنين|عام|أعوام|قرن|قرون|جد[يهك]?|جدها|ماضي|ذكرى|ذكريات)(?![\u0621-\u064a])")
LOW = {"sad", "scared", "tired", "thinking", "worried", "crying", "ashamed", "angry", "afraid"}
GUIDE = """[فيديو ثلاثي الأبعاد] المتاح مجسّماً: «الراوي»، ولد بشعر سرح ووشاح أصفر، في غرفة الحكايات ليلاً وأمامه كتاب وفانوس. يكلّم المشاهد وفمه ويداه وعيناه تتحرك مع الكلام، ولقطات لساعة جيب قديمة. لا أماكن ولا شخصيات غيرها.
- المتكلم هو الراوي وحده (narrator)، وهو من ينطق كلامه أمام المشاهد: اكتبه حديثاً مباشراً بجمل قصيرة، بلا حوار بين شخصيات. ما لا يُرى يُحكى.
- إن كان في الموضوع شيء يُشرح شكله أو تركيبه فاجعل له مشهد blender مع template: model وقطع parts من تصميمك، بحد أقصى مشهدين.
- للأرقام والمقارنات استعمل بطاقات number و chart و compare."""


# ما يعمل فعلاً في هذا الوضع: تعرضه صفحة «اصنع» وحده
CHARS = [{"id": "teller", "name": "الراوي", "say": "يحكي بوجهه ويديه", "img": "dteller"}, {"id": "watch", "name": "ساعة الجد", "say": "لقطات قريبة ودقّات", "img": "dwatch"}]
KITS = ("whatif", "breakdown", "graph", "countdown")
SECONDS = (30, 60, 90)
STORIES = [  # أفكار أصلية تكفيها الغرفة والولد والساعة
    ("الساعة المتأخرة", "ساعة جدي كانت تتأخر خمس دقائق كل يوم، ورفض أن يصلحها. بعد سنوات فهمت أنه كان يؤخرها عمداً ليبقى معنا خمس دقائق أطول"),
    ("الدقيقة الضائعة", "لماذا تمر ساعة اللعب كأنها دقيقة، وتمر دقيقة الانتظار كأنها ساعة؟ ولد يجرّب ذلك بساعة جده"),
    ("الرسالة داخل الساعة", "ولد فتح ظهر ساعة جده فوجد كلمة واحدة محفورة بالداخل، وظل أسبوعاً يسأل عن معناها حتى فهمها وحده"),
    ("ماذا داخل ساعة الجيب؟", "ماذا يوجد داخل ساعة الجيب؟ كيف يحوّل نابض صغير حركته إلى دقّات منتظمة"),
    ("لو توقف الزمن", "ماذا لو توقف الزمن دقيقة واحدة وبقيت أنت وحدك تتحرك؟"),
    ("قبل الساعات", "كيف عرف الناس الوقت قبل اختراع الساعات؟ من الظل إلى الماء إلى النابض")]


def ready(): return SRC.is_file() and bool(talk_set())


@functools.lru_cache(1)
def talk_set():
    """مكتبة أداء الراوي: مقاطع تبدأ وتنتهي كلها بوضعية السكون نفسها، فيتصل أي مقطع بأي مقطع بلا قفزة. تُفك من body.mp4 مرة واحدة."""
    try: B = json.loads((TALK / "box.json").read_text()); src = TALK / "body.mp4"; d = config.DATA / "cache" / f"teller_{src.stat().st_size}"; n = len(B["box"])
    except (OSError, ValueError, KeyError): return None
    if not (d / f"b_{n - 1:03}.jpg").is_file() or not (d / "ok").exists():
        for old in d.parent.glob("teller_*"): old != d and shutil.rmtree(old, ignore_errors=True)
        d.mkdir(parents=True, exist_ok=True)
        try: subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-fps_mode", "passthrough", "-q:v", "2", "-start_number", "0", str(d / "b_%03d.jpg")], check=True)
        except (OSError, subprocess.CalledProcessError): return None
        if len(list(d.glob("b_*.jpg"))) != n: return None
        (d / "ok").touch()
    return B["segs"], B["box"], d


HUSH = re.compile(r"(سر[ّ]?(ه|ها|اً|ا)?(?![\u0621-\u064a])|فجأة|همس|ظلام|خوف|خاف|خطر|اختف|لكن|لم يكن يعلم|لا أحد|وحيد|سيف|قتال|مات|دم |صمت|ليلة|[؟?])")
def feel(s): return next((a.get("emotion") for a in s.get("actors") or [] if a.get("emotion") and a["emotion"] != "neutral"), "neutral")


def plan(S):
    """اللقطة المناسبة لكل مشهد: رقم المشهد ← اسمها. لا تتكرر اللقطة نفسها مرتين متتاليتين."""
    out, last, n = {}, None, {}
    ix = [i for i, s in enumerate(S) if s["type"] in SWAP and not s.get("media")]
    for i in ix:
        s = S[i]; k = "watch" if TIME.search(re.sub(r"[\u064b-\u0652]", "", s.get("narration") or "")) else "low" if feel(s) in LOW else "look"
        L = {"watch": ["watch_wide", "talk", "watch_near", "talk_near", "watch_low", "talk_deep"], "low": ["talk_deep", "talk_near", "talk"], "look": ["talk", "talk_near", "talk_deep"] if not HUSH.search(s.get("narration") or "") else ["talk_deep", "talk", "talk_near"]}[k]
        q = L[n.get(k, 0) % len(L)]
        if q == last: n[k] = n.get(k, 0) + 1; q = L[n[k] % len(L)]
        n[k] = n.get(k, 0) + 1; out[i] = last = q
    return out


def build(name, secs, out):
    """لقطة بالطول المطلوب: تمشي إلى آخرها ثم ترجع بهدوء، فلا تقفز الصورة."""
    a, b, crop, flip = SHOTS[name]; vf = "setpts=PTS-STARTPTS" + (f",crop=iw*{crop[2]}:ih*{crop[3]}:iw*{crop[0]}:ih*{crop[1]}" if crop else "") + (",hflip" if flip else "") + ",scale=720:1280:flags=lanczos,setsar=1"
    if secs <= b - a: g = f"[0:v]{vf}[v]"
    else: n = round((b - a) * 24); g = f"[0:v]{vf},split[p][q];[q]reverse[r];[p][r]concat=n=2:v=1,loop=loop=-1:size={2 * n}[v]"
    tmp = out.with_suffix(".part.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(a), "-t", f"{b - a:.3f}", "-i", str(SRC), "-filter_complex", g, "-map", "[v]", "-an", "-r", "24", "-t", f"{secs:.2f}", "-c:v", "libx264", "-crf", "15", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(tmp)], check=True)
    tmp.replace(out); return out


SHAPE = {**dict.fromkeys("اأإآىهعحخغقة", "A"), **dict.fromkeys("يئكجنلر", "E"), **dict.fromkeys("وؤ\u064f", "O"), **dict.fromkeys("سشصضزذظثتدطف", "S"), **dict.fromkeys("بم", None)}


def mouths(say, words, secs, fps=BEAT):
    """شكل الفم لكل إطار من حروف الكلمة المنطوقة في تلك اللحظة: A مفتوح، E عريض، O مضموم، S أسنان، None مغلق."""
    out = [None] * max(1, round(secs * fps)); W = words_of(say or "")
    for j, (a, z) in enumerate(words or []):
        w = W[j] if j < len(W) else ""; L = [SHAPE[c] for c in re.sub(r"^ال(?=.{2})", "ل", w) if c in SHAPE] or ["E"]; a, z = (a + LEAD) * fps, (z + LEAD) * fps
        for n in range(int(a), min(len(out), max(int(a) + 1, round(z)))): out[n] = L[min(len(L) - 1, max(0, int((n - a) / max(.5, z - a) * len(L))))]
    k = max(1, round(fps / 12))
    for n in range(2 * k, len(out)):  # لا يثبت الفم على شكل واحد طول الكلمة
        if out[n] and len(set(out[n - 2 * k:n + 1])) == 1: out[n:n + k] = [{"A": "E", "E": "S", "O": "E", "S": "E"}[x] if x == out[n] else x for x in out[n:n + k]]
    return out


NEXT = {None: "SO", "S": (None, "E", "O"), "E": ("S", "A"), "A": ("E",), "O": (None, "S")}  # جيران كل شكل: لا قفز من فم مغلق إلى فم مفتوح
def speak(say, words, secs, fps=24):
    """فم الراوي: الشكل الغالب كل ثُمن ثانية، والانتقال إليه خطوة في الإطار، فلا تظهر الأسنان ولا تختفي فجأة."""
    M = mouths(say, words, secs, fps); out, now = [], None
    def step(a, b):
        if a == b: return a
        seen, Q = {a}, [(x, x) for x in NEXT[a]]
        for x, first in Q:
            if x == b: return first
            if x not in seen: seen.add(x); Q += [(y, first) for y in NEXT[x]]
    for n in range(len(M)):
        g = M[n // 3 * 3:n // 3 * 3 + 3]; now = step(now, max(g, key=lambda x: (g.count(x), x == "A"))); out.append(now)
    for n in range(1, 4):  # يغلق فمه قبل نهاية اللقطة
        if len(out) > 8: out[-n] = None
    for n in range(len(out) - 4, 0, -1):
        if out[n] == out[n + 1] or out[n] in NEXT[out[n + 1]]: break
        out[n] = step(out[n + 1], out[n])
    return out


GEST = {"full": ("open", "heart"), "near": ("heart", "open"), "deep": ("hush", "heart"), "bye": ("open", "heart")}
REST = 55  # أقل ما بين رمشتين بالإطارات: رمشتان في ثانية تبدوان خللاً
@functools.lru_cache(1)
def awake():
    """إطارات السكون التي يرمش فيها ← نظيرها بعين مفتوحة."""
    return {int(k): v for k, v in json.loads((TALK / "box.json").read_text()).get("awake", {}).items()}


def acts(name, n, seed=0):
    """ترتيب المقاطع ليملأ n إطاراً بالضبط: إيماءة ثم سكون، والسكون يطول أو يقصر قليلاً. يعيد رقم الصورة لكل إطار، ويبدأ وينتهي بالسكون نفسه."""
    G = talk_set()[0]; idle = G["idle1"][1]; size = lambda k: G[k][1]; P, used = [], 0
    while len(P) < 12:
        k = GEST[name][len(P) % 2]
        if used + size(k) + max(.75 * idle * (len(P) + 1), 26) > n: break
        P.append(k); used += size(k)
    rest = n - used; m = max(1, round(rest / idle)); gaps = [0] * (len(P) + 1)
    for j in range(m): gaps[j % len(gaps)] += 1
    out, done, c = [], 0, seed
    def play(k, t): a, z = G[k]; out.extend(a + min(z - 1, int((i + .5) * z / t)) for i in range(t))
    for g, k in zip(gaps, P + [None]):
        for _ in range(g): t = round(rest * (done + 1) / m) - round(rest * done / m); play("idle1" if c % 2 == 0 else "idle2", t); done += 1; c += 1
        if k: play(k, size(k))
    A = awake(); shut = [i for i in range(1, n) if out[i] - G["open"][0] in range(9, 11) or out[i] - G["heart"][0] in range(9, 11) or out[i] - G["hush"][0] in range(11, 13)]; i = 0
    while i < n:  # رمشة السكون تُحذف إن قاربتها رمشة أخرى
        if out[i] not in A: i += 1; continue
        j = i
        while j < n and out[j] in A: j += 1
        if any(abs(q - (i + j) // 2) < REST for q in shut): out[i:j] = [A[x] for x in out[i:j]]
        else: shut.append((i + j) // 2)
        i = j
    return out


@functools.lru_cache(12)
def face(f, k):
    """إطار الجسم وفوقه مربع الفم: يُضبط مكانه على البكسل ثم تُنعّم حوافه."""
    _, X, d = talk_set(); b = Image.open(d / f"b_{f:03}.jpg").convert("RGB"); p = TALK / f"m_{ {v: a for a, v in awake().items()}.get(f, f):03}_{k}.jpg"
    if not k or not p.is_file(): return b
    m = Image.open(p).convert("RGB"); w, h = m.size; x, y = X[f][:2]; B, M = np.asarray(b, np.int16), np.asarray(m, np.int16); e = max(3, w // 12); ring = np.ones((h, w), bool); ring[e:-e, e:-e] = False
    far = lambda q: np.abs(B[y + q[1]:y + q[1] + h, x + q[0]:x + q[0] + w] - M)[ring].mean() + .02 * (abs(q[0]) + abs(q[1]))
    dx, dy = min(((i, j) for i in range(-1, 2) for j in range(-1, 2) if 0 <= y + j <= B.shape[0] - h and 0 <= x + i <= B.shape[1] - w), key=far, default=(0, 0))
    a = Image.new("L", (w, h)); ImageDraw.Draw(a).ellipse((w * .06, h * .06, w * .94, h * .94), fill=255); b.paste(m, (x + dx, y + dy), a.filter(ImageFilter.GaussianBlur(w * .035))); return b


@functools.lru_cache(1)
def room(): return Image.open(TALK / "wide.jpg").convert("RGB")
BOOK = (.5, .885)  # وسط الكتاب المفتوح داخل الإطار الطولي: منه يخرج الضوء الذي ينقلنا إلى القصة ويرجعنا منها
SAFE = (.115, .955)  # من أعلى الشعر إلى أسفل الكتاب: لا تقصّه الكاميرا أبداً
ZOOM = {"full": (1, .95), "near": (.89, .86), "deep": (.95, .87), "bye": (.88, .98)}  # ارتفاع الإطار في أول اللقطة وآخرها
def lens(name, u, secs, asp, into=False, out=False, a=None):
    """أين تنظر الكاميرا بعد u من الثانية: مركز وارتفاع بنسبة من ارتفاع الإطار، ثم مقدار ضوء الكتاب. حركة واحدة هادئة في اللقطة، بلا اقتراب مفاجئ، والرأس واليدان والكتاب داخلها دائماً. a: من حيث وقفت لقطته السابقة، فلا يقفز حجمه بين لقطتين متصلتين."""
    e = lambda t: t * t * (3 - 2 * t); b = ZOOM[name][1]; a = a or ZOOM[name][0]; h = a + (b - a) * e(min(1, max(0, u / max(1, secs)))); lo, hi = SAFE; y = min(1 - h / 2, max(h / 2, (lo + hi) / 2)); D = 1.0
    return .5, y, h, FULL * (e(min(1, max(0, 1 - (secs - u) / D))) if into else e(max(0, 1 - u / D)) if out else 0)


FULL = .42  # الضوء يغمر الكتاب ولا يملأ الشاشة: من داخله يفتح المحرك القصة (portal في engine/film.js)، فلا شاشة فارغة أبداً
def gate(name, last, size):
    """موضع الكتاب على الشاشة في آخر اللقطة أو أولها، بنسبة من العرض والارتفاع."""
    _, y, h, _ = lens(name, 1 if last else 0, 1, size[0] / size[1]); return round(BOOK[0], 3), round((BOOK[1] - y + h / 2) / h, 3)
def glow(z, g, cx, cy):
    """ضوء دافئ يكبر من الكتاب حتى يملأ الشاشة."""
    W, H = z.size; w, h = max(8, W // 8), max(8, H // 8); Y, X = np.mgrid[:h, :w]; r = np.hypot((X + .5) * 8 - cx, (Y + .5) * 8 - cy) / math.hypot(max(cx, W - cx), max(cy, H - cy)); R = 1.9 * g; a = np.clip((R - r) / .55, 0, 1); a = a * a * (3 - 2 * a)
    m = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC); return Image.composite(Image.new("RGB", (W, H), (255, 236, 196)), z, m)


def tell(name, secs, say, words, out, size=(1080, 1920), seed=0, into=False, leave=False, fps=24, a=None):
    """الراوي يتكلم: فمه من كلمات المشهد، وجسمه من مكتبة الأداء، والكاميرا تقترب بهدوء. into ينقلنا ضوء الكتاب إلى القصة في آخر المشهد، و leave يرجعنا منها في أوله."""
    n = max(1, round(secs * fps)); M = speak(say, words, secs, fps); A = acts(name, n, seed); W, H = size; asp = W / H; w0, h0 = face(0, None).size; big = asp > w0 / h0 + .02; C = room() if big else None; X = (C.width - w0) // 2 if big else 0; cw = C.width if big else w0; tmp = out.with_suffix(".part.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "15", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(tmp)], stdin=subprocess.PIPE); had = im = None
    try:
        for i in range(n):
            if had != (A[i], M[i]):
                had = (A[i], M[i]); im = face(*had)
                if big: C2 = C.copy(); C2.paste(im, (X, 0)); im = C2
            x, y, h, g = lens(name, i / fps, (n - 1) / fps, asp, into, leave, a); h *= h0; w = h * asp
            if w > cw: w = cw; h = w / asp
            cx = min(cw - w / 2, max(w / 2, X + x * w0)); cy = min(h0 - h / 2, max(h / 2, y * h0)); z = im.resize((W, H), Image.BICUBIC, box=(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
            if g > 0: z = glow(z, g, (X + BOOK[0] * w0 - cx + w / 2) * W / w, (BOOK[1] * h0 - cy + h / 2) * H / h)
            p.stdin.write(z.tobytes())
    finally: p.stdin.close(); bad = p.wait()
    if bad: raise subprocess.CalledProcessError(bad, "ffmpeg")
    tmp.replace(out); return out


def faces(S):
    """لقطات الراوي أمام الكاميرا: رقم المشهد ← (اللقطة، يدخل الكتاب، يخرج منه)."""
    out = {}
    for k in ("open", "end"):
        I = [i for i, s in enumerate(S) if s.get("tell") == k]
        for j, i in enumerate(I):
            t = HUSH.search(S[i].get("narration") or ""); first, last = j == 0, j == len(I) - 1
            name = ("full" if first and k == "open" else "bye" if last and k == "end" and len(I) > 1 else "deep" if t else "near"); prev = out.get(i - 1, ("",))[0]
            if name == prev: name = {"deep": "near", "near": "deep", "full": "near", "bye": "near"}[name]
            out[i] = (name, k == "open" and last, k == "end" and first)
    return out


def front(b, V, w, clip, size, log=lambda m: None):
    """يضع الراوي في مشاهد tell قبل رسم أي صورة."""
    P = faces(b["scenes"])
    if P and not talk_set(): log("إطارات الراوي غير موجودة؛ رُسمت مشاهده بالكود"); return 0
    for s in b["scenes"]: s.pop("portal", None)
    for i, (k, a, z) in P.items():
        h = ZOOM[P[i - 1][0]][1] if i - 1 in P and not z else None; s = b["scenes"][i]; T = V[i].get("words") or []; secs = round(max(V[i]["dur"] + (1.35 if a else 1.0), s.get("hold") or 0, 2.6), 1); f = w / f"tell4_{k}_{i}_{zlib.crc32(json.dumps([s.get('narration'), T, secs, a, z, size, h]).encode()):08x}.mp4"
        if not f.exists(): tell(k, secs, s.get("narration"), T, f, size, i, a, z, a=h)
        s["hold"] = secs; clip(s, i, f)  # المقطع كاملاً: كان يُقص آخره فيضيع الضوء
        t = b["scenes"][i + 1] if a and i + 1 < len(b["scenes"]) else s if z and i else None
        if t is not None and (t is s or not t.get("tell")): t["portal"] = {"k": "in" if a else "out", **dict(zip("xy", gate(k, a, size)))}; t["transition"] = "fade"
    return len(P)


def dress(b, V, w, clip, log=lambda m: None):
    """يضع اللقطات في اللوحة قبل رسم أي صورة، فلا تُصرف حصة الصور. clip(مشهد، رقمه، الملف)."""
    if not ready(): log("لقطات 3D غير موجودة؛ أكمل بالرسم العادي"); return 0
    P = plan(b["scenes"])
    for i, k in P.items():
        secs = round(max(V[i]["dur"] + 1.2, b["scenes"][i].get("hold") or 0, 3), 1); s = b["scenes"][i]; T = V[i].get("words") or []
        h = ZOOM[TALKS[P[i - 1]]][1] if P.get(i - 1) in TALKS else None
        f = w / (f"d3_v4_{k}_{i}_{zlib.crc32(json.dumps([s.get('narration'), T, secs, h]).encode()):08x}.mp4" if k in TALKS else f"d3_{k}_{secs}.mp4")
        if not f.exists(): tell(TALKS[k], secs, s.get("narration"), T, f, (1080, 1920), i, a=h) if k in TALKS else build(k, secs, f)
        clip(s, i, f)
    return len(P)
