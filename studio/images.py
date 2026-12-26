"""الصور: مولّدات مجانية بالتتابع، ثم صور مرخّصة، والرسم بالكود يبقى الضمان الأخير."""
from __future__ import annotations
import base64, concurrent.futures as cf, hashlib, io, pathlib, random, re, threading, time, urllib.parse
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
from . import config, net
from .net import ApiError, COOL

Image.MAX_IMAGE_PIXELS = 60_000_000
STYLE_PROMPT = {
    "cartoon": "flat 2D vector cartoon background, simple big shapes, flat solid colors, thick clean dark purple outlines, minimal texture, TV cartoon layout, not realistic, not painterly",
    "anime": "anime film background art, luminous sky, detailed hand-painted scenery, crisp light and shadow",
    "cinematic": "cinematic film still, dramatic volumetric light, shallow depth of field, anamorphic, rich color grading",
    "history": "flat gouache paper cut-out historical background, muted sand and teal colors, dark brown ink outlines",
    "documentary": "archival documentary film still, black and white photograph look, period setting, dramatic window light",
    "storybook": "children's storybook illustration, gouache on textured paper, warm muted palette",
    "silhouette": "layered paper-cut silhouette landscape, glowing gradient backlight",
    "noir": "black and white film noir still, hard shadows, venetian light, high contrast",
    "pixel": "detailed 16-bit pixel art background", "chalk": "white chalk drawing on dark green chalkboard",
    "chibi": "cute anime background art, soft pastel light, clean simple shapes, detailed sky, warm sunlight and tree shadows on the ground",
    "comic": "comic book background, bold black ink shadows, warm dramatic light, crisp line art, limited palette",
    "clay": "handmade claymation miniature set, soft studio light, clay and felt textures, shallow depth of field",
    "paper": "layered cut paper diorama, visible paper edges, soft drop shadows, warm colors",
    "rubber": "1930s black and white cartoon background, soft ink wash, vintage film",
    "stars": "polished 3D animated family film environment, soft global illumination, rounded friendly shapes, rich warm colors, gentle depth of field, high detail render",
    "neon": "cyberpunk night scene, magenta and cyan neon tubes, wet reflective floor, dark background, volumetric haze",
    "hologram": "dark empty room with cyan holographic grid", "blueprint": "white technical line drawing on blueprint blue paper"}
NEGATIVE = "text, letters, watermark, logo, signature, deformed, extra limbs, blurry, low quality"


PLACE = {"glade": "forest clearing with a wooden hut", "riverside": "forest river bank", "iceshop": "old Baghdad alley ice shop", "bakery": "old alley bakery", "cottage": "humble mud-brick room", "souk": "narrow old Baghdad alley with wooden bay windows", "chamber": "royal bedchamber with a large arched window", "hall": "arabesque palace hall with arches", "terrace": "palace terrace overlooking an old city", "city": "city street with buildings", "village": "old Middle Eastern mud-brick village lane with domes and palm trees", "desert": "sand dunes", "forest": "forest clearing with tall trees", "mountains": "green mountain valley", "snow": "snowy pine field", "shore": "sandy beach and sea", "sea": "open sea", "space": "alien planet surface under stars", "underwater": "sea floor with plants", "room": "cozy bedroom interior with a window", "office": "office interior", "library": "old library interior with tall bookshelves", "classroom": "classroom interior", "lab": "science laboratory interior", "palace": "arabesque palace hall with arches", "cave": "rocky cave interior", "spaceship": "spaceship corridor", "stage": "theatre stage with curtains", "station": "old railway station platform under a roof", "alley": "narrow old stone alley between tall houses", "void": "simple abstract gradient backdrop"}
WHEN = {"day": "bright daylight", "dusk": "sunset", "night": "deep blue moonlit night", "dawn": "soft dawn light", "storm": "dark stormy sky"}
PEOPLE = r"(?i)\b(girls?|boys?|m[ae]n|wom[ae]n|child(ren)?|kids?|person|people|crowd|faces?|portraits?|eyes?|hands?|close-?up|characters?|figures?|silhouettes? of|elders?|sheikh|old man|villagers?|she|he|her|his|reflection|cats?|dogs?)\b"


INDOOR = {"chamber", "cottage", "hall", "room", "library", "office", "palace", "classroom", "lab", "cave", "spaceship"}


def backdrop_prompt(prompt, place, when, props=(), old=False):
    """وصف خلفية خالية: يحذف كل جملة فيها شخص أو أداة سترسمها الشخصيات فوقها."""
    ban = [re.escape(p) for p in props] + (["trains?", "locomotives?", "tunnels?", "rail(road|way)?s?", "tracks?"] if {"train", "tunnel", "rails"} & set(props) else []) + (["clocks?", "clock faces?"] if "clock" in props else []); ok = [c.strip() for c in re.split(r"[,.;]| with | and ", prompt or "") if c.strip() and not re.search(PEOPLE, c) and not (ban and re.search(r"(?i)\b(" + "|".join(ban) + r")s?\b", c))]
    return f"empty background scenery: {', '.join(ok[:4]) or PLACE.get(place, place)}, {'' if ok and place == 'city' else PLACE.get(place, place)}, {WHEN.get(when, '')}, " + ("eye-level wide view, large empty flat ground across the lower third, deserted, nobody" if old else f"wide shot from adult eye level, horizon exactly at mid height, doors and furniture at human scale{'' if place in INDOOR else ', buildings and trees rise far above eye level'}, clear empty flat ground in front, deserted, nobody")


PLACES = lambda: config.ROOT / "places"
NEAR = {"alley": "village", "station": "city", "office": "library", "lab": "classroom", "spaceship": "space", "stage": "palace", "sea": "shore"}
def place(name, when, asp):
    """مكان مجسّم جاهز داخل النظام: لا يحتاج إنترنت ولا حصة، وأفقه عند العين تماماً."""
    n = NEAR.get(name, name); o = "p" if asp == "9:16" else "l"
    for t in ({"dawn": "dusk", "storm": "night"}.get(when, when), "night", "day"):
        if (f := PLACES() / f"{n}_{t}_{o}.webp").is_file(): return f
    return None


def horizon(path):
    """أين خط الأفق في الخلفية؟ (0 أعلى الصورة، 1 أسفلها). عليه تُضبط أحجام الناس."""
    from . import llm
    if not config.key("gemini"): return .5
    def chk(j):
        v = float(j["y"]); v = v / 100 if v > 1 else v
        if not 0 < v < 1: raise ValueError("y بين 0 و 1")
        return v
    try: v = llm.ask("You measure perspective in pictures. JSON only.", 'Find the eye-level horizon of this picture: where receding parallel lines (roofs, walls, road edges, floor) converge, even if hidden behind buildings. Return {"y": fraction from the top edge, 0 to 1}', js=True, light=True, images=[("image/jpeg", pathlib.Path(path).read_bytes())], temp=0, check=chk)
    except (ApiError, KeyError, TypeError, ValueError): return .5
    return round(min(.64, max(.38, v)), 3)


def look(path, props=()):
    """نظرة سريعة على الخلفية. تعيد True إن كانت سليمة، و"dup" إن تكررت فيها أداة فقط، وFalse إن كان فيها شخص."""
    from . import llm
    if not config.key("gemini"): return True
    try: j = llm.ask("أجب بدقة وبصيغة JSON فقط.", f'هل في هذه الخلفية إنسان أو وجه أو حيوان كبير؟ وهل يظهر فيها بوضوح أي من: {", ".join(props) or "لا شيء"}؟ أعد {{"person":true أو false,"dup":true أو false}}', js=True, light=True, images=[("image/jpeg", pathlib.Path(path).read_bytes())], temp=0)
    except ApiError: return True
    if not isinstance(j, dict): return True
    return False if j.get("person") is True or j.get("bad") is True else "dup" if j.get("dup") is True else True


def _size(asp, area):
    r = {"16:9": 16 / 9, "9:16": 9 / 16, "1:1": 1}[asp]; w = (area * r) ** .5
    return max(256, int(w // 64 * 64)), max(256, int(w / r // 64 * 64))


def _b64(s): return base64.b64decode(s.split(",", 1)[-1])


STRONG = threading.local()  # مشهد يُرسم الآن بالدقة القوية
def strong(): return getattr(STRONG, "on", False)


def cloudflare(prompt, asp, seed, ref):
    acc, tok = config.key("cloudflare_account"), config.key("cloudflare")
    if not (acc and tok): return None
    base = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/"; h = {"Authorization": "Bearer " + tok}
    w, hh = _size(asp, 1024 * 1024)
    big = strong() and COOL.ready("img:klein9")
    try:  # FLUX.2 يقبل صورة مرجعية فتبقى الشخصية ثابتة بين المشاهد
        f = {"prompt": (None, prompt[:2000]), "width": (None, str(w)), "height": (None, str(hh)), "seed": (None, str(seed))}
        if ref:
            im = Image.open(ref).convert("RGB"); im.thumbnail((500, 500)); b = io.BytesIO(); im.save(b, "JPEG", quality=92)
            f["input_image_0"] = ("ref.jpg", b.getvalue(), "image/jpeg")
        if big:  # الرسام الأقوى: حصته اليومية نحو سبع صور، ثم نعود إلى الرسام المعتاد
            try:
                if s := (lambda j: (j.get("result") or j).get("image"))(net.call("POST", base + "@cf/black-forest-labs/flux-2-klein-9b", "Cloudflare القوي", headers=dict(h), files=dict(f), tries=1, timeout=150).json()): return _b64(s), "FLUX.2 klein 9B عبر Cloudflare Workers AI", "شروط نموذج FLUX"
            except ApiError as e: COOL.fail("img:klein9", e)
        r = net.call("POST", base + "@cf/black-forest-labs/flux-2-klein-4b", "Cloudflare", headers=dict(h), files=f, tries=2, timeout=120).json()
    except ApiError as e:
        if e.status in (401, 402, 403, 429): raise
        r = net.call("POST", base + "@cf/black-forest-labs/flux-1-schnell", "Cloudflare", headers=dict(h), json={"prompt": prompt[:2000], "steps": 6, "seed": seed}, tries=2, timeout=120).json()
    s = (r.get("result") or r).get("image")
    if not s: raise ApiError("Cloudflare: لا توجد صورة في الرد")
    return _b64(s), "FLUX عبر Cloudflare Workers AI", "شروط نموذج FLUX"


def pollinations(prompt, asp, seed, ref):
    k = config.key("pollinations"); w, h = _size(asp, 1024 * 1024 if k else 740 * 740); q = urllib.parse.quote(prompt[:900], safe="")
    if k:
        r = net.call("GET", f"https://gen.pollinations.ai/image/{q}", "Pollinations", params={"model": "flux", "width": w, "height": h, "seed": seed}, headers={"Authorization": "Bearer " + k}, timeout=180)
        return r.content, "FLUX عبر Pollinations", "شروط Pollinations"
    if not config.settings()["images"]["watermarked"]: return None
    r = net.call("GET", f"https://image.pollinations.ai/prompt/{q}", "Pollinations المجاني", params={"width": w, "height": h, "seed": seed}, timeout=180, max_wait=60)
    return r.content, "Pollinations المجاني (بشعار الموقع)", "شروط Pollinations"


def huggingface(prompt, asp, seed, ref):
    k = config.key("huggingface")
    if not k: return None
    w, h = _size(asp, 1024 * 1024)
    r = net.call("POST", "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell", "Hugging Face", timeout=180,
                 headers={"Authorization": "Bearer " + k, "Accept": "image/png"}, json={"inputs": prompt[:1500], "parameters": {"width": w, "height": h, "seed": seed}})
    return r.content, "FLUX.1 schnell عبر Hugging Face", "Apache-2.0 (النموذج)"


def horde(prompt, asp, seed, ref):
    base = "https://aihorde.net/api/v2/"; h = {"apikey": config.key("horde") or "0000000000", "Client-Agent": "AlfStudio:1.0:personal"}
    w, hh = _size(asp, 576 * 576)
    j = net.call("POST", base + "generate/async", "AI Horde", headers=dict(h), json={"prompt": f"{prompt[:900]} ### {NEGATIVE}", "nsfw": False, "censor_nsfw": True, "r2": True,
                 "params": {"width": w, "height": hh, "steps": 24, "n": 1, "seed": str(seed), "sampler_name": "k_euler_a"}}).json()
    i = j.get("id")
    if not i: raise ApiError("AI Horde: لم يُقبل الطلب")
    end = time.time() + 120  # متطوعون: إن طال الدور فالبديل المرسوم أسرع
    while time.time() < end:
        net.nap(6); c = net.call("GET", base + "generate/check/" + i, "AI Horde", headers=dict(h)).json()
        if c.get("faulted") or c.get("is_possible") is False: raise ApiError("AI Horde: لا يوجد متطوع متاح")
        if c.get("done"):
            g = net.call("GET", base + "generate/status/" + i, "AI Horde", headers=dict(h)).json().get("generations") or []
            if not g or g[0].get("censored"): raise ApiError("AI Horde: لا توجد نتيجة", 400)
            s = g[0]["img"]
            return (net.download(s, who="AI Horde") if s.startswith("http") else _b64(s)), f"{g[0].get('model', 'Stable Diffusion')} عبر AI Horde", "رخصة النموذج"
    try: net.call("DELETE", base + "generate/status/" + i, "AI Horde", headers=dict(h), tries=1)
    except ApiError: pass
    raise ApiError("AI Horde: طال الانتظار أكثر من دقيقتين")


def commons(query, asp, seed, ref):
    """صور حقيقية من ويكيميديا، بشرط رخصة تسمح بالاستخدام التجاري والتعديل."""
    r = net.call("GET", "https://commons.wikimedia.org/w/api.php", "Wikimedia", params={"action": "query", "format": "json", "generator": "search", "gsrsearch": f"filetype:bitmap {query[:120]}",
                 "gsrnamespace": 6, "gsrlimit": 12, "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 1920}).json()
    pages = sorted((r.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    for p in pages:
        i = (p.get("imageinfo") or [{}])[0]; m = i.get("extmetadata", {}); lic = m.get("LicenseShortName", {}).get("value", "")
        if i.get("mime") not in ("image/jpeg", "image/png") or i.get("width", 0) < 1000: continue
        if not re.match(r"(?i)^(public domain|pd|cc0|cc[- ]by([- ]sa)?[- ][\d.]+)", lic): continue
        who = re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", "")).strip()[:90] or "ويكيميديا"
        return net.download(i.get("thumburl") or i["url"], who="Wikimedia", hosts=["wikimedia.org"]), f"{who} — {i.get('descriptionurl', '')}", lic
    raise ApiError("Wikimedia: لا توجد صورة مناسبة برخصة حرة")


def openverse(query, asp, seed, ref):
    r = net.call("GET", "https://api.openverse.org/v1/images/", "Openverse", params={"q": query[:120], "license_type": "commercial,modification", "page_size": 10,
                 "aspect_ratio": {"16:9": "wide", "9:16": "tall", "1:1": "square"}[asp]}).json()
    for x in r.get("results", []):
        if (x.get("width") or 0) < 900 and (x.get("height") or 0) < 900: continue
        try: return net.download(x["url"], who="Openverse"), f"{x.get('creator') or 'غير معروف'} — {x.get('foreign_landing_url', '')}", f"CC {x.get('license', '').upper()} {x.get('license_version', '')}"
        except ApiError: continue
    raise ApiError("Openverse: لا توجد صورة مناسبة")


def local(prompt, asp, seed, ref):
    """مولّد على جهازك بواجهة Automatic1111/Forge: بلا حدود ولا مفاتيح."""
    url = config.settings()["images"].get("local_url")
    if not url: return None
    w, h = _size(asp, 1024 * 1024)
    r = net.call("POST", url.rstrip("/") + "/sdapi/v1/txt2img", "المولّد المحلي", json={"prompt": prompt, "negative_prompt": NEGATIVE, "width": w, "height": h, "seed": seed, "steps": 24}, timeout=600).json()
    return _b64(r["images"][0]), "مولّد محلي", "حسب النموذج المثبت"


PRO = threading.local()  # طلب صاحب القناة أن يرسم ChatGPT هذا الفيديو
def pro():
    from . import codex
    return codex.linked() and COOL.ready("img:chatgpt")


def chatgpt(prompt, asp, seed, ref):
    if not getattr(PRO, "on", False): return None
    from . import codex
    size = {"9:16": "vertical 9:16 portrait", "16:9": "wide 16:9 landscape", "1:1": "square 1:1"}[asp]
    return codex.picture(f"{prompt}\nComposition: {size}, one single full-frame image, main subject inside the central area, lower third calm for captions." + ("\nThe attached picture is the character reference sheet: keep the same faces, hair, clothes and colors for the same people. Do not copy its layout." if ref else ""), ref), "ChatGPT Images باشتراك صاحب القناة", "شروط OpenAI: الناتج لصاحب الحساب"


PROVIDERS = {f.__name__: f for f in (chatgpt, local, cloudflare, pollinations, huggingface, horde, commons, openverse)}
REAL = {"commons", "openverse"}


def judge(data):
    """يرفض الصورة التالفة أو الفارغة أو أحادية اللون."""
    try:
        im = Image.open(io.BytesIO(data)); im.load(); im = ImageOps.exif_transpose(im).convert("RGB")
    except Exception as e: raise ApiError(f"ملف الصورة تالف ({type(e).__name__})")
    if min(im.size) < 256: raise ApiError("الصورة صغيرة جداً")
    st = im.resize((64, 64)).convert("L"); px = list(st.tobytes()); m = sum(px) / len(px); sd = (sum((v - m) ** 2 for v in px) / len(px)) ** .5
    if sd < 6: raise ApiError("الصورة فارغة أو بلون واحد")
    return im


def polish(im, style, asp="16:9", real=False):
    """معالجة كل صورة قبل دخولها الفيديو: قص للمقاس، تكبير، توازن ضوء، حدة، ثم لمسة تطابق الأسلوب."""
    W, H = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}[asp]; k9 = 1.5 if strong() else 1; W, H = int(W * k9), int(H * k9); r = max(W / im.width, H / im.height) * 1.12
    if real and min(W / im.width, H / im.height) * im.width < W * .72: r = min(r, 1)  # صورة أرشيفية بشكل مختلف: لا تُقص
    if r > 1: im = im.resize((round(im.width * min(r, 2.4)), round(im.height * min(r, 2.4))), Image.LANCZOS)
    im.thumbnail((int(2400 * k9),) * 2, Image.LANCZOS)
    if real and style == "documentary": return im.filter(ImageFilter.UnsharpMask(1.6, 60, 3))
    im = Image.blend(im, ImageOps.autocontrast(im, cutoff=(.4, .4), preserve_tone=True), .6)
    E = ImageEnhance
    if style in ("cartoon", "paper", "chibi"): im = E.Color(im.filter(ImageFilter.ModeFilter(5)) if style != "chibi" else im).enhance(1.08)
    elif style == "comic": im = Image.blend(im, ImageOps.posterize(im.filter(ImageFilter.ModeFilter(5)), 4), .6); im = E.Contrast(im).enhance(1.12)
    elif style == "clay": im = E.Color(im.filter(ImageFilter.GaussianBlur(1.6))).enhance(1.12)
    elif style == "storybook": im = E.Color(im).enhance(.88)
    elif style == "neon": im = E.Color(E.Brightness(im).enhance(.62)).enhance(1.35)
    elif style == "noir": im = E.Contrast(ImageOps.grayscale(im).convert("RGB")).enhance(1.18)
    elif style == "cinematic": im = E.Contrast(im).enhance(1.06)
    if style in ("cartoon", "chibi", "comic", "storybook", "clay") and (sat := sum(im.resize((48, 48)).convert("HSV").split()[1].tobytes()) / 587520) > .50: im = E.Color(im).enhance(max(.62, .50 / sat))  # رسامان مختلفان: تشبّع لوني متقارب، فلا يصرخ مكان بين مكانين
    return im if style == "clay" else im.filter(ImageFilter.UnsharpMask(2, 70, 3))


def get(prompt, out, *, asp="16:9", style="cartoon", real=False, query="", seed=None, ref=None, first="", log=print):
    """يعيد وصف المصدر أو None إن فشل الجميع (فيُرسم المشهد بالكود)."""
    seed = seed if seed is not None else random.randrange(1, 2 ** 31); out = pathlib.Path(out)
    order = (["chatgpt"] if getattr(PRO, "on", False) else []) + ["local"] + [p for p in config.settings()["images"]["order"] if p in PROVIDERS]
    order = [p for p in order if p in REAL] + ([] if real == "only" else [p for p in order if p not in REAL]) if real else [p for p in order if p not in REAL]
    if first in order: order.remove(first); order.insert(0, first)  # كل رسام يبدأ من خدمة مختلفة حين يرسمون معاً
    full = f"{prompt}. {STYLE_PROMPT.get(style, '')}. No text, no letters, no watermark."
    for p in order:
        if not COOL.ready("img:" + p): continue
        for attempt in range(2):
            try:
                r = PROVIDERS[p]((query or prompt) if p in REAL else full, asp, seed + attempt * 7919, ref)
                if r is None: break
                im = polish(judge(r[0]), style, asp, p in REAL); out.parent.mkdir(parents=True, exist_ok=True); im.save(out, "JPEG", quality=93)
                COOL.ok("img:" + p); log(f"صورة من: {r[1][:70]}")
                return {"source": r[1], "license": r[2], "provider": p, "ai": p not in REAL, "sha": hashlib.sha256(out.read_bytes()).hexdigest()[:12]}
            except ApiError as e:
                log(str(e))
                if e.fatal or e.status == 429 or attempt: COOL.fail("img:" + p, e) if e.status != 400 else None; break
            except (KeyError, ValueError, TypeError, OSError) as e:
                log(f"{p}: رد غير متوقع ({type(e).__name__})"); break
    return None


def painters():
    """الرسامون الجاهزون الآن من عائلة واحدة (FLUX)، حتى لا يختلف الأسلوب بين خلفية وأخرى."""
    k = {"cloudflare": config.key("cloudflare") and config.key("cloudflare_account"), "pollinations": config.key("pollinations"), "huggingface": config.key("huggingface"), "local": config.settings()["images"].get("local_url")}
    if getattr(PRO, "on", False) and COOL.ready("img:chatgpt"): return ["chatgpt"]
    return [p for p in ("local", *config.settings()["images"]["order"]) if k.get(p) and COOL.ready("img:" + p)]


def together(jobs, log=print, tick=None):
    """يرسم عدة صور في الوقت نفسه: jobs قائمة من معاملات get. كل صورة تُحفظ مع بطاقتها، ومن تعثّر يُعاد لاحقاً وحده."""
    P = painters(); n = min(len(jobs), max(1, int(config.settings()["images"].get("painters") or 3)), 6)
    if not P or n < 2: return 0
    stop, on, done, big = getattr(net.LOCAL, "cancel", None), strong(), [0], getattr(PRO, "on", False)
    def go(x):
        i, j = x; net.LOCAL.cancel = stop; STRONG.on = on; PRO.on = big; j = dict(j); f = pathlib.Path(j.pop("out")); pr = j.pop("prompt")
        c = get(pr, f, first=P[i % len(P)], log=log, **j)
        if c: config.write_json(f.with_suffix(".json"), c); done[0] += 1
        tick and tick(done[0]); return bool(c)
    with cf.ThreadPoolExecutor(n) as ex: F = [ex.submit(go, x) for x in enumerate(jobs)]; R = [f.result() for f in F]
    log(f"رسم {len(P)} {'رسامين' if len(P) > 1 else 'رسام'} {sum(R)} من {len(R)} صور معاً"); return sum(R)
