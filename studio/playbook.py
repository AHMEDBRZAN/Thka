"""دليل العقول: كل خطأ له علامة تكشفه، ودليل يثبته، وما ليس خطأ، وإصلاحه، ومصدره. يقرؤه المدققون والمخرج، ويتطور بنداً بنداً من نتائج التحقق ومن رأي صاحب القناة.
الفكرة من أبحاث منشورة (قواعد مقفلة بدليل قابل للفحص، وتحديث تراكمي بعدّادات)، والكود هنا مكتوب لهذا الاستوديو."""
from __future__ import annotations
import functools, re, time
from . import config

FILE = lambda: config.DATA / "playbook.json"
@functools.lru_cache(1)
def born(): return config.read_json(config.ROOT / "studio" / "playbook.json")
def ids(): return {r["id"] for r in born()["rules"]}
def book(): return config.read_json(FILE(), {}) or {}
clip = lambda t, n=150: " ".join(str(t or "").split())[:n]


def guess(problem):
    """بند الدليل الأقرب إن نسي المدقق ذكره."""
    t = str(problem)
    for i, k in (("textover", r"(نص|كتابة|كلمة|كلمات|ترجمة|سطر|حروف).{0,30}(متداخل|تداخل|مكدس|فوق بعض|تلمس|يلمس|متراكب)|(تداخل|تراكب).{0,16}(نص|كلم|كتاب|ترجم)"), ("textcut", r"(نص|كلمة|كتابة|عنوان).{0,24}(مقصوص|مقطوع|خارج)"), ("ghost", r"(شبح|مكرر.{0,8}شخصية|شخصية.{0,12}مكرر)"), ("empty", r"(مشهد|مكان|لقطة|صورة).{0,14}(فارغ|خال)"), ("language", r"(لغوي|نحوي|ركيك|صياغة)"), ("speaker", r"بصوت الراوي|على لسان الراوي")):
        if re.search(k, t): return i
    return ""


def mark(rule, right, case="", by=""):
    """نتيجة التحقق من ملاحظة: صحيحة أم إنذار خاطئ. تُحدَّث عدّادات البند وحده."""
    if rule not in ids(): return
    with config._LOCK:
        m = book(); x = m.setdefault(rule, {"yes": 0, "no": 0, "false": [], "true": []}); x["yes" if right else "no"] += 1; x["last"] = time.strftime("%Y-%m-%d")
        if case: k = "true" if right else "false"; x[k] = ([c for c in x[k] if c != clip(case)] + [clip(case)])[-3:]
        config.write_json(FILE(), m)


def trust(rule):
    """كم تصدق ملاحظات هذا البند: من 0 إلى 1. يبدأ متفائلاً قليلاً."""
    x = book().get(rule) or {}; return (x.get("yes", 0) + 2) / (x.get("yes", 0) + x.get("no", 0) + 3)


def rules(who):
    """ما يقرؤه المدقق قبل أن يحكم."""
    m = book(); out = []
    for r in born()["rules"]:
        if who not in r["who"]: continue
        x = m.get(r["id"]) or {}; no = r["not"] + [f"إنذار خاطئ سابق: {c}" for c in x.get("false", [])]
        out.append(f"[{r['id']}] {r['name']}\n  تكشفه: {r['sign']}\n  دليلك: {r['proof']}\n  ليس خطأ: {'؛ '.join(no)}\n  إصلاحه: {r['fix']}" + ("\n  أخطأتَ في هذا البند كثيراً من قبل: لا تذكره إلا بدليل واضح جداً" if trust(r["id"]) < .4 else ""))
    return "طريقة الحكم:\n- " + "\n- ".join(re.sub(r"\s*\[http[^\]]+\]", "", x) for x in born()["method"]) + "\n\nبنود الدليل:\n" + "\n".join(out)


def director():
    """النسخة القصيرة للمخرج: يمنع الخطأ قبل وقوعه. الأكثر تكراراً أولاً."""
    m = book(); return sorted(born()["rules"], key=lambda r: -(m.get(r["id"]) or {}).get("yes", 0))
def prevent(n=12): return "\n".join(f"- {r['name']}: {r['fix']}" for r in director()[:n])


def listing():
    m = book(); return [{"id": r["id"], "name": r["name"], "sign": r["sign"], "fix": r["fix"], "src": r["src"], "yes": (m.get(r["id"]) or {}).get("yes", 0), "no": (m.get(r["id"]) or {}).get("no", 0), "learned": (m.get(r["id"]) or {}).get("false", [])} for r in born()["rules"]]
