"""حزم أصوات يرفعها صاحب القناة من هاتفه. تبقى على هذا الجهاز، ومطفأة إلى أن يؤكد أن له حق استعمالها في فيديوهات ربحية."""
from __future__ import annotations
import io, pathlib, re, shutil, tempfile, threading, zipfile
import numpy as np
from . import board, config
from .net import ApiError
from .voice import SR, decode, save

EXT = {".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aif", ".aiff"}
MOST, BIG, SKIP = 400, 400_000_000, re.compile(r"(^|/)(__MACOSX|\.)")
# أسماء الاستوديو ← ما يقابلها في أسماء الملفات، الأقرب أولاً. النقر والهواء والجرس تبقى مضبوطة على مقام الموسيقى
NAMES = {"hit": ("short hit", "cine strike", "impact", "hit"), "riser": ("short riser", "riser"), "fail": ("downer", "error", "fail"), "glass": ("glass",), "gear": ("gear",), "stone": ("stone",), "paper": ("paper", "page"), "shutter": ("camera", "shutter"), "marker": ("marker", "pen"),
         "glitch": ("distorting glitch", "glitch", "stutter"), "shimmer": ("shimmer", "sparkle"), "type": ("typewriter", "keyboard"), "door": ("door",), "knock": ("knock",), "thunder": ("thunder",), "splash": ("splash",), "sword": ("sword",), "heartbeat": ("heartbeat",)}
AR = {"whoosh": "هواء", "impact": "ضربة", "riser": "تصاعد", "glitch": "تشويش", "ui": "نقر وتنبيه", "texture": "ملمس وأشياء", "ending": "ختام"}
LK = threading.Lock()


def _root(): d = config.DATA / "packs"; d.mkdir(parents=True, exist_ok=True); return d
def _dir(i):
    if not re.fullmatch(r"[a-z0-9-]{1,40}", str(i)) or not (d := _root() / i / "pack.json").exists(): raise ApiError("هذه الحزمة غير موجودة")
    return d.parent
def words(s): return [w for w in re.findall(r"[a-z]{2,}", str(s).lower()) if w not in ("sfx", "sound", "sounds", "effect", "the", "fx", "wav", "mp")]


def level(x):
    """يقص الصمت، ويجعل أعلى جزء من كل صوت بالقوة نفسها: حزم كثيرة فيها صوت صارخ وآخر لا يُسمع."""
    if len(x) < SR * .03 or not np.isfinite(x).all() or np.abs(x).max() < .004: return None
    p = np.abs(x); x = x[max(0, int(np.argmax(p > p.max() * .05)) - int(SR * .01)):][:SR * 8].copy(); h = int(SR * .05); n = max(1, len(x) // h)
    r = max(float(np.sqrt((x[i * h:(i + 1) * h] ** 2).mean())) for i in range(n)); x *= min(.2 / max(r, 1e-5), .8 / np.abs(x).max()); f = min(len(x) // 3, int(SR * .08)); x[-f:] *= np.linspace(1, 0, f); return x


def install(name, data):
    """ملف ‎.zip فيه أصوات. لا يُفك إلى القرص إلا الصوت نفسه، بأسماء نصنعها نحن."""
    try: z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile: raise ApiError("ارفع الحزمة كملف ‎.zip")
    I = [f for f in z.infolist() if not f.is_dir() and not SKIP.search(f.filename.replace("\\", "/")) and pathlib.PurePosixPath(f.filename.replace("\\", "/")).suffix.lower() in EXT]
    if not I: raise ApiError("لا توجد أصوات داخل هذا الملف")
    if len(I) > MOST or sum(f.file_size for f in I) > BIG: raise ApiError(f"الحزمة كبيرة: الحد {MOST} صوت")
    title = board.text(re.sub(r"\.zip$", "", name, flags=re.I).replace("_", " "), 60) or "حزمة أصوات"; i = "-".join(words(title))[:40].strip("-") or "pack"; items = []
    with LK, tempfile.TemporaryDirectory(dir=_root(), prefix=".t") as t:
        t = pathlib.Path(t); out = t / "out"; out.mkdir()
        for n, f in enumerate(sorted(I, key=lambda f: f.filename)):
            p = pathlib.PurePosixPath(f.filename.replace("\\", "/")); w = " ".join(words(p.stem)); raw = t / f"in{p.suffix.lower()}"; raw.write_bytes(z.read(f))
            try: x = level(decode(raw))
            except Exception: x = None  # ملف تالف لا يُسقط الحزمة
            if x is None or not w: continue
            save(out / f"{n}.wav", x); g = " ".join(words(p.parent.name)); items.append({"f": n, "name": w, "group": next((a for k, a in AR.items() if k in g), ""), "dur": round(len(x) / SR, 2)})
        if not items: raise ApiError("لم أستطع قراءة أي صوت من الحزمة")
        old = config.read_json(_root() / i / "pack.json") or {}; m = {"id": i, "title": old.get("title") or title, "on": old.get("on") is True, "items": items}; config.write_json(out / "pack.json", m)
        shutil.rmtree(_root() / i, ignore_errors=True); shutil.move(str(out), str(_root() / i))
    return {**m, "missed": len(I) - len(items)}


def every(): return [m for f in sorted(_root().glob("*/pack.json")) if (m := config.read_json(f))]
def toggle(i, on, rights=False):
    d = _dir(i); m = config.read_json(d / "pack.json")
    if on and not rights: raise ApiError("أكد أولاً أن لك حق استعمال هذه الأصوات")
    m["on"] = bool(on); config.write_json(d / "pack.json", m); return m
def remove(i): shutil.rmtree(_dir(i))
def path(i, n): return _dir(i) / f"{int(n)}.wav"


def find(name="", want=""):
    """(الموجة، المصدر) من حزمة مشغّلة، أو None. كل كلمات الطلب يجب أن تكون في اسم الصوت."""
    ask = [words(want)] if want else [words(q) for q in NAMES.get(name, ())]
    for m in (m for m in every() if m.get("on")):
        for q in ask:
            for x in m["items"]:
                if q and all(any(w == v or len(w) > 3 and v.startswith(w) for v in x["name"].split()) for w in q): return decode(path(m["id"], x["f"])), {"source": f"{m['title']}: {x['name']}", "license": "حزمة رفعها صاحب القناة وأكد حقه فيها"}
    return None
