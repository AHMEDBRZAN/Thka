"""المدقق الخامس: الكتابة. يقيس كل نص على الشاشة قبل الرسم: هل خرج من الإطار؟ هل وقع نص فوق نص؟ هل صغر حتى لا يُقرأ؟"""
from __future__ import annotations
import copy, re
from . import memory


def times(s):
    """لحظات الفحص: بعد استقرار كل عنصر، وقرب نهاية المشهد."""
    d = s["dur"]; T = {round(d * .5, 2), round(max(.1, d - .5), 2)} | {round(min(d - .2, c + .75), 2) for c in s.get("cues") or []}
    return sorted(t for t in T if t > 0)


def judge(R, w, h):
    """مستطيلات النصوص في إطار واحد ← عيوبها. لا رأي، أرقام فقط."""
    out, k = [], min(w, h) / 1080; R = [r for r in R if re.search(r"\w", r["s"]) and r["a"] > .5 and r["x1"] - r["x0"] > 2]; B = [r for r in R if r.get("plate")]; R = [r for r in R if not r.get("plate")]
    for b in B:  # اللوح خلف كلمته: لا تخرج منه همزتها، ولا تلمسه كلمة أخرى
        for a in R:
            x, y = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"]), min(a["y1"], b["y1"]) - max(a["y0"], b["y0"])
            if x <= 2 * k or y <= 2 * k: continue
            if a["s"] == b["s"]: (a["y0"] < b["y0"] - k or a["y1"] > b["y1"] + k or a["x0"] < b["x0"] - k or a["x1"] > b["x1"] + k) and out.append(("textcut", a["s"], a["g"]))
            else: out.append(("textover", f"{a['s']} ⁄ لوح «{b['s']}»", a["g"]))
    for r in R:
        if r["x0"] < -.004 * w or r["x1"] > 1.004 * w or r["y0"] < -.004 * h or r["y1"] > 1.004 * h: out.append(("textout", r["s"], r["g"]))
        if r["z"] < 25 * k and r["g"] != "end": out.append(("texttiny", r["s"], r["g"]))
        if r.get("cut"): out.append(("textcut", r["s"], r["g"]))
    for i, a in enumerate(R):
        for b in R[i + 1:]:
            if a["s"] == b["s"] or (a["g"] == b["g"] == "cap"): continue
            x, y = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"]), min(a["y1"], b["y1"]) - max(a["y0"], b["y0"])
            if x > 0 and y > 0 and x * y > .10 * min((q["x1"] - q["x0"]) * (q["y1"] - q["y0"]) for q in (a, b)): out.append(("textover", f"{a['s']} ⁄ {b['s']}", "cap" if "cap" in (a["g"], b["g"]) else a["g"]))
    return out


SCROLL = {"timeline", "newspaper", "evidence", "map"}  # بطاقات تتحرك فوقها الكاميرا، فخروج بعضها مقصود
LOOSE = set("في من على إلى عن مع أن إن و أو ثم التي الذي هذا هذه بن ابن ما لا كل بعد قبل بين".split())


def short(t, n):
    """أول n كلمات دون أن تنتهي بحرف معلّق."""
    W = str(t or "").split()
    if len(W) <= n: return t
    W = W[:n]
    while len(W) > 1 and W[-1].strip("،.:؛") in LOOSE: W.pop()
    return " ".join(W).rstrip("،.:؛")


def trim(s):
    """يختصر أطول نصوص البطاقة نحو الثلث، ولا يقترب من كلام الراوي ولا من الاقتباس."""
    cut = lambda t: short(t, max(3, int(len(str(t).split()) * .65))) if len(str(t or "").split()) > 3 else t
    if s["type"] != "quote": s["text"] = cut(s.get("text"))
    s["items"] = [cut(q) if isinstance(q, str) else {**q, "text": cut(q.get("text"))} for q in s["items"]] if s.get("items") else s.get("items")
    for k, f in (("data", "label"), ("events", "text")):
        for q in s.get(k) or []: q[f] = short(q[f], 2) if k == "data" else cut(q[f])
    for k in ("right", "left"):
        if isinstance(s.get(k), dict): s[k] = {**s[k], "title": cut(s[k].get("title")), "text": cut(s[k].get("text"))}
    for k in [k for k in s if s[k] is None]: s.pop(k)


def audit(st, film):
    out = []
    for i, s in enumerate(film["scenes"]):
        if s["type"] == "end": continue
        for t in times(s):
            for code, tx, g in judge(st.pg.evaluate("t=>texts(t)", s["start"] + t), film["w"], film["h"]):
                if code == "textout" and s["type"] in SCROLL: continue
                if not any(x["code"] == code and x["scene"] == i + 1 for x in out): out.append({"code": code, "scene": i + 1, "id": None, "g": g, "what": tx[:80], "text": memory.CODES[code][0]})
    return out


def echoes(s):
    """هل تكتب البطاقة كلام الراوي نفسه؟ عندها فقط يجوز إخفاء الترجمة، وإلا ضاع الكلام على من يشاهد بلا صوت."""
    from .voice import norm, words_of
    say = {norm(w) for w in words_of(s.get("narration") or "") if len(norm(w)) > 2}; card = {norm(w) for w in words_of(" ".join(str(v) for k in ("text", "sub", "items", "events", "right", "left", "data") for v in [s.get(k)] if v))}
    return not say or len(say & card) >= .5 * len(say)


def mend(b, iss):
    """يصلح دون أن يغيّر كلام الراوي: يفصل الترجمة عن البطاقة، ويختصر السطر الثانوي، ثم العنوان."""
    b = copy.deepcopy(b); done = []
    for x in iss:
        if not x["code"].startswith("text"): continue
        s = b["scenes"][x["scene"] - 1]; old = copy.deepcopy(s)
        if x["code"] == "textover" and x["g"] == "cap" and s["type"] != "story" and echoes(s): s["nocap"] = True  # البطاقة تكتب الكلام نفسه
        elif s.get("sub"): s["sub"] = ""
        elif any(isinstance(q, dict) and q.get("sub") for q in s.get("items") or []): [q.update(sub="") for q in s["items"]]
        elif s["type"] == "story" and s.get("text"): s["text"] = ""
        else: trim(s)
        if s != old: done.append(x)
    return b, done
