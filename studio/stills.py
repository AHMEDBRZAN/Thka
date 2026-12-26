"""فيديو من الصور: «من صورك» يركّب صوراً ولّدتها أو صوّرتها، و«عرض منتج» يحرّك صورة المنتج داخل استوديو مضاء."""
from __future__ import annotations
import re, shutil
import numpy as np
from PIL import Image
from . import board, cast, inputs, llm
from .net import ApiError

KITS = ("photos", "product")
CARDS = {"title", "number", "chart", "timeline", "compare", "map", "countdown"}  # بطاقات البيانات تبقى كما هي
SHOTS = "reveal hero turn float drop macro points final".split()
TURN = ["hero", "turn", "macro", "float"]  # تتناوب، فلا تتكرر لقطتان متتاليتان
MOVES = "push right rise pull left drift down".split()
FRAME = {"9:16": "vertical 9:16", "16:9": "wide 16:9", "1:1": "square 1:1"}
LOOK = {"cartoon": "clean 2D cartoon illustration, bold outlines, flat bright colors", "anime": "hand-painted anime film frame, luminous light", "cinematic": "photorealistic cinematic film still, natural skin and materials, soft directional light, shallow depth of field", "storybook": "children's storybook gouache illustration, warm muted colors",
        "documentary": "documentary photograph, natural light, real textures", "comic": "comic book illustration, confident ink lines, limited palette", "clay": "handmade clay animation set, soft studio light", "paper": "layered cut-paper diorama with soft shadows", "rubber": "1930s black and white cartoon, film grain",
        "stars": "polished 3D animated family film frame, soft global light, rounded shapes", "history": "flat gouache illustration of old Baghdad, sand and teal colors", "chibi": "cute chibi illustration, pastel light"}


def is_(br): return (br or {}).get("kit") in KITS


def pics(br, kinds=("image",)):
    """صور صاحب القناة بترتيبها: رقم في أول الاسم أو آخره يحكم، وإلا فترتيب الرفع."""
    L = [m for f in br.get("files") or [] if (m := inputs.get(f)) and m["kind"] in kinds]
    N = [re.search(r"^\D{0,12}?(\d{1,3})(?!\d)", m["name"].rsplit(".", 1)[0]) or re.search(r"(?<!\d)(\d{1,3})\)?$", m["name"].rsplit(".", 1)[0]) for m in L]; K = [int(x[1]) if x else None for x in N]
    return [m for _, m in sorted(zip(K, L), key=lambda z: z[0])] if L and None not in K and len(set(K)) == len(K) else L


def share(n, P):
    """يوزّع الصور على المشاهد بالترتيب ولا يُسقط صورة: مشهد فيه صور كثيرة، أو صورة تمتد على مشاهد متتالية."""
    k = len(P)
    if not n or not k: return [[] for _ in range(n)]
    if k >= n: return [P[i * k // n:(i + 1) * k // n] for i in range(n)]
    return [[P[i * k // n]] for i in range(n)]


def fit(b, br):
    """يحوّل لوحة المشاهد إلى فيديو صور أو عرض منتج، ويضع كل صورة في مكانها."""
    S = b["scenes"]; P = pics(br); b["clean"] = True; ix = [i for i, s in enumerate(S) if not s.get("tell") and s["type"] not in CARDS or s["type"] == "title" and br["kit"] == "product"]
    if br["kit"] == "product":
        if not P: raise ApiError("ارفع صورة المنتج أولاً", fatal=True)
        last = None; n = 0
        for j, i in enumerate(ix):
            s = S[i]; items = [{"text": board.text(x.get("text") if isinstance(x, dict) else x, 34)} for x in (s.get("items") or [])][:4]; items = [x for x in items if x["text"]]
            shot = "reveal" if j == 0 else "final" if j == len(ix) - 1 and j else s.get("shot") if s.get("shot") in SHOTS and s.get("shot") not in (last, "reveal", "final") else "points" if items and last != "points" else None
            if not shot or shot == "points" and not items: shot = TURN[n % 4] if TURN[n % 4] != last else TURN[(n + 1) % 4]; n += 1
            last = shot; S[i] = {**{k: s[k] for k in ("sid", "narration", "key", "sfx", "tone", "hold", "take") if k in s}, "type": "product", "speaker": "narrator", "shot": shot, "text": board.text(s.get("text"), 46), "sub": board.text(s.get("sub"), 60), "items": items if shot == "points" else [], "media": P[j % len(P)]["id"], "fx": [], "transition": "fade" if j == 0 else "cut" if j % 2 else "flash" if shot == "drop" else "zoom"}
    else:
        for j, (i, Q) in enumerate(zip(ix, share(len(ix), P))):
            s = S[i]; q = {**{k: s[k] for k in ("sid", "narration", "key", "sfx", "tone", "hold", "take", "image") if k in s}, "type": "image", "speaker": s.get("speaker") or "narrator", "text": board.text(s.get("text"), 40) if s["type"] == "title" else "", "sub": "", "fx": [f for f in s.get("fx") or [] if f in ("rain", "snow", "dust", "embers", "fireflies", "leaves", "petals")][:1], "mv": MOVES[j % len(MOVES)], "transition": ["fade", "cut", "cut", "whip", "cut", "zoom"][j % 6]}
            q["image"] = {"prompt": draft(s, b), "query": "", "real": False} if not (s.get("image") or {}).get("prompt") or s["type"] != "image" else s["image"]
            if Q: q["media"] = Q[0]["id"]; q["more"] = [m["id"] for m in Q[1:]]
            S[i] = q
    return b


def draft(s, b):
    """وصف احتياطي للصورة من مكان المشهد وأشخاصه، حين لا يكتبه العقل."""
    C = {c["id"]: c for c in b.get("characters") or []}; who = ", ".join(f"{'a woman' if C[a['id']].get('voice') == 'f' else 'a man'} looking {a.get('emotion') or 'calm'}" for a in s.get("actors") or [] if a["id"] in C); z = s.get("set") or {}
    return f"{who + ' in ' if who else ''}{z.get('name') or 'a quiet place'}, {z.get('time') or 'day'}" + (f", {', '.join(p['name'] for p in s.get('props') or [])[:80]}" if s.get("props") else "")


def write(b, br, log=lambda m: None):
    """يكتب وصف صورة لكل مشهد بالإنجليزية، ويثبّت شكل الأشخاص في كل الأوصاف."""
    I = [i for i, s in enumerate(b["scenes"]) if s["type"] == "image" and not s.get("media") and not s.get("tell")]
    if not I or not llm.available(): return b
    def chk(j):
        L = j.get("prompts") if isinstance(j, dict) else None
        if not isinstance(L, list) or len(L) != len(I) or not all(isinstance(x, str) and len(x) > 25 for x in L): raise ValueError(f"أريد {len(I)} أوصاف في prompts بترتيب المشاهد")
        return j
    names = {c["id"]: c["name"] for c in b.get("characters") or []}; who = lambda s: names.get(s.get("speaker"), "") if (s.get("speaker") or "narrator") != "narrator" else ""
    N = "\n".join(f"{n + 1}. {('[يتكلم ' + who(b['scenes'][i]) + '] ') if who(b['scenes'][i]) else ''}{b['scenes'][i]['narration']}" for n, i in enumerate(I))
    try: j = llm.ask("أنت مدير تصوير يكتب أوصاف صور لمولّد صور. كل وصف يُقرأ وحده، فلا تقل «الرجل نفسه».", f"القصة: {b['title']}\nالمشاهد بالترتيب:\n{N}\n" + (f"أبطال القصة كما رُسموا من قبل، التزم بهم حرفياً: {b['sheet']}\n" if b.get("sheet") else "") + """
اكتب لكل مشهد وصفاً إنجليزياً من 35 إلى 60 كلمة لصورة ثابتة واحدة: من فيها وماذا يفعل في هذه اللحظة، المكان والوقت، مصدر الضوء ولونه، حجم اللقطة وزاوية الكاميرا.
- ثبّت لكل شخص عمره وشعره ولباسه وألوانه، وكررها حرفياً في كل وصف يظهر فيه.
- غيّر حجم اللقطة بين مشهد وآخر: واسعة ثم متوسطة ثم قريبة أو تفصيل.
- المشهد الذي كُتب قبله [يتكلم فلان]: لقطة متوسطة أو قريبة له، وجهه كله ظاهر ومتجه نحو الكاميرا، وعيناه مفتوحتان، وفمه مغلق (mouth closed)، ولا يد أمام وجهه. الصورة تُحرّك بعد ذلك ويتكلم فيها.
- الشخص المهم في وسط الصورة أو أعلاها قليلاً، والثلث الأسفل هادئ لأن الترجمة فوقه.
- moves: لكل مشهد جملة إنجليزية قصيرة تصف حركة هادئة واحدة لتلك الصورة إن حُوّلت إلى مقطع من ثماني ثوان: ما يتحرك، وماذا تفعل الكاميرا.
- لا كتابة ولا شعارات ولا أشخاص حقيقيين مشهورين ولا شخصيات أفلام.
أعد JSON: {"prompts":["..."],"moves":["..."],"cast":"بالإنجليزية: كل شخص يظهر في أكثر من مشهد، بعمره وشعره ولباسه وألوانه، حتى أربعة أشخاص. فارغ إن لم يتكرر أحد"}""", js=True, role="director", temp=.6, log=log, check=chk)
    except ApiError as e: log(f"أوصاف الصور من المكان والأشخاص فقط: {e}"); return b
    if board.text(j.get("cast")) and not b.get("sheet"): b["sheet"] = board.text(j["cast"], 700)
    mv = j.get("moves") if isinstance(j.get("moves"), list) else []
    for n, (i, x) in enumerate(zip(I, j["prompts"])): b["scenes"][i]["image"] = {"prompt": board.text(x, 500), "query": "", "real": False, **({"move": board.text(mv[n], 240)} if n < len(mv) and board.text(mv[n]) else {})}
    return b


def prompts(b, br):
    """ما يلصقه صاحب القناة في ChatGPT أو غيره: وصف لكل صورة ناقصة، ورقمها هو ترتيب رفعها."""
    out = []; look = LOOK.get(b["style"], LOOK["cinematic"])
    for i, s in enumerate(b["scenes"], 1):
        if s["type"] == "image" and not s.get("tell"): out.append({"n": len(out) + 1, "scene": i, "say": s["narration"], "have": bool(s.get("media")), "move": (s.get("image") or {}).get("move", ""), "prompt": f"{((s.get('image') or {}).get('prompt') or s['narration']).rstrip('. ')}. Style: {look}. Format: {FRAME.get(br['aspect'], 'vertical 9:16')}, one single full-frame image. Keep the lower third calm and uncluttered. No text, no letters, no logos, no borders."})
    return out


def place(p, files, at=None):
    """صور جديدة لمشروع مكتوب: بعددها كلها توزّع على المشاهد، وبعدد الناقص تملأ الناقص بالترتيب."""
    b, br = p["board"], p["brief"]; new = [m["id"] for f in files if (m := inputs.get(f)) and m["kind"] in ("image", "video")]
    if not new: raise ApiError("اختر صورة أو مقطعاً واحداً على الأقل", fatal=True)
    if len(new) == 1 and isinstance(at, int) and 0 <= at < len(b["scenes"]) and b["scenes"][at]["type"] in ("image", "product") and not b["scenes"][at].get("tell"): b["scenes"][at].pop("more", None); b["scenes"][at]["media"] = new[0]; br["files"] = list(dict.fromkeys([*(br.get("files") or []), *new]))[-60:]; return b, br  # مقطع أو صورة لمشهد بعينه
    ix = [i for i, s in enumerate(b["scenes"]) if s["type"] in ("image", "product") and not s.get("tell")]; gap = [i for i in ix if not b["scenes"][i].get("media")]; P = [m["id"] for m in pics({"files": new}, ("image", "video"))]
    if not ix: raise ApiError("هذا المشروع ليس فيديو صور", fatal=True)
    T = gap if gap and len(P) <= len(gap) else ix
    for i, Q in zip(T, [[x] for x in P] if T is gap else share(len(ix), P)):
        s = b["scenes"][i]; s["media"] = Q[0]; s.pop("more", None)
        if len(Q) > 1: s["more"] = Q[1:]
    br["files"] = list(dict.fromkeys([*(br.get("files") or []), *P]))[-60:]; return b, br


def cut(path, out):
    """يفصل المنتج عن خلفيته حين تكون بلون واحد. خلفية مزدحمة؟ تبقى الصورة كاملة وتتحرك كاملة."""
    im = Image.open(path).convert("RGB"); im.thumbnail((1600, 1600))
    try: c = cast._clean(cast._cut(im))
    except ApiError: return False
    a = np.asarray(c)[..., 3]; ys, xs = np.nonzero(a > 30)
    if not len(ys) or (a > 128).mean() > .86: return False
    c.crop((max(0, xs.min() - 3), max(0, ys.min() - 3), min(c.width, xs.max() + 4), min(c.height, ys.max() + 4))).save(out); return True


def dress(s, i, w, imgs):
    """ينسخ صور المشهد إلى ملفات العمل ويخبر المحرك بها."""
    m = inputs.get(s["media"]); s["mine"] = True
    if s["type"] == "product":
        f = w / f"cut_{m['id']}.png"; no = f.with_suffix(".no")
        if not f.exists() and not no.exists() and not cut(m["path"], f): no.touch()
        s["cut"] = f.exists(); g = w / f"img{i}{'.png' if s['cut'] else '.jpg'}"; shutil.copy(f if s["cut"] else m["path"], g); imgs[i] = f"/p/work/{g.name}"; return
    shutil.copy(m["path"], w / f"img{i}.jpg"); imgs[i] = f"/p/work/img{i}.jpg"; R = [f"img{i}"]
    for n, x in enumerate(s.pop("more", None) or [], 1):
        if (z := inputs.get(x)): shutil.copy(z["path"], w / f"img{i}_{n}.jpg"); imgs[f"{i}_{n}"] = f"/p/work/img{i}_{n}.jpg"; R.append(f"img{i}_{n}")
    if len(R) > 1: s["reel"] = R
