"""أصوات حقيقية مسجّلة من Openverse، ثم ويكيميديا إن بلغ حده: ملك عام أو CC0 فقط، فلا تحتاج إذناً ولا ذكر اسم. تُحفظ على الجهاز فتُنزّل مرة واحدة."""
from __future__ import annotations
import hashlib, re, subprocess, threading, time
import numpy as np
from . import board, config, llm, net, packs
from .net import ApiError
from .voice import SR, decode, save

# ما كان يُولَّد بالكود ويوجد له تسجيل حقيقي أفضل: عبارة البحث، وما يجب أن يذكره عنوان التسجيل
HITS = {"knock": ("door knock", "knock"), "gallop": ("horse gallop", "horse|gallop|hoof"), "door": ("creaky door", "creak|squeak|door"), "thunder": ("thunder clap", "thunder"), "splash": ("water splash", "splash"), "sword": ("sword clash", "sword|blade"),
        "type": ("typewriter", "typewriter|typing"), "roar": ("lion roar", "roar|growl"), "whistle": ("steam train whistle", "whistle"),
        "glass": ("glass breaking", "glass"), "gear": ("clock gears", "gear|clockwork|mechanism"), "stone": ("stone sliding", "stone|rock"), "paper": ("page turn", "page|paper"), "shutter": ("camera shutter", "shutter|camera")}
BEDS = {"rain": ("rain ambience", "rain"), "wind": ("wind ambience", "wind"), "sea": ("ocean waves", "wave|sea|ocean|surf"), "fire": ("campfire crackling", "fire|crackl"), "night": ("crickets night", "cricket|night"), "city": ("city ambience", "city|street|traffic|urban")}
MOST, TRIES, AGAIN = 8, 3, 7 * 86400  # أصوات جديدة لكل فيديو، محاولات لكل صوت، ومتى نعيد البحث عمّا لم نجده
BAD = re.compile(r"(?i)music|song|loop|beat|melody|remix|synth|voice|speech|talk|podcast|scream|sex|gun|8.?bit|game|underwater|distort|spoken|pronunc|anthem|symphon|sonata|interview")
LK = threading.Lock()


def _dir(): d = config.DATA / "sounds"; d.mkdir(parents=True, exist_ok=True); return d
def words(q): return [w for w in re.findall(r"[a-z]{3,}", str(q).lower()) if w not in ("the", "and", "sound", "effect", "with", "ambience")][:4]


def commons(q):
    """ملك عام أو CC0 من ويكيميديا، بالشكل الذي يعيده Openverse."""
    for n in range(3):  # يعيد أحياناً صفحة فارغة برسالة خطأ ورمز 200
        r = net.call("GET", "https://commons.wikimedia.org/w/api.php", "Wikimedia", tries=2, timeout=20, params={"action": "query", "format": "json", "generator": "search", "gsrsearch": f"filetype:audio {q[:80]}", "gsrnamespace": 6, "gsrlimit": 15, "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiextmetadatafilter": "LicenseShortName|Artist"}).json(); out = []
        if "error" not in r: break
        if n == 2: raise ApiError(f"Wikimedia: {str(r['error'].get('info', ''))[:120]}")
        net.nap(3)
    for p in sorted((r.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99)):
        i = (p.get("imageinfo") or [{}])[0]; m = i.get("extmetadata") or {}; lic = str((m.get("LicenseShortName") or {}).get("value", ""))
        out.append({"title": re.sub(r"^File:|\.\w{2,4}$", "", p.get("title", "")).replace("_", " "), "license": "cc0" if re.match(r"(?i)cc0", lic) else "pdm" if re.match(r"(?i)(public domain|pd\b)", lic) else lic, "duration": (i.get("duration") or 0) * 1000, "url": i.get("url"), "creator": re.sub(r"<[^>]+>", "", str((m.get("Artist") or {}).get("value", ""))), "foreign_landing_url": i.get("descriptionurl")})
    return out


def openverse(q): return net.call("GET", "https://api.openverse.org/v1/audio/", "Openverse", tries=1, timeout=20, params={"q": q[:80], "license": "cc0,pdm", "page_size": 20}).json().get("results") or []


def search(q, must, bed):
    """النتائج الصالحة مرتبة: رخصة حرة تماماً، وعنوان يذكر الصوت نفسه، وطول مناسب."""
    out, err = [], None
    for f in (openverse, commons):
        if not net.COOL.ready("sound:" + f.__name__): err = err or ApiError(net.COOL.why.get("sound:" + f.__name__, "") or "بلغ حده"); continue
        try: out = good(f(q), must, bed)
        except ApiError as e: net.COOL.fail("sound:" + f.__name__, e); err = e; continue
        if out: return out
    if err: raise err  # لا نسجّل «غير موجود» لأن الموقع كان مشغولاً
    return []


def good(rows, must, bed):
    out = []
    for n, x in enumerate(rows):
        t, s = str(x.get("title") or ""), (x.get("duration") or 0) / 1000
        if str(x.get("license")).lower() not in ("cc0", "pdm") or x.get("mature") or not x.get("url"): continue
        if not re.search(must, t, re.I) or BAD.search(t) or not (12 <= s <= 400 if bed else .15 <= s <= 30): continue
        out.append((n + (0 if bed or s <= 6 else 6), x))
    return [x for _, x in sorted(out, key=lambda v: v[0])]


def tidy(x, bed):
    """يقص الصمت من أوله، ويوحّد ارتفاعه، ويُنهيه بنعومة."""
    if len(x) < SR * .1 or not np.isfinite(x).all() or np.abs(x).max() < .004: return None
    x = x - x.mean()
    if bed:
        x = x[:SR * 90]; n = min(len(x), SR * 24); h = SR // 2; e = [float(np.sqrt((x[i:i + n] ** 2).mean())) for i in range(0, len(x) - n + 1, h)]; a = int(np.argsort(e)[len(e) // 2]) * h; x = x[a:a + n]
        r = np.sqrt((x ** 2).mean()); x = np.clip(x / max(r, 1e-5) * .04, -.35, .35); f = SR; y = x[f:].copy(); k = np.linspace(0, 1, f); y[-f:] = y[-f:] * (1 - k) + x[:f] * k; return y  # آخره يلتقي بأوله فيتكرر بلا قطع
    p = np.abs(x); a = max(0, int(np.argmax(p > p.max() * .08)) - int(SR * .01)); x = x[a:a + int(SR * 4.5)].copy(); f = min(len(x) // 3, int(SR * .35)); x[-f:] *= np.linspace(1, 0, f); x[:48] *= np.linspace(0, 1, 48)[:len(x)]
    return x / np.abs(x).max() * .75


def hear(path, what, bed):
    """عقل يسمع التسجيل ويتأكد أنه الصوت المطلوب. None: لا أحد متاح ليسمع."""
    if not config.key("gemini"): return None
    a = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-t", "8", "-ac", "1", "-ar", "24000", "-b:a", "48k", "-f", "mp3", "-"], capture_output=True).stdout
    def ok(j):
        if not isinstance(j.get("match"), bool): raise ValueError("أعد match")
        return j
    try: j = llm.ask("تسمع مؤثراً صوتياً وتصفه بأمانة.", f'هل هذا التسجيل هو فعلاً: "{what}"؟ أجب match:false إن كان فيه كلام أو موسيقى أو ضجيج يغطي الصوت، أو كان صوتاً آخر. أعد JSON: {{"match":true,"heard":"ما تسمعه في كلمات"}}', js=True, images=[("audio/mpeg", a)], temp=.1, only=("gemini",), check=ok, total=45, light=True)
    except (ApiError, ValueError): return None
    return j["match"]


def get(q, must="", bed=False, fresh=True, log=print):
    """(الموجة، المصدر) أو None. fresh=False: من المحفوظ فقط."""
    ws = words(q); must = must or "|".join(ws)
    if not must: return None
    k = hashlib.sha1(f"{' '.join(ws)}|{bed}".encode()).hexdigest()[:14]; f, j = _dir() / f"{k}.wav", _dir() / f"{k}.json"; m = config.read_json(j)
    if m and m.get("ok") and f.exists(): return decode(f), m
    if not fresh or m and time.time() - m.get("at", 0) < AGAIN: return None
    with LK:
        for x in search(q, must, bed)[:TRIES]:
            tmp = _dir() / f".{k}.in"
            try: tmp.write_bytes(net.download(x["url"], 25_000_000, "الأصوات")); y = tidy(decode(tmp), bed)
            except ApiError: continue
            finally: tmp.unlink(missing_ok=True)
            if y is None: continue
            t = _dir() / f".{k}.wav"; save(t, y)
            if hear(t, q, bed) is False: t.unlink(missing_ok=True); log(f"صوت لا يطابق «{q}»، أجرب غيره"); continue
            t.replace(f); m = {"ok": True, "q": q, "source": f"{board.text(x.get('title'), 60)} — {board.text(x.get('creator'), 40) or 'غير معروف'} — {x.get('foreign_landing_url') or ''}", "license": "CC0" if str(x["license"]).lower() == "cc0" else "ملك عام", "at": time.time()}
            config.write_json(j, m); log(f"صوت حقيقي: {q} ← {m['source'][:90]}"); return decode(f), m
        config.write_json(j, {"ok": False, "q": q, "at": time.time()}); return None


class Kit:
    """أصوات فيلم واحد. كل فشل يعود بهدوء إلى الصوت المولّد."""
    def __init__(self, log=print): self.log, self.new, self.got, self.credits, self.off = log, 0, {}, [], config.settings()["sound"]["real"] is not True

    def _get(self, q, must, bed):
        k = (q, bed)
        if self.off: return None
        if k not in self.got:
            self.got[k] = None
            try:
                r = get(q, must, bed, fresh=False, log=self.log)
                if r is None and self.new < MOST: self.new += 1; r = get(q, must, bed, log=self.log)
                if r: self.got[k] = r[0]; self.credits.append({"source": r[1]["source"], "license": r[1]["license"], "ai": False})
            except ApiError as e:
                self.log(f"الأصوات الحقيقية: {e}؛ استعملت المولّدة")
                self.new = MOST  # الموقع لا يردّ: لا ننتظره لكل صوت
        return self.got[k]

    def hit(self, name="", find=""):
        """حزمة صاحب القناة إن شغّلها، ثم التسجيلات الحرة."""
        k = ("pack", name, find)
        if k not in self.got:
            try: r = packs.find("" if find else name, find)
            except (ApiError, OSError): r = None
            self.got[k] = r[0] if r else None
            if r: self.credits.append({**r[1], "ai": False})
        if self.got[k] is not None: return self.got[k]
        return self._get(find, "", False) if find else self._get(*HITS[name], False) if name in HITS else None
    def bed(self, kind, d):
        x = self._get(*BEDS[kind], True) if kind in BEDS else None
        return None if x is None else np.tile(x, int(np.ceil(SR * d / len(x))))[:int(SR * d)]
