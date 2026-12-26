"""الراوي المجسّم: شخصية القناة. يحكي أمام الكاميرا في أول الفيديو وآخره، أو طوال الفيديو في الوضع ثلاثي الأبعاد.
إطاراته مرسومة مسبقاً (studio3d/narrator)، فيركّبها أي جهاز بلا كرت شاشة: الجسم، وفوقه مربع الفم حسب الحرف المنطوق، ثم حركة الكاميرا."""
from __future__ import annotations
import functools, json, math, re, subprocess, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import config
from .voice import words_of

SRC = config.ROOT / "studio3d/show/film1.mp4"
TALK = config.ROOT / "studio3d/show/narrator"  # b_001.jpg الجسم، و m_001_A.jpg مربع الفم لكل شكل، و box.json مكانه، و wide.jpg الغرفة العريضة
LEAD, BEAT = .35, 12  # الصوت يبدأ بعد أول المشهد بهذا القدر، والرسم 12 إطاراً في الثانية
LOOP, DEEP = 40, 24  # حلقة الحديث ثم حلقة السرّ (ينحني ويهمس والكتاب يضيء)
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
    """إطارات الراوي. ينقصها إطار؟ يحل محله أقرب إطار من حلقته، فلا يتوقف الفيديو."""
    try: B = json.loads((TALK / "box.json").read_text())
    except (OSError, ValueError): return None
    F = {int(k) for k in B if (TALK / f"b_{int(k):03}.jpg").is_file()}; N = {}
    for a, n in ((1, LOOP), (LOOP + 1, DEEP)):
        own = [f for f in F if a <= f < a + n]
        if len(own) < n / 2: return None
        N.update({f: min(own, key=lambda q: min(abs(q - f), n - abs(q - f))) for f in range(a, a + n)})
    return N, B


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


def mouths(say, words, secs):
    """شكل الفم لكل إطار من حروف الكلمة المنطوقة في تلك اللحظة: A مفتوح، E عريض، O مضموم، S أسنان، None مغلق."""
    out = [None] * max(1, round(secs * BEAT)); W = words_of(say or "")
    for j, (a, z) in enumerate(words or []):
        w = W[j] if j < len(W) else ""; L = [SHAPE[c] for c in re.sub(r"^ال(?=.{2})", "ل", w) if c in SHAPE] or ["E"]; a, z = (a + LEAD) * BEAT, (z + LEAD) * BEAT
        for n in range(int(a), min(len(out), max(int(a) + 1, round(z)))): out[n] = L[min(len(L) - 1, max(0, int((n - a) / max(.5, z - a) * len(L))))]
    for n in range(1, len(out)):  # لا يثبت الفم على شكل واحد طول الكلمة
        if out[n] and n > 1 and out[n] == out[n - 1] == out[n - 2]: out[n] = {"A": "E", "E": "S", "O": "E", "S": "E"}[out[n]]
    return out


@functools.lru_cache(40)
def face(f, k):
    """إطار الجسم وفوقه مربع الفم: يُضبط مكانه على البكسل ثم تُنعّم حوافه."""
    b = Image.open(TALK / f"b_{f:03}.jpg").convert("RGB"); p = TALK / f"m_{f:03}_{k}.jpg"
    if not k or not p.is_file(): return b
    m = Image.open(p).convert("RGB"); w, h = m.size; x, y = talk_set()[1][str(f)][:2]; B, M = np.asarray(b, np.int16), np.asarray(m, np.int16); e = max(3, w // 12); ring = np.ones((h, w), bool); ring[e:-e, e:-e] = False
    far = lambda q: np.abs(B[y + q[1]:y + q[1] + h, x + q[0]:x + q[0] + w] - M)[ring].mean()
    dx, dy = min(((i, j) for i in range(-2, 3) for j in range(-2, 3) if 0 <= y + j <= B.shape[0] - h and 0 <= x + i <= B.shape[1] - w), key=far, default=(0, 0))
    a = Image.new("L", (w, h)); ImageDraw.Draw(a).ellipse((w * .06, h * .06, w * .94, h * .94), fill=255); b.paste(m, (x + dx, y + dy), a.filter(ImageFilter.GaussianBlur(w * .035))); return b


@functools.lru_cache(1)
def room(): return Image.open(TALK / "wide.jpg").convert("RGB")
BOOK = (.388, .845)  # صورة الكتاب المفتوح داخل الإطار الطولي: منها ندخل إلى القصة ونخرج
def lens(name, u, secs, asp, into=False, out=False):
    """أين تنظر الكاميرا بعد u من الثانية: مركز وارتفاع بنسبة من ارتفاع الإطار، ثم مقدار الوهج."""
    e = lambda t: t * t * (3 - 2 * t); v = e(min(1, u / max(1, secs))); wide = asp > .7
    x, y, h = {"full": (.5, .5, 1 - .07 * v), "near": (.5, .43 if not wide else .44, .72 - .05 * v), "deep": (.5, .50, .86 - .10 * v), "bye": (.5, .5, .90 + .10 * v)}[name]; g = 0; D = .95
    k = e(max(0, 1 - (secs - u) / D)) if into else e(max(0, 1 - u / D)) if out else 0
    if k > 0: k2 = k * k * (.35 + .65 * k); x, y = x + (BOOK[0] - x) * k ** .8, y + (BOOK[1] - y) * k ** .8; h = h * (.085 / h) ** k2; g = max(0, k - .62) / .38
    return x, y, h, g


def tell(name, secs, say, words, out, size=(1080, 1920), seed=0, into=False, leave=False, fps=24):
    """الراوي يتكلم: فمه من كلمات المشهد، وجسمه من الحلقة المرسومة، والكاميرا تقترب بهدوء. into تدخل الكتاب في آخر المشهد، و leave تخرج منه في أوله."""
    near = talk_set()[0]; M = mouths(say, words, secs); W, H = size; asp = W / H; w0, h0 = face(near[1], None).size; big = asp > w0 / h0 + .02; C = room() if big else None; X = (C.width - w0) // 2 if big else 0; cw = C.width if big else w0; deep = name == "deep"; n0, L = (LOOP, DEEP) if deep else (0, LOOP); tmp = out.with_suffix(".part.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "15", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(tmp)], stdin=subprocess.PIPE); had = im = None
    try:
        for i in range(max(1, round(secs * fps))):
            u = i / fps; n = min(len(M) - 1, int(u * BEAT)); q = (n + seed) % (2 * L); f = near[n0 + (q if q < L else 2 * L - 1 - q) + 1]
            if had != (f, M[n]):
                had = (f, M[n]); im = face(f, M[n])
                if big: C2 = C.copy(); C2.paste(im, (X, 0)); im = C2
            x, y, h, g = lens(name, u, secs, asp, into, leave); h *= h0; w = h * asp
            if w > cw: w = cw; h = w / asp
            cx = min(cw - w / 2, max(w / 2, X + x * w0)); cy = min(h0 - h / 2, max(h / 2, y * h0)); z = im.resize((W, H), Image.BICUBIC, box=(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
            if g > 0: z = Image.blend(z, Image.new("RGB", (W, H), (255, 236, 196)), min(1, g))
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
    for i, (k, a, z) in P.items():
        s = b["scenes"][i]; T = V[i].get("words") or []; secs = round(max(V[i]["dur"] + (1.35 if a else 1.0), s.get("hold") or 0, 2.6), 1); f = w / f"tell_{k}_{i}_{zlib.crc32(json.dumps([s.get('narration'), T, secs, a, z, size]).encode()):08x}.mp4"
        if not f.exists(): tell(k, secs, s.get("narration"), T, f, size, i * 17 % 60, a, z)
        clip(s, i, f)
    return len(P)


def dress(b, V, w, clip, log=lambda m: None):
    """يضع اللقطات في اللوحة قبل رسم أي صورة، فلا تُصرف حصة الصور. clip(مشهد، رقمه، الملف)."""
    if not ready(): log("لقطات 3D غير موجودة؛ أكمل بالرسم العادي"); return 0
    P = plan(b["scenes"])
    for i, k in P.items():
        secs = round(max(V[i]["dur"] + 1.2, b["scenes"][i].get("hold") or 0, 3), 1); s = b["scenes"][i]; T = V[i].get("words") or []
        f = w / (f"d3_{k}_{i}_{zlib.crc32(json.dumps([s.get('narration'), T, secs]).encode()):08x}.mp4" if k in TALKS else f"d3_{k}_{secs}.mp4")
        if not f.exists(): tell(TALKS[k], secs, s.get("narration"), T, f, (1080, 1920), i * 24 % 80 if i != min(P) else 0) if k in TALKS else build(k, secs, f)
        clip(s, i, f)
    return len(P)
