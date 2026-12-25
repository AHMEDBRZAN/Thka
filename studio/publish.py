"""حزمة النشر: ترجمة SRT وصورتان مصغّرتان ووصف ومصادر وفحص الأصالة."""
from __future__ import annotations
import copy, datetime, pathlib, re
from . import board, books, channel
from .render import Stage


def stamp(t): ms = round(max(0, t) * 1000); return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
def srt(film): return "\n".join(f"{i}\n{stamp(q['a'])} --> {stamp(q['b'])}\n{' '.join(q['w'])}\n" for i, q in enumerate(film["captions"], 1))


def chapters(b, film):
    """فصول يوتيوب: تبدأ من 0:00، ثلاثة على الأقل، وكل فصل 10 ثوانٍ فأكثر."""
    if film["dur"] < 60: return ""
    out, last = [], -99
    for s, q in zip(b["scenes"], film["scenes"]):
        if q["start"] - last >= max(10, film["dur"] / 9): last = q["start"]; n = s.get("text") or " ".join(s["narration"].split()[:5]).strip("،.؟!"); out.append(f"{int(last // 60)}:{int(last % 60):02} {n or b['title']}")
    if film["dur"] - last < 13 and len(out) > 3: out.pop()
    return "\n".join(out) if len(out) >= 3 else ""


def thumbs(film, b, folder, texts, idx):
    from PIL import Image
    import io
    S = film["scenes"]; good = [i for i, s in enumerate(b["scenes"]) if s["type"] == "story" and s.get("actors")]; i0 = idx if idx in good or not good else good[0]; other = next((i for i in good if i != i0 and b["scenes"][i]["set"]["name"] != b["scenes"][i0]["set"]["name"]), next((i for i in good if i != i0), i0)); out = []
    for n, i in enumerate((i0, other)):
        s = copy.deepcopy(S[i]); t = min(s["dur"] * .6, s["dur"] - .4); side = "right" if n == 0 else "left"
        if s["type"] == "story" and s["actors"]:
            a = s["actors"][0]; to = next((z["to"] for z in a["actions"] if "to" in z), a["x"]); a["x"] = 24 if side == "right" else 76; a["dir"] = side; a["actions"] = [z for z in a["actions"] if z["do"] not in ("walk", "run", "enter", "exit", "flee", "turn", "look")][:1]
            for z in a["actions"]: z["a"], z["b"] = 0, s["dur"] + 1
            a["emotion"] = a["emotion"] if a["emotion"] not in ("neutral", "tired") else "surprised"; a["speaks"] = False; s["actors"] = [a]; s["props"] = [{**p, "a": None} for p in s["props"][:1] if abs(p["x"] - a["x"]) > 25]; s["camera"] = [{"a": 0, "shot": "medium", "target": a["id"], "thumb": True, "move": "still"}]
            for p in s["props"]: p.pop("a", None)
        s.update(start=0, transition="cut", text=""); f = {**film, "w": 1280, "h": 720, "scenes": [s], "captions": [], "env": [], "thumb": {"text": texts[n % len(texts)], "side": side}}
        with Stage(f, folder) as st: data = st.shot(t, .95)
        p = pathlib.Path(folder) / f"thumb{n + 1}.jpg"; Image.open(io.BytesIO(data)).convert("RGB").save(p, "JPEG", quality=92); out.append(p.name)
    return out


def write(b, film, folder, pk, credits, sim, br, voice_kind):
    bk = br.get("book"); folder = pathlib.Path(folder); (folder / "captions.srt").write_text(srt(film), "utf8"); ch = chapters(b, film); used = sorted({f"- {c['source']} ({c['license']})" for c in credits if c} | ({"- الثعلب: PixelMannen وtomkranis و@AsoboStudio و@scurest، بألوان معدّلة (CC BY 4.0)"} if "fox" in film.get("beasts", {}) else set()))
    facts = [f"- {board.text(f.get('claim'), 200)} — {f.get('url') or 'راجعها بنفسك قبل النشر'}" for f in b.get("facts", []) if isinstance(f, dict) and f.get("claim")]; ai = any(c and c.get("ai") for c in credits); real = b["style"] == "cinematic" and ai
    checks = [("ok" if sim[0] < .35 else "bad", f"التشابه مع حلقاتك السابقة {sim[0]:.0%}" + (f" (الأقرب: {sim[1]})" if sim[1] else "")),
              ("warn" if voice_kind in ("edge", "eleven", "hamsa") else "ok", {"edge": "الصوت من خدمة Edge غير الرسمية، وشروط استخدامها التجاري غير واضحة. الأسلم لقناة مربحة تسجيل صوتك", "gemini": "الصوت من Gemini", "orpheus": "الصوت من Orpheus عبر Groq", "hamsa": "الصوت من همسة؛ راجع شروط خطتك قبل الربح", "eleven": "الصوت من ElevenLabs. إن كانت خطتك مجانية فلا يُسمح بالربح منه، ويلزم ذكر elevenlabs.io في العنوان أو الوصف", "user": "الصوت صوتك، وهذا أقوى دليل أصالة", "caption": "بلا تعليق صوتي؛ سجّل صوتك لتقوية الفيديو"}.get(voice_kind, "")),
              ("warn" if real else "ok", "فيه صور مولّدة تبدو واقعية: اختر «نعم» في سؤال المحتوى المعدّل أو الاصطناعي عند الرفع" if real else "الرسم كرتوني واضح؛ الإفصاح مطلوب فقط إن أضفت مشاهد تبدو حقيقية"),
              ("warn" if facts else "ok", f"راجع {len(facts)} حقائق وردت في النص" if facts else "لا توجد حقائق مسجلة تحتاج مراجعة")] + ([("ok" if bk["ok"] else "warn", "المصدر: " + (bk.get("license") or "كتاب قديم، ملك عام في أمريكا. ابحث عن اسم القصة في يوتيوب قبل النشر"))] if bk else [])
    desc = "\n\n".join(x for x in (pk["description"], (f"القصة {books.credit(bk)}، أُعيدت كتابتها ورسمها. الأصل: {bk['url'] or bk['original']}") if bk else "", ("الفصول:\n" + ch) if ch else "", ("المصادر:\n" + "\n".join(facts)) if facts else "", ("مصادر الصور والأصوات:\n" + "\n".join(used)) if used else "", " ".join(pk["hashtags"]), f"© {datetime.date.today().year} {film['brand'].get('name', '')}") if x)
    (folder / "publish.txt").write_text("العناوين المقترحة:\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(pk["titles"], 1)) + "\n\nالوصف:\n" + desc + "\n\nالوسوم:\n" + "، ".join(pk["tags"]) + "\n\nتعليق للتثبيت:\n" + pk["comment"] + "\n\nقبل النشر:\n" + "\n".join("- " + c[1] for c in checks), "utf8"); return {**pk, "description": desc[:4900], "checks": [{"s": a, "t": t} for a, t in checks if t]}
