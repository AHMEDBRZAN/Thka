"""فهرس الأصوات: لكل صوت معرّف واحد مثل gemini:Charon أو orpheus:sultan أو ar-IQ-BasselNeural، ومن يصلح للراوي ومن يصلح للشخصية."""
from __future__ import annotations
import re, zlib
from . import cast as cast_, config, net
from .net import ApiError

_E = """IQ-Bassel m عراقي — باسل|IQ-Rana f عراقية — رنا|SA-Hamed m سعودي — حامد|SA-Zariyah f سعودية — زارية|JO-Taim m أردني — تيم|JO-Sana f أردنية — سناء|SY-Laith m سوري — ليث|SY-Amany f سورية — أماني|EG-Shakir m مصري — شاكر|EG-Salma f مصرية — سلمى
LB-Rami m لبناني — رامي|LB-Layla f لبنانية — ليلى|AE-Hamdan m إماراتي — حمدان|AE-Fatima f إماراتية — فاطمة|KW-Fahed m كويتي — فهد|KW-Noura f كويتية — نورة|QA-Moaz m قطري — معاذ|QA-Amal f قطرية — أمل|BH-Ali m بحريني — علي|BH-Laila f بحرينية — ليلى|OM-Abdullah m عُماني — عبدالله|OM-Aysha f عُمانية — عائشة
YE-Saleh m يمني — صالح|YE-Maryam f يمنية — مريم|LY-Omar m ليبي — عمر|LY-Iman f ليبية — إيمان|TN-Hedi m تونسي — هادي|TN-Reem f تونسية — ريم|MA-Jamal m مغربي — جمال|MA-Mouna f مغربية — منى|DZ-Ismael m جزائري — إسماعيل|DZ-Amina f جزائرية — أمينة"""
EDGE = {f"ar-{n}Neural": (g, d) for n, g, d in (x.split(" ", 2) for x in _E.replace("\n", "|").split("|"))}  # الترتيب ترتيب التفضيل
_G = """Charon m راوٍ وثائقي واثق|Sadaltager m راوٍ عارف|Algieba m ناعم للقصص|Iapetus m واضح|Orus m حازم|Alnilam m جاد|Schedar m متزن|Rasalgethi m معلوماتي|Algenib m خشن لشيخ أو شرير|Enceladus m هامس للرعب|Umbriel m هادئ|Fenrir m متحمس للأكشن|Puck m مرح لفتى|Achird m ودود|Zubenelgenubi m عفوي|Sadachbia m حيوي
Kore f راوية حازمة|Sulafat f دافئة للقصص|Gacrux f ناضجة لأم أو جدة|Aoede f خفيفة|Despina f ناعمة|Achernar f رقيقة|Vindemiatrix f لطيفة|Erinome f واضحة|Leda f شابة لفتاة|Zephyr f مشرقة|Autonoe f مشرقة هادئة|Laomedeia f متحمسة|Callirrhoe f مرتاحة|Pulcherrima f جريئة"""
GEMINI = {n: (g, d) for n, g, d in (x.split(" ", 2) for x in _G.replace("\n", "|").split("|"))}
ORPHEUS = {"sultan": ("m", "سلطان"), "fahad": ("m", "فهد"), "abdullah": ("m", "عبدالله"), "noura": ("f", "نورة"), "lulwa": ("f", "لولوة"), "aisha": ("f", "عائشة")}
HAMSA = {"Lyali": ("f", "ليالي، عراقية"), "Fatma": ("f", "فاطمة، عراقية")}
ORDER = ["orpheus", "gemini", "hamsa", "eleven", "edge"]
INFO = {"gemini": ("Gemini", "gemini", "ثلاثون صوتاً يفهم النبرة واللهجة. حده اليومي محدود، وGoogle قد تراجع نصوص الخطة المجانية"),
        "orpheus": ("Orpheus سعودي عبر Groq", "groq", "الأول في الترتيب: ستة أصوات سعودية طبيعية مجانية، صوت لكل شخصية، بحد يومي نحو مئة جملة. يلزم مرة واحدة أن توافق على شروط النموذج في موقع Groq"),
        "hamsa": ("همسة — أصوات عراقية", "hamsa", "أصوات عراقية حقيقية. تحتاج مفتاحاً من tryhamsa.com، وله رصيد بداية ثم يصير مدفوعاً"),
        "eleven": ("ElevenLabs", "eleven", "الأقوى تمثيلاً. الخطة المجانية لا تسمح بالاستعمال التجاري؛ لقناة تربح تحتاج الخطة المدفوعة"),
        "edge": ("Edge — باسل ورنا وكل العرب", None, "32 صوتاً عربياً بلا مفتاح، أولها باسل ورنا. يعمل وحده حين ينتهي الحد المجاني لغيره. نبرته أبسط، وشروط استعماله التجاري غير واضحة")}
FILE = lambda: config.DATA / "voices.json"
KEYNAME = {"gemini": "gemini", "orpheus": "groq", "hamsa": "hamsa", "eleven": "eleven"}


def ready(e): return e == "edge" or bool(config.key(KEYNAME[e]))
def engine_of(v): e = str(v).split(":", 1)[0]; return e if e in ORDER else "edge" if v in EDGE else ""
def raw(v): return str(v).split(":", 1)[-1]


def table(e):
    if e == "gemini": return {f"gemini:{k}": v for k, v in GEMINI.items()}
    if e == "orpheus": return {f"orpheus:{k}": v for k, v in ORPHEUS.items()}
    if e == "edge": return EDGE
    more = {k: tuple(v) for k, v in ((config.read_json(FILE(), {}) or {}).get(e) or {}).items()}
    return more or ({f"hamsa:{k}": v for k, v in HAMSA.items()} if e == "hamsa" else {})


def every(): return {"auto": "الأفضل المتاح (تلقائي)"} | {k: v[1] for e in ORDER for k, v in table(e).items()}
def groups(): return [{"id": e, "title": INFO[e][0], "note": INFO[e][2], "ready": ready(e), "voices": [{"id": k, "g": g, "t": t} for k, (g, t) in table(e).items()]} for e in ORDER]


def refresh(log=print):
    """يجلب أصوات حسابك من ElevenLabs وهمسة، لأنها تختلف من حساب إلى آخر."""
    out = config.read_json(FILE(), {}) or {}
    if config.key("eleven"):
        try: L = net.call("GET", "https://api.elevenlabs.io/v1/voices", "ElevenLabs", headers={"xi-api-key": config.key("eleven")}, timeout=40).json().get("voices") or []; out["eleven"] = {f"eleven:{v['voice_id']}": ["f" if (v.get("labels") or {}).get("gender") == "female" else "m", str(v.get("name", ""))[:50]] for v in L if re.fullmatch(r"\w+", str(v.get("voice_id")))}; log(f"ElevenLabs: {len(out['eleven'])} صوتاً")
        except (ApiError, ValueError) as e: log(str(e))
    if config.key("hamsa"):
        try:
            j = net.call("GET", "https://api.tryhamsa.com/v2/tts/voices/catalog?language=ar-IQ", "همسة", headers={"Authorization": "Token " + config.key("hamsa")}, timeout=40).json(); got = {}
            def walk(x):
                if isinstance(x, list): [walk(y) for y in x]
                elif isinstance(x, dict):
                    n = x.get("name") or x.get("speaker")
                    if isinstance(n, str) and re.fullmatch(r"[\w .\-]{2,40}", n) and "gender" in x: got[f"hamsa:{n}"] = ["f" if str(x["gender"]).lower().startswith("f") else "m", n + "، عراقي"]
                    else: [walk(y) for y in x.values()]
            walk(j)
            if got: out["hamsa"] = got; log(f"همسة: {len(got)} صوتاً عراقياً")
        except (ApiError, ValueError) as e: log(str(e))
    config.write_json(FILE(), out); return groups()


def chain(want="auto", engine="auto"):
    """ترتيب الخدمات لهذا الفيديو: ما اخترته أولاً، ثم الأقرب جودة، وEdge آخر الجميع."""
    if engine == "none": return []
    first = engine if engine in ORDER else engine_of(want); L = [e for e in ORDER if ready(e) and table(e)]
    if first in L: L.remove(first); L.insert(0, first)
    if first != "eleven" and "eleven" in L: L.remove("eleven")  # لا يُستعمل إلا إن اخترته، بسبب شرط الاستعمال التجاري
    return L


BEST = {"gemini": {"m": "gemini:Charon", "f": "gemini:Sulafat"}, "orpheus": {"m": "orpheus:sultan", "f": "orpheus:noura"}, "edge": {"m": "ar-IQ-BasselNeural", "f": "ar-IQ-RanaNeural"}}


def narrator(e, want="auto"):
    """صوت الراوي في هذه الخدمة: اختيارك إن كان منها، وإلا الأقرب له جنساً ولهجة."""
    T = table(e)
    if want in T: return want
    g = next((table(x)[want][0] for x in ORDER if want in table(x)), "m")
    return BEST.get(e, {}).get(g) or next((k for k, v in T.items() if v[0] == g), next(iter(T)))


def cast(e, chars, nar):
    """صوت مختلف وثابت لكل شخصية، بحسب جنسها وعمرها، ولا يشبه الراوي."""
    T = table(e); used = {nar}; out = {}
    for c in chars:
        if c.get("voiceAs") in out: out[c["id"]] = out[c["voiceAs"]]; continue  # الشخصية نفسها في عمر أو شكل آخر
        if c.get("voiceName") in T: out[c["id"]] = c["voiceName"]; used.add(c["voiceName"]); continue
        g = c.get("voice", "m"); l = cast_.as_look(c); pool = [k for k, v in T.items() if v[0] == g] or list(T); pref = []
        if e == "gemini":
            if l.get("scale", 1) < .85: pref = ["gemini:Leda", "gemini:Zephyr"] if g == "f" else ["gemini:Puck", "gemini:Sadachbia"]
            elif l.get("beard") == "long" or l.get("hair", "").lower() in ("#d8d4cc", "#ffffff", "#e8e4da"): pref = ["gemini:Gacrux"] if g == "f" else ["gemini:Algenib", "gemini:Schedar"]
            else: pref = ["gemini:Aoede", "gemini:Despina", "gemini:Erinome", "gemini:Kore"] if g == "f" else ["gemini:Orus", "gemini:Achird", "gemini:Iapetus", "gemini:Fenrir"]
        elif e == "orpheus": pref = ["orpheus:aisha", "orpheus:lulwa", "orpheus:noura"] if g == "f" else (["orpheus:abdullah", "orpheus:fahad"] if l.get("scale", 1) < .85 or l.get("beard", "none") in ("none", "", "short") else ["orpheus:fahad", "orpheus:abdullah"]) + ["orpheus:sultan"]
        elif e == "edge": pref = [k for k in pool if k[:5] == nar[:5]] + pool
        free = [k for k in pref + pool if k not in used]; k = next((k for k in pref if k not in used), None) or (free[zlib.crc32(c["id"].encode()) % len(free)] if free else min([k for k in pool if k != nar] or pool, key=lambda k: list(out.values()).count(k))); out[c["id"]] = k; used.add(k)
    return out


def tints(who, nar, chars):
    """درجة الصوت بأنصاف النغمات: الطفل أعلى والشيخ أخفض، ومن اضطر لمشاركة صوت غيره يختلف عنه بوضوح."""
    out, n = {}, {nar: 1}
    for c in chars:
        if c.get("voiceAs") in out: out[c["id"]] = out[c["voiceAs"]]; continue
        l = cast_.as_look(c); v = who[c["id"]]; k = n.get(v, 0); n[v] = k + 1; own = v.startswith("gemini:")  # Gemini يمثّل العمر بنفسه
        age = 0 if own else 3 if l.get("scale", 1) < .85 else -1.5 if l.get("beard") == "long" else 2.5 if l.get("kind") in ("bird", "cat") else 0
        out[c["id"]] = age + [0, -2.5, 2.5, -4, 4][min(k, 4)]
    return out


PACE = {"sad": -8, "cry": -10, "tired": -12, "scared": 8, "angry": 6, "happy": 4, "surprised": 5, "determined": -3, "worried": 3}
def pace(rate, emotion):
    """سرعة الجملة تتبع إحساس قائلها، حتى لا يقرأ الصوت الآلي كل شيء بنبرة واحدة."""
    m = re.fullmatch(r"([+-]\d{1,2})%", rate or ""); return f"{max(-40, min(40, (int(m[1]) if m else 0) + PACE.get(emotion, 0))):+d}%"


ACCENT = {"iraqi": "Iraqi Arabic, natural Baghdadi accent", "gulf": "Gulf Arabic accent", "egyptian": "Egyptian Arabic, Cairene accent", "levantine": "Levantine Arabic accent", "msa": "clear Modern Standard Arabic, correct vowels"}
FEEL = {"happy": "smiling and warm", "sad": "quiet and heavy-hearted", "cry": "voice breaking, close to tears", "angry": "tense, controlled anger", "scared": "breathy and afraid", "surprised": "astonished", "curious": "curious, leaning in", "tired": "slow and weary", "determined": "firm and resolute", "proud": "proud, lifted chin", "shy": "soft and hesitant", "smug": "teasing, half a smile", "worried": "uneasy, quick"}
MOODY = {"mystery": "low, intimate, holding a secret", "tense": "near whisper, dread building", "sad": "tender and slow", "epic": "grand, rising energy", "action": "urgent, punchy", "happy": "bright and playful", "oriental": "like an old storyteller by the river", "calm": "calm and warm", "wonder": "full of wonder"}


def style(dialect="msa", *, emotion=None, mood=None, look=None, narrator=True, first=False):
    """وصف الأداء لمحرّك الصوت: لهجة، دور، إحساس."""
    l = look or {}; who = "professional storyteller for a short film" if narrator else "a child character" if l.get("scale", 1) < .85 else "an old wise character" if l.get("beard") == "long" else "a character in a film, acting not reading"
    s = f"{who}. {ACCENT.get(dialect, ACCENT['msa'])}. {FEEL.get(emotion) or MOODY.get(mood) or 'warm and vivid'}. Natural breaths, varied rhythm, never monotone"
    return s + (". Opening line: grab attention at once" if first else "")
