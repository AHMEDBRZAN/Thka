"""المطابقة: ما يقوله الراوي يجب أن يُرى. يستخرج من كل جملة المكان والأشياء والأفعال، ويكمل ما نسيه الذكاء، ويقسم اللقطات."""
from __future__ import annotations
import copy, re
from .voice import norm, words_of

# الاسم في الرسم: الكلمات العربية التي تعنيه
THINGS = {"train": "قطار قاطرة", "tunnel": "نفق", "rails": "قضبان سكة تحويلة", "mirror": "مرآة مرايا", "candle": "شمعة شموع", "clock": "ساعة ساعات", "bridge": "جسر", "lake": "بحيرة", "clocktower": "برج", "gears": "تروس ترس", "boat": "سفينة قارب زورق", "car": "سيارة", "rocket": "صاروخ",
          "door": "باب", "chest": "كنز صندوق", "well": "بئر", "tent": "خيمة", "house": "كوخ", "fire": "نار", "telescope": "تلسكوب", "bed": "سرير", "map": "خريطة", "key": "مفتاح", "book": "كتاب", "scroll": "رسالة مخطوطة", "sword": "سيف", "crown": "تاج", "crystal": "بلورة", "phone": "هاتف", "rock": "صخرة صخور انهيار", "lighthouse": "فنار فناره", "oven": "فرن تنور", "bread": "رغيف خبز أرغفة", "cradle": "مهد", "nail": "مسمار مسامير", "necklace": "قلادة", "wheel": "مغزل غزل", "loom": "نول نسيج", "sewing": "خياطة إبرة", "astrolabe": "أسطرلاب اسطرلاب"}
PLACES = {"room": "غرفة سرير مرآة نافذة منزل", "station": "محطة رصيف", "alley": "أزقة زقاق حارة"}
SAME = {"room": "room chamber cottage hall library office palace classroom", "station": "station", "alley": "alley village souk bakery iceshop"}
DOES = {"run": "ركض جرى اندفع هرب", "jump": "قفز", "fall": "سقط وقع تعثر", "sleep": "نام غفا", "sit": "جلس", "cry": "بكى", "walk": "مشى سار"}
VERB = {"run": "ركض يركض تركض جرى يجري اندفع يندفع اندفعت هرب يهرب هربت", "jump": "قفز يقفز قفزت تقفز", "fall": "تعثر تعثرت", "sleep": "نام ينام نامت تنام غفا", "sit": "جلس يجلس جلست تجلس", "cry": "بكى يبكي بكت تبكي", "walk": "مشى يمشي مشت تمشي سار يسير سارت تسير",
        "laugh": "ضحك يضحك ضحكت تضحك قهقه", "sigh": "تنهد يتنهد تنهدت", "dance": "رقص يرقص رقصت ترقص", "punch": "لكم يلكم لكمه", "kick": "ركل يركل ركلت ركله", "hug": "عانق يعانق عانقت احتضن احتضنت", "wink": "غمز يغمز غمزت",
        "sneak": "تسلل يتسلل تسللت تتسلل", "spin": "استدار يستدير استدارت", "stumble": "ترنح يترنح ترنحت", "stretch": "تمطى يتمطى استيقظ استيقظت", "power": "توهجت توهج", "cheer": "احتفل يحتفل احتفلت"}
BEASTS = {"bear": "دب دبة دببة", "deer": "غزال غزالة غزلان", "horse": "حصان خيل خيول فرس جواد مهر", "camel": "جمل ناقة جمال", "dog": "كلب كلاب", "cat": "قط قطة هر", "wolf": "ذئب ذئاب", "fox": "ثعلب", "lion": "أسد", "cow": "بقرة ثور", "sheep": "خروف غنم", "elephant": "فيل", "bird": "طائر عصفور حمامة",
          "rooster": "ديك ديوك ديكة", "chicken": "دجاجة دجاج دجاجات كتكوت كتاكيت", "rabbit": "أرنب أرانب أرنبة", "mouse": "فأر فأرة فئران", "goat": "ماعز معزة عنزة تيس جدي", "tiger": "نمر نمور نمرة", "leopard": "فهد فهود",
          "donkey": "حمار حمير أتان", "pig": "خنزير خنازير", "turtle": "سلحفاة سلاحف", "frog": "ضفدع ضفدعة ضفادع", "snake": "أفعى أفاعي ثعبان ثعابين", "crocodile": "تمساح تماسيح", "whale": "حوت حيتان", "dolphin": "دلفين دلافين", "fish": "سمكة أسماك", "spider": "عنكبوت عناكب", "bat": "خفاش خفافيش وطواط", "crow": "غراب غربان", "dino": "ديناصور ديناصورات"}
UNDRAWN = {norm(w) for w in "قرد قرود نحلة نحل فراشة فراشات بطة بومة زرافة عقرب".split()}  # لا رسم لها: لا نضع مكانها حيواناً آخر
OPENS = re.compile(r"(انفتح|فُتح|فُتِح|يُفتح|ينفتح|انفتحت|فتح|فتحت|يفتح|تفتح)\s+(\S+\s+){0,1}(ال)?باب")
# كلمات لها معنيان: عقرب الساعة ليس حيواناً، و«جدي» والد أبي لا ماعز، و«جمال المكان» حُسن لا إبل، و«جمل قصيرة» كلام، و«دبّ الخوف» فعل
_CLOCK = re.compile(r"(ساع(ة|ات|ت[يهك])|ثوان|ثاني|دقائق|دقيقة|الوقت|الزمن|منبه|ميناء)"); _STING = re.compile(r"(لدغ|لسع|سام|سمّ|سمه|ذيل|صحراء|رمال|جحر|زحف|يزحف|تحت (ال)?(حجر|صخر))")
def beast_word(ws, j, story=""):
    """هل الكلمة هنا حيوان فعلاً؟ يقرأ ما حولها، وللعقرب بقية القصة أيضاً."""
    w = norm(ws[j]); b = re.sub(r"^(و|ف)?(بال|كال|لل|ال)", "", w) if re.match(r"^(و|ف)?(بال|كال|لل|ال)", w) else re.sub(r"^[وف](?=\w{3})", "", w); al = bool(re.match(r"^(و|ف)?(بال|كال|لل|ال)", w)); t = " ".join(ws); nx = norm(ws[j + 1]) if j + 1 < len(ws) else ""; pv = norm(ws[j - 1]) if j else ""
    if pv in (norm("برج"), norm("مواليد")): return False
    if b.startswith(norm("عقرب")): return bool(_STING.search(t)) or not (_CLOCK.search(t) or _CLOCK.search(story))
    if b == norm("جدي"): return al or bool(re.search(r"(ماعز|معز|عنز|قطيع)", t)) or nx in (norm("صغير"), norm("أبيض"), norm("أسود"))
    if b.startswith(norm("جمال")): return b == norm("جمال") and not (not al and nx.startswith("ال")) and bool(re.search(r"(قافل|قوافل|سنام|ناق|راع|رعاة|قطيع|بدو|ركب|رحال|جمل|تحمل|حمول)", t))
    if b == norm("جمل"): return al or not re.search(r"(قصيرة|طويلة|مفيدة|كاملة|مكتوبة|كتب|يكتب|قرأ|يقرأ|عبار|كلمات|كلمة|سطر|أسطر)", t)
    if b == norm("مهر") or b.startswith(norm("مهرها")): return not re.search(r"(عروس|زواج|يتزوج|تزوج|خطب|دفع|أبيها|أبوها|ذهب)", t)
    if b == norm("دب"): return al or not (re.match(r"(ال)?(خوف|رعب|نوم|نعاس|حماس|نشاط|ذعر|حزن|ياس|فزع|خلاف|شك|قلق|حيا|دف)", nx) or nx == norm("في"))
    if b == norm("نحل"): return not re.match(r"(جسم|جسد|وجه)", nx)
    return not (pv.startswith(norm("اسمه")) or pv.startswith(norm("اسمها")) or pv in {norm(x) for x in "السيد الأستاذ العم الدكتور الشيخ صديقه صديقي أخوه أخي يدعى".split()} and not al)


def kinds(t, names=()):
    """الحيوانات التي يسمّيها الكلام. «لم يرَ قط» نفي، وليست قطة. names: أسماء بشر في القصة، مثل «فهد»."""
    ws = words_of(t); out = []; K = {k: {norm(x) if norm(x) in WHOLE else stem(x) for x in v.split()} for k, v in BEASTS.items()}; neg = re.search(r"(^|\s)(لم|لن|ما|لا)\s", t)
    for j, w in enumerate(ws):
        if WOMAN.search(w) or norm(w) in names: continue
        f = forms(w); k = next((k for k, v in K.items() if f & v), None)
        if k and k not in out and not (k == "cat" and norm(w) == "قط" and neg) and beast_word(ws, j): out.append(k)
    return out


def animals(b):
    """الحيوان المذكور هو الذي يظهر: لا قطة مكان الديك. وما يعود في القصة ولم يضعه المخرج يُضاف."""
    C, F, N = b["characters"], [], {}; people_ = {norm(w) for c in C if c["look"].get("kind") == "human" for w in words_of(c["name"]) if not norm(w).startswith("ال")}
    for i, s in enumerate(b["scenes"]):
        for k in kinds(s["narration"], people_): N.setdefault(k, []).append(i)
    for c in C:  # «الديك» ديك، لا رجل اسمه الديك
        k9 = kinds(" ".join(words_of(c["name"])[:1])); h9 = c["look"]
        if k9 and h9.get("kind") == "human" and re.match(r"^ال", norm(c["name"])) or k9 and h9.get("kind") in BEASTS and h9["kind"] not in k9 and k9[0] in N: h9["kind"] = k9[0]; h9.pop("color", None); F.append(f"«{c['name']}» رُسم حيواناً لا إنساناً")
    SPIRIT = re.compile(r"(شبح|أشباح|طيف|أطياف|روح|أرواح|شفاف|ذكرى|يتذكر|تذكر|حلم|خيال|مستقبل|ماضي|الماضي)")
    for i, s in enumerate(b["scenes"], 1):
        for a in s.get("actors") or []:
            if a.get("ghost") and not SPIRIT.search(s["narration"]): a.pop("ghost"); F.append(f"مشهد {i}: {a['id']} حاضر حقاً، وليس طيفاً شفافاً")
    if not N: return F
    for c in C:
        k = c["look"].get("kind")
        if k in BEASTS and k not in N:
            new = next((x for x in list(N) if not any(o["look"].get("kind") == x for o in C) and (x in kinds(c["name"]) or any(c["id"] in {a["id"] for a in b["scenes"][i].get("actors") or []} for i in N[x]))), None)
            if new: F.append(f"«{c['name']}» صار {BEASTS[new].split()[0]} كما في النص"); c["look"]["kind"] = new; c["look"].pop("color", None); c["name"] = c["name"] if new in kinds(c["name"]) else BEASTS[new].split()[0]
    if b.get("style") in ("stars", "history"): return F
    for k, L in N.items():
        if any(c["look"].get("kind") == k for c in C) or len(C) >= 11: continue
        S = [b["scenes"][i] for i in L if b["scenes"][i]["type"] == "story" and not HEARD.search(b["scenes"][i]["narration"]) and not re.search(r"(الخارج|خارج|النافذة|الشارع)", b["scenes"][i]["narration"])]  # ما سُمع أو مرّ خلف النافذة لا يدخل الغرفة
        if len(L) < 2 and not any(doer(ws, j) == k for s in S for ws in [words_of(s["narration"])] for j, w in enumerate(ws) if any(norm(w) in {norm(x) for x in v.split()} for v in VERB.values()) or COMES.search(w)): continue  # ذكر عابر أو تشبيه
        if not S or any((s.get("outside") or {}).get("kind") == k for s in S): continue
        C.append({"id": k, "name": BEASTS[k].split()[0], "voice": "m", "voiceName": "", "look": {**next((dict(c["look"]) for c in C if c["look"].get("kind") == "human"), {}), "kind": k, "scale": 1}}); C[-1]["look"].pop("color", None); F.append(f"النص يذكر «{BEASTS[k].split()[0]}» فأضفته إلى الشخصيات")
        for s in S:
            if len(s["actors"]) < 4: s["actors"].append({"id": k, "x": _free(s, 72, 22), "y": 0, "dir": "left", "emotion": "neutral", "actions": []})
    return F
CROWD = {norm(w) for w in "الناس الجنود الحراس الأطفال اللصوص الرجال النساء الجيش القطار الماء الدم الوقت".split()}
NEG = {norm(w) for w in "لا لم لن ليس ليست بلا دون بدون".split()}
HOUR = re.compile(r"(بعد|قبل|كل|منذ|خلال|نصف|لمدة|مدة|ربع|في)\s+(ال)?ساع(ة|ات)")
FROZE, BACK, LEAVE, GO = re.compile(r"(تجم[ّ]?د|توقف|متوقف|تتوقف|بلا عقارب)"), re.compile(r"(إلى الخلف|للخلف|للوراء|إلى الوراء|بالعكس|بجنون)"), re.compile(r"(غادر|انطلق|مرّ|عبر|انحرف|اتجه|يتجه|وصل|سار|اختفى|ابتلع|دخل|يدخل|خرج)"), re.compile(r"(ابتلع|دخل|يدخل|عبر|اختفى|يختفي)")
WIDE = {"rails", "lake", "tunnel", "train", "bridge", "mirror", "window", "clocktower", "lighthouse", "house", "tent"}  # تقف خلف الشخصيات فلا تُزاح عنها
INSIDE = set("chamber cottage hall room office library classroom lab palace cave spaceship".split())


def stem(w):
    """جذع تقريبي: يحذف أدوات أول الكلمة والضمائر من آخرها."""
    w = norm(w); w = re.sub(r"^(و|ف)(?=\w{3})", "", w); w = re.sub(r"^(بال|كال|لل|ال)(?=\w{2})", "", w)
    return w


# كلمات تشبه غيرها بعد حذف حرف: «الكبيرة» ليست «بئراً»، و«ثلاث مرات» ليست «مرآة»، و«الفنار» ليس «ناراً»
WHOLE = {re.sub(r"^ال", "", norm(w)) for w in "كبير كبيرة كبيرات كبيرهم كبيرين كبيران مرات فنار فنارة فرنك نفقة كباب".split()}


def forms(w):
    """كل قراءة محتملة للكلمة، بلا مطابقة جزئية: «منارة» ليست «نار»."""
    b = re.sub(r"^(و|ف)?(بال|كال|لل|ال)(?=\w{2})", "", norm(w))
    for q in WHOLE:
        if re.fullmatch(rf"[وف]?[بلك]?{q}", b): return {q}
    a = stem(w); out = {a}
    for x in list(out):
        if len(x) > 3 and x[0] in "بلك": out.add(x[1:])
    for x in list(out):
        for s in ("هما", "كما", "هم", "هن", "كم", "نا", "ها", "ه", "ك", "ي"):
            if x.endswith(s) and len(x) - len(s) >= 2: out.add(x[:-len(s)]); 
    for x in list(out):
        if x.endswith("ت") and len(x) > 3: out.add(x[:-1] + "ه")
    return out


def root(w):
    """يقرّب «يغلق» من «أغلق» و«ينظر» من «نظر» لمزامنة الحركة مع كلمتها."""
    w = re.sub(r"^(و|ف|س)(?=\w{3})", "", norm(w)); w = re.sub(r"^(ال)(?=\w{2})", "", w); w = re.sub(r"^[يتنا](?=\w{3})", "", w); return re.sub(r"(وا|ون|ان|ها|ه|ت)$", "", w) if len(w) > 4 else w


WOMAN = re.compile(r"مرَ?أ(ة|ت)")  # «المرأة» ليست «المرآة»
def _has(ws, table, skip=()):
    """[(الاسم، الكلمة، ترتيبها)] لكل ما ذُكر، دون المنفي."""
    out = []; K = {n: {norm(k) if norm(k) in WHOLE else stem(k) for k in v.split()} for n, v in table.items()}
    for i, w in enumerate(ws):
        if WOMAN.search(w): continue
        f = forms(w)
        for n, k in K.items():
            if f & k and n not in skip and n not in {o[0] for o in out}: out.append((n, w, i))
    return out


def doer(ws, j):
    """من فعل الفعل؟ «ركض حصان» فاعله الحصان، فلا يركض البطل مكانه."""
    w = ws[j + 1] if j + 1 < len(ws) else ""; f = forms(w) if w and beast_word(ws, j + 1) else set()
    k = next((k for k, v in BEASTS.items() if f & {stem(x) for x in v.split()}), None)
    if not k and j and not re.match(r"[وف]", norm(ws[j])) and not (j > 1 and norm(ws[j - 2]) in {norm("على"), norm("فوق")}):  # «شاهد حصاناً يركض»: الفاعل قبل الفعل
        f = {x for y in (ws[j - 1], re.sub(r"(اً|ًا|ا)$", "", ws[j - 1])) for x in forms(y)}; k = next((k for k, v in BEASTS.items() if f & {stem(x) for x in v.split()}), None)
    return k or ("crowd" if norm(w) in CROWD else None)


def things(s):
    """الأشياء المرئية التي ذكرتها الجملة."""
    t = s["narration"]; ws = words_of(t); out = _has(ws, THINGS)
    hour = HOUR.search(t)
    out = [o for o in out if not (o[0] == "clock" and hour and not re.search(r"عقرب|عقارب|دقات|معلق", t)) and not (o[2] and norm(ws[o[2] - 1]) in {norm("بلا"), norm("دون"), norm("بدون")})]
    if "انهيار" in t and not any(o[0] == "rock" for o in out): out.append(("rock", next(w for w in ws if "انهيار" in w), 0))
    return out


def shown(s):
    """ما يظهر فعلاً في المشهد: أدوات، وما في الأيدي، وما يرسمه المكان نفسه."""
    n = s["set"]["name"]; have = {p["name"] for p in s.get("props", [])} | {a.get("carry") for a in s.get("actors", [])} | {z.get("prop") for a in s.get("actors", []) for z in a["actions"]} | {s.get("object"), s.get("prop")}
    eq = {"book": {"openbook", "book"}, "scroll": {"scroll", "letter"}, "phone": {"phone", "telephone"}, "clock": {"clock", "clocktower", "watch"}, "door": {"door", "opendoor"}, "clocktower": {"clocktower"}}
    got = set(have)
    for k, v in eq.items():
        if v & have: got.add(k)
    if n == "cave": got |= {"tunnel", "rock"}
    if n in ("sea", "shore"): got.add("lake")
    if n == "library": got.add("book")
    return got - {None}


OWNED = {norm(w) for w in "ابن ابنة بنت زوجة قصر باب بيت تاج عرش جيش حراس غرفة خاتم سيف اسم أمر أوامر خزنة خزائن ثياب".split()}  # «ابن الملك» لا يعني حضور الملك
ORD = {norm("الأولى"): 1, norm("الأول"): 1, norm("الثانية"): 2, norm("الثاني"): 2, norm("الثالثة"): 3, norm("الثالث"): 3}
MANY = {norm(w) for w in "عجائز العجائز عمات العمات خالات الخالات الثلاث الثلاثة".split()}
def cast_in(s, chars):
    """الشخصيات التي سمّاها النص في هذه الجملة."""
    ws = [w for j, w in enumerate(words_of(s["narration"])) if not (j and re.sub(r"^[وفبل](?=\w{3})", "", norm(words_of(s["narration"])[j - 1])) in OWNED)]; N = {norm(w) for w in ws}; f = set().union(*[forms(w) for w in ws] or [set()]); all3 = bool(N & MANY) and len(N & MANY) > 1 or bool(N & {norm("العجائز"), norm("العمات"), norm("الخالات")}); out = []
    for c in chars:
        if c["id"] == "narrator": continue
        nw = words_of(c["name"]); nth = ORD.get(norm(nw[-1])) if len(nw) > 1 else None; hit = any(stem(w) in f for k, w in enumerate(nw) if len(stem(w)) > 1 and (k == 0 or not w.startswith("ال")))  # «شيخ الحلم» لا يحضر لأن النص قال «الحلم»
        if nth: said = {ORD[w] for w in N if w in ORD}; hit = all3 or hit and nth in (said or {1})
        if hit: out.append(c["id"])
    return out


# أدوار يذكرها النص ولم يضعها المخرج في قائمة الشخصيات: (الكلمات، المعرف، الاسم، الصوت، الشكل)
OLDW = {"kind": "human", "outfit": "dress", "top": "#6b5a7a", "pants": "#6b5a7a", "hair": "#d8d4cc", "hairStyle": "bun", "old": True, "lashes": True}
ROLES = [("عجوز", "old", "العجوز", "f", OLDW), ("ملكة", "queen", "الملكة", "f", {"outfit": "dress", "top": "#7a3f86", "pants": "#7a3f86", "hat": "crown", "hair": "#6a4a3a", "hairStyle": "long", "lashes": True}), ("خادم", "servant", "الخادم", "m", {"outfit": "coat", "top": "#4f6b5c", "hair": "#3a2a26"}), ("خادمة", "maid", "الخادمة", "f", {"outfit": "dress", "top": "#5c7f86", "pants": "#5c7f86", "hairStyle": "bun", "lashes": True}),
         ("حارس", "guard", "الحارس", "m", {"outfit": "armor", "top": "#6b7280", "hat": "warrior"}), ("قاضي", "judge", "القاضي", "m", {"outfit": "robe", "top": "#2f3a4a", "hat": "turban", "beard": "long", "hair": "#d8d4cc"}), ("وزير", "vizier", "الوزير", "m", {"outfit": "robe", "top": "#3f6b8a", "hat": "turban", "beard": "short"}), ("ساحرة", "witch", "الساحرة", "f", {"outfit": "robe", "top": "#4b2f66", "hairStyle": "long", "hair": "#2a1a30", "lashes": True})]
COMES = re.compile(r"(ظهر|جاء|أتت|أتى|دخل|وصل|رأى|رأت|قابل|سأل|طلب|قال|أقام|أنجز|مرّ|مر|وقف|اقترب|طرق|أمر|فتح|ساعد|نادى|نادت)")
TRAIT = [("foot", r"قدم\S*\s+(ال)?كبير|(ال)?كبير\S*\s+(ال)?قدم", 2.3), ("nose", r"أنف\S*\s+(\S+\s+)?(ال)?(كبير|أحمر|ضخم)", 2.3), ("girth", r"(سمين|بدين|عريض|اتساع|ضخم الجس)", 1.5), ("stoop", r"(منحني|محدودب|أحدب)", True)]
def people(b):
    """من يذكره النص فاعلاً يصير شخصية بصفته، ولا يبقى صوتاً بلا جسد."""
    C, F = b["characters"], []
    if b.get("style") in ("stars",): return F
    have = lambda w: any(stem(w) in {stem(x) for x in words_of(c["name"])} for c in C); al = " ".join(s["narration"] for s in b["scenes"])
    trio = re.search(r"(العمات|عمات|العجائز|عجائز|الخالات)", al)
    for w, i, name, v, look in ROLES:
        if have(w) or any(c["id"] == i for c in C) or len(C) >= 11: continue
        if w == "عجوز" and any(c["look"].get("old") or c["look"].get("beard") == "long" and re.search(r"رجل عجوز|العجوز قال", al) for c in C): continue
        if w in ("ملكة",) and any(c["look"].get("hat") == "crown" and c["voice"] == "f" for c in C): continue
        for s in b["scenes"]:
            ws = words_of(s["narration"]); j = next((j for j, x in enumerate(ws) if stem(w) in forms(x) and j and COMES.search(ws[j - 1])), None)
            if s["type"] != "story" or j is None: continue
            n = 3 if w == "عجوز" and trio else 1
            for k in range(n):
                L = dict(look)
                if n == 1:
                    near = " ".join(ws[j:j + 6])
                    for t, rx, val in TRAIT:
                        if re.search(rx, near): L[t] = val
                else: L.update([{"foot": 2.3}, {"girth": 1.5, "top": "#7a5a4a", "pants": "#7a5a4a"}, {"nose": 2.3, "stoop": True, "top": "#4a6a5a", "pants": "#4a6a5a"}][k])
                C.append({"id": i + (str(k + 1) if n > 1 else ""), "name": name + ((" الأولى", " الثانية", " الثالثة")[k] if n > 1 else ""), "voice": v, "voiceName": "", "look": {"kind": "human", "skin": "medium", "hairStyle": "short", "hat": "none", "hatColor": "#fff4dc", "beard": "none", "glasses": False, "lashes": False, "scale": 1, "pants": "#3f5f8a", "shoe": "#7a3b3a", "hair": "#4a2b45", "outfit": "shirt", "top": "#5fa3c4", **L}})
            F.append(f"النص يذكر «{name}» فصار{'ت ثلاث شخصيات' if n > 1 else ' شخصية'} في القصة"); break
    return F


DIRECT = re.compile(r"(^|\s)(أنا|إنني|إني|سأ\w{3,}|أستطيع|قضيتُ?|أحتاج|أجد|اذهبي|تعالي|تعالين)(\s|$)|(قدمكِ?|أنفكِ?|جسدكِ?|ابنتكِ?|مساعدتكِ?|وجهكِ?|اسمكِ?)(\s|[؟?.!،]|$)")
def mouths(L):
    """أسطر فيها كلام مباشر لشخصية، وصاحبها مكتوب «الراوي». راوٍ يحكي عن نفسه من أولها إلى آخرها سليم."""
    R = [(i, x) for i, x in enumerate(L, 1) if (x.get("speaker") or "narrator") == "narrator"]; bad = [i for i, x in R if DIRECT.search(str(x.get("say") or ""))]
    return bad if len(bad) >= 2 and len(bad) < len(R) * .55 else []


def gaps(b):
    """ما قاله الراوي ولا يراه المشاهد. تُعرض على المخرج قبل الرسم."""
    out = []
    story = " ".join([b.get("title") or "", *[s["narration"] for s in b["scenes"]]])
    if b.get("exact") is True: return out  # قصص المكتبة أُخرجت مشهداً مشهداً؛ ما غاب عن الصورة غاب عمداً
    for i, s in enumerate(b["scenes"], 1):
        if s["type"] not in ("story", "closeup"): continue
        miss = [w for n, w, _ in things(s) if n not in shown(s)]
        if miss: out.append(f"المشهد {i}: النص يذكر «{'» و«'.join(miss[:4])}» ولا يظهر في الصورة")
        if bad := [w for ws in [words_of(s["narration"])] for j, w in enumerate(ws) if re.sub(r"^(و|ف)?(بال|كال|لل|ال)?", "", norm(w)) in UNDRAWN and beast_word(ws, j, story)]: out.append(f"المشهد {i}: لا رسم عندي لـ«{bad[0]}». اجعله مشهد image، أو غيّر الجملة إلى حيوان من القائمة، ولا تضع مكانه حيواناً آخر")
        if s["type"] == "story":
            no = [c for c in cast_in(s, b["characters"]) if c not in {a["id"] for a in s["actors"]}]
            if no: out.append(f"المشهد {i}: الشخصية {'، '.join(no)} مذكورة وغير موجودة")
            if not s["actors"] and not s["props"]: out.append(f"المشهد {i}: فارغ بلا شخصية ولا شيء")
    return out


def _free(s, want, need=20):
    X = [a["x"] for a in s["actors"]] + [z["to"] for a in s["actors"] for z in a["actions"] if "to" in z] + [p["x"] for p in s["props"] if p["name"] not in WIDE]
    return next((x for x in sorted(range(10, 93, 3), key=lambda x: abs(x - want)) if all(abs(x - y) >= need for y in X)), want)


MOTOR = re.compile(r"(مكبس|مكابس|أسطوان|اسطوان|عمود (المرفق|الكامات)|شمعة (الإشعال|الاشعال)|احتراق داخلي)"); MOTION = re.compile(r"(شرار|وقود|بنزين|انفجار|عجلات|العجلة|تتحرك|يدور|تدور)")
def motor(b):
    """كلام عن داخل المحرك يُرى داخل المحرك: مقطع يعمل بمكبسه وشرارته، لا روبوت يتكلم عنه."""
    F = []; S = b["scenes"]
    if b.get("exact") is True or not any(MOTOR.search(s["narration"]) for s in S): return F
    hot = [i for i, s in enumerate(S) if MOTOR.search(s["narration"])]
    for i, s in enumerate(S):
        if s["type"] == "story" and (i in hot or any(abs(i - h) <= 2 for h in hot) and MOTION.search(s["narration"]) and not re.search(r"(أبواب|الباب|رصيف|السر)", s["narration"]) and s["narration"].strip()[-1:] not in "؟?"):
            s.update(type="closeup", object="engine", text=""); s["actors"], s["props"] = [], []; s.pop("nocap", None); F.append(f"مشهد {i + 1}: محرك مقطوع يعمل، لأن الكلام عن داخله")
    return F


def fit(b):
    """يكمل اللوحة حتى تطابق كلامها. يعيد (اللوحة، ما غيّره)."""
    b = copy.deepcopy(b); F = []; C = b["characters"]; human = [c for c in C if c["id"] != "narrator"]
    for c in C:  # الظل ظل، لا رجل بثوب
        n = {stem(w) for w in words_of(c["name"])}
        if c["look"]["kind"] == "human" and n & {"ظل", "ظلال"}:
            c["look"]["kind"] = "shadow"; o = next((x for x in human if x is not c and x["look"]["kind"] == "human"), None); F.append(f"«{c['name']}» صار ظلاً حقيقياً")
            if o: c["look"].update({k: o["look"][k] for k in ("hairStyle", "outfit", "hat", "scale", "beard")})
    F += motor(b)
    if b.get("exact") is not True: F += people(b) + animals(b); human = [c for c in C if c["id"] != "narrator"]
    all_say = {n for s in b["scenes"] for n, _, _ in things(s)}
    for i, s in enumerate(b["scenes"], 1):
        t = s["narration"]; ws = words_of(t); hint = f"{t} {s.get('see', '')}"
        if s["type"] != "story": continue
        # المكان
        pl = _has(ws, PLACES) or _has(words_of(s.get("see", "")), PLACES)
        if pl:
            n = pl[0][0]
            if s["set"]["name"] not in SAME[n].split(): F.append(f"مشهد {i}: المكان {n} كما في النص"); s["set"]["name"] = n
        for n9, rx, ok9 in (("forest", r"(في|إلى|وسط|داخل|عبر|دخل|دخلت)\s+(ال)?(غابة|غابات|أدغال)", ("forest", "glade", "riverside")), ("desert", r"(في|إلى|وسط|عبر|قطع|قطعت)\s+(ال)?(صحراء|صحارى|بادية)", ("desert",))):
            if not pl and b.get("exact") is not True and re.search(rx, t) and s["set"]["name"] not in ok9: s["set"]["name"] = n9; F.append(f"مشهد {i}: المكان {n9} كما في النص")
        inside = s["set"]["name"] in INSIDE
        # الشخصيات المذكورة
        on = {a["id"] for a in s["actors"]}
        for c in cast_in(s, C):
            if c not in on and len(s["actors"]) < 4: s["actors"].append({"id": c, "x": _free(s, 34 if not on else 68, 24), "y": 0, "dir": "left" if on else "right", "emotion": "neutral", "actions": []}); on.add(c); F.append(f"مشهد {i}: أضفت {c} لأن النص يذكره")
        # الأشياء المذكورة
        have = shown(s); th = things(s); names = [n for n, _, _ in th]
        for n, w, _ in th:
            if n in have or (n == "clocktower" and "clock" not in names and "ساعة" not in b["title"]): continue
            if n in ("map", "key", "book", "sword", "phone") and s["actors"] and not s["actors"][0].get("carry"): s["actors"][0]["carry"] = n; F.append(f"مشهد {i}: {n} في يد الشخصية"); continue
            p = {"name": n, "x": {"tunnel": 74, "train": 30, "rails": 50, "lake": 50, "bridge": 50}.get(n, _free(s, 74)), "y": 0, "scale": 1, "on": ""}
            if n == "rails" and inside: continue
            s["props"].append(p); F.append(f"مشهد {i}: أضفت {n} لأن النص يقول «{w}»")
        if "train" in all_say and "train" not in names and re.search(r"ضوء.{0,12}(المصباح|القطار)|مصباح القطار", t) and not s["actors"]:  # ضوء القطار، لا مصباح بيت
            s["props"] = [p for p in s["props"] if p["name"] not in ("lamp", "lantern")] + [{"name": n, "x": x, "y": 0, "scale": 1, "on": ""} for n, x in (("tunnel", 78), ("train", 22)) if n not in shown(s)]; F.append(f"مشهد {i}: الضوء ضوء القطار")
        if any(p["name"] == "tunnel" for p in s["props"]) and "rock" not in names: s["props"] = [p for p in s["props"] if p["name"] != "rock"]
        if re.search(r"(انهيار|مسدود|سُدّ)", t) and (R := next((p for p in s["props"] if p["name"] == "rock" and not p.get("drop")), None)):
            R.update(x=80, y=0, scale=2.2); s["props"] = [p for p in s["props"] if p["name"] != "rock" or p is R] + [{**R, "x": 95, "scale": 2.4}, {**R, "x": 88, "y": 150, "scale": 1.9}]
        if (M := next((p for p in s["props"] if p["name"] == "mirror"), None)) and s["actors"]:  # المرآة أمام صاحبها
            a = next((a for a in s["actors"] if next((c["look"]["kind"] for c in C if c["id"] == a["id"]), "") != "shadow"), s["actors"][0]); d = 1 if a["x"] < 50 else -1; M["x"] = a["x"] + 25 * d; a["dir"] = "right" if d > 0 else "left"
            for o in s["actors"]:
                if o is not a and abs(o["x"] - M["x"]) < 24: o["x"] = max(6, min(94, M["x"] + 26 * d))
        P = {p["name"]: p for p in s["props"]}
        if "train" in P:
            T = P["train"]; T["y"] = 0
            if "rails" not in P: s["props"].append({"name": "rails", "x": 50, "y": 0, "scale": 1, "on": ""})
            neg = re.search(r"(لم|لا|لن)\s+(يدخل|يخرج|يصل|يغادر)", t)
            if "to" not in T and not neg:
                if "tunnel" in P and GO.search(t): P["tunnel"]["x"] = 74; T.update(x=2, to=150, **{"on": ""})
                elif "tunnel" not in P and inside and (m := re.search(r"(يختفي|اختفى)", t)): T["fade"] = m[1]
                elif LEAVE.search(t): T.update(x=-45, to=150, on="")
        for p in s["props"]:
            if p["name"] == "lamp" and not inside: p["name"] = "lantern"; F.append(f"مشهد {i}: مصباح الطاولة لا يوضع في الخارج")
            if p["name"] == "clock":
                if FROZE.search(t): p["still"] = True
                elif BACK.search(t) and re.search(r"(تدور|دارت|يدور|عقارب)", t): p["spin"] = True
                if p["y"] < 60: p["y"] = 330 if s["set"]["name"] == "station" else 430; p["wall"] = s["set"]["name"] == "alley" or inside
                p["on"] = ""
            if p["name"] == "candle" and (m := re.search(r"(تنطفئ|انطفأت|انطفأ|أطفأ)", t)): p["off"] = m[1]
            if p["name"] == "mirror" and re.search(r"(لم يعد يقلد|لا يقلد|يسبق|يتأخر)", t): p["lag"] = .9
        ck = [p for p in s["props"] if p["name"] == "clock"]
        if len(ck) == 1 and re.search(r"ساعات", t) and not HOUR.search(t):
            for x, y in ((18, 470), (84, 430)): s["props"].append({**ck[0], "x": x, "y": y, "scale": .8})
        s["props"] = s["props"][:8]
        # لا يبدأ الفيديو بمكان خالٍ
        if not s["actors"] and not set(names) & {"train", "boat", "rocket", "car"} and human and (i == 1 or not s["props"] or not {p["name"] for p in s["props"]} & set(names)):
            s["actors"].append({"id": human[0]["id"], "x": 34, "y": 0, "dir": "right", "emotion": "curious", "actions": [{"do": "look", "dir": "up"}]}); F.append(f"مشهد {i}: أضفت {human[0]['id']} حتى لا يكون المشهد خالياً")
            if len(human) > 1 and human[1]["look"]["kind"] == "shadow" and "ظل" in t: s["actors"].append({"id": human[1]["id"], "x": 66, "y": 0, "dir": "left", "emotion": "curious", "actions": [{"do": "walk", "to": 84}]})
        lone = human and s["actors"] and all(next((c["look"]["kind"] for c in C if c["id"] == a["id"]), "") == "shadow" for a in s["actors"])
        if lone and (own := next((c for c in human if c["look"]["kind"] != "shadow"), None)):  # لا ظل بلا صاحبه
            s["actors"][0].update(x=68, dir="left"); s["actors"].append({"id": own["id"], "x": 34, "y": 0, "dir": "right", "emotion": "surprised", "actions": []}); F.append(f"مشهد {i}: أضفت {own['id']} مع ظله")
            if re.search(r"(انفصل|يتجول|يبتعد|هرب)", t): s["actors"][0]["actions"] = [{"do": "walk", "to": 88}]
        # الأفعال المذكورة
        A = [a for a in s["actors"] if a["id"] in cast_in(s, C)] or s["actors"]
        if A:
            for d, v in VERB.items():
                K = {norm(x) for x in v.split()}; j = next((j for j, w in enumerate(ws) if (re.sub(r"^(و|ف)(?=\w{3})", "", norm(w)) in K or norm(w) in K) and not (j and norm(ws[j - 1]) in NEG)), None)
                if j is not None and (k := doer(ws, j)) and k not in {next((c["look"]["kind"] for c in C if c["id"] == a["id"]), "") for a in s["actors"]}:
                    if d == "run" and k != "crowd" and k != "bird" and inside and HEARD.search(re.split(r"\bثم\b", " ".join(ws[max(0, j - 5):j + 1]))[-1]) and not re.search(r"(رأى|شاهد|أبصر|يرى)", t):  # سُمع ولم يُرَ: صوت بلا صورة
                        s["sfx"] = s.get("sfx", []) + ([{"name": "gallop", "on": ws[j], "at": None}] if k in ("horse", "camel") and not any(x["name"] == "gallop" or x.get("find") for x in s.get("sfx", [])) else [])
                    elif d == "run" and k != "crowd" and k != "bird" and inside and re.search(r"الخارج|خارج|النافذة|الشارع|الطريق|المطر", t) and not s.get("outside"):  # يُرى من النافذة، ولا يدخل الغرفة
                        s["outside"] = {"kind": k, "on": ws[j]}; F.append(f"مشهد {i}: {ws[j + 1]} يمر خلف النافذة")
                        for a in s["actors"]:
                            if 10 < a["x"] < 48: a["x"] = 60
                            a["actions"] = [z for z in a["actions"] if z["do"] not in TRAVEL] + [{"do": "look", "dir": "left", "on": ws[j], "emotion": "surprised", "for": 2.5}, {"do": "turn", "dir": "left", "on": ws[j]}]
                    continue
                if j is not None and not any(z["do"] in ({"run", "flee"} if d == "run" else {d, "walk", "enter"} if d == "walk" else {d}) for z in A[0]["actions"]): A[0]["actions"].append({"do": d, "on": ws[j], **({"to": 82 if A[0]["x"] < 50 else 18} if d in ("run", "walk", "sneak") else {})}); F.append(f"مشهد {i}: {A[0]['id']} ينفذ «{ws[j]}»")
        for a in s["actors"]:
            x = a["x"]; first = next((w for j, w in enumerate(ws) if not doer(ws, j) and (re.sub(r"^(و|ف)(?=\w{3})", "", norm(w)) in {norm(v) for v in VERB["run"].split()})), None)
            for z in a["actions"]:
                if z["do"] == "run" and first and not z.get("for"): z["on"] = first; z["for"] = 3.2; a["x"] = x = 8 if x < 50 else 92; z["to"] = 90 if x < 50 else 10
                if z["do"] in ("walk", "run", "flee", "dash", "sneak") and "to" in z:
                    if abs(z["to"] - x) < (30 if z["do"] not in ("walk", "sneak") else 6): z["to"] = 88 if x < 50 else 12  # من يركض يقطع مسافة
                    x = z["to"]
                if z.get("on") and not any(root(z["on"].split()[0]) == root(w) or norm(z["on"].split()[0]) in norm(w) for w in ws): z.pop("on")  # كلمة ليست في النص
    F += sensible(b); b["matched"] = 5; return b, F


HEARD = re.compile(r"(سمع|يسمع|سمعت|صوت|وقع حوافر)")
OLD = {"hats": {"tarboosh", "turban", "crown", "warrior"}, "outfits": {"armor"}}  # الثوب والغترة يُلبسان اليوم أيضاً، فلا يكفيان
OLDEN, MODERN = re.compile(r"(الخليفة|الأمير|الوالي|السلطان|الملك|ملك|الوزير|القاضي|جارية|الجارية|درهم|دراهم|دينار|دنانير|قديم الزمان|سالف|الفارس)"), re.compile(r"(هاتف|سيارة|حاسوب|كمبيوتر|تلفاز|إنترنت|مستشفى|مدرسة|قطار|مطار|كهرباء|هولوغرام|روبوت)")
DEEPER = {"palace": "hall", "alley": "souk", "room": "chamber"}
# مؤثر لا يذكره النص زينة تشتّت: من «الوعد الذي حمل السيف»
WHY = {"confetti": r"(احتف|عيد|فاز|فوز|نجح|نجاح|انتصر|نصر|عرس|زفاف|تخرج|مبروك|هدف|مليون|جائزة)", "petals": r"(زهر|زهور|ورد|وردة|بتل|ربيع|حديق|بستان|عرس|كرز)", "speedlines": r"(ركض|يركض|سرع|سريع|انطلق|اندفع|هرب|طار|قفز|سباق|لحق|ضرب|هجم|صاروخ|سيارة|قطار)", "lightleak": r"(تذكر|تذك|ذكر|ماض|حلم|طفولت|قديم)"}
SAYS = re.compile(r"(^|\s)(أنا|إنني|إني|سأ\S+|لن أ\S+|أرى|أريد|يا (أمي|أبي|ابني|بني|ولدي|صديقي|سيدي)|ابني|أمي|أبي|هل ت\S+)(\s|،|$)")


def forest(b):
    """غابة فيها كوخ: مكان واحد ثابت. الكوخ بابه في جداره، والنهر في الغابة نفسها."""
    S = [s for s in b["scenes"] if s["type"] == "story" and s["set"]["name"] == "forest"]
    if not any({p["name"] for p in s["props"]} & {"house", "door", "opendoor"} or re.search(r"(كوخ|حطاب|حطّاب)", s["narration"]) for s in S): return []
    for s in S:
        s["set"]["name"] = "riverside" if re.search(r"(نهر|جسر|ضفة|جدول)", s["narration"]) else "glade"
        s["props"] = [p for p in s["props"] if p["name"] not in ("house", "door", "opendoor", "tree", "rock", "fence", "bridge")]
        if s["set"]["name"] == "glade": s.setdefault("stock", {}).setdefault("door", {"a": 1})
    return ["الغابة: فسحة واحدة بكوخها وصخرتها وأشجارها في كل المشاهد"]


NEWS = re.compile(r"(عاجل|خبر|أخبار|الأخبار|نشرة|صحيفة|صحف|جريدة|إذاعة|تلفاز|تلفزيون|مذيع|أعلن|إعلان)")
PHONE = re.compile(r"(هاتف|هواتف|رسالة|رسائل|إشعار|اشعار|جوال|موبايل|محمول|واتساب|تطبيق|منشور|تعليق|دردشة)")
def overlays(b):
    """الدائرة والتجميد والشريط والهاتف: لسبب في النص، ومرات قليلة حتى تبقى مؤثرة."""
    F, n = [], {"circle": 0, "freeze": 0, "ticker": 0}; most = {"circle": 2, "freeze": 1 + len(b["scenes"]) // 14, "ticker": 1}; C = b["characters"]; al = " ".join(s["narration"] for s in b["scenes"]); old = bool(OLDEN.search(al) or any(c["look"].get("hat") in OLD["hats"] for c in C)) and not MODERN.search(al)
    for i, s in enumerate(b["scenes"], 1):
        t = s["narration"]
        for k, why in (("ticker", old or not NEWS.search(t)), ("circle", s["type"] in ("evidence", "map", "hero", "phone", "title", "quote", "beforeafter", "countdown", "kinetic")), ("freeze", s["type"] in ("evidence", "map", "hero", "phone", "title", "quote", "list", "beforeafter", "countdown", "kinetic"))):
            if s.get(k) and (why or n[k] >= most[k]): s.pop(k); F.append(f"مشهد {i}: {({'ticker': 'شريط الأخبار', 'circle': 'الدائرة', 'freeze': 'تجميد اللقطة'})[k]} بلا سبب أو تكرر، حذفته")
            elif s.get(k): n[k] += 1
        if s["type"] == "phone" and (old or not PHONE.search(t)): s["type"] = "list"; s["items"] = [x["text"] for x in s["items"]]; s["text"] = ""; F.append(f"مشهد {i}: لا هاتف في هذه القصة، صار قائمة")
    return F


def sensible(b):
    """منطق المشهد: السماء والمكان ورد الفعل تتبع ما يقوله النص. من أخطاء فيديوهات سابقة أصلحناها."""
    F = []; C = b["characters"]; old = any(c["look"].get("hat") in OLD["hats"] or c["look"].get("outfit") in OLD["outfits"] for c in C if c["look"].get("kind", "human") == "human") or bool(OLDEN.search(" ".join(s["narration"] for s in b["scenes"]))); old = old and not MODERN.search(" ".join(s["narration"] for s in b["scenes"])); pics = b.get("style") in ("stars", "history", "documentary", "noir", "silhouette", "chalk", "pixel", "hologram", "blueprint", "rubber", "neon", "comic")
    if old:
        for c in C:  # خوذة الحارس القديم خوذة فارس لا خوذة فضاء
            if c["look"].get("hat") == "helmet" and c["look"].get("outfit") != "space": c["look"]["hat"] = "warrior"; F.append(f"{c['name']}: خوذة فارس")
    F += overlays(b)
    if not pics: F += forest(b)
    for i, s in enumerate(b["scenes"], 1):
        if s["type"] != "story": continue
        t = s["narration"]; n = s["set"]["name"]; fx = s.get("fx") or []
        name = lambda f: f if isinstance(f, str) else f["name"]; fast = any(z["do"] in ("run", "flee", "dash", "punch", "kick", "power", "dodge", "jump") for a in s["actors"] for z in a["actions"])
        if bad := [name(f) for f in fx if name(f) in WHY and not re.search(WHY[name(f)], t) and not (name(f) == "speedlines" and fast)]: fx = s["fx"] = [f for f in fx if name(f) not in bad]; F.append(f"مشهد {i}: مؤثر بلا سبب حُذف ({'، '.join(bad)})")
        for a in s["actors"]:  # من يدخل يأتي من جهته، ولا يخترق من يقف في الغرفة
            for z in a["actions"]:
                near = "right" if a["x"] > 50 else "left"
                if z["do"] == "enter" and z.get("from") != near and any((o["x"] < a["x"]) == (near == "right") for o in s["actors"] if o is not a): z["from"] = near; F.append(f"مشهد {i}: {a['id']} يدخل من الجهة الأقرب إليه")
        if s.get("speaker") == "narrator" and SAYS.search(t) and len(who := [a["id"] for a in s["actors"] if any(z["do"] in ("talk", "explain") for z in a["actions"])]) == 1 and not any(c["name"].split()[0] in t for c in C if c["id"] == who[0] and c["name"] and not t.startswith("أنا")): s["speaker"] = who[0]; F.append(f"مشهد {i}: الكلام بصوت صاحبه")
        if old and not pics and n in DEEPER: s["set"]["name"] = DEEPER[n]; F.append(f"مشهد {i}: مكان ثابت من زمن القصة")
        if s["set"]["name"] in ("souk", "alley", "village") and not pics and re.search(r"(فرن|خباز|مخبز|رغيف)", " ".join(x["narration"] for x in b["scenes"])) and not MODERN.search(t):  # الفرن مبني في جدار مخبزه، لا وسط الطريق
            P9 = {p["name"] for p in s["props"]}
            if P9 & {"oven", "coldoven", "bread"} or re.search(r"(فرن|خباز|مخبز|رغيف)", t):
                s["set"]["name"] = "bakery"; s.setdefault("stock", {}); s["stock"].setdefault("lit", {"a": 0 if "coldoven" in P9 else 1}); s["stock"].setdefault("loaves", {"a": 10}); s["props"] = [p for p in s["props"] if p["name"] not in ("oven", "coldoven", "bread", "door", "opendoor", "table")]; F.append(f"مشهد {i}: الفرن في جدار المخبز")
        if s["set"]["name"] in ("souk", "alley", "village") and not pics and (old or s["set"]["name"] == "souk") and "ثلج" in (T9 := " ".join(x["narration"] for x in b["scenes"])) and re.search(r"(بائع|باع|يبيع|بيع|درهم|دكان|رطل|أرطال)", T9):
            s["set"]["name"] = "iceshop"; s.setdefault("stock", {}).setdefault("blocks", {"a": 5}); s["props"] = [p for p in s["props"] if p["name"] not in ("table", "door", "opendoor", "chest", "box")]; F.append(f"مشهد {i}: دكان الثلج مكان ثابت")
        if "rain" in fx and re.search(r"(نجوم|النجم|القمر)", t) and not re.search(r"(مطر|ممطر|غيم|غيوم|عاصف)", t): s["fx"] = [f for f in fx if f != "rain"]; F.append(f"مشهد {i}: سماء صافية، فالنجوم لا تُرى مع المطر")
        if re.search(r"(ممطر|تحت المطر|هطل|يهطل|المطر)", t) and not {"rain", "snow"} & set(s["fx"]): s["fx"] = s["fx"] + ["rain"]; F.append(f"مشهد {i}: مطر كما في النص")
        if (m := re.search(r"(طرقاً|طرقا|طرق|طرقات|يطرق|دقّ|طُرق)\S*\s+(على\s+)?(ال)?باب", t)) and s["set"]["name"] in INSIDE:  # من سمع طرقاً ينتبه إلى الباب
            if not any(x["name"] == "knock" for x in s.get("sfx", [])): s["sfx"] = s.get("sfx", []) + [{"name": "knock", "on": m[1], "at": None}]
            if not any(p["name"] in ("door", "opendoor") for p in s["props"]): s["props"].append({"name": "door", "x": 86, "y": 0, "scale": 1, "on": ""})
            for a in s["actors"][:1]:
                if not any(z["do"] in ("look", "turn", "walk", "run") for z in a["actions"]): a["actions"].append({"do": "look", "dir": "right", "on": m[1], "emotion": "surprised", "for": 3}); F.append(f"مشهد {i}: {a['id']} ينتبه إلى الباب")
    S = [s for s in b["scenes"] if s["type"] == "story"]
    for a, z in zip(S, S[1:]):  # المطر لا ينقطع بين جملتين في المكان نفسه، والباب يبقى في جداره
        if a["set"] == z["set"] and z["set"]["name"] in ("souk", "chamber", "hall", "terrace", "bakery", "iceshop", "cottage"):
            if "rain" in a["fx"] and "rain" not in z["fx"]: z["fx"] = z["fx"] + ["rain"]
            if (d := next((p for p in a["props"] if p["name"] in ("door", "opendoor") and a["set"]["name"] == "chamber"), None)) and not any(p["name"] in ("door", "opendoor") for p in z["props"]): z["props"].append({**d, "on": ""})
    for a, z in zip(S[::-1][1:], S[::-1]):
        if a["set"] == z["set"] and a["set"]["name"] == "chamber" and (d := next((p for p in z["props"] if p["name"] in ("door", "opendoor")), None)) and not any(p["name"] in ("door", "opendoor") for p in a["props"]): a["props"].append({**d, "name": "door", "on": ""})
    return F


TRAVEL = ("run", "flee", "dash", "walk", "sneak", "enter", "exit")


def cuts(s, dur, stops, wide=False):
    """قواعد المونتاج: كل قطع له سبب. المتكلم أولاً، ثم من يسمعه، ثم الشيء المذكور. لا لقطة خاطفة ولا قفزة بين لقطتين متشابهتين."""
    cam = s["camera"]
    if s["type"] != "story": return cam
    ids = [a["id"] for a in s["actors"]]; sp = s.get("speaker") if s.get("speaker") in ids else None
    have = [p["name"] for p in s["props"]]; look = [n if n in have else next((h for h in have if h.endswith(n)), None) for n, _, _ in things(s) if n not in ("rails", "lake", "bridge")]; look = [n for n in dict.fromkeys(look) if n]  # الفرن المذكور قد يكون «فرناً مطفأً» أو «فرناً عليه عش»
    blow = next(((a, z) for a in s["actors"] for z in a["actions"] if z["do"] in ("punch", "kick", "power")), None)
    if blow and len(cam) < 3 and dur > 2.6 and (hit := blow[1]["a"] + (.4 if blow[1]["do"] != "power" else .9)) < dur - .5:  # هدوء، وجه، قبضة، ضربة، ثم أثرها
        me = blow[0]["id"]; other = next((i for i in ids if i != me), me); q = [{"a": 0, "shot": "wide", "move": "push"}]
        if hit > 1.7: q += [{"a": round(hit - 1.05, 3), "shot": "close", "target": other, "move": "push", "cut": True}]
        if hit > .9: q += [{"a": round(hit - .5, 3), "shot": "extreme", "target": me, "move": "crash", "cut": True}]
        q += [{"a": round(hit - .08, 3), "shot": "medium", "target": me, "move": "dutch", "cut": True}]
        if dur - hit > 1.4: q += [{"a": round(hit + .85, 3), "shot": "close", "target": other, "move": "handheld", "cut": True}]
        if dur - hit > 2.8: q += [{"a": round(hit + 1.75, 3), "shot": "wide", "move": "pull", "cut": True}]
        q[0]["a"] = 0; return q
    hot = any(z["do"] in ("punch", "kick", "power", "dodge") for a in s["actors"] for z in a["actions"]) or bool({"impact", "shockwave", "debris"} & {f if isinstance(f, str) else f["name"] for f in s.get("fx") or []})
    going = {a["id"]: [(z["a"], z.get("b") or z["a"] + 2) for z in a["actions"] if z["do"] in TRAVEL] for a in s["actors"]}; moving = any(going.values()) or any("to" in p for p in s["props"]); shock = {a["id"] for a in s["actors"] if a.get("emotion") in ("surprised", "scared", "angry")}
    key = lambda c: (c.get("shot"), c.get("target"), c.get("prop")); C = []
    for c in sorted(cam, key=lambda c: c["a"]):
        m = c.get("move", "still"); c = dict(c)
        if m == "still" or (not hot and (m in ("orbit", "dutch", "handheld") or (m == "crash" and c.get("target") not in shock) or (m in ("pan_left", "pan_right") and not (moving or not ids)))): m = "pull" if len(C) % 3 == 2 else "push"
        c["move"] = m
        if C and (c["a"] - C[-1]["a"] < 1.5 and not hot or key(c) == key(C[-1])): continue
        if C: c["cut"] = True
        C.append(c)
    while len(C) > 1 and dur - C[-1]["a"] < 1.4 and not hot: C.pop()
    C[0]["a"] = 0
    if s.get("calm"): return C
    who = sp or max(s["actors"], key=lambda a: len(a["actions"]))["id"] if ids else None; other = next((i for i in ids if i != who), None); seq = []
    if sp: seq = [{"shot": "medium", "target": sp}, {"shot": "close", "target": sp}] + ([{"shot": "close", "target": other}] if other and dur > 7 else [])
    else:
        seq = [{"shot": "close", "prop": n} for n in look[-1:]] + ([{"shot": "medium", "target": who}] if who else []) + ([{"shot": "close", "target": who}] if who else []) + ([{"shot": "medium", "target": other}] if other else []) + [{"shot": "wide", "target": None}]
        if len(seq) == 1: seq = [{"shot": "medium", "target": None}, {"shot": "wide", "target": None}]
    out, k = [], 0; edge = [c["a"] for c in C] + [dur]
    for j, c in enumerate(C):
        out.append(c); cur, z = c["a"], edge[j + 1]
        while z - cur > 5.6:
            x = min([t for t in stops if cur + 2.4 <= t <= min(cur + 5, z - 2)] or [cur + min(4.2, (z - cur) / 2)], key=lambda t: abs(t - cur - 3.8)); q = None
            for _ in seq:
                q = seq[k % len(seq)]; k += 1
                if key({"target": None, **q}) != key({"target": None, **out[-1]}) and not (q["shot"] != "wide" and any(u <= x + .4 < v for u, v in going.get(q.get("target"), []))): break
            else: q = {"shot": "wide", "target": None}
            if key({"target": None, **q}) == key({"target": None, **out[-1]}): break
            out.append({**q, "move": "pull" if q["shot"] == "wide" else "push", "a": round(x, 3), "cut": True}); cur = x
    return out
