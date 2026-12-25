"""ذاكرة القناة: ما نُشر، ومنع التكرار، وقراءة إحصاءات يوتيوب، واقتراح الأفكار."""
from __future__ import annotations
import csv, difflib, io, re, statistics as st, time
from . import config, llm
from .net import ApiError
from .voice import norm, words_of
FILE = lambda: config.DATA / "channel_memory.json"
STOP = {norm(x) for x in "في من على إلى عن هذا هذه التي الذي كان كانت لم لا ما أن إن كل ثم أو هو هي مع قد لكن بعد قبل عند بين".split()}


def memory(): return config.read_json(FILE(), {}) or {}
def past(n=25): return "\n".join(f"- {e['title']} | عالم: {e.get('world', '')} | نمط: {e.get('style', '')}" for e in memory().get("episodes", [])[-n:]) or "لا يوجد"
def lessons(n=8): return [x["t"] for x in memory().get("lessons", [])[-n:]]
def learn(t):
    """يحفظ طلب إصلاح كتبه صاحب القناة كدرس للفيديوهات القادمة."""
    t = " ".join(str(t).split())[:180]
    if len(t) < 12: return
    with config._LOCK:
        m = memory(); L = [x for x in m.get("lessons", []) if difflib.SequenceMatcher(None, x["t"], t).ratio() < .8]; m["lessons"] = (L + [{"t": t, "at": time.strftime("%Y-%m-%d")}])[-30:]; config.write_json(FILE(), m)
def forget(i):
    with config._LOCK:
        m = memory(); L = m.get("lessons", [])
        if 0 <= i < len(L): L.pop(i); m["lessons"] = L; config.write_json(FILE(), m)
def sig(b): return sorted({norm(w) for s in b["scenes"] for w in words_of(s["narration"]) if len(norm(w)) > 3} - STOP)


def remember(pid, b, world=""):
    with config._LOCK:
        m = memory(); m["episodes"] = [e for e in m.get("episodes", []) if e["id"] != pid] + [{"id": pid, "title": b["title"], "style": b["style"], "world": world or " / ".join(dict.fromkeys(s["set"]["name"] for s in b["scenes"]))[:120], "sig": sig(b)[:400], "at": time.strftime("%Y-%m-%d")}]; config.write_json(FILE(), m)


def similarity(b, pid=None):
    A = set(sig(b)); best = (0, None)
    for e in memory().get("episodes", []):
        if e["id"] == pid or (" — الجزء " in b["title"] and e["title"].split(" — الجزء ")[0] == b["title"].split(" — الجزء ")[0]): continue  # أجزاء القصة الواحدة تتشابه طبعاً
        B = set(e.get("sig", [])); s = max(len(A & B) / max(1, len(A | B)), difflib.SequenceMatcher(None, b["title"], e["title"]).ratio() * .5); best = max(best, (s, e["title"]), key=lambda x: x[0])
    return best


COLS = {"title": ("عنوان الفيديو", "video title", "title", "المحتوى"), "views": ("المشاهدات", "views"), "ctr": ("نسبة النقر", "click-through rate", "ctr"), "watch": ("متوسط نسبة المشاهدة", "average percentage viewed"), "avg": ("متوسط مدة المشاهدة", "average view duration"), "subs": ("المشتركون", "subscribers"), "imp": ("مرات الظهور", "impressions")}
def _n(v):
    v = str(v or "").translate(str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")).replace(",", "").replace("٬", "").replace("%", "").strip()
    if re.fullmatch(r"\d+:\d\d(:\d\d)?", v): p = [int(x) for x in v.split(":")]; return sum(x * 60 ** i for i, x in enumerate(reversed(p)))
    try: return float(v)
    except ValueError: return None


def analyze(text):
    """ملف CSV من YouTube Studio ← تشخيص واضح بلا تخمين."""
    R = list(csv.DictReader(io.StringIO(text.lstrip("\ufeff")))); H = list(R[0]) if R else []
    pickc = lambda ks: next((h for k in ks for h in H if h and h.strip().lower() == k), None) or next((h for k in ks for h in H if h and k in h.lower()), None); C = {k: pickc(v) for k, v in COLS.items()}
    if not C["title"] or not C["views"]: raise ApiError("لم أجد عمودي العنوان والمشاهدات. نزّل «بيانات الجدول» من إحصاءات YouTube Studio بصيغة CSV", fatal=True)
    V = [{k: (r.get(c) if k == "title" else _n(r.get(c))) for k, c in C.items() if c} for r in R]; V = [v for v in V if v.get("title") and v["title"].strip().lower() not in ("total", "الإجمالي", "المجموع") and v.get("views") is not None]
    if not V: raise ApiError("الجدول فارغ", fatal=True)
    V.sort(key=lambda v: -v["views"]); med = st.median(v["views"] for v in V); T = []
    m = lambda k: st.median([v[k] for v in V if v.get(k) is not None] or [0]); T.append(f"حللت {len(V)} فيديو. وسيط المشاهدات {med:,.0f}، وأعلى فيديو «{V[0]['title']}» بـ {V[0]['views']:,.0f}.")
    if C["ctr"]:
        for v in [v for v in V if (v.get("ctr") or 99) < m("ctr") * .8 and (v.get("watch") or 0) >= m("watch")][:3]: T.append(f"«{v['title']}»: من يدخل يكمل، لكن قليلون ينقرون ({v['ctr']}%). غيّر العنوان والصورة فقط.")
    if C["watch"]:
        for v in [v for v in V if (v.get("watch") or 999) < m("watch") * .8 and (v.get("ctr") or 0) >= m("ctr")][:3]: T.append(f"«{v['title']}»: النقر جيد لكن المشاهد يغادر مبكراً ({v['watch']}%). المشكلة في البداية أو في وعد العنوان.")
    top = V[:max(3, len(V) // 4)]; low = V[len(V) // 2:]; f = lambda X: {w for v in X for w in {norm(q) for q in words_of(v["title"])} - STOP if len(w) > 2}; good = [w for w in f(top) - f(low) if sum(w in {norm(q) for q in words_of(v["title"])} for v in top) > 1]
    if good: T.append("كلمات تتكرر في الأنجح وتغيب عن الأضعف: " + "، ".join(good[:6]) + ".")
    if len(V) < 12: T.append("العدد قليل، فاعتبر هذه مؤشرات لا أحكاماً.")
    with config._LOCK: M = memory(); M["stats"] = {"at": time.strftime("%Y-%m-%d"), "top": [v["title"] for v in V[:8]], "low": [v["title"] for v in V[-5:]], "tips": T}; config.write_json(FILE(), M)
    return {"tips": T, "top": V[:8], "count": len(V)}


SEEDS = ["ماذا لو استيقظت مدينة كاملة بلا ذاكرة؟", "الرجل الذي حفر نفقاً ليرى النجوم", "كيف قاس عالم قديم حجم الأرض بعصا وظل؟", "آخر رسالة من سفينة لا تصل", "القط الذي كان يعرف موعد المطر", "لماذا نحلم؟ رحلة داخل ليلة واحدة", "الباب الذي يفتح على الأمس", "حارس المكتبة التي تكتب نفسها"]
def ideas(topic="", log=print):
    s = memory().get("stats", {}); ch = config.settings()["channel"]
    def chk(j):
        x = [i for i in j.get("ideas", []) if isinstance(i, dict) and i.get("title")]
        if len(x) < 4: raise ValueError("أريد 8 أفكار في ideas")
        return x[:8]
    try: return {"ideas": llm.ask("أنت محرر قناة يوتيوب عربية. تقترح أفكاراً أصلية قابلة للرسم، ولا تعد بأرقام مشاهدات.", f"القناة: {ch['name']} — {ch['topic']}\nمجال مطلوب: {topic or 'حر'}\nحلقات سابقة:\n{past()}\nالأنجح: {s.get('top', [])}\nالأضعف: {s.get('low', [])}\n" + 'أعد JSON: {"ideas":[{"title":"","hook":"أول جملة","why":"سبب واحد محدد","style":"cartoon|anime|cinematic|storybook|documentary|comic|clay|paper|rubber|stars|history|chibi","shape":"9:16|16:9"}]} بثماني أفكار متنوعة.', js=True, temp=1, log=log, check=chk), "source": "ai"}
    except ApiError as e: return {"ideas": [{"title": t, "hook": "", "why": "", "style": "cartoon", "shape": "9:16"} for t in SEEDS], "source": "seed", "note": str(e)}
