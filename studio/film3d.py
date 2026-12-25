"""خيار «ثلاثي الأبعاد»: لقطات Blender المجسّمة (studio3d) مكان مشاهد القصة المرسومة. الصوت والترجمة والبطاقات والمكساج كما هي."""
from __future__ import annotations
import functools, json, re, subprocess, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import config
from .voice import words_of

SRC = config.ROOT / "studio3d/show/film1.mp4"
TALK = config.ROOT / "studio3d/show/talk"  # b_001.jpg جسم الولد، و m_001_A.jpg مربع فمه لكل شكل، و box.json مكانه
LEAD, BEAT = .35, 12  # الصوت يبدأ بعد أول المشهد بهذا القدر، والرسم 12 إطاراً في الثانية
TALKS = {"talk": (None, False), "talk_near": ((.06, .08, .88, .88), False), "talk_side": (None, True)}
FACE, WATCH = (.13, .05, .74, .74), (0, .28, .72, .72)  # قصّ أقرب: يسار، أعلى، عرض، ارتفاع
SHOTS = {  # الاسم: (بداية، نهاية، القص، يُعكس يميناً ويساراً)
    "boy_rise": (8.7, 12.7, None, False), "boy_down": (7.92, 9.5, None, False), "boy_look": (10.5, 12.7, None, False),
    "boy_down_near": (7.92, 9.5, FACE, True), "boy_look_near": (10.5, 12.7, FACE, True),
    "watch_wide": (0, 7.8, None, False), "watch_near": (3.6, 7.8, None, False), "watch_low": (0, 4.2, WATCH, False)}
SWAP = {"story", "image", "closeup", "hero"}  # ما يُرسم كرتوناً يصير لقطة مجسّمة، والبطاقات والمجسمات تبقى
TIME = re.compile(r"(?<![\u0621-\u064a])(?:و|ف|ب|ل|ك)?(?:ال|لل)?(?:ساع(?:ة|ات|تين|ت[يهك]\w*)|وقت\w*|زمن\w*|زمان\w*|دقيقة|دقائق|ثانية|ثوان\w*|عقارب\w*|عقرب\w*|تاريخ\w*|قديم\w*|سنة|سنوات|سنين|عام|أعوام|قرن|قرون|جد[يهك]?|جدها|ماضي|ذكرى|ذكريات)(?![\u0621-\u064a])")
LOW = {"sad", "scared", "tired", "thinking", "worried", "crying", "ashamed", "angry", "afraid"}
GUIDE = """[فيديو ثلاثي الأبعاد] المتاح مجسّماً: ولد في غرفته ليلاً أمام طاولة عليها ساعة جيب قديمة، يكلّم المشاهد وفمه ويداه يتحركان مع الكلام، ولقطات للساعة نفسها. لا أماكن ولا شخصيات غيرها.
- المتكلم هو الراوي وحده (narrator)، والولد هو من ينطق كلامه أمام المشاهد: اكتبه حديثاً مباشراً بجمل قصيرة، بلا حوار بين شخصيات. ما لا يُرى يُحكى.
- إن كان في الموضوع شيء يُشرح شكله أو تركيبه فاجعل له مشهد blender مع template: model وقطع parts من تصميمك، بحد أقصى مشهدين.
- للأرقام والمقارنات استعمل بطاقات number و chart و compare."""


# ما يعمل فعلاً في هذا الوضع: تعرضه صفحة «اصنع» وحده
CHARS = [{"id": "boy", "name": "الولد", "say": "يتكلم بفمه ويديه", "img": "dboy"}, {"id": "watch", "name": "ساعة الجد", "say": "لقطات قريبة ودقّات", "img": "dwatch"}]
KITS = ("whatif", "breakdown", "graph", "countdown")
SECONDS = (30, 60, 90)
STORIES = [  # أفكار أصلية تكفيها الغرفة والولد والساعة
    ("الساعة المتأخرة", "ساعة جدي كانت تتأخر خمس دقائق كل يوم، ورفض أن يصلحها. بعد سنوات فهمت أنه كان يؤخرها عمداً ليبقى معنا خمس دقائق أطول"),
    ("الدقيقة الضائعة", "لماذا تمر ساعة اللعب كأنها دقيقة، وتمر دقيقة الانتظار كأنها ساعة؟ ولد يجرّب ذلك بساعة جده"),
    ("الرسالة داخل الساعة", "ولد فتح ظهر ساعة جده فوجد كلمة واحدة محفورة بالداخل، وظل أسبوعاً يسأل عن معناها حتى فهمها وحده"),
    ("ماذا داخل ساعة الجيب؟", "ماذا يوجد داخل ساعة الجيب؟ كيف يحوّل نابض صغير حركته إلى دقّات منتظمة"),
    ("لو توقف الزمن", "ماذا لو توقف الزمن دقيقة واحدة وبقيت أنت وحدك تتحرك؟"),
    ("قبل الساعات", "كيف عرف الناس الوقت قبل اختراع الساعات؟ من الظل إلى الماء إلى النابض")]


def ready(): return SRC.is_file()


@functools.lru_cache(1)
def talk_set():
    """إطارات الولد المتكلم. ينقصها إطار؟ يحل محله أقرب إطار مرسوم، فلا يتوقف الفيديو."""
    try: B = json.loads((TALK / "box.json").read_text())
    except (OSError, ValueError): return None
    F = sorted(int(k) for k in B if (TALK / f"b_{int(k):03}.jpg").is_file()); return ({n: min(F, key=lambda f: min(abs(f - n), 40 - abs(f - n))) for n in range(1, 41)}, B) if len(F) >= 20 else None


def feel(s): return next((a.get("emotion") for a in s.get("actors") or [] if a.get("emotion") and a["emotion"] != "neutral"), "neutral")


def plan(S):
    """اللقطة المناسبة لكل مشهد: رقم المشهد ← اسمها. لا تتكرر اللقطة نفسها مرتين متتاليتين."""
    out, last, n = {}, None, {}
    ix = [i for i, s in enumerate(S) if s["type"] in SWAP and not s.get("media")]
    for i in ix:
        s = S[i]; k = "watch" if TIME.search(re.sub(r"[\u064b-\u0652]", "", s.get("narration") or "")) else "low" if feel(s) in LOW else "look"
        L = {"watch": ["watch_wide", "talk", "watch_near", "talk_side", "watch_low", "talk_near"], "low": ["talk_near", "boy_down", "talk", "talk_side"], "look": ["talk", "talk_near", "talk_side"]}[k] if talk_set() else ["boy_rise"] if i == ix[0] and k != "watch" else {"watch": ["watch_wide", "boy_down", "watch_near", "boy_down_near", "watch_low"], "low": ["boy_down", "boy_down_near", "watch_near"], "look": ["boy_look", "boy_look_near", "boy_rise"]}[k]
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


@functools.lru_cache(220)
def face(f, k):
    """إطار الجسم وفوقه مربع الفم: يُضبط مكانه على البكسل ثم تُنعّم حوافه."""
    b = Image.open(TALK / f"b_{f:03}.jpg").convert("RGB"); p = TALK / f"m_{f:03}_{k}.jpg"
    if not k or not p.is_file(): return b
    m = Image.open(p).convert("RGB"); w, h = m.size; x, y = talk_set()[1][str(f)][:2]; B, M = np.asarray(b, np.int16), np.asarray(m, np.int16); e = max(3, w // 12); ring = np.ones((h, w), bool); ring[e:-e, e:-e] = False
    far = lambda q: np.abs(B[y + q[1]:y + q[1] + h, x + q[0]:x + q[0] + w] - M)[ring].mean()
    dx, dy = min(((i, j) for i in range(-2, 3) for j in range(-2, 3) if 0 <= y + j <= B.shape[0] - h and 0 <= x + i <= B.shape[1] - w), key=far, default=(0, 0))
    a = Image.new("L", (w, h)); ImageDraw.Draw(a).ellipse((w * .06, h * .06, w * .94, h * .94), fill=255); b.paste(m, (x + dx, y + dy), a.filter(ImageFilter.GaussianBlur(w * .035))); return b


def talk(name, secs, say, words, out, seed=0):
    """الولد يتكلم: فمه من كلمات المشهد، ويداه ورأسه من الحلقة المرسومة ذهاباً ثم إياباً فلا تتكرر الحركة نفسها."""
    crop, flip = TALKS[name]; near = talk_set()[0]; M = mouths(say, words, secs); w, h = face(near[1], None).size
    vf = (f"crop=iw*{crop[2]}:ih*{crop[3]}:iw*{crop[0]}:ih*{crop[1]}," if crop else "") + ("hflip," if flip else "") + "scale=720:1280:flags=lanczos,unsharp=5:5:.45,setsar=1"; tmp = out.with_suffix(".part.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(BEAT), "-i", "-", "-vf", vf, "-r", "24", "-c:v", "libx264", "-crf", "15", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(tmp)], stdin=subprocess.PIPE)
    try:
        for n, k in enumerate(M): q = (n + seed) % 80; p.stdin.write(face(near[(q if q < 40 else (80 - q) % 40) + 1], k).tobytes())
    finally: p.stdin.close(); bad = p.wait()
    if bad: raise subprocess.CalledProcessError(bad, "ffmpeg")
    tmp.replace(out); return out


def dress(b, V, w, clip, log=lambda m: None):
    """يضع اللقطات في اللوحة قبل رسم أي صورة، فلا تُصرف حصة الصور. clip(مشهد، رقمه، الملف)."""
    if not ready(): log("لقطات 3D غير موجودة؛ أكمل بالرسم العادي"); return 0
    P = plan(b["scenes"])
    for i, k in P.items():
        secs = round(max(V[i]["dur"] + 1.2, b["scenes"][i].get("hold") or 0, 3), 1); s = b["scenes"][i]; T = V[i].get("words") or []
        f = w / (f"d3_{k}_{i}_{zlib.crc32(json.dumps([s.get('narration'), T, secs]).encode()):08x}.mp4" if k in TALKS else f"d3_{k}_{secs}.mp4")
        if not f.exists(): talk(k, secs, s.get("narration"), T, f, i * 24 % 80 if i != min(P) else 0) if k in TALKS else build(k, secs, f)
        clip(s, i, f)
    return len(P)
