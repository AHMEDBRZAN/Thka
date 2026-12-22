"""ذاكرة الأخطاء الدائمة: كل عيب اكتشفه مدقق وأُصلح يُحفظ هنا، ويُمنع في كل فيديو بعده."""
from __future__ import annotations
import difflib, re, time
from . import config
from .voice import DIAC, norm, words_of

FILE = lambda: config.DATA / "lessons.json"
# الرمز: (اسم العيب، القاعدة التي يلتزم بها المخرج، كيف يُمنع)
CODES = {
    "giant": ("شخصية أكبر من المكان", "الشخصيات بحجم إنسان: البيوت والأشجار أعلى منها بكثير، وscale بين 0.7 و1.08", "الخلفية مثبتة عند مستوى العين وتكبر مع الشخصية"),
    "shaky": ("كاميرا تهتز أو تغيّر اتجاهها", "حركة كاميرا واحدة بطيئة في اللقطة: push أو pull أو still", "لا اهتزاز خارج مشاهد الضرب"),
    "fast": ("كاميرا أسرع من العين", "لا pan إلا مع شخصية تمشي", "سرعة الكاميرا محدودة"),
    "jump": ("قفزة بين لقطتين متشابهتين", "كل قطع ينقل إلى حجم لقطة مختلف أو شخص آخر", "تُدمج اللقطتان"),
    "short": ("لقطة خاطفة", "كل لقطة ثانيتان على الأقل إلا في القتال", "تُحذف اللقطة القصيرة"),
    "unseen": ("المتكلم لا يظهر", "من يتكلم يكون في وسط اللقطة ووجهه ظاهر", "الكاميرا تنتقل إلى المتكلم"),
    "crop": ("رأس مقصوص", "الرأس كله داخل اللقطة المتوسطة والواسعة", "لقطة أوسع"),
    "overlap": ("شخصية فوق شخصية", "22 على الأقل بين كل شخصيتين", "تُبعد إحداهما"),
    "backward": ("مشي إلى الخلف", "من يمشي يلتفت إلى جهة سيره", "يُصحح الاتجاه"),
    "dizzy": ("التفاتات كثيرة بلا سبب", "التفاتة واحدة في الجملة ولها سبب", "تُحذف الالتفاتات الزائدة"),
    "slip": ("انزلاق أسرع من المشي", "المشي 16 وحدة في الثانية والركض 34", "تطول مدة المشي"),
    "teleport": ("شخصية تنتقل فجأة بين مشهدين", "الشخصية تبدأ المشهد من حيث وقفت في السابق إن كان المكان نفسه", "تبدأ من مكانها السابق"),
    "wobble": ("الصورة النهائية ترتجف", "لا حركات كاميرا متعاكسة متقاربة", "كاميرا أهدأ")}


def book(): m = config.read_json(FILE(), {}) or {}; return {"codes": m.get("codes") or {}, "notes": m.get("notes") or [], "say": m.get("say") or {}}
def _edit(f):
    with config._LOCK: m = book(); f(m); config.write_json(FILE(), m)


def seen(codes, title=""):
    """عيوب حركة أُصلحت الآن. تُعدّ وتبقى قاعدتها ملزمة."""
    def f(m):
        for c in codes:
            if c in CODES: x = m["codes"].setdefault(c, {"n": 0, "first": time.strftime("%Y-%m-%d")}); x.update(n=x["n"] + 1, last=time.strftime("%Y-%m-%d"), title=str(title)[:60])
    codes and _edit(f)


def note(problem, fix="", who=""):
    """عيب وجده مدقق وأُصلح: يصير قاعدة يقرؤها المخرج والمدققون."""
    t = " ".join(str(problem).split())[:170]
    if len(t) < 10: return
    def f(m):
        old = next((x for x in m["notes"] if difflib.SequenceMatcher(None, x["t"], t).ratio() > .72), None)
        if old: old["n"] += 1; old["last"] = time.strftime("%Y-%m-%d")
        else: m["notes"] = (m["notes"] + [{"t": t, "fix": " ".join(str(fix).split())[:170], "who": who, "n": 1, "last": time.strftime("%Y-%m-%d")}])[-60:]
    _edit(f)


def spell(before, after):
    """كلمة صُحح نطقها بالتشكيل مرة، فتُنطق صحيحة دائماً. يعيد ما حفظه."""
    A, B = words_of(before), words_of(after); clean = lambda w: re.sub(r"[^\w\u0610-\u061a\u064b-\u065f\u0670]", "", w); got = {}
    if [norm(a) for a in A] != [norm(b) for b in B]: return got
    for a, b in zip(A, B):
        a, b = clean(a), clean(b)
        if a != b and DIAC.search(b) and len(norm(b)) > 2: got[norm(b)] = b
    got and _edit(lambda m: m.update(say=dict(list({**m["say"], **got}.items())[-300:]))); return got


def voiced(text):
    """النص كما يُنطق: الكلمات التي سبق تصحيحها تُكتب بتشكيلها. الشاشة لا تتغير."""
    S = book()["say"]
    if not S or not text: return text
    def one(m): w = m[0]; return S[norm(w)] if norm(w) in S and not DIAC.search(w) else w
    return re.sub(r"[\w\u064b-\u065f\u0670]+", one, text)


def rules(n=14):
    """ما يُحقن في عمل المخرج والناقد والمدققين."""
    m = book(); C = sorted(m["codes"].items(), key=lambda x: -x[1]["n"]); return [CODES[c][1] for c, _ in C if c in CODES] + [x["t"] + (f" ← {x['fix']}" if x.get("fix") else "") for x in sorted(m["notes"], key=lambda x: (x["n"], x["last"]))[-n:]]
def listing():
    m = book(); return [{"k": "codes:" + c, "t": CODES[c][0], "fix": CODES[c][2], "n": x["n"], "last": x["last"]} for c, x in m["codes"].items() if c in CODES] + [{"k": f"notes:{i}", "t": x["t"], "fix": x.get("fix", ""), "n": x["n"], "last": x["last"]} for i, x in enumerate(m["notes"])] + [{"k": "say:" + k, "t": f"نطق كلمة «{v}»", "fix": "تُنطق هكذا دائماً", "n": 1, "last": ""} for k, v in m["say"].items()]
def forget(k):
    a, _, b = str(k).partition(":")
    def f(m):
        if a == "notes" and b.isdigit() and int(b) < len(m["notes"]): m["notes"].pop(int(b))
        elif a in ("codes", "say"): m[a].pop(b, None)
    _edit(f)
