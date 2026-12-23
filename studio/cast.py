"""الشخصيات المصوّرة: مكتبة جاهزة من لوحات صاحب القناة، وإضافة شخصية جديدة من صورة أو لوحة أوجه."""
from __future__ import annotations
import functools, io, json, pathlib, re, secrets, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import config
from .net import ApiError

DIRS = lambda: (config.ROOT / "cast", config.DATA / "cast")
AGES = {"child": "طفل", "adult": "بالغ", "old": "مسن", "animal": "حيوان", "robot": "روبوت"}
POSES = "cross thumb wave point cheer run sit lie crouch book kick fire".split()
RIG = ("q_body", "q_arm0", "q_arm1", "side_body", "side_pelvis", "side_leg")  # أجزاء الشخصية ذات المفاصل
STAND = ("front", "q", "side", "back")


def _stamp(): return tuple(sorted((str(d), d.stat().st_mtime_ns) for d in DIRS() if d.exists()))
@functools.lru_cache(4)
def _all(_):
    out = {}
    for d in DIRS():
        for f in sorted(d.glob("*/meta.json")) if d.exists() else []:
            m = config.read_json(f)
            if m and m.get("v", {}).get("front"): out[f.parent.name] = {**m, "own": d != DIRS()[0]}
    return out
def every(): return _all(_stamp())
def meta(i): return every().get(str(i))
def file(i, name):
    if not re.fullmatch(r"[a-z0-9_]{2,24}", str(i)) or not re.fullmatch(r"[a-z0-9_]{1,16}\.webp", str(name)): return None
    return next((f for d in DIRS() if (f := d / i / name).is_file()), None)
def listing(): return [{"id": k, "name": m["name"], "voice": m["voice"], "age": AGES.get(m["age"], ""), "about": m["about"], "own": m["own"], "views": len([v for v in m["v"] if v in STAND]), "poses": len([v for v in m["v"] if v not in STAND]), "spin": m.get("spin")} for k, m in every().items()]
# أدوات مجسّمة: ارتفاع كل واحدة بوحدات المشهد (320 وحدة = متر، قبل مضاعف الحجم الحقيقي)
THINGS = dict(oven=300, coldoven=300, nestoven=300, birdnest=70, bread=74, chest=135, table=236, chair=300, bed=300, door=560, opendoor=560, lantern=130, lamp=170, book=46, openbook=52, key=100, coin=90, well=320, tent=240, boat=330, crown=80, cup=80, flower=130, sword=210, scroll=130, candle=150, box=150, rock=110, heart=110, star=110, crystal=150, sign=250, ball=90, car=230, tree=480, palm=480, house=350, streetlight=540)
def things(b):
    """الأدوات المستعملة في هذا الفيديو ولها رسم مجسّم."""
    use = {n for s in b["scenes"] for n in [p["name"] for p in s.get("props", [])] + [a.get("carry") for a in s.get("actors", [])] + [z.get("prop") for a in s.get("actors", []) for z in a["actions"]]}
    return {n: THINGS[n] for n in use if n in THINGS and (config.ROOT / "things" / f"{n}.webp").is_file()}


def assets(ids):
    """ملفات الصور التي يحمّلها محرك الرسم لشخصيات هذا الفيديو."""
    out = {}
    for i in ids:
        if (meta(i) or {}).get("spin"): out[f"pup:{i}:spin"] = f"/cast/{i}/spin.webp"
        if (meta(i) or {}).get("rig"): out.update({f"pup:{i}:{v}": f"/cast/{i}/{v}.webp" for v in RIG})
        for v, q in (meta(i) or {"v": {}})["v"].items():
            out[f"pup:{i}:{v}"] = f"/cast/{i}/{v}.webp"
            for k in range(len((q.get("face") or {}).get("brows") or [])): out[f"pup:{i}:{v}:b{k}"] = f"/cast/{i}/{v}_b{k}.webp"
    return out


def guide():
    """ما يعرفه المخرج عن الممثلين المتاحين."""
    return "\n".join(f"- {k}: {m['name']} — {m['about']} ({'أنثى' if m['voice'] == 'f' else 'ذكر'}، {AGES.get(m['age'], '')}). وضعياته: {'، '.join(v for v in m['v'] if v not in STAND) or 'وقوف ومشي وكلام'}" for k, m in every().items())


def assign(chars):
    """في أسلوب النجوم لكل شخصية ممثل مصوّر: ما اختاره المخرج، وإلا الأقرب جنساً وعمراً."""
    used = {c["look"].get("puppet") for c in chars}
    for c in chars:
        l = c["look"]
        if c["id"] == "narrator" or l.get("puppet"): continue
        k = l["kind"]; age = "robot" if k == "robot" else "animal" if k not in ("human", "shadow") else "child" if l["scale"] < .87 else "old" if l["beard"] == "long" or l["hair"].lower() in ("#ffffff", "#d8d4cc", "#e8e4da") else "adult"
        def far(i): m = every()[i]; return (i in used, m["voice"] != c["voice"], m["age"] != age, m["age"] not in ("child", "adult"), k in ("fox", "wolf", "dog") and i != "fox", k == "dino" and i != "dragon")
        if every(): l["puppet"] = min(every(), key=far); l["kind"] = "puppet"; used.add(l["puppet"])
    return chars


def as_look(c):
    """عمر الممثل المصوّر بلغة محرك الأصوات."""
    l = c.get("look") or {}; m = meta(l.get("puppet")) if l.get("puppet") else None
    return {**l, "scale": .7 if m["age"] in ("child", "animal") else 1, "beard": "long" if m["age"] == "old" else "none"} if m else l


# ---- شخصية جديدة من صورة
def _cut(im):
    """يحذف الخلفية الفاتحة أو ذات اللون الواحد المتصلة بالحافة."""
    im = im.convert("RGB"); a = np.asarray(im).astype(int); edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]); bg = np.median(edge, 0)
    if np.abs(edge - bg).max(1).mean() > 26: raise ApiError("الخلفية غير موحّدة. أرسل الشخصية على خلفية بيضاء أو بلون واحد", fatal=True)
    near = np.abs(a - bg).max(2) < 24; m = Image.fromarray((near * 255).astype(np.uint8)); p = Image.new("L", (im.width + 2, im.height + 2), 255); p.paste(m, (1, 1)); ImageDraw.floodfill(p, (0, 0), 128); out = np.asarray(p)[1:-1, 1:-1] == 128
    al = Image.fromarray(((~out) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1)); al = np.clip((np.asarray(al).astype(int) - 60) * 1.4, 0, 255).astype(np.uint8)
    if not .04 < (al > 128).mean() < .96: raise ApiError("لم أستطع فصل الشخصية عن الخلفية. جرّب خلفية بيضاء", fatal=True)
    return Image.fromarray(np.dstack([a.astype(np.uint8), al]))


def _clean(c):
    """يرمي القطع الصغيرة المنفصلة، وجيوب الخلفية المحبوسة بين الساقين أو خلف الشعر."""
    from scipy import ndimage as nd
    a = np.asarray(c).copy(); g = a[..., :3].astype(int); L, n = nd.label(a[..., 3] > 40)
    if n > 1:
        z = np.bincount(L.ravel())[1:]; bad = [i + 1 for i, k in enumerate(z) if k < z.max() * .02]; m = nd.binary_dilation(np.isin(L, bad), iterations=2) & ((L == 0) | np.isin(L, bad)); a[m, 3] = 0
    out = a[..., 3] < 8
    if out.sum() < 50: return Image.fromarray(a)
    bg = np.median(g[out], 0); near = (np.abs(g - bg).max(2) < 9) & ~out; L, n = nd.label(near); z = np.bincount(L.ravel())
    for i in range(1, n + 1):
        if .0008 < z[i] / out.size < .03:
            q = L == i; ys = np.nonzero(q)[0]
            if g[q].std(0).max() < 1.6 and (bg.min() < 225 or ys.mean() > out.shape[0] * .72): a[nd.binary_dilation(q, iterations=2) & (np.abs(g - bg).max(2) < 60), 3] = 0  # الأبيض قد يكون قميصاً أو عيناً، فلا نمسه إلا بين الساقين
    return Image.fromarray(a)


def _wipe(a, x, y, rx, ry):
    """يمحو الفم بلون البشرة من طرفيه، ليرسمه المحرك متحركاً."""
    H, W = a.shape[:2]
    for j in range(max(0, int(y - ry)), min(H, int(y + ry) + 1)):
        w = rx * max(0, 1 - ((j - y) / ry) ** 2) ** .5; x0, x1 = int(max(3, x - w)), int(min(W - 4, x + w))
        if x1 - x0 > 2: l, r = a[j, x0 - 3:x0, :3].mean(0), a[j, x1:x1 + 3, :3].mean(0); u = np.linspace(0, 1, x1 - x0)[:, None]; a[j, x0:x1, :3] = l * (1 - u) + r * u


def _box(b, W, H):
    v = [float(x) for x in b]; x0, y0, x1, y1 = v
    if not (0 <= x0 < x1 <= 1000 and 0 <= y0 < y1 <= 1000): raise ValueError("box خارج الصورة")
    return int(x0 * W / 1000), int(y0 * H / 1000), int(x1 * W / 1000), int(y1 * H / 1000)


def add(path, name, voice, age, log=print):
    """صورة شخصية واحدة أو لوحة أوجه ← ممثل جاهز. يحتاج عقلاً يرى الصور لتحديد الوجه."""
    from . import llm
    name = " ".join(str(name).split())[:30]
    if not name: raise ApiError("اكتب اسم الشخصية", fatal=True)
    im = Image.open(path).convert("RGB"); W, H = im.size
    if min(W, H) < 250: raise ApiError("الصورة صغيرة. أرسل صورة طولها 600 بكسل على الأقل", fatal=True)
    see = lambda pic: [("image/jpeg", (lambda b: (pic.convert("RGB").save(b, "JPEG", quality=90), b.getvalue())[1])(io.BytesIO()))]
    def chk(j):
        out = {}
        for f in j["figures"]:
            v = f.get("view")
            if v in (*STAND, *POSES) and v not in out: out[v] = _box(f["box"], W, H)
        if "front" not in out: raise ValueError("أريد figure واحدة على الأقل view=front للجسم كاملاً")
        return out
    log("أبحث عن الأوجه والوضعيات في الصورة"); V = llm.ask("You locate full-body character drawings on a picture. JSON only.", f"Find every separate FULL-BODY drawing (head to feet) of the main character. Ignore busts, faces, hands, shoes. view: front (facing viewer), q (three-quarter), side (profile), back, or pose name from: {' '.join(POSES)}. One per view. box = [x0,y0,x1,y1] in 0-1000 of width and height, tight around that drawing. " + 'Return {"figures":[{"view":"front","box":[0,0,1000,1000]}]}', js=True, images=see(im), temp=0, check=chk, log=log)
    i = "u" + secrets.token_hex(4); d = DIRS()[1] / i; tmp = d.with_name("_" + i); shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True); M = {"name": name, "voice": "f" if voice == "f" else "m", "age": age if age in AGES else "child", "h": {"child": 435, "adult": 520, "old": 500, "animal": 410, "robot": 430}.get(age, 435), "about": "أضفتها من صورة", "v": {}}
    try:
        for v, b in V.items():
            px, py = int(W * .008) + 2, int(H * .008) + 2; c = _cut(im.crop((max(0, b[0] - px), max(0, b[1] - py), min(W, b[2] + px), min(H, b[3] + py)))); c = _clean(c); bb = c.getchannel("A").point(lambda z: 255 if z > 40 else 0).getbbox(); c = c.crop(bb); k = min(3, 950 / c.height); c = c.resize((int(c.width * k), int(c.height * k)), Image.LANCZOS); w, h = c.size; q = {"w": w, "h": h, "cx": w / 2, "hip": h, "neck": 1}
            if v in STAND:
                def face(j):
                    r = {"hip": float(j["legs_top"]), "neck": float(j["chin"])}
                    if not 350 < r["hip"] <= 1000 or not 80 < r["neck"] < 700: raise ValueError("legs_top أو chin غير منطقي")
                    if v in ("front", "q"):
                        r["eyes"] = [[float(z) for z in e[:4]] for e in j["eyes"][:2]]; r["mouth"] = [float(z) for z in j["mouth"][:3]]
                        if not r["eyes"] or any(not (0 < e[0] < 1000 and 0 < e[1] < r["neck"] + 40 and 5 < e[2] < 220) for e in r["eyes"]) or not max(e[1] for e in r["eyes"]) < r["mouth"][1] < r["neck"] + 60: raise ValueError("العينان فوق الفم، والفم فوق الذقن")
                    return r
                log(f"أحدد الوجه في الوضع «{v}»"); r = llm.ask("You measure drawings precisely. JSON only.", 'Coordinates are 0-1000 of this image width (x) and height (y). Return {"eyes":[[center_x,center_y,half_width,half_height] for each visible eye],"mouth":[center_x,center_y,half_width],"chin":y of the chin bottom,"legs_top":y where the two legs become separate below the clothes hem}', js=True, images=see(Image.alpha_composite(Image.new("RGBA", c.size, "white"), c)), temp=0, check=face, log=log); q.update(hip=round(r["hip"] * h / 1000), neck=round(r["neck"] * h / 1000))
                if "eyes" in r:
                    a = np.asarray(c).copy(); X, Y = w / 1000, h / 1000; E = [[e[0] * X, e[1] * Y, e[2] * X, e[3] * Y] for e in r["eyes"]]; m = [r["mouth"][0] * X, r["mouth"][1] * Y, max(6, r["mouth"][2] * X)]; lid = []
                    for x, y, rx, ry in E: p = a[int(y + ry * 1.4):int(y + ry * 1.9) + 1, int(x - rx * .4):int(x + rx * .4) + 1, :3].reshape(-1, 3); lid.append("#%02x%02x%02x" % tuple(int(z) for z in np.median(p, 0) * .95) if len(p) else "#e0a884")
                    _wipe(a, m[0], m[1], m[2] * 1.35, m[2] * .5); c = Image.fromarray(a); q["face"] = {"eyes": E, "brows": [], "mouth": m, "lid": lid, "mc": "#5c2a24", "lash": "#2a1a1c", "robot": age == "robot"}
            else: q["r"] = {"sit": .65, "lie": .55, "crouch": .7}.get(v, .95)
            c.save(tmp / f"{v}.webp", quality=90); M["v"][v] = q
        config.write_json(tmp / "meta.json", M); tmp.rename(d); d.parent.touch()
    except Exception: shutil.rmtree(tmp, ignore_errors=True); raise
    log(f"أضفت {name}: {len(M['v'])} رسمات"); return i


def remove(i):
    m = meta(i)
    if not m or not m["own"]: raise ApiError("لا يمكن حذف شخصية من المكتبة الأساسية", fatal=True)
    shutil.rmtree(DIRS()[1] / i); DIRS()[1].touch()
