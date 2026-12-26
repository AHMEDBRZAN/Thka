"""لوحة الفيديو: المفردات المسموحة، تصحيح ما يكتبه الذكاء، ثم تحويلها إلى فيلم بتوقيت دقيق."""
from __future__ import annotations
import datetime, difflib, itertools, re
from . import atlas, match, cast, config, models3d
from .voice import norm, words_of, silent
from .audio import SFX, MOODS

STYLES = {"cartoon": "كرتون", "anime": "أنمي", "cinematic": "سينمائي", "storybook": "كتاب قصص", "documentary": "وثائقي", "comic": "كوميكس", "clay": "صلصال", "paper": "قصاصات ورق", "rubber": "كرتون الثلاثينات", "stars": "رسوم مجسّمة", "history": "كرتون التاريخ", "chibi": "تشيبي"}
GONE = {"noir": "documentary", "silhouette": "paper", "pixel": "cartoon", "chalk": "cartoon", "neon": "anime", "hologram": "cinematic", "blueprint": "cinematic"}  # أساليب حذفها صاحب القناة؛ المشروع القديم ينتقل إلى أقربها
PLAIN = {"rubber", "history"}  # تُرسم خلفياتها بالكود كي تطابق خطوطها
SETS = "city village desert forest mountains snow shore sea space underwater room office library classroom lab palace cave spaceship stage void station alley souk chamber hall terrace bakery iceshop cottage glade riverside".split()
TIMES = "day dusk night dawn storm".split()
PROPS = "ice halves cheese coldoven nestoven birdnest book openbook pen lantern lamp phone laptop chest door opendoor tree palm rock fire boat rocket car table chair bed telescope clock coin key crystal flag sign box star heart bulb map scroll sword shovel crown flower cup ball camera house tent potion portal well train rails tunnel mirror window candle bridge lake clocktower streetlight gears lighthouse oven bread cradle snake nail necklace wheel loom sewing astrolabe".split()
FX = "rain snow dust fireflies embers leaves petals fog godrays sparkles confetti bubbles smoke lightning speedlines shockwave glitch magic bokeh impact debris energy lightleak sandstorm northstar".split()
ACTIONS = "reveal descend emerge enter exit walk run flee dodge turn talk wave point think cheer clap jump sit kneel look nod shake scared hold give raise read write push dig fight fall sleep cry bow pray fly float roar spin punch kick dash power dance shrug facepalm crossarms hips salute stumble stretch wink laugh sigh hug sneak".split()
EMOTIONS = "neutral happy sad cry angry scared surprised curious tired determined proud shy smug worried".split()
OUTFITS = "shirt suit labcoat space armor thobe robe abaya dress hoodie coat".split()
HATS = "none hijab ghutra turban tarboosh cap crown helmet warrior".split()
HAIRS = "short spiky long curly bun bald ponytail bob wavy braid".split()
BEARDS = "none short long mustache".split()
SKINS = "light medium tan brown dark".split()
KINDS = "human cat dog bear deer wolf fox lion horse donkey zebra camel sheep cow pig elephant rooster chicken rabbit mouse goat tiger leopard turtle frog snake crocodile whale shark dolphin fish spider bat crow dino triceratops longneck bird robot shadow puppet".split()
BEASTS = config.read_json(config.ROOT / "engine/beasts/beasts.json") or {}  # حيوانات مأخوذة من مجسمات متحركة
TYPES = "story title number list compare chart timeline quote image clip physics manim blender newspaper closeup evidence hero map phone beforeafter countdown kinetic product".split()
PINS, FEEL = "photo note paper map".split(), "good bad plain".split()  # لوحة الأدلة، وبطاقة الفكرة الواحدة
CLOSE = "lock watch telephone typewriter letter key camera footprints hook engine".split()
SHOTS, MOVES = "wide medium close extreme".split(), "still push pull pan_left pan_right crane orbit dutch crash handheld".split()
TRANS = "fade cut iris wipe flash whip zoom".split()
TONES = "warm cold danger dream toxic".split()  # لون العالم: يفرّق بين الواقع والعالم الآخر
DIACRITIC = re.compile(r"[\u064b-\u0652\u0640]")
ASPECT = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}
STOCK = {"loaves": 24, "ledge": 4, "cheese": 1, "door": 1, "lit": 1, "key": 1, "bridge": 1, "blocks": 5, "frost": 1, "gold": 1}  # ما في المخبز، بعدده: يتغير على كلمة، ولا يظهر شيء من فراغ
DEEP = {"souk", "chamber", "hall", "terrace", "bakery", "iceshop", "cottage", "glade", "riverside"}  # أماكن القصص القديمة، مرسومة بمنظور ثابت: لا تُولَّد لها صورة ولا تتغير بين اللقطات
ALIAS = {"bazaar": "souk", "royal_room": "chamber", "throne_room": "hall", "balcony": "terrace", "observatory": "terrace", "asturlab": "astrolabe", "market": "village", "old_city": "village", "baghdad": "village", "beach": "shore", "ocean": "sea", "house": "room", "bedroom": "room", "home": "room", "kitchen": "room", "school": "classroom", "castle": "palace", "jungle": "forest",
         "street": "city", "lane": "alley", "railway": "station", "platform": "station", "locomotive": "train", "track": "rails", "tracks": "rails", "frozen_lake": "lake", "tower": "clocktower", "planet": "space", "moon": "space", "laboratory": "lab", "sunset": "dusk", "evening": "dusk", "morning": "dawn", "sunrise": "dawn", "noon": "day", "afternoon": "day", "speak": "talk", "say": "talk", "explain": "talk", "stand": "look", "celebrate": "cheer", "crouch": "kneel",
         "fear": "scared", "shocked": "surprised", "excited": "happy", "confident": "proud", "embarrassed": "shy", "hit": "punch", "attack": "punch", "charge": "power", "rotate": "spin", "twirl": "spin", "sprint": "dash", "giggle": "laugh", "jacket": "coat", "sweater": "hoodie", "explosion": "impact", "electricity": "energy", "torch": "lantern", "campfire": "fire", "ship": "boat", "spaceship_prop": "rocket", "letter": "scroll", "paper": "scroll", "zoom_in": "push", "zoom_out": "pull", "closeup": "close", "close-up": "close", "full": "wide", "stars": "sparkles", "dissolve": "fade", "tiger": "lion", "rabbit": "cat"}

SCHEMA = f"""{{"title":"عنوان عربي","style":"{'|'.join(STYLES)}","music":"{'|'.join(MOODS)}",
"characters":[{{"id":"latin_id","name":"اسم","voice":"m|f","look":{{"kind":"{'|'.join(KINDS)}","skin":"{'|'.join(SKINS)}","hair":"#hex","hairStyle":"{'|'.join(HAIRS)}","outfit":"{'|'.join(OUTFITS)}","top":"#hex","pants":"#hex","hat":"{'|'.join(HATS)}","hatColor":"#hex","beard":"{'|'.join(BEARDS)}","glasses":false,"lashes":false,"eyes":"#hex لون العينين","stripes":false,"aura":"#hex لون الطاقة، اختياري","scale":1.0,"foot":"1 إلى 2.6 قدم كبيرة","nose":"1 إلى 2.6 أنف كبير أحمر","girth":"1 إلى 1.6 جسد عريض","stoop":"true لظهر منحنٍ","old":"true لوجه مسن","color":"#hex للحيوان","puppet":"في أسلوب stars فقط: معرّف ممثل من قائمة الممثلين المصوّرين"}}}}],
"scenes":[{{"type":"story","narration":"النص المنطوق","speaker":"narrator|id","set":{{"name":"{'|'.join(SETS)}","time":"{'|'.join(TIMES)}"}},
"actors":[{{"id":"latin_id","x":30,"dir":"right|left","carry":"أداة يحملها طوال المشهد، اختياري","ghost":false,"emotion":"{'|'.join(EMOTIONS)}","actions":[{{"do":"{'|'.join(ACTIONS)}","on":"كلمة من النص تبدأ عندها الحركة","for":2.0,"to":60,"prop":"اسم أداة","dir":"up|down|left|right|camera|back","emotion":"..."}}]}}],
"props":[{{"name":"{'|'.join(PROPS)}","x":70,"to":"رقم إن كان الشيء يتحرك مثل قطار أو قارب","y":0,"scale":1,"still":"true لساعة متجمدة","spin":"true لساعة تدور للخلف","off":"كلمة تنطفئ عندها الشمعة","drop":false,"on":"كلمة يظهر عندها، أو يسقط من الأعلى عندها إن كان drop:true"}}],"stock":{{"loaves":{{"a":20,"b":19,"on":"كلمة"}},"ledge":{{"a":0}},"cheese":{{"a":0}},"door":{{"a":0}},"lit":{{"a":1}}}},"fx":["{'|'.join(FX)}"],"tone":"اختياري: {'|'.join(TONES)}","wet":false,
"camera":[{{"shot":"{'|'.join(SHOTS)}","target":"latin_id","move":"{'|'.join(MOVES)}","on":"كلمة","cut":false}}],
"sfx":[{{"name":"{'|'.join(SFX)}","on":"كلمة","find":"اختياري، لصوت غير موجود في القائمة: كلمتان بالإنجليزية لصوت حقيقي يذكره النص، مثل horse gallop"}}],"circle":{{"on":"كلمة","target":"latin_id أو اسم أداة من props","text":"كلمة إلى ثلاث، اختياري"}},"freeze":{{"on":"كلمة","text":"كلمتان إلى أربع"}},"ticker":{{"tag":"عاجل","text":"جملة الخبر"}},"key":["أهم كلمة"],"transition":"{'|'.join(TRANS)}","image":{{"prompt":"English background description, no people","real":false,"query":"English search words"}}}},
{{"type":"title","text":"3 إلى 6 كلمات","sub":"","narration":""}},{{"type":"number","value":14.9,"prefix":"","suffix":" مليون","text":"وصف","year":false,"narration":""}},{{"type":"list","text":"عنوان","items":["..."],"narration":"اذكر البنود بكلماتها"}},
{{"type":"compare","text":"","right":{{"title":"","text":"","prop":""}},"left":{{"title":"","text":"","prop":""}},"narration":""}},{{"type":"chart","text":"","suffix":"","data":[{{"label":"","value":1}}],"narration":""}},{{"type":"timeline","text":"","events":[{{"year":"1021","text":""}}],"narration":""}},
{{"type":"quote","text":"","by":"","narration":""}},{{"type":"image","text":"","image":{{"prompt":"","real":true,"query":""}},"narration":""}},{{"type":"physics","text":"","prop":"coin","count":26,"narration":""}},{{"type":"manim","template":"function|circle_wave","expression":"sin(x)","text":"","narration":""}},{{"type":"blender","template":"text3d|planet|model","model":{{"shot":"explode|assemble|orbit|push","use":"watch|phone|astrolabe أو فارغ","parts":[{{"shape":"box|cylinder|sphere|cone|torus|tube|gear","size":[1,1,0.2],"at":[0,0,0],"rot":[0,0,0],"color":"#c9ced6","mat":"matte|metal|gold|glass|glow|wood|rubber","lift":0.5,"spin":0,"ring":[12,1.5],"grid":[5,3,0.4,0.4]}}]}},"text":"","narration":""}},{{"type":"newspaper","text":"عنوان الجريدة","sub":"سطر تحته","date":"تاريخ من المصادر أو فارغ","object":"{'|'.join(CLOSE)}","narration":""}},{{"type":"evidence","text":"عنوان اللوحة","items":[{{"kind":"{'|'.join(PINS)}","text":"2 إلى 5 كلمات كما في النص","sub":"","prop":"اسم أداة أو شيء من closeup","mark":false}}],"narration":"يذكر الأدلة بترتيبها"}},{{"type":"map","text":"عنوان قصير","view":"المنطقة الظاهرة، مثل: الوطن العربي أو أوروبا، أو فارغ","items":[{{"place":"اسم بلد أو مدينة","text":"","value":"رقم قصير من المصادر أو فارغ"}}],"route":"true للرحلة","vehicle":"boat|train|car|rocket أو فارغ","count":false,"narration":"يذكر الأماكن بترتيبها"}},{{"type":"hero","items":[{{"text":"كلمة إلى ثلاث","sub":"","prop":"","mood":"{'|'.join(FEEL)}"}}],"narration":""}},{{"type":"beforeafter","text":"","before":{{"title":"قبل","set":{{"name":"مكان","time":"وقت"}},"actors":[{{"id":"latin_id","x":50,"emotion":"sad"}}],"props":[{{"name":"أداة","x":75}}],"tone":"اختياري"}},"after":{{"title":"بعد","set":{{"name":"مكان","time":"وقت"}},"actors":[{{"id":"latin_id","x":50,"emotion":"happy"}}],"props":[{{"name":"أداة","x":75}}],"tone":"اختياري"}},"on":"كلمة يبدأ عندها الانكشاف","narration":""}},{{"type":"countdown","from":5,"text":"ما ننتظره","sub":"ثوانٍ أو أيام","end":"كلمة الوصول","narration":""}},{{"type":"kinetic","text":"الجملة نفسها كما في narration، حتى 14 كلمة","key":["الكلمة الأهم"],"narration":""}},{{"type":"phone","text":"9:41","items":[{{"sub":"اسم المرسل","text":"نص الرسالة، حتى عشر كلمات"}}],"narration":"يذكر الرسائل بترتيبها"}},{{"type":"closeup","object":"{'|'.join(CLOSE)} أو اسم أداة من props","sight":"مع astrolabe فقط: ارتفاع النجمة بالدرجات","lock":"true ليظهر رقم الزاوية","text":"","narration":""}}]}}"""


def pick(v, allowed, default=None):
    """أقرب قيمة مسموحة، حتى لا يسقط الفيديو بسبب كلمة غير معروفة."""
    if not isinstance(v, str): return default
    k = v.strip().lower().replace(" ", "_"); k = k if k in allowed else ALIAS.get(k, k)
    if k in allowed: return k
    m = difflib.get_close_matches(k, list(allowed), 1, .74); return m[0] if m else default


def num(v, lo, hi, d):
    try: v = float(v)
    except (TypeError, ValueError): return d
    return d if v != v else max(lo, min(hi, v))


def color(v, d): return v if isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v) else d
def text(v, n=200):
    if isinstance(v, bool) or not isinstance(v, (str, int, float)): return ""
    return re.sub(r"\s+", " ", re.sub(r"[<>{}\u202a-\u202e\u2066-\u2069]", "", str(v))).strip()[:n]


def sound(v): return " ".join(re.findall(r"[a-z]{3,}", text(v, 40).lower())[:3])  # وصف صوت حقيقي بالإنجليزية
def L(v): return v if isinstance(v, list) else [] if v in (None, "") else [v]
def D(v): return v if isinstance(v, dict) else {}


def clean(b, *, style=None):
    """يعيد لوحة صالحة دائماً، مع قائمة بما أُصلح."""
    if not isinstance(b, dict): raise ValueError("اللوحة يجب أن تكون كائناً")
    fixes = []; out = {"title": text(b.get("title"), 90) or "فيديو جديد", "style": GONE.get(style, style) or pick(GONE.get(b.get("style"), b.get("style")), STYLES, "cartoon"), "music": pick(b.get("music"), [*MOODS, "none"], "mystery"), "characters": [], "scenes": []}
    if b.get("clean") is True: out["clean"] = True  # صور صاحب القناة بألوانها، بلا فلتر الأسلوب
    ids = {}
    for i, c in enumerate(L(b.get("characters"))[:12]):
        c = D(c); k, l = str(c.get("id") or f"c{i}"), D(c.get("look")); cid = re.sub(r"\W+", "_", k)[:24] or f"c{i}"
        if cid in {x["id"] for x in out["characters"]}: continue
        ids[k] = cid; ids[text(c.get("name"))] = cid
        out["characters"].append({"id": cid, "name": text(c.get("name"), 40) or cid, "voice": "f" if c.get("voice") == "f" else "m", "voiceName": text(c.get("voiceName"), 40), **({"voiceAs": re.sub(r"\W+", "_", str(c["voiceAs"]))[:24]} if c.get("voiceAs") else {}), "look": {
            "kind": pick(l.get("kind"), KINDS, "human"), "skin": pick(l.get("skin"), SKINS, "medium"), "hair": color(l.get("hair"), "#4a2b45"), "hairStyle": pick(l.get("hairStyle"), HAIRS, "short"), "outfit": pick(l.get("outfit"), OUTFITS, "shirt"),
            "top": color(l.get("top"), ["#5fa3c4", "#c7604f", "#5f9a6d", "#8a6fb8"][i % 4]), "pants": color(l.get("pants"), "#3f5f8a"), "shoe": color(l.get("shoe"), "#7a3b3a"), "hat": pick(l.get("hat"), HATS, "none"), "hatColor": color(l.get("hatColor"), "#fff4dc"),
            "beard": pick(l.get("beard"), BEARDS, "none"), "glasses": l.get("glasses") is True, "lashes": l.get("lashes") is True, "scale": num(l.get("scale"), .5, 1.4, 1), **({"flour": True} if l.get("flour") is True else {}), **({"cloak": True} if l.get("cloak") is True else {}), **{z: round(num(l.get(z), 1, 2.6 if z != "girth" else 1.6, 1), 2) for z in ("foot", "nose", "girth") if num(l.get(z), 1, 3, 1) > 1}, **{z: True for z in ("stoop", "old") if l.get(z) is True}, **({"stripes": True} if l.get("stripes") is True else {}), **{z: l[z] for z in ("eyes", "aura", "tie", "belt") if color(l.get(z), None)}, **({"color": l["color"]} if color(l.get("color"), None) else {}), **({"cape": l["cape"]} if color(l.get("cape"), None) else {})}})
        if (pm := cast.meta(l.get("puppet"))): z = out["characters"][-1]; z["look"].update(kind="puppet", puppet=str(l["puppet"])); z["voice"] = pm["voice"]
        elif out["characters"][-1]["look"]["kind"] == "puppet": out["characters"][-1]["look"]["kind"] = "human"
    if out["style"] == "stars": cast.assign(out["characters"])
    if out["style"] == "history":  # محرّك التاريخ يرسم البشر فقط
        for c in out["characters"]:
            if c["look"]["kind"] != "human": fixes.append(f"«{c['name']}» صار إنساناً: كرتون التاريخ يرسم البشر فقط"); c["look"]["kind"] = "human"; c["look"].pop("puppet", None)
    known = {c["id"] for c in out["characters"]}; who = lambda v: ids.get(str(v), str(v))
    for i, s in enumerate(L(b.get("scenes"))[:120]):
        s = D(s); t = pick(s.get("type"), TYPES, "story"); q = {"type": t, "narration": text(s.get("narration"), 900)}
        sp = who(s.get("speaker")); q["speaker"] = sp if sp in known else "narrator"; st = D(s.get("set")) or {"name": s.get("set")}
        name = pick(st.get("name"), SETS, None); q["set"] = {"name": name or ("void" if t != "story" else "stage"), "time": pick(st.get("time"), TIMES, "day" if t == "story" else "night")}
        if t == "story" and not name: fixes.append(f"مشهد {i + 1}: مكان غير معروف «{text(st.get('name'), 20)}»، استعملت مسرحاً")
        if t == "story":
            q["actors"] = []
            for n, a in enumerate(L(s.get("actors"))[:6]):
                a = D(a); aid = who(a.get("id"))
                if aid not in known: fixes.append(f"مشهد {i + 1}: شخصية غير معرّفة «{text(a.get('id'), 20)}»"); continue
                acts = []
                for z in L(a.get("actions"))[:8]:
                    z = {"do": z} if isinstance(z, str) else D(z); do = pick(z.get("do"), ACTIONS)
                    if not do: fixes.append(f"مشهد {i + 1}: حركة غير معروفة «{text(z.get('do'), 20)}»"); continue
                    y = {"do": do, "on": text(z.get("on"), 40), "at": num(z.get("at"), 0, 1, None), "for": num(z.get("for"), .3, 30, None)}
                    if do in ("walk", "run", "flee", "dash", "sneak", "enter") and z.get("to") is not None: y["to"] = num(z["to"], -20, 120, 50)
                    if do in ("walk", "run", "flee", "dash", "sneak") and "to" not in y: y["to"] = 80 if num(a.get("x"), -20, 120, 50) < 50 else 20
                    if do == "exit": y["side"] = "left" if z.get("dir") == "left" or z.get("side") == "left" else "right"
                    if do == "enter": y["from"] = "right" if z.get("from") == "right" or z.get("dir") == "left" else "left"
                    if z.get("dir") in ("up", "down", "left", "right", "camera", "back"): y["dir"] = z["dir"]
                    if pick(z.get("prop"), PROPS): y["prop"] = pick(z["prop"], PROPS)
                    if pick(z.get("emotion"), EMOTIONS): y["emotion"] = pick(z["emotion"], EMOTIONS)
                    acts.append({k: v for k, v in y.items() if v not in (None, "")})
                x = num(a.get("x"), -20, 120, [50, 72, 28, 88, 12, 60][n])
                q["actors"].append({"id": aid, "x": x, "y": num(a.get("y"), 0, 600, 0), "dir": "left" if a.get("dir") == "left" else "right", **({"carry": pick(a.get("carry"), PROPS)} if pick(a.get("carry"), PROPS) else {}), **({"ghost": True} if a.get("ghost") is True else {}), "emotion": pick(a.get("emotion"), EMOTIONS, "neutral"), "actions": acts})
            xs = sorted(q["actors"], key=lambda a: a["x"])  # لا يقف اثنان في المكان نفسه
            for a, z in zip(xs, xs[1:]):
                if z["x"] - a["x"] < (g9 := 27 if out["style"] == "chibi" else 17): z["x"] = min(112, a["x"] + g9)
            q["props"] = [{"name": pick(D(p).get("name") if isinstance(p, dict) else p, PROPS), "x": num(D(p).get("x"), -10, 110, 78), "y": num(D(p).get("y"), 0, 900, 0), "scale": num(D(p).get("scale"), .3, 3, 1), "on": text(D(p).get("on"), 40), **({"drop": True} if D(p).get("drop") is True else {}), **{z: True for z in ("still", "spin", "wall") if D(p).get(z) is True}, **({"to": num(D(p)["to"], -60, 160, 50)} if num(D(p).get("to"), -60, 160, None) is not None else {}), **({"off": text(D(p)["off"], 40)} if isinstance(D(p).get("off"), str) and len(D(p)["off"]) < 20 and D(p)["off"] else {}), **({"fade": text(D(p)["fade"], 40)} if isinstance(D(p).get("fade"), str) and D(p)["fade"] else {}), **({"lag": num(D(p)["lag"], 0, 2, 0)} if D(p).get("lag") else {})} for p in L(s.get("props"))[:8] if pick(D(p).get("name") if isinstance(p, dict) else p, PROPS)]
            q["camera"] = [{"shot": pick(D(z).get("shot"), SHOTS, "wide"), "target": who(D(z).get("target")) if who(D(z).get("target")) in {a["id"] for a in q["actors"]} else None, **({"prop": pick(D(z).get("prop"), PROPS)} if pick(D(z).get("prop"), PROPS) else {}), "move": pick(D(z).get("move"), MOVES, "still"), "on": text(D(z).get("on"), 40), "at": num(D(z).get("at"), 0, 1, None), "cut": D(z).get("cut") is True} for z in L(s.get("camera"))[:4]]
            if (z9 := {k9: {"a": int(num(D(v9).get("a"), 0, STOCK[k9], 0)), **({"b": int(num(D(v9).get("b"), 0, STOCK[k9], 0)), "on": text(D(v9).get("on"), 40)} if D(v9).get("b") is not None else {})} for k9, v9 in D(s.get("stock")).items() if k9 in STOCK}): q["stock"] = z9
            if pick(D(s.get("outside")).get("kind"), KINDS): q["outside"] = {"kind": pick(s["outside"]["kind"], KINDS), "on": text(s["outside"].get("on"), 40)}
            q["text"] = text(s.get("text"), 60)
        else: q["text"] = text(s.get("text"), 160); q["sub"] = text(s.get("sub"), 80)
        if t == "number": q.update(value=num(str(s.get("value", 0)).replace(",", ""), -1e12, 1e12, 0), prefix=text(s.get("prefix"), 8), suffix=(" " if str(s.get("suffix", "")).startswith(" ") else "") + text(s.get("suffix"), 20), year=s.get("year") is True)
        if t == "list": q["items"] = [text(x, 70) for x in L(s.get("items"))[:6] if text(x)]
        if t == "evidence": q["items"] = [{"kind": pick(D(x).get("kind"), PINS, "photo"), "text": text(D(x).get("text"), 60), "sub": text(D(x).get("sub"), 50), "prop": pick(D(x).get("prop"), CLOSE + PROPS), "mark": D(x).get("mark") is True} for x in L(s.get("items"))[:6] if text(D(x).get("text"))]
        if t == "map":
            q["items"] = []
            for x in L(s.get("items"))[:14]:
                x = {"place": x} if isinstance(x, str) else D(x); p9 = atlas.find(x.get("place") or x.get("text"), x.get("lon"), x.get("lat")) or atlas.find(x.get("text"))
                if p9: q["items"].append({"place": p9["name"], "text": text(x.get("text"), 34) or p9["name"], "value": text(x.get("value"), 22), "at": p9["at"], **({"iso": p9["iso"]} if p9.get("iso") else {"lon": p9["at"][0], "lat": p9["at"][1]})})
                else: fixes.append(f"مشهد {i + 1}: لا أعرف موقع «{text(x.get('place') or x.get('text'), 24)}» على الخريطة، حذفته")
            q.update(area=text(s.get("area") or (s.get("view") if isinstance(s.get("view"), str) else ""), 30), route=s.get("route") in (True, "true"), count=s.get("count") in (True, "true"), vehicle=pick(s.get("vehicle"), "boat train car rocket".split()) or "")
            if (v9 := atlas.view(q["area"])): q["view"] = v9
        if t == "hero": q["items"] = [{"text": text(D(x).get("text"), 34), "sub": text(D(x).get("sub"), 60), "prop": pick(D(x).get("prop"), CLOSE + PROPS), "mood": pick(D(x).get("mood"), FEEL, "plain")} for x in L(s.get("items"))[:5] if text(D(x).get("text"))]
        if t == "beforeafter":
            for z, d in (("before", "قبل"), ("after", "بعد")):  # كل جهة مشهد صغير ساكن: مكان وأشخاص وأشياء
                v = D(s.get(z)); m9 = clean({"style": out["style"], "exact": True, "characters": [], "scenes": [{"type": "story", "set": v.get("set") or s.get("set"), "props": v.get("props"), "narration": ""}]})[0]["scenes"][0]
                q[z] = {"title": text(v.get("title"), 16) or d, "set": m9["set"], "props": m9["props"][:4], "actors": [{"id": who(D(a).get("id")), "x": num(D(a).get("x"), 8, 92, 50), "y": 0, "dir": "left" if D(a).get("dir") == "left" else "right", "emotion": pick(D(a).get("emotion"), EMOTIONS, "neutral"), "actions": []} for a in L(v.get("actors"))[:3] if who(D(a).get("id")) in known], **({"tone": pick(v.get("tone"), TONES)} if pick(v.get("tone"), TONES) else {})}
            q["on"] = text(s.get("on"), 40); q["set"] = dict(q["after"]["set"])
        if t == "product": q["shot"] = pick(s.get("shot"), "reveal hero turn float drop macro points final".split(), "hero"); q["items"] = [{"text": text(D(x).get("text"), 34)} for x in L(s.get("items"))[:4] if text(D(x).get("text"))]
        if t in ("product", "image"):
            if isinstance(s.get("focus"), list) and len(s["focus"]) == 2: q["focus"] = [num(v, 0, 1, .5) for v in s["focus"]]
            if s.get("mv"): q["mv"] = text(s["mv"], 8)
            if L(s.get("more")): q["more"] = [re.sub(r"[^0-9a-f]", "", str(x))[:20] for x in L(s["more"])[:8]]
        if t == "countdown": q["from"] = int(num(s.get("from") or s.get("value"), 2, 10, 5)); q["end"] = text(s.get("end"), 18)
        if t == "phone": q["items"] = [{"text": text(D(x).get("text"), 70), "sub": text(D(x).get("sub") or D(x).get("app"), 24)} for x in L(s.get("items"))[:4] if text(D(x).get("text"))]; q["text"] = text(s.get("text"), 14)
        if t == "compare":
            for z in ("right", "left"): v = D(s.get(z)); q[z] = {"title": text(v.get("title"), 40), "text": text(v.get("text"), 90), "prop": pick(v.get("prop"), PROPS)}
        if t == "chart": q["data"] = [{"label": text(D(x).get("label"), 24), "value": num(D(x).get("value"), 0, 1e12, 0)} for x in L(s.get("data"))[:7]]; q["suffix"] = text(s.get("suffix"), 12)
        if t == "timeline": q["events"] = [{"year": text(D(x).get("year"), 14), "text": text(D(x).get("text"), 90)} for x in L(s.get("events"))[:7]]
        if t == "quote": q["by"] = text(s.get("by"), 50)
        if t == "newspaper": q["date"] = text(s.get("date"), 40)
        if t in ("newspaper", "closeup"): q["object"] = pick(s.get("object") or s.get("prop"), CLOSE + PROPS, "camera" if t == "newspaper" else "letter")
        if t == "closeup" and q["object"] == "astrolabe" and s.get("sight"): q["sight"] = num(s["sight"], 5, 80, 33); q["lock"] = s.get("lock") is True  # قياس ارتفاع نجمة: الذراع تبحث ثم تثبت، ومع lock تظهر الزاوية
        if t == "physics": q["prop"] = pick(s.get("prop"), PROPS); q["count"] = int(num(s.get("count"), 4, 60, 26))
        if t in ("manim", "blender"): q["template"] = text(s.get("template"), 20); q["expression"] = text(s.get("expression"), 80); q.update({"model": m9} if q["template"] == "model" and (m9 := models3d.clean(s.get("model"))) else {})
        need = {"list": "items", "evidence": "items", "hero": "items", "map": "items", "phone": "items", "chart": "data", "timeline": "events"}.get(t)
        if t == "kinetic" and not q["text"]: q["text"] = q["narration"]
        if (need and not q[need]) or (t in ("title", "quote", "newspaper", "kinetic") and not q["text"]): fixes.append(f"مشهد {i + 1}: {t} ناقص البيانات، صار عنواناً"); q["type"] = "title"; q["text"] = q["text"] or " ".join(words_of(q["narration"])[:5]) or out["title"]
        im = D(s.get("image"))
        if text(im.get("prompt"), 500) or text(im.get("query")): q["image"] = {"prompt": text(im.get("prompt"), 500), "query": text(im.get("query"), 90), "real": im.get("real") is True, **({"move": text(im["move"], 240)} if text(im.get("move")) else {})}
        for z in ("media", "media_start"):
            if s.get(z) not in (None, ""): q[z] = num(s[z], 0, 36000, 0) if z == "media_start" else re.sub(r"[^\w.\-]", "", str(s[z]))[:80]
        if out["style"] != "history" or t != "story":  # كرتون التاريخ طبقة رسم أخرى
            z = D(s.get("circle"))
            if z: w9 = who(z.get("target")); q["circle"] = {"on": text(z.get("on"), 40), "at": num(z.get("at"), 0, 1, None), "text": text(z.get("text"), 30), **({"id": w9} if w9 in {a["id"] for a in q.get("actors", [])} else {"prop": p9} if (p9 := pick(z.get("target"), PROPS)) and any(p["name"] == p9 for p in q.get("props", [])) else {"x": num(z.get("x"), 5, 95, 50), "y": num(z.get("y"), 15, 75, 42)})}
            z = D(s.get("freeze"))
            if z: q["freeze"] = {"on": text(z.get("on"), 40), "at": num(z.get("at"), 0, 1, None), "text": text(z.get("text"), 34)}
        if text(D(s.get("ticker")).get("text")): q["ticker"] = {"tag": text(s["ticker"].get("tag"), 14) or "خبر", "text": text(s["ticker"]["text"], 140)}
        q["fx"] = [f for f in dict.fromkeys(pick(D(x).get("name") if isinstance(x, dict) else x, FX) for x in L(s.get("fx"))) if f][:3]; q["pixel"] = [re.sub(r"[^a-z0-9/\-]", "", str(x))[:50] for x in L(s.get("pixel"))[:2]]
        q["sfx"] = [{"name": pick(D(x).get("name") if isinstance(x, dict) else x, SFX), "on": text(D(x).get("on"), 40), "at": num(D(x).get("at"), 0, 1, None), **({"find": f} if (f := sound(D(x).get("find"))) else {})} for x in L(s.get("sfx"))[:5] if pick(D(x).get("name") if isinstance(x, dict) else x, SFX) or sound(D(x).get("find"))]
        q["key"] = [text(k, 40) for k in L(s.get("key"))[:3]]; q["transition"] = pick(s.get("transition"), TRANS, "fade"); q["hold"] = num(s.get("hold"), 0, 12, 0); s.get("calm") is True and q.update(calm=True)
        if out["style"] == "documentary" and t == "image" and i and q["transition"] in ("fade", "iris", "wipe"): q["transition"] = "flash"  # وميض قبل الصورة الأرشيفية
        if pick(s.get("tone"), TONES): q["tone"] = pick(s["tone"], TONES)
        if s.get("nocap") is True: q["nocap"] = True
        if s.get("wet") is True: q["wet"] = True
        if s.get("tell") in ("open", "end") and t == "image": q["tell"] = s["tell"]  # الراوي المجسّم أمام الكاميرا
        if text(s.get("see")): q["see"] = text(s["see"], 300)
        for z in ("reroll", "take"):
            if num(s.get(z), 0, 99, 0): q[z] = int(num(s[z], 0, 99, 0))
        if re.fullmatch(r"s\d{1,4}", str(s.get("sid"))): q["sid"] = s["sid"]
        out["scenes"].append(q)
    if not out["scenes"]: raise ValueError("لا توجد مشاهد في الرد")
    number(out); fixes += [] if b.get("exact") is True else sense(out)  # قصة مكتوبة بإخراجها: لا تُنقل أدواتها
    for k in ("sheet", "facts", "youtube", "hook", "matched", "exact", "previewed"):
        if b.get(k): out[k] = b[k]
    return out, fixes


ASNUM = dict(zip(range(2, 11), "اثنان ثلاثة أربعة خمسة ستة سبعة ثمانية تسعة عشرة".split()))


def number(b):
    """لكل مشهد رقم ثابت لا يتغير بالترتيب، حتى يجده المدقق بعد الحذف والنقل."""
    seen, n = set(), 1
    for s in b["scenes"]:
        if not s.get("sid") or s["sid"] in seen:
            used = {x.get("sid") for x in b["scenes"]} | seen
            while f"s{n}" in used: n += 1
            s["sid"] = f"s{n}"
        seen.add(s["sid"])
    return b


LAND = set("well house tent boat portal door opendoor tunnel bridge clocktower".split())
HAND = set("lantern lamp book openbook scroll map key sword phone camera pen potion".split())
RARE = {"cave": "كهف مغار نفق سرداب", "space": "فضاء كوكب قمر نجوم مجر", "underwater": "أعماق غواص غرق تحت الماء", "spaceship": "مركبة فضاء", "snow": "ثلج جليد شتاء", "stage": "مسرح"}
WEAK = {norm(w) for w in "كيف لماذا ماذا هل قبل بعد لكن ثم حين عندما الذي التي هذا هذه كان كانت لم لن على إلى من في عن أن بل هو هي لو".split()}


INDOOR = {"chamber", "cottage", "hall", "room", "office", "library", "classroom", "lab", "palace", "spaceship"}
DOORX = {"chamber": 86, "cottage": 86, "hall": 74, "room": 86, "office": 55, "library": 86, "classroom": 90, "lab": 86, "palace": 82.9, "spaceship": 54}  # أين يتسع الجدار لباب، ولا يغطي نافذة ولا رفاً
def doors(s, bg=False):
    """الباب جزء من الجدار: مكانه مدخل ثابت في كل غرفة، وفي الخارج هو باب بيت. لا يقف باب وحده في وسط الأرض."""
    n, out, seen = s["set"]["name"], [], False
    for p in s["props"]:
        if p["name"] not in ("door", "opendoor") or p.get("drop"): out.append(p); continue
        if n in INDOOR:
            if bg or seen: continue  # خلفية جاهزة: بابها مرسوم فيها على جدارها
            seen = True; out.append({**p, "x": DOORX[n], "y": 0, "scale": 1, "_ok": 1}); p = out[-1]; p.pop("a", None); p.pop("on", None)
        elif n in ("souk", "terrace", "bakery", "iceshop", "glade", "riverside"): continue  # أبواب الزقاق مرسومة في جدرانه
        elif n in ("village", "alley", "city", "street", "snow", "forest", "mountains", "station") and p["name"] == "door":
            if bg or any(x["name"] == "house" for x in s["props"]): continue
            out.append({**p, "name": "house"})
        else: out.append(p)
    return out


def sense(b):
    """منطق المشهد: مكان ثابت، أداة واحدة في يد صاحبها، وأفعال تطابق الكلام."""
    keep = {}; F, prev, say = [], None, norm("".join(s["narration"] for s in b["scenes"]))
    for i, s in enumerate(b["scenes"]):
        n = s["set"]["name"]
        if s["type"] != "story": continue
        if prev and n in RARE and n != prev["set"]["name"] and not any(norm(w) in say for w in RARE[n].split()): s["set"]["name"] = prev["set"]["name"]; F.append(f"مشهد {i + 1}: القصة لم تذكر {n}؛ أبقيت المكان السابق")
        mark = {p["name"] for p in s["props"]} & LAND
        if prev and mark & {p["name"] for p in prev["props"]} and s["set"]["name"] != prev["set"]["name"]: s["set"]["name"] = prev["set"]["name"]; F.append(f"مشهد {i + 1}: المعلم نفسه يبقى في المكان نفسه")
        for a in s["actors"]:
            held = {z.get("prop") for z in a["actions"] if z.get("prop")} | ({a["carry"]} if a.get("carry") else set())
            for p in list(s["props"]):
                if p["name"] in HAND and (p["name"] in held or abs(p["x"] - a["x"]) < 26):
                    s["props"].remove(p)
                    if p["name"] not in held and not a.get("carry") and p["name"] in ("lantern", "lamp", "book", "map", "key") and (p["name"] in ("lantern", "lamp") or p["name"] in {n for n, _, _ in match.things(s)}): a["carry"] = p["name"]
                    F.append(f"مشهد {i + 1}: {p['name']} في يد الشخصية بدل الأرض")
            for z in a["actions"]:
                if z["do"] == "jump" and re.search(r"(للخلف|الخلف|تفاد|تراجع)", s["narration"]): z["do"] = "dodge"
            k9 = keep.get(a["id"])  # ما كان في يده يبقى فيها ما دام في المكان نفسه والنص ذكره قريباً. من «الجمال الكسول»: كتاب بقي في يدها الفيديو كله
            if k9 and k9[1:3] == (s["set"]["name"], s["set"]["time"]) and i - k9[3] <= 3 and not a.get("carry") and not held: a["carry"] = k9[0]
            now = a.get("carry") or ("lantern" if held & {"lantern"} else None); said = now and (now not in match.THINGS or now in {n for n, _, _ in match.things(s)})
            if now and (said or not k9 or k9[0] != now): keep[a["id"]] = (now, s["set"]["name"], s["set"]["time"], i)
            if s["speaker"] == "narrator": a["actions"] = [z for z in a["actions"] if z["do"] != "talk"]  # لا يحرك فمه بصوت الراوي
        for p in s["props"]:
            if p["name"] in ("rock", "box", "chest", "crystal", "star") and re.search(r"(هوت|سقط|وقع|انهار|تهاو|ارتطم)", s["narration"]):
                p["drop"] = True; p["on"] = p["on"] or next(w for w in words_of(s["narration"]) if re.search(r"(هوت|سقط|وقع|انهار|تهاو|ارتطم)", w))
        s["key"] = [k for k in s["key"] if norm(k) not in WEAK] or ([max(words_of(s["narration"]), key=lambda w: len(norm(w)))] if s["narration"] else [])
        if b["style"] != "pixel": s["pixel"] = []
        prev = s
    return F


IDLE = [{"do": "nod"}, {"do": "look", "dir": "down"}, {"do": "nod"}, {"do": "look", "dir": "up"}]  # حركة هادئة لمن ينتظر، بلا التفات


def review(b, seconds=None):
    """ملاحظات إخراجية تُعاد إلى المخرج ليصلحها."""
    if b.get("clean"): return []
    n, S = [], b["scenes"]; spoken = sum(len(words_of(s["narration"])) for s in S); est = sum(silent(s["narration"])[1] + .8 for s in S)
    if seconds and not .6 <= est / seconds <= 1.45: n.append(f"المدة المقدّرة {est:.0f} ثانية والمطلوب {seconds}؛ عدّل طول النص")
    if len(S) > 4 and sum(s["type"] in ("story", "clip") for s in S) < len(S) * (.2 if b["style"] == "documentary" else .45): n.append("أكثر الفيديو بطاقات؛ حوّل بعضها إلى مشاهد story فيها شخصيات تتحرك")
    for i in range(len(S) - 3):
        if len({(s["type"], (s.get("set") or {}).get("name"), tuple(c["shot"] for c in s.get("camera") or []), tuple(a["id"] for a in s.get("actors") or [])) for s in S[i:i + 4]}) == 1: n.append(f"أربعة مشاهد متتالية بالمكان واللقطة والشخصيات نفسها بدءاً من {i + 1}؛ غيّر حجم اللقطة"); break
    if S and len(words_of(S[0]["narration"])) > 16: n.append("الافتتاحية طويلة؛ اجعل أول جملة أقل من 12 كلمة")
    long = [i + 1 for i, s in enumerate(S) if len(words_of(s["narration"])) > 34]
    if long: n.append(f"نص طويل جداً في المشاهد {long[:6]}؛ قسّمها")
    if b["style"] == "history":
        wide = [i + 1 for i, s in enumerate(S) if s["type"] == "story" and s.get("speaker") != "narrator" and len(words_of(s["narration"])) > 9]
        if len(wide) > 2: n.append(f"حوار أطول من تسع كلمات في المشاهد {wide[:6]}؛ قصّره ليظهر على ورقة بجانب الرأس")
        if len(S) > 5 and sum(s["type"] == "story" and s.get("speaker") != "narrator" for s in S) < len(S) * .25: n.append("الحوار قليل؛ اجعل ربع المشاهد على الأقل كلاماً بين الشخصيات")
    run = max((sum(1 for _ in g) for k, g in itertools.groupby(s["type"] for s in S) if k in ("hero", "evidence", "map", "phone", "kinetic")), default=0)
    if run > 1: n.append("بطاقات hero أو evidence أو map متتالية؛ ضع بينها مشهد story فيه حركة")
    bare = [i + 1 for i, s in enumerate(S) if s["type"] in ("hero", "evidence", "map") and not any(find_word(w, words_of(s["narration"])) is not None for x in s["items"] for w in words_of(x["text"]) if len(norm(w)) > 2)]
    if bare: n.append(f"بطاقات لا يذكرها الراوي في المشاهد {bare[:4]}؛ اجعل كلمة البطاقة من السرد")
    if not spoken: n.append("لا يوجد أي نص منطوق")
    return n


def find_word(on, ws, start=0):
    t = [norm(x) for x in words_of(on)]
    if not t: return None
    N = [norm(w) for w in ws]; strip = lambda w: re.sub(r"^(و|ف|ب|ل|ك)?(ال)?", "", w) or w
    for f in (lambda a, b: a == b, lambda a, b: strip(a) == strip(b), lambda a, b: len(a) > 3 and (a in b or b in a and len(b) > 3)):
        for i in range(start, len(N)):
            if f(t[0], N[i]): return i
    from .match import root
    r = root(t[0]); return next((i for i in range(start, len(N)) if len(r) > 2 and root(N[i]) == r), None)


WHO_COL = ["#ffd166", "#7fd8ff", "#ff9f8f", "#a5e887", "#d9b0ff", "#ffc2e2"]  # لون اسم كل شخصية وكلامها


def compile(b, voices, *, aspect="16:9", fps=30, brand=None, palette=None, images=None, quality=1080, beat=None, end=True):
    """اللوحة + توقيت الكلام = فيلم جاهز للرسم. كل حركة تقع على كلمتها."""
    W, H = ASPECT[aspect]; k = quality / 1080; W, H = int(W * k) // 2 * 2, int(H * k) // 2 * 2; images = images or {}; t0, scenes, caps, vox = 0., [], [], []; cols = {}; names = {c["id"]: (c["name"], cols.setdefault(c["name"], WHO_COL[len(cols) % len(WHO_COL)])) for c in b["characters"] if c["id"] != "narrator"}
    for i, (s, v) in enumerate(zip(b["scenes"], voices)):
        ws, T = words_of(s["narration"]), v["words"]; lead = .35 if T else .1; tail = .45; need = {"title": 2.4, "number": 2.8, "chart": 3.6, "quote": 3, "list": 1 + 1.1 * len(s.get("items", [])), "timeline": 1.2 + 1.5 * len(s.get("events", [])), "compare": 3.6, "physics": 4, "newspaper": 3.4, "evidence": 1.8 + 1.7 * len(s.get("items", [])), "map": 2.4 + 1.1 * len(s.get("items", [])), "phone": 1.6 + 1.3 * len(s.get("items", [])), "beforeafter": 5.2, "countdown": 1.9 + .62 * s.get("from", 5), "kinetic": 1.2 + .3 * len(s.get("text", "").split()), "hero": .8 + 1.3 * len(s.get("items", [])), "closeup": 2.4}.get(s["type"], 2.2)
        dur = max(lead + v["dur"] + tail, need, s.get("hold", 0), s.get("clip_dur", 0) if not T else 0)
        if beat: nxt = np_ceil(t0 + dur, beat); dur = nxt - t0 if nxt - t0 - dur < .62 else dur
        dur = round(dur * fps) / fps; end_w = lead + (T[-1][1] if T else dur * .8); q = {k2: v2 for k2, v2 in s.items() if k2 not in ("narration", "key", "hold", "image", "media", "media_start", "pixel", "sid", "reroll", "take", "see")}; q.update(start=round(t0, 4), dur=round(dur, 4)); q.pop("nocap", None) and __import__("studio.letters", fromlist=["x"]).echoes(s) and q.update(noCaptions=True)
        def when(z, d):
            j = find_word(z.get("on", ""), ws)
            if j is not None and T: return max(0, lead + T[j][0] - .08)
            return z["at"] * dur if z.get("at") is not None else d
        if s["type"] == "story":
            q["actors"] = []; pv = scenes[-1] if scenes and scenes[-1].get("actors") and scenes[-1]["set"] == s["set"] else None
            for a in s["actors"]:
                acts = []; mine = [z for z in a["actions"] if z["do"] != "talk" or a["id"] == s["speaker"] or not s["narration"]]; m = len(mine)  # لا تتحرك شفتا أحد بصوت غيره
                for n, z in enumerate(mine):
                    A = 0. if z["do"] == "enter" and not z.get("on") else when(z, dur * (.04 + .8 * n / max(1, m))); o = {**z, "a": round(min(A, dur - .3), 3)}
                    if z["do"] in ("walk", "run", "flee", "dash", "sneak", "enter", "exit"): o["b"] = round(min(dur - .05, A + z["for"]), 3) if z.get("for") else None
                    else: o["b"] = round(min(dur + .3, A + (z.get("for") or max(1.6, dur - A + .3))), 3)
                    acts.append({k2: v2 for k2, v2 in o.items() if k2 not in ("on", "at", "for") and v2 is not None})
                pa = next((x for x in pv["actors"] if x["id"] == a["id"]), None) if pv else None; low = next((z["do"] for z in (pa or {}).get("actions", []) if z["do"] in ("sit", "sleep", "kneel") and z["b"] >= pv["dur"] - .3), None)
                for z in acts:  # من كان جالساً يبقى جالساً، ولا يجلس من جديد في كل جملة
                    if low and z["do"] == low: z["a"] = -1.5; break
                hold = [z for z in acts if z["do"] not in ("walk", "run", "flee", "dash", "sneak", "enter", "exit", "emerge", "reveal", "descend", "turn", "look", "nod", "talk", "wink", "spin")]  # وضعية واحدة في كل لحظة
                for x, y in zip(sorted(hold, key=lambda z: z["a"]), sorted(hold, key=lambda z: z["a"])[1:]): x["b"] = min(x["b"], y["a"] + .15)
                busy, k = sorted((z["a"], min(dur, z.get("b") or z["a"] + 1.6)) for z in acts), i + len(q["actors"]); cur = .5
                for A, B in busy + [(dur, dur)]:
                    while A - cur > 3: acts.append({**IDLE[k % len(IDLE)], "a": round(cur + 1, 3), "b": round(cur + 2.2, 3)}); cur += 4; k += 1
                    cur = max(cur, B)
                if not acts and dur > 1.4: acts.append({**IDLE[k % len(IDLE)], "a": round(dur * .3, 3), "b": round(min(dur, dur * .3 + 1.3), 3)})  # لا تقف شخصية جامدة مشهداً كاملاً، ولو كان قصيراً
                q["actors"].append({**a, "actions": acts, "speaks": a["id"] == s["speaker"]})
            cam = s["camera"] or [{"shot": ("medium" if any(a["id"] == s["speaker"] for a in s["actors"]) else ["wide", "medium", "wide", "medium"][i % 4]) if s["actors"] else "wide", "target": s["speaker"] if any(a["id"] == s["speaker"] for a in s["actors"]) else None, "move": "push"}]
            q["camera"] = [{**{k2: v2 for k2, v2 in z.items() if k2 not in ("on", "at") and v2 is not None}, "a": 0 if n == 0 else round(when(z, dur * n / len(cam)), 3)} for n, z in enumerate(cam)]
            q["props"] = [{k2: v2 for k2, v2 in p.items() if k2 not in ("on", "off", "fade")} | ({"fade": round(when({"on": p["fade"]}, dur * .4), 3)} if p.get("fade") else {}) | ({"off": round(when({"on": p["off"]}, dur * .5), 3)} if p.get("off") else {}) | ({"m": round(when(p, .2), 3), "mb": round(min(dur, when(p, .2) + max(3.2, dur * .8)), 3)} if "to" in p else {}) | ({} if "to" in p else {}) | ({"a": round(max(0, when(p, 0) - (.3 if p.get("drop") else 0)), 3)} if p.get("on") and "to" not in p else {}) for p in s["props"]]
            if (m9 := match.OPENS.search(s["narration"])) and (d9 := next((p for p in q["props"] if p["name"] == "door" and not p.get("drop")), None)):  # «فُتح الباب»: يُرى الباب وهو يُفتح
                d9["open"] = round(min(when({"on": m9[0].split()[0]}, dur * .4), max(.2, dur - 1)), 3); s["sfx"] = s["sfx"] + ([] if any(x["name"] == "door" for x in s["sfx"]) or "door" not in SFX else [{"name": "door", "at": d9["open"] / dur, "on": ""}])
            q["camera"] = match.cuts({**s, "actors": q["actors"], "props": q["props"], "camera": q["camera"]}, dur, [lead + T[j][1] + .08 for j in range(len(ws) - 1) if re.search(r"[.!؟?،؛:…]$", ws[j])] if T else [])
            if s.get("stock"): q["stock"] = {k9: [v9["a"], v9.get("b", v9["a"]), round(when(v9, dur * .5), 3)] for k9, v9 in s["stock"].items()}
            q["props"] = doors(q, bool(images.get(i)))
            if s["set"]["name"] in ("chamber", "cottage") and not images.get(i):  # النائم على سريره لا على الأرض
                for a in q["actors"]:
                    if any(z["do"] == "sleep" for z in a["actions"]) and not any("to" in z for z in a["actions"]): a["y"] = 138; a["x"] = min(max(a["x"], 34), 62); [z.update({"a": -1.5, **({"wake": round(when({"on": m9[0]}, dur * .4), 3)} if (m9 := re.search(r"(أيقظ|استيقظ)\w*", s["narration"])) else {})}) for z in a["actions"] if z["do"] == "sleep"]
            if s["set"]["name"] in DEEP and pv and not images.get(i) and not b.get("exact"):  # المكان نفسه: قطع نظيف، ومن وقف في مكان يبدأ منه
                q["transition"] = "cut"
                for a in q["actors"]:
                    o = next((x for x in pv["actors"] if x["id"] == a["id"]), None)
                    if o and not any(z["do"] in ("enter", "emerge") for z in a["actions"]) and -5 < (e9 := next((z["to"] for z in reversed(o["actions"]) if "to" in z), o["x"])) < 105: a["x"] = e9
            if s.get("outside") and s["set"]["name"] in ("room", "office", "classroom", "chamber") and not images.get(i): q["outside"] = {"kind": s["outside"]["kind"], "a": round(min(when(s["outside"], dur * .5), dur - 1.2), 3)}; q["camera"] = [{"a": 0, "shot": "wide", "move": "push"}]  # النافذة والباب ومن في الغرفة في لقطة واحدة
            st = [x for a in q["actors"] for x in [a["x"]] + [z["to"] for z in a["actions"] if "to" in z] if -5 < x < 105]; gap = 25 if aspect == "9:16" else 15
            for p in q["props"]:
                if p["name"] in ("door", "opendoor", "star", "bulb") or p["name"] in match.WIDE or p.get("y"): continue
                hop = next((a for a in q["actors"] if any(z["do"] == "dodge" for z in a["actions"])), None)
                if p.get("drop") and hop: p["x"] = hop["x"] + (5 if hop["dir"] == "right" else -5); p["_ok"] = 1; s["sfx"] = s["sfx"] + [{"name": "hit", "at": min(1, (p.get("a", 0) + .42) / dur), "on": ""}]; continue
                spots = sorted(range(4, 97, 2), key=lambda x: abs(x - p["x"])); taken = st + [r["x"] for r in q["props"] if r is not p and r.get("_ok")]
                p["x"] = p["x"] if all(abs(p["x"] - x) >= gap for x in taken) else next((x for x in spots if all(abs(x - y) >= gap for y in taken)), max(spots, key=lambda x: min([abs(x - y) for y in taken] or [0]))); p["_ok"] = 1
                if p.get("drop"): s["sfx"] = s["sfx"] + [{"name": "hit", "at": min(1, (p.get("a", 0) + .42) / dur), "on": ""}]
        key = {"list": "items", "evidence": "items", "hero": "items", "map": "items", "phone": "items", "product": "items", "timeline": "events", "compare": "sides"}.get(s["type"])
        if key:
            I = s.get(key) if key != "sides" else [s["right"]["title"], s["left"]["title"]]; cu, st = [], 0
            for n, x in enumerate(I):
                w = (x.get("year", "") + " " + (x.get("sub", "") + " " if s["type"] == "phone" else "") + x.get("text", "")) if isinstance(x, dict) else x; j = next((j for c in words_of(w) if len(norm(c)) > 2 and (j := find_word(c, ws, st)) is not None), None); c = lead + T[j][0] - .1 if j is not None and T else .3 + n * max(.5, (end_w - .3) / len(I)); st = j + 1 if j is not None else st; cu.append(round(max(c, cu[-1] + .45 if cu else .15), 3))
            q["cues"] = [min(c, dur - .5) for c in cu]
        for a9 in q.get("actors", []):  # صوت الضربة على لحظة التلامس، ودورة الجسم معها هواء
            for z in a9["actions"]:
                if z["do"] in ("punch", "kick"): s["sfx"] = s["sfx"] + [{"name": "hit", "at": min(1, (z["a"] + n9 * (1.1 if z["do"] == "punch" else 1.3) + .4) / dur), "on": ""} for n9 in range(max(1, min(3, int((z["b"] - z["a"]) / 1.3))))]
                if z["do"] in ("spin", "dash"): s["sfx"] = s["sfx"] + [{"name": "whoosh", "at": z["a"] / dur, "on": ""}]
                if z["do"] == "power": s["sfx"] = s["sfx"] + [{"name": "riser", "at": z["a"] / dur, "on": ""}]
        hits = [{"a": round(z["a"] + .4, 3), "x": round(max(4, min(96, a9["x"] + (11 if a9.get("dir") != "left" else -11))), 1)} for a9 in q.get("actors", []) for z in a9["actions"] if z["do"] in ("punch", "kick")]
        q["fx"] = [{"name": f} | ({"a": round(when({"on": (s["sfx"] or [{}])[0].get("on", "")}, dur * .3), 3)} if f in ("lightning", "shockwave", "impact", "debris") else {}) | ({"a": min(h["a"] for h in hits)} if hits and f in ("shockwave", "impact", "debris") else {}) | ({"a": 0, "b": min(dur, 1.6)} if f == "speedlines" and dur > 4 else {}) for f in s["fx"]]
        hits += [{"a": f["a"], "x": hits[0]["x"] if hits else 50, "ground": True} for f in q["fx"] if f["name"] in ("impact", "debris") and "a" in f]
        hits += [{"a": round(p["a"] + .42, 3), "x": p["x"], "ground": True} for p in q.get("props", []) if p.get("drop") and "a" in p]
        for h in sorted(hits, key=lambda h: h["a"]):  # ارتطامان واضحان في المشهد يكفيان، ومتباعدان حتى لا يومض الفيديو
            if h["a"] < dur - .3 and len(q.setdefault("hits", [])) < 2 and all(h["a"] - x["a"] > .9 for x in q["hits"]): q["hits"].append(h)
            elif h.get("ground"): [x.update(ground=True) for x in q["hits"] if abs(h["a"] - x["a"]) <= .9]
        q["sfx"] = [{"name": x["name"], "a": round(when(x, .1), 3), **({"find": x["find"]} if x.get("find") else {})} for x in s["sfx"]]; q["shakes"] = [x["a"] for x in q["sfx"] if x["name"] in ("hit", "thunder", "roar")]
        for p in q.get("props", []):
            if p["name"] == "train" and "to" in p: q["sfx"] += [{"name": "whistle", "a": max(0, p["m"] - .1), "gain": .5}] + [{"name": "train", "a": round(p["m"] + k * 3.4, 2), "gain": .45} for k in range(max(1, int((p["mb"] - p["m"]) / 3.6)))]
        if s["type"] == "beforeafter":
            q["a"] = round(max(.9, min(when(s, dur * .38), dur - 3)), 3); q["sfx"] += [{"name": "whoosh", "a": q["a"], "gain": .5}, {"name": "shimmer", "a": round(q["a"] + .5, 3), "gain": .3}]
            for z in ("before", "after"): q[z] = {**s[z], "type": "story", "dur": round(dur, 4), "fx": [], "camera": [{"a": 0, "shot": "wide", "move": "push"}]}; q[z]["props"] = doors(q[z])
        if s["type"] == "countdown":  # العد يملأ الكلام: الوصول مع آخر كلمة تقريباً
            n9 = s["from"]; stop = max(1.2, min(dur - 1.3, end_w - .3 if T else dur)); q["a"] = round(max(.3, stop - n9 * min(1., (stop - .3) / n9)), 3); j = find_word(ASNUM.get(n9, str(n9)), ws); q["a"] = round(lead + T[j][0] - .1, 3) if j is not None and T and (stop - lead - T[j][0]) / n9 >= .34 else q["a"]; q["beat"] = round((stop - q["a"]) / n9, 4); q["sfx"] += [{"name": "tick", "a": round(q["a"] + k * q["beat"], 3), "gain": .5} for k in range(n9)] + [{"name": "hit", "a": round(stop, 3), "gain": .5}, {"name": "success", "a": round(stop + .1, 3), "gain": .35}]
        if s["type"] == "kinetic":  # كل كلمة على صوتها، والترجمة لا تعيدها تحتها
            W9 = [w for w in s["text"].split() if w]; st = 0; cu = []
            for w in W9: j = find_word(w, ws, st); j = j if j is not None and j - st < 5 else None; cu.append(lead + T[j][0] if j is not None and T else None); st = j + 1 if j is not None else st
            same = sum(c is not None for c in cu) >= len(cu) * .7
            for n9 in range(len(cu)):
                if cu[n9] is None: nx = next(((m, cu[m]) for m in range(n9 + 1, len(cu)) if cu[m] is not None), (len(cu), end_w)); pv9 = cu[n9 - 1] if n9 else .15; cu[n9] = pv9 + (nx[1] - pv9) / (nx[0] - n9 + 1)
            q["cues"] = [round(min(c, dur - .4), 3) for c in cu]; q["hot"] = sorted({j for x in s["key"] if (j := find_word(x, W9)) is not None})[:2]; q["noCaptions"] = same or not T; q["sfx"] += [{"name": "pop", "a": q["cues"][j], "gain": .4} for j in q["hot"]]
        for k9 in ("circle", "freeze"):
            if s.get(k9): q[k9] = {k: v9 for k, v9 in s[k9].items() if k not in ("on", "at")} | {"a": round(max(.35, min(when(s[k9], dur * .5), dur - 1.5)), 3)}; q["sfx"].append({"name": "marker" if k9 == "circle" else "shutter", "a": q[k9]["a"], "gain": .4})
        if s.get("circle") and s.get("freeze"): q["circle"]["a"] = round(max(.35, min(q["circle"]["a"], q["freeze"]["a"] - .75)), 3)  # تُرسم قبل أن تتجمد الصورة
        if (p9 := (s.get("circle") or {}).get("prop")) and s["type"] == "story" and not any(z.get("prop") == p9 for z in q["camera"]):  # الشيء الذي تحيطه الدائرة يُرى كاملاً: الكاميرا تقطع إليه قبلها
            a9 = round(max(0, q["circle"]["a"] - .45), 3); q["camera"] = [z for z in q["camera"] if z["a"] < a9 - .6 or z["a"] == 0 and a9 > .6] + [{"shot": "close", "prop": p9, "move": "push", "cut": True, "a": a9 if a9 > .6 else 0}]
        if s["type"] == "phone": q["sfx"] += [{"name": "pop", "a": c, "gain": .5} for c in q["cues"]]
        if i and s["transition"] in ("wipe", "iris", "whip", "zoom"): q["sfx"].append({"name": "whoosh", "a": 0, "gain": .35})
        if s["type"] in ("evidence", "hero", "map"): q["sfx"] += [{"name": "whoosh" if s["type"] == "evidence" else "pop", "a": max(0, c - .35 if s["type"] == "evidence" else c), "gain": .3} for c in q["cues"][1:]]
        if s["type"] in ("list", "compare", "timeline"): q["sfx"] += [{"name": "pop", "a": c, "gain": .35} for c in q["cues"]]
        if s["type"] == "newspaper": q["sfx"].append({"name": "hit", "a": .12, "gain": .3})
        if s["type"] == "closeup" and (z := {"lock": "tick", "watch": "tick", "typewriter": "type", "telephone": "bell", "key": "tick", "camera": "pop", "footprints": "step", "engine": "tick"}.get(s["object"])): q["sfx"].append({"name": z, "a": .25, "gain": .4})
        if s["type"] == "number": q["sfx"].append({"name": "success", "a": 1.4, "gain": .4})
        if images.get(i): q["bg"] = f"img{i}"
        if s.get("frames"): q["frames"] = s["frames"]
        if s.get("sprites"): q["sprites"] = [{**z, "a": round(when(z, dur * .3), 3)} for z in s["sprites"]]
        keys = {j for x in s["key"] if (j := find_word(x, ws)) is not None}
        lim = 19 if aspect == "9:16" else 28
        first = len(caps); tag = {"who": names[s["speaker"]][0], "c": names[s["speaker"]][1]} if s["speaker"] in names else {}
        for n, m in phrases(ws, T, lim):
            a, z = t0 + lead + T[n][0] - .06, t0 + lead + T[m][1] + .22; nx = t0 + lead + T[m + 1][0] - .06 if m + 1 < len(ws) else t0 + dur - .1
            caps.append({"a": round(max(0, a), 3), "b": round(nx if nx - z < .9 else max(z, min(nx, a + 1.3)), 3), "w": [re.sub(r"[،؛:.]$", "", w) for w in ws[n:m + 1]], "s": [round(t0 + lead + T[j][0], 3) for j in range(n, m + 1)], "k": [j - n for j in range(n, m + 1) if j in keys], **tag})
        vox.append({"file": v.get("file"), "start": t0 + lead, "words": [[t0 + lead + a, t0 + lead + z] for a, z in T]}); scenes.append(q); t0 += dur
    sakuga(b, scenes)
    if end: scenes.append({"type": "end", "start": round(t0, 4), "dur": 3.2, "transition": "fade", "sfx": [{"name": "bell", "a": .3, "gain": .35}], "noCaptions": True}); t0 += 3.2
    assets = {"logo": "/logo", **{f"img{i}": u for i, u in images.items()}, **{z["sheet"]: z["url"] for s in b["scenes"] for z in s.get("sprites", [])}}; pups = [c["look"]["puppet"] for c in b["characters"] if c["look"].get("puppet")]; assets.update(cast.assets(pups)); th = cast.things(b) if pups or b["style"] == "stars" else {}; assets.update({"thing:" + n: f"/things/{n}.webp" for n in th}); bs = beasts(b); assets.update({"beast:" + k: f"/engine/beasts/{k}.webp" for k in bs})
    return {"w": W, "h": H, "fps": fps, "dur": round(t0 * fps) / fps, "style": {"stars": "cartoon", "history": "paper"}.get(b["style"], b["style"]), **({"look": "stars"} if b["style"] == "stars" else {}), **({"clean": True} if b.get("clean") else {}), **({"engine": "history"} if b["style"] == "history" else {}), **({"world": True} if any(s["type"] == "map" for s in scenes) else {}), "puppets": {i: cast.meta(i) for i in pups}, "things": th, "beasts": bs, "palette": palette or {}, "brand": {"year": datetime.date.today().year, **(brand or {})}, "assets": assets, "characters": {c["id"]: c for c in b["characters"]}, "scenes": scenes, "captions": caps, "env": [], "envRate": 60}, vox


TIED = {norm(w) for w in "على من في إلى عن مع ثم أن إن أنّ إنّ أو حتى لا لم لن ما كل بعض بين تحت فوق عند قبل بعد داخل خارج خلف أمام نحو حول مثل غير هذا هذه ذلك تلك الذي التي الذين كان كانت كانوا قد لقد هو هي هم يا أي بلا دون بدون حين عندما كلما لأن كأن لكن لكنه لكنها ليس ليست سوى إلا أكثر أقل أول آخر منذ خلال كما كيف ماذا لماذا متى هل حيث إذا لو أما فقد وقد".split()}
def beasts(b):
    """الحيوانات التي تظهر في هذا الفيلم ولها مجسم."""
    if not config.settings()["animals"]["real"] or b["style"] in ("history", "stars"): return {}
    K = {c["look"].get("kind") for c in b["characters"]} | {(s.get("outside") or {}).get("kind") for s in b["scenes"]}; return {k: BEASTS[k] for k in sorted(x for x in K if x) if k in BEASTS}


HOT = ("power", "dash", "raise", "jump")
def sakuga(b, scenes):
    """أسلوب الأنمي: لقطة ذروة واحدة في الفيلم كله، ولها وحدها إطار الصدمة. نفضّل آخر ضربة قبل الخاتمة."""
    if b["style"] != "anime" or any(q.get("hits") for q in scenes): return  # للضربة إطار صدمتها أصلاً
    L = [(HOT.index(z["do"]), -q["start"], q, z, a) for q in scenes if q["type"] == "story" for a in q.get("actors", []) for z in a["actions"] if z["do"] in HOT and z["a"] + .5 < q["dur"]]
    if L: _, _, q, z, a = min(L, key=lambda x: x[:2]); q["fx"] = q.get("fx", []) + [{"name": "sakuga", "a": round(max(0, z["a"]) + .22, 3), "x": round(max(10, min(90, a["x"])), 1)}]


def tie(a, b):
    """كم يؤلم فصل الكلمتين المتجاورتين: حرف عن مجروره، ومضاف عن مضاف إليه، وموصوف عن صفته."""
    x, y = norm(a), norm(b); al = lambda w: re.match(r"(وال|بال|فال|كال|لل|ال)\w{2}", w)
    if x in TIED or re.sub(r"^[وف](?=\w{2})", "", x) in TIED: return 10
    if re.search(r"[\u064b-\u064d]$|اً$|ًا$", a): return 2.5 if re.search(r"[\u064b-\u064d]$|اً$|ًا$", b) else 0
    if al(x) and re.match(r"ال\w{2}", y): return 5
    if not al(x) and re.match(r"ال\w{2}", y): return 5 if not re.match(r"^(و|ف)?[يتن]\w{2,}", x) else 2
    return 1 if not al(x) and not al(y) else 0


def phrases(ws, T, lim):
    """يقسم الجملة إلى عبارات تُقرأ وحدها: من كلمتين إلى خمس في سطرين كحد أقصى، لا تنقطع في وسط المعنى ولا تمر أسرع من القراءة."""
    out, n = [], 0
    while n < len(ws):
        e = n
        while e < len(ws) - 1 and not re.search(r"[.!؟?،؛:…][\"»”)]*$", ws[e]): e += 1
        best = {n: (0., None)}
        for j in range(n + 1, e + 2):
            for i in range(max(n, j - 6), j):
                if i not in best: continue
                k, ch = j - i, len(" ".join(DIACRITIC.sub("", w) for w in ws[i:j]))
                if k > 1 and ch > lim * 1.75: continue
                d = (T[j][0] if j < len(T) else T[j - 1][1] + .4) - T[i][0] if T else 1.5
                c = best[i][0] + 1 + {1: 7 if e > n else 0, 2: 1.2, 3: 0, 4: 0, 5: 1.6, 6: 4}[k] + max(0, ch - lim) * .22 + max(0, 1 - d) * 7 + (tie(ws[j - 1], ws[j]) if j <= e else 0)
                if j not in best or c < best[j][0]: best[j] = (c, i)
        q, G = e + 1, []
        while q != n: i = best[q][1]; G.insert(0, (i, q - 1)); q = i
        out += G; n = e + 1
    return out


def np_ceil(t, beat):
    import math
    return next((x for x in beat if x >= t - .02), t) if isinstance(beat, list) else math.ceil((t - .02) / beat) * beat
