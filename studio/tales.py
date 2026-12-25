"""مكتبة القصص الكاملة: نص مكتوب من البداية إلى النهاية، بحواره وحركته. لا يخترع الذكاء فيها شيئاً."""
from __future__ import annotations
import functools, re
from . import board, config
from .voice import norm, silent, words_of
DIR = config.ROOT / "studio" / "tales"
NARR = {"ر", "الراوي", "narrator"}
_val = lambda v: True if v == "true" else float(v) if re.fullmatch(r"-?\d+(\.\d+)?", v) else v


def parse(txt):
    """يقرأ ملف قصة: رأس، ثم شخصيات، ثم أجزاء، وكل سطر: المتكلم: النص :: الإخراج."""
    T = {"cast": [], "parts": []}
    for n, l in enumerate(txt.splitlines(), 1):
        l = l.strip()
        if not l or l.startswith("#"): continue
        if l.startswith("=="): T["parts"].append({"title": l.strip("= "), "lines": []}); continue
        if l.startswith("@"): a, _, p = l[1:].partition("|"); at = a.split(); T["parts"][-1]["lines"].append({"set": at[0], "time": at[1], "tone": (at + [""] * 3)[2], "bg": p.strip()}); continue
        k, _, v = l.partition(":")
        if not T["parts"]:
            if k == "cast":
                i, nm, g, lk = v.strip().split("|"); lk = {a: _val(b) for a, b in (x.split("=", 1) for x in lk.split(","))}; T["cast"].append({"id": i, "name": nm, "voice": g, "as": lk.pop("as", ""), "look": lk})
            else: T[k.strip()] = v.strip()
            continue
        say, _, d = v.partition("::"); T["parts"][-1]["lines"].append({"by": k.strip(), "say": say.strip(), "do": [x.strip() for x in d.split(";") if x.strip()], "n": n})
    return T


def _split(tok):
    w, _, on = tok.partition("#"); return w, on


def build(T, k, *, style=None):
    """جزء واحد ← لوحة مشاهد كاملة. ما وُضع في المشهد يبقى فيه حتى يخرج."""
    P = T["parts"][k]; S, here, A, props, fresh = [], None, {}, [], True; stock = {}; ids = {c["id"] for c in T["cast"]}; bad = []
    for l in P["lines"]:
        if "set" in l: here, A, props, fresh = l, {}, [], True; continue
        by = "narrator" if l["by"] in NARR else l["by"]; q = {"type": "story", "narration": l["say"], "speaker": by, "set": {"name": here["set"], "time": here["time"]}, "fx": [], "sfx": [], "key": [], "camera": [], "transition": ("cut" if not S else "fade") if fresh else "cut"}
        if by != "narrator" and by not in ids: bad.append(f"سطر {l['n']}: {by}")
        if here["tone"]: q["tone"] = here["tone"]
        if here["bg"]: q["image"] = {"prompt": here["bg"] + ", no people, no text", "real": False}
        acts, moved, gone = {}, {}, []; props = [{x: y for x, y in p.items() if x not in ("on", "drop", "to")} for p in props]
        for d in l["do"]:
            c, r = d[0], d[1:]
            if c == "*": q["fx"].append(r); (r in board.FX) or bad.append(f"سطر {l['n']}: {r}")
            elif c == "=": q["key"] = r.split(",")
            elif c == "!": w, on = _split(r); q["sfx"].append({"name": w, "on": on}); (w in board.SFX) or bad.append(f"سطر {l['n']}: {w}")
            elif c == "~": w, on = _split(r); b = w.split("."); q["camera"].append({"shot": b[0], "target": b[1] if len(b) > 1 and b[1] not in board.PROPS else None, **({"prop": b[1]} if len(b) > 1 and b[1] in board.PROPS else {}), "move": b[2] if len(b) > 2 else "still", "on": ""}); on and q["camera"][-1].update(on=on) if len(q["camera"]) > 1 else on and q["camera"].insert(0, {"shot": "wide", "move": "still", "on": ""}) is None and q["camera"][-1].update(on=on)
            elif c == "&":  # حالة المكان: &loaves=20>19#يختفي ، تبقى حتى تتغير
                w, on = _split(r); k9, _, v9 = w.partition("="); a9, _, b9 = v9.partition(">"); (k9 in board.STOCK and re.fullmatch(r"\d+(>\d+)?", v9)) or bad.append(f"سطر {l['n']}: {d}")
                q.setdefault("stock", {})[k9] = {"a": int(a9), **({"b": int(b9), "on": on} if b9 else {})}
            elif c == "%": q.update(type="closeup", object=r)
            elif d.startswith("-prop:"): props = [p for p in props if p["name"] != d[6:]]
            elif c == "-": A.pop(r, None)
            elif c == "+":
                w, on = _split(r); fl = w.split("."); wall = "wall" in fl; drop = "drop" in fl; still = "still" in fl; w = re.sub(r"\.(wall|drop|still)", "", w); m = re.fullmatch(r"(\w+)@(\d+)(?:\*([\d.]+))?", w)
                if not m or m[1] not in board.PROPS: bad.append(f"سطر {l['n']}: {d}"); continue
                props = [p for p in props if p["name"] != m[1]] + [{"name": m[1], "x": float(m[2]), **({"scale": float(m[3])} if m[3] else {}), **({"wall": True} if wall else {}), **({"drop": True} if drop else {}), **({"still": True} if still else {}), **({"on": on} if on else {})}]
            else:
                w = d.split(); m = re.fullmatch(r"(\w+)@(-?\d+)(<?)", w[0])
                if not m or m[1] not in ids: bad.append(f"سطر {l['n']}: {w[0]}"); continue
                a = A.setdefault(m[1], {"id": m[1], "emotion": "neutral"}); a.update(x=float(m[2]), dir="left" if m[3] else "right"); a.pop("ghost", None); acts[m[1]] = []
                for t in w[1:]:
                    t, on = _split(t); t, _, hold = t.partition("~"); on, _, h9 = on.partition("~"); hold = hold or h9
                    if t in board.EMOTIONS: a["emotion"] = t; continue
                    if t == "ghost": a["ghost"] = True; continue
                    if t.startswith("carry="): a.pop("carry", None); t[6:] != "none" and a.update(carry=t[6:]); continue
                    t, _, pr = t.partition("="); t, _, dr = t.partition("."); t, _, to = t.partition(">"); z = {"do": t}
                    if t not in board.ACTIONS: bad.append(f"سطر {l['n']}: {t}"); continue
                    if on: z["on"] = on
                    if pr: z["prop"] = pr
                    if dr: z["dir"] = dr
                    if hold: z["for"] = float(hold)
                    if to:
                        z["to"] = float(to); moved[m[1]] = z["to"]; far = abs(z["to"] - a["x"])  # الخروج من الشاشة يأخذ معظم الجملة، والمشي بسرعة إنسان
                        z["for"] = round(min(max(1.2, silent(l["say"])[1] * .85), far / (34 if t in ("run", "flee", "dash") else 16)), 2) if 0 <= z["to"] <= 100 else round(max(1.6, silent(l["say"])[1] * .95), 2)
                    acts[m[1]].append(z)
        if board.DEEP & {here["set"]}:
            q["calm"] = True; q["stock"] = {**stock, **q.get("stock", {})}; stock = {x: {"a": y.get("b", y["a"])} for x, y in q["stock"].items()}
        if by in ids and by not in A: bad.append(f"سطر {l['n']}: المتكلم {by} ليس في المشهد")
        for i, a in A.items():  # المتكلم يتكلم، ومن معه ينظر إليه
            x = acts.get(i) or []
            if i == by and not any(z["do"] == "talk" for z in x): x = [{"do": "talk"}] + x
            if i not in acts and by in A and by != i: a["dir"] = "right" if A[by]["x"] > a["x"] else "left"
            acts[i] = x
        for w in q["key"] + [z.get("on") for z in list(q.get("stock", {}).values()) + q["sfx"] + q["camera"] + sum(acts.values(), [])]:
            if w and board.find_word(w, words_of(l["say"])) is None: bad.append(f"سطر {l['n']}: الكلمة «{w}» ليست في النص")
        if q["type"] == "story":
            q["actors"] = [{**a, "actions": acts[i]} for i, a in A.items()]; q["props"] = [dict(p) for p in props]
            if not q["camera"]: q["camera"] = [{"shot": "medium" if by in A else "wide", "target": by if by in A else None, "move": "push"}]
        else: q["camera"] = []
        S.append(q); fresh = False
        for i, x in moved.items():
            if i in A:
                if -5 < x < 105: A[i]["dir"] = "right" if x > A[i]["x"] else "left"; A[i]["x"] = x
                else: A.pop(i)
    N = len(T["parts"]); used = {a["id"] for s in S for a in s.get("actors", [])}
    ch = [{"id": c["id"], "name": c["name"], "voice": c["voice"], "voiceAs": c["as"], "look": c["look"]} for c in T["cast"]]; name = T["title"] + (f" — الجزء {k + 1}: {P['title']}" if N > 1 else "")
    b, fx = board.clean({"title": name, "style": style if style in board.STYLES else T["style"], "music": T["music"], "characters": ch, "scenes": S, "matched": 3, "exact": True}); b["youtube"] = pack(T, k); b["previewed"] = 1
    return b, bad + [f for f in fx if "غير معروف" in f or "غير معرّفة" in f]


def pack(T, k):
    N = len(T["parts"]); P = T["parts"][k]; part = f" | الجزء {k + 1} من {N}" if N > 1 else ""
    d = T["about"] + ("" if k + 1 >= N else "\n\nالتكملة في الجزء القادم.") + f"\n\nالقصة {T['from'] if T['from'].startswith(('من', 'عن')) else ': ' + T['from']}."
    return {"titles": [(T["title"] + part)[:95], f"{P['title']}{part}" if N > 1 else f"قصة: {T['title']}", f"{T['lesson'][:70]}"], "description": d, "tags": ["قصة", "قصص عربية", T["title"], T["cat"], "حكايات", "قصص قبل النوم", "أنيميشن عربي"], "hashtags": ["#قصص", "#" + T["title"].replace(" ", "_"), "#ألف_قصة_وفكرة"], "comment": "ماذا تتوقع في الجزء القادم؟" if k + 1 < N else "ماذا كنت ستفعل لو كنت مكانه؟", "thumb_text": [T["title"][:26]] + ([f"الجزء {k + 1}"] if N > 1 else []), "thumb_scene": next((i for i, l in enumerate([x for x in P["lines"] if "say" in x]) if any(d.startswith("~close") for d in l["do"]) and l["do"][0][0] not in "%*+-"), 1)}


@functools.lru_cache(None)
def every(): return {t["id"]: t for t in (parse(f.read_text("utf8")) for f in sorted(DIR.glob("*.txt")))}


def secs(P): return round(sum(silent(l["say"])[1] + .9 for l in P["lines"] if "say" in l))
def listing():
    """ما تعرضه صفحة القصص: القصة كاملة تُقرأ قبل صنعها."""
    out = []
    for t in every().values():
        nm = {c["id"]: c["name"] for c in t["cast"]}
        out.append({k: t[k] for k in ("id", "title", "cat", "style", "about", "lesson", "from")} | {"voices": len({c["as"] or c["id"] for c in t["cast"]}) + 1, "parts": [{"title": p["title"], "seconds": secs(p), "text": [[nm.get(l["by"], ""), l["say"]] for l in p["lines"] if "say" in l]} for p in t["parts"]]})
    return out
