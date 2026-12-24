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
    "textover": ("كتابة فوق كتابة", "نص البطاقة قصير ولا يعيد كلام الراوي كله", "تُخفى الترجمة عن البطاقة أو يُحذف السطر الثانوي"),
    "textout": ("كتابة خارج الإطار", "العنوان خمس كلمات أو أقل", "يُختصر النص"),
    "textcut": ("كلمة مقصوصة", "لا كلمة أطول من ورقتها", "تكبر الورقة"),
    "texttiny": ("كتابة صغيرة لا تُقرأ على الهاتف", "نص البطاقة كلمتان إلى خمس", "يُحذف السطر الثانوي"),
    "wobble": ("الصورة النهائية ترتجف", "لا حركات كاميرا متعاكسة متقاربة", "كاميرا أهدأ")}

# ما تعلمناه من فيديوهات سابقة وصار جزءاً من النظام نفسه، حتى في تثبيت جديد
BORN = ["ما يذكره الراوي من شيء أو حيوان يظهر في المشهد نفسه من أوله", "الشيء الذي تتغير حالته يظهر قبل التغيّر وبعده: coldoven قبل الاشتعال ثم oven",
        "تغيّر الفصل أو الوقت يحتاج set جديداً، مثل ثلج ثم ربيع", "ما يحكيه المتكلم من ذكرى يكفيه وجهه، ولا يلزم أن يظهر", "بعد لقطتين متتابعتين للمتكلم وحده أظهر من يسمعه أو المكان",
        "شيء جديد يُرى كل ثانيتين إلى أربع ثوان، وأول ثانيتين فيهما أغرب ما في القصة", "البطاقة كلمتان إلى خمس من كلام الراوي، وليست كلامه كله", "من يُخاطَب بالنداء (يا مولاي، أيها الوزير) يظهر أمام المتكلم، ولا يظهر مكانه شخص آخر", "البضاعة والملابس والأفعال تناسب الطقس الذي يقوله النص: الثلج نادر في الحر لا في مدينة متجمدة، ولا نجوم مع المطر", "لا شيء ولا شخص يظهر أو يختفي فجأة: يدخل ماشياً أو محمولاً أو كان في المكان من قبل، ولكل شيء سبب في القصة",
        "المكان الواحد يبقى بأبوابه ونوافذه وألوانه، ويتغير ضوؤه وحده بالتدريج: نهار ثم غروب ثم ليل ثم فجر", "من يسمع صوتاً يلتفت إلى جهته ثم يتحرك نحوه، وما سُمع ولم يُرَ يكفيه صوته", "القصص القديمة أماكنها: souk زقاق وسوق، chamber حجرة قصر، hall مجلس الحكم، terrace شرفة ورصد نجوم؛ والملك بثوبه لا بقميص",
        "لا قالب ثابت بين الفيديوهات: غيّر المكان وطريقة الافتتاح والنهاية كل مرة"]
WHY = {"bored": ("ممل", "الإيقاع: جمل أقصر، ومفاجأة أو سؤال كل ثلاثة مشاهد، ولا مشهد بلا حدث"), "voice": ("الأصوات", "الحوار: جمل قصيرة سهلة النطق كما يتكلم الناس، والشعور واضح في الكلام"),
       "story": ("القصة", "القصة: هدف واضح للبطل من أول عشر ثوان، وعقبة، ونهاية تجيب عن البداية"), "motion": ("الحركة", "الحركة: فعل واحد واضح لكل شخصية في المشهد، ولا مشي بلا سبب"), "look": ("الصورة", "الصورة: نوّع بين لقطة واسعة وقريبة، والشيء المهم ظاهر وحوله فراغ")}


def book(): m = config.read_json(FILE(), {}) or {}; return {"codes": m.get("codes") or {}, "notes": m.get("notes") or [], "say": m.get("say") or {}, **{k: m.get(k) or d for k, d in (("maybe", []), ("no", []), ("grow", []), ("rates", {}))}}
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


def _like(a, b): return difflib.SequenceMatcher(None, a, b).ratio() > .72
def suspect(problem, fix="", who="", pid=""):
    """عيب رآه مدقق ولم يُصلح. إن عاد في فيديو آخر فهو عادة سيئة، ويصير قاعدة."""
    t = " ".join(str(problem).split())[:170]; m = book()
    if len(t) < 10 or any(_like(x, t) for x in m["no"]): return False
    old = next((x for x in m["maybe"] if _like(x["t"], t)), None)
    if old and pid not in old["in"]:
        _edit(lambda m: m.update(maybe=[x for x in m["maybe"] if x["t"] != old["t"]])); note(problem, fix, who); return True
    if any(_like(x["t"], t) for x in m["notes"]): note(problem, fix, who); return True
    if not old: _edit(lambda m: m.update(maybe=(m["maybe"] + [{"t": t, "in": [pid]}])[-60:]))
    return False


def reject(problem):
    """تجاهله صاحب القناة: إنذار خاطئ، فلا يعود ولا يُحفظ كعيب."""
    t = " ".join(str(problem).split())[:170]; _edit(lambda m: m.update(no=([x for x in m["no"] if not _like(x, t)] + [t])[-40:], maybe=[x for x in m["maybe"] if not _like(x["t"], t)], notes=[x for x in m["notes"] if not _like(x["t"], t)]))
def rejected(n=10): return book()["no"][-n:]


def grade(pid, title, first, left, fixed):
    """سجل النمو: كم عيباً وُجد في كل فيديو، وكم بقي بعد التحسين."""
    _edit(lambda m: m.update(grow=([x for x in m["grow"] if x["id"] != pid] + [{"id": pid, "title": str(title)[:60], "first": first, "left": left, "fixed": fixed, "at": time.strftime("%Y-%m-%d")}])[-60:]))
def growth():
    G = book()["grow"]; say = ""
    if len(G) >= 6: a, b = (sum(x["first"] for x in q) / 3 for q in (G[:3], G[-3:])); say = f"كان في كل فيديو نحو {a:.1f} ملاحظات في البداية، وصارت {b:.1f} في آخر ثلاثة." + (" النظام يتحسّن." if b < a else " لم يتحسّن بعد؛ قيّم الفيديوهات ليعرف ذوقك.")
    return {"list": G[::-1][:12], "say": say}


def rate(pid, title, style, up, why=()):
    """رأي صاحب القناة في الفيديو أهم من رأي المدققين."""
    _edit(lambda m: m.update(rates=dict(list({**{k: v for k, v in m["rates"].items() if k != pid}, pid: {"title": str(title)[:60], "style": style, "up": bool(up), "why": [w for w in why if w in WHY] if not up else []}}.items())[-40:])))
def taste():
    R = list(book()["rates"].values())[-10:]; n = {w: sum(w in r["why"] for r in R) for w in WHY}; up = [r["title"] for r in R if r["up"]][-3:]
    return [WHY[w][1] for w, k in sorted(n.items(), key=lambda x: -x[1]) if k] + ([f"أعجبت صاحب القناة: {'، '.join(f'«{t}»' for t in up)}؛ حافظ على مستواها"] if up else [])


def spell(before, after):
    """كلمة صُحح نطقها بالتشكيل مرة، فتُنطق صحيحة دائماً. يعيد ما حفظه."""
    A, B = words_of(before), words_of(after); clean = lambda w: re.sub(r"[^\w\u0610-\u061a\u064b-\u065f\u0670]", "", w); got = {}
    if [norm(a) for a in A] != [norm(b) for b in B]: return got
    for a, b in zip(A, B):
        a, b = clean(a), clean(b)
        if a != b and DIAC.search(b) and len(norm(b)) > 2: got[norm(b)] = b
    got and _edit(lambda m: m.update(say=dict(list({**m["say"], **got}.items())[-300:]))); return got


def voiced(text, marks=None):
    """النص كما يُنطق: الكلمات التي سبق تصحيحها تُكتب بتشكيلها. الشاشة لا تتغير."""
    S = {**(marks or {}), **book()["say"]}  # تصحيحك أنت مقدّم على اختيار المجلس
    if not S or not text: return text
    def one(m): w = m[0]; return S[norm(w)] if norm(w) in S and not DIAC.search(w) else w
    return re.sub(r"[\w\u064b-\u065f\u0670]+", one, text)


def rules(n=14):
    """ما يُحقن في عمل المخرج والناقد والمدققين."""
    m = book(); C = sorted(m["codes"].items(), key=lambda x: -x[1]["n"]); return BORN + taste() + [CODES[c][1] for c, _ in C if c in CODES] + [x["t"] + (f" ← {x['fix']}" if x.get("fix") else "") for x in sorted(m["notes"], key=lambda x: (x["n"], x["last"]))[-n:]]
def listing():
    m = book(); return [{"k": "codes:" + c, "t": CODES[c][0], "fix": CODES[c][2], "n": x["n"], "last": x["last"]} for c, x in m["codes"].items() if c in CODES] + [{"k": f"notes:{i}", "t": x["t"], "fix": x.get("fix", ""), "n": x["n"], "last": x["last"]} for i, x in enumerate(m["notes"])] + [{"k": "say:" + k, "t": f"نطق كلمة «{v}»", "fix": "تُنطق هكذا دائماً", "n": 1, "last": ""} for k, v in m["say"].items()]
def forget(k):
    a, _, b = str(k).partition(":")
    def f(m):
        if a == "notes" and b.isdigit() and int(b) < len(m["notes"]): m["notes"].pop(int(b))
        elif a in ("codes", "say"): m[a].pop(b, None)
    _edit(f)
