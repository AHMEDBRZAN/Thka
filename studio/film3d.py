"""خيار «ثلاثي الأبعاد»: لقطات Blender المجسّمة (studio3d) مكان مشاهد القصة المرسومة. الصوت والترجمة والبطاقات والمكساج كما هي."""
from __future__ import annotations
import re, subprocess
from . import config

SRC = config.ROOT / "studio3d/show/film1.mp4"
FACE, WATCH = (.13, .05, .74, .74), (0, .28, .72, .72)  # قصّ أقرب: يسار، أعلى، عرض، ارتفاع
SHOTS = {  # الاسم: (بداية، نهاية، القص، يُعكس يميناً ويساراً)
    "boy_rise": (8.7, 12.7, None, False), "boy_down": (7.92, 9.5, None, False), "boy_look": (10.5, 12.7, None, False),
    "boy_down_near": (7.92, 9.5, FACE, True), "boy_look_near": (10.5, 12.7, FACE, True),
    "watch_wide": (0, 7.8, None, False), "watch_near": (3.6, 7.8, None, False), "watch_low": (0, 4.2, WATCH, False)}
SWAP = {"story", "image", "closeup", "hero"}  # ما يُرسم كرتوناً يصير لقطة مجسّمة، والبطاقات والمجسمات تبقى
TIME = re.compile(r"(?<![\u0621-\u064a])(?:و|ف|ب|ل|ك)?(?:ال|لل)?(?:ساع(?:ة|ات|تين|ت[يهك]\w*)|وقت\w*|زمن\w*|زمان\w*|دقيقة|دقائق|ثانية|ثوان\w*|عقارب\w*|عقرب\w*|تاريخ\w*|قديم\w*|سنة|سنوات|سنين|عام|أعوام|قرن|قرون|جد[يهك]?|جدها|ماضي|ذكرى|ذكريات)(?![\u0621-\u064a])")
LOW = {"sad", "scared", "tired", "thinking", "worried", "crying", "ashamed", "angry", "afraid"}
GUIDE = """[فيديو ثلاثي الأبعاد] المتاح مجسّماً: ولد في غرفته ليلاً يحمل ساعة جيب قديمة، وينظر إليها أو إلى المشاهد، ولقطات للساعة نفسها. لا أماكن ولا شخصيات غيرها.
- اكتب السرد بصوت الراوي وحده، ولا تعتمد على أن يرى المشاهد شخصيات أو أماكن أخرى: ما لا يُرى يُحكى.
- إن كان في الموضوع شيء يُشرح شكله أو تركيبه فاجعل له مشهد blender مع template: model وقطع parts من تصميمك، بحد أقصى مشهدين.
- للأرقام والمقارنات استعمل بطاقات number و chart و compare."""


def ready(): return SRC.is_file()


def feel(s): return next((a.get("emotion") for a in s.get("actors") or [] if a.get("emotion") and a["emotion"] != "neutral"), "neutral")


def plan(S):
    """اللقطة المناسبة لكل مشهد: رقم المشهد ← اسمها. لا تتكرر اللقطة نفسها مرتين متتاليتين."""
    out, last, n = {}, None, {}
    ix = [i for i, s in enumerate(S) if s["type"] in SWAP and not s.get("media")]
    for i in ix:
        s = S[i]; k = "watch" if TIME.search(re.sub(r"[\u064b-\u0652]", "", s.get("narration") or "")) else "low" if feel(s) in LOW else "look"
        L = ["boy_rise"] if i == ix[0] and k != "watch" else {"watch": ["watch_wide", "boy_down", "watch_near", "boy_down_near", "watch_low"], "low": ["boy_down", "boy_down_near", "watch_near"], "look": ["boy_look", "boy_look_near", "boy_rise"]}[k]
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


def dress(b, V, w, clip, log=lambda m: None):
    """يضع اللقطات في اللوحة قبل رسم أي صورة، فلا تُصرف حصة الصور. clip(مشهد، رقمه، الملف)."""
    if not ready(): log("لقطات 3D غير موجودة؛ أكمل بالرسم العادي"); return 0
    P = plan(b["scenes"])
    for i, k in P.items():
        secs = round(max(V[i]["dur"] + 1.2, b["scenes"][i].get("hold") or 0, 3), 1); f = w / f"d3_{k}_{secs}.mp4"
        if not f.exists(): build(k, secs, f)
        clip(b["scenes"][i], i, f)
    return len(P)
