"""المخرج: بحث ← فكرة ← سيناريو ← ناقد ← لوحة مشاهد ← حزمة نشر. وله بديل يعمل بلا ذكاء اصطناعي."""
from __future__ import annotations
import json, re, zlib
from . import board, channel, config, llm, match, net, skills, voices
from .net import ApiError
from .voice import norm, words_of

DIALECT = {"msa": "العربية الفصحى المبسطة", "iraqi": "اللهجة العراقية", "gulf": "اللهجة الخليجية", "egyptian": "اللهجة المصرية", "levantine": "اللهجة الشامية"}
WHO = """أنت مخرج وكاتب أفلام قصيرة لقناة يوتيوب عربية. تتخصص في شيء واحد: فيديوهات فيها فكرة وقصة، كرتون وأنمي وسينما، تُرسم شخصياتها وتتحرك.
قواعد لا تُكسر: فكرة أصلية، لا تقليد لشخصيات أو أعمال معروفة، لا أرقام أو حقائق غير مؤكدة، لا اقتباسات مختلقة لأشخاص حقيقيين، لا نصائح صحية أو مالية أو قانونية بصفة خبير، محتوى يصلح للعائلة. عند طلب JSON لا تكتب شيئاً خارجه."""


def wiki(q, lang="ar"):
    try:
        r = net.call("GET", f"https://{lang}.wikipedia.org/w/api.php", "ويكيبيديا", tries=2, timeout=20, params={"action": "query", "format": "json", "generator": "search", "gsrsearch": q[:150], "gsrlimit": 2, "prop": "extracts|info", "inprop": "url", "exintro": 1, "explaintext": 1, "exlimit": 2}).json()
        return [{"title": p["title"], "url": p.get("fullurl", ""), "text": p.get("extract", "")[:2200]} for p in (r.get("query") or {}).get("pages", {}).values() if p.get("extract")]
    except (ApiError, ValueError, KeyError): return []


def pace(br):
    """كلمة في الثانية بحسب الصوت المستعمل، وتُصحح من قياس فيديوهاتك السابقة."""
    e = br.get("voice", "auto"); e = config.settings()["voice"]["engine"] if e == "auto" else e; e = (voices.chain(br.get("voiceName") or config.settings()["voice"]["name"], e if e in voices.ORDER else "auto") or ["edge"])[0]
    try: v = float((config.read_json(config.DATA / "pace.json") or {}).get(e) or 0)
    except (TypeError, ValueError): v = 0
    return min(2.4, max(1.0, v)) if v else {"gemini": 1.5, "edge": 1.85}.get(e, 1.65)


def _head(br, extra=""):
    ch = config.settings()["channel"]; n = br["seconds"]
    return f"""القناة: {ch['name']} — {ch['topic']}. الجمهور: {ch['audience']}.
الموضوع المطلوب: {br['topic']}
المدة: {n} ثانية تقريباً، أي نحو {int(n * pace(br))} كلمة منطوقة. المقاس: {br['aspect']}. اللغة: {DIALECT.get(br['dialect'], DIALECT['msa'])}.
{'النمط البصري: ' + board.STYLES[br['style']] if br.get('style') in board.STYLES else 'اختر أنسب نمط بصري.'}
{('ملاحظات صاحب القناة: ' + br['notes']) if br.get('notes') else ''}
{extra}"""


def research(br, log):
    try: q = llm.ask(WHO, _head(br) + '\nهل يحتاج هذا الموضوع حقائق؟ أعد JSON: {"needs_facts":true,"queries":[{"q":"عبارة بحث","lang":"ar|en"}]} بأربع عبارات كحد أقصى. القصة الخيالية البحتة لا تحتاج.', js=True, temp=.3, light=True, log=log, check=lambda j: None if isinstance(j, dict) else (_ for _ in ()).throw(ValueError("أعد كائناً")))
    except ApiError: raise
    if not q.get("needs_facts"): return []
    out, seen = [], set()
    for x in (q.get("queries") or [])[:4]:
        x = x if isinstance(x, dict) else {"q": str(x)}
        for p in wiki(str(x.get("q", "")), "en" if x.get("lang") == "en" else "ar"):
            if p["url"] not in seen: seen.add(p["url"]); out.append(p)
    log(f"مصادر: {len(out)} صفحة" if out else "لم أجد مصادر؛ سأتجنب الأرقام غير المؤكدة"); return out[:7]


def _src(src): return "\n\n".join(f"[{i + 1}] {s['title']} ({s['url']})\n{s['text']}" for i, s in enumerate(src))


def concept(br, src, mats, log):
    g, used = skills.context("concept", _about(br, mats), br.get("skills")); g += lessons(); past = channel.past()
    def chk(j):
        c = [x for x in j.get("concepts", []) if isinstance(x, dict) and x.get("title") and x.get("hook")]
        if len(c) < 2: raise ValueError("أريد concepts فيها ثلاث أفكار، لكل منها title و hook و angle و world و style و score")
        return {"concepts": c[:3], "best": min(int(board.num(j.get("best"), 0, 2, 0)), len(c[:3]) - 1)}
    r = llm.ask(WHO + "\n\n" + g, _head(br, f"مواد مرفقة من صاحب القناة:\n{mats}\n\nمصادر موثوقة:\n{_src(src)}\n\nحلقات سابقة يجب ألا تكرر فكرتها أو عالمها:\n{past}") + '\nاقترح ثلاث أفكار مختلفة فعلاً. لكل فكرة سؤال مفتوح يبقي المشاهد، ومنعطف قرب النهاية، وعالم بصري واحد. أعد JSON: {"concepts":[{"title":"","hook":"أول جملة منطوقة","angle":"زاوية التناول","twist":"المنعطف","world":"العالم البصري","style":"","why":"لماذا تنجح","score":8}],"best":0}', js=True, log=log, check=chk)
    _used("الفكرة", used, log)
    return r


def _about(br, mats="", con=None):
    """وصف مختصر للفيديو تُختار به المهارات."""
    c = con or {}; st = br.get("style") or c.get("style") or ""
    return " ".join(str(x) for x in (br["topic"], br.get("notes") or "", c.get("title", ""), c.get("angle", ""), c.get("world", ""), st, board.STYLES.get(st, ""), "فيديو مرفق" if 'النوع="video"' in (mats or "") else ""))


def _used(stage, used, log):
    if used: log(f"مهارات {stage}: " + "، ".join(u.split(" — ")[0] for u in used))


def lessons():
    """ما طلبت أنت إصلاحه في فيديوهات سابقة، حتى لا يتكرر الخطأ."""
    L = channel.lessons(); return "\n\n# دروس من طلبات صاحب القناة السابقة، التزم بها حين تنطبق\n" + "\n".join("- " + x for x in L) if L else ""


def guide(name): f = skills.BUILTIN / f"{name}.md"; return f.read_text("utf8") if f.exists() else ""


def style_note(style):
    """الجزء الخاص بهذا الأسلوب من دليل الأساليب."""
    m = re.search(rf"(?ms)^## {re.escape(style or '-')}\b.*?(?=^## |\Z)", guide("styles")); return "\n\n# كيف يُخرج هذا الأسلوب\n" + m[0] if m else ""


def script(br, con, src, mats, log):
    g, used = skills.context("script", _about(br, mats, con), br.get("skills")); _used("السيناريو", used, log); g += "\n\n" + guide("documentary") if (br.get("style") or con.get("style")) == "documentary" else ""; lo = int(br["seconds"] * pace(br) * .85)
    def chk(j):
        S = [x for x in j.get("lines", []) if isinstance(x, dict) and board.text(x.get("say"))]
        n = sum(len(words_of(x["say"])) for x in S); j["lines"] = S
        if len(S) < 3: raise ValueError("أريد lines فيها ثلاثة أسطر على الأقل")
        if n < lo: raise llm.Weak(f"النص {n} كلمة فقط؛ المطلوب بين {lo} و{int(lo * 1.4)} كلمة موزعة على جمل", j)
        return j
    j = llm.ask(WHO + "\n\n" + g, _head(br, f"الفكرة المختارة: {json.dumps(con, ensure_ascii=False)}\n\nمصادر (لا تذكر حقيقة إلا منها أو مما هو مستقر ومعروف):\n{_src(src)}\n\nمواد مرفقة:\n{mats}") + '\nاكتب السيناريو. كل سطر جملة واحدة من 6 إلى 16 كلمة، فيها شيء واحد يُرى. أول سطر أقل من 12 كلمة وفيه الشخصية أو الشيء الأهم. اكتب بأشياء وأفعال تُرسم، لا بأفكار مجردة مثل «الزمن سجن». أعد JSON: {"title":"","characters":[{"id":"","name":"","who":"وصف"}],"lines":[{"speaker":"narrator|id","say":"","see":"المكان بالضبط، ومن فيه، وماذا يفعل، والشيء المهم الذي يظهر"}],"facts":[{"claim":"","source":1}]}', js=True, log=log, check=chk)
    g, used = skills.context("critic", _about(br, mats, con), br.get("skills")); _used("النقد", used, log)
    try:
        k = llm.ask(WHO + "\nأنت الآن ناقد صارم.\n" + g, f"{_head(br)}\nالسيناريو:\n{json.dumps(j, ensure_ascii=False)}\n\nالمصادر:\n{_src(src)}\n\nأصلح: افتتاحية ضعيفة، تكرار، حشو، حقيقة بلا مصدر، لغة مترجمة، نهاية بلا جواب. أعد السيناريو كاملاً محسّناً بالصيغة نفسها، وأضف \"notes\":[\"ما غيّرته\"].", js=True, temp=.5, log=log, check=chk)
        for n in (k.get("notes") or [])[:4]: log(f"الناقد: {board.text(n)}")
        j = {**j, **{x: y for x, y in k.items() if y}}
    except ApiError as e: log(f"تخطيت الناقد: {e}")
    return j


def storyboard(br, con, scr, mats, log, tick=None):
    docu = (br.get("style") or con.get("style")) == "documentary"; g, used = skills.context("board", _about(br, mats, con), br.get("skills"), 7500); _used("المشاهد", used, log); g += lessons(); L, out, cast = scr["lines"], [], []
    if docu: g += "\n\n" + guide("documentary")
    g += style_note(br.get("style") or con.get("style"))
    batch = [L[i:i + 5] for i in range(0, len(L), 5)]; meta = {}
    for n, part in enumerate(batch):
        log(f"أوزّع المشاهد: الجزء {n + 1} من {len(batch)}")
        if tick: tick(f"أوزّع المشاهد والحركة {n + 1}/{len(batch)}", .62 + .26 * n / len(batch))
        def chk(j, part=part, n=n):
            if n and cast: j["characters"] = cast
            b, fx = board.clean(j, style=br.get("style") or None); said = {norm(w) for s in b["scenes"] for w in words_of(s["narration"])}; want = [norm(w) for x in part for w in words_of(x["say"])]; miss = [w for w in want if w not in said]
            if len(miss) > len(want) * .25: raise ValueError(f"أسقطت جزءاً من النص المنطوق. انقل كل الجمل حرفياً إلى narration. كلمات ناقصة: {' '.join(miss[:15])}")
            own = set(want); keep = [s for s in b["scenes"] if not words_of(s["narration"]) or sum(norm(w) in own for w in words_of(s["narration"])) >= .6 * len(words_of(s["narration"]))]
            if keep: b["scenes"] = keep  # لا تتكرر جمل من جزء آخر
            for s in b["scenes"]:  # وصف الكاتب لما يُرى يبقى مع مشهده
                w9 = {norm(w) for w in words_of(s["narration"])}; ln = max(part, key=lambda x: len(w9 & {norm(w) for w in words_of(x["say"])}))
                if w9 and board.text(ln.get("see")): s["see"] = board.text(ln["see"], 300)
            lost = match.gaps(b); b2, done = match.fit(b); fx = fx + done; b.update(b2)
            nt = [x for x in board.review(b) if "حركة" in x or "بطاقات" in x or "المكان" in x]
            b["_fix"] = fx
            nt += match.gaps(b) + (lost if len(lost) > max(2, len(b["scenes"]) * .5) else [])
            if nt: raise llm.Weak("؛ ".join(nt[:8]), b)
            return b
        b = None
        try:
            b = llm.ask(WHO + "\n\n" + g, f"""حوّل هذا الجزء ({n + 1} من {len(batch)}) إلى لوحة مشاهد. النمط: {br.get('style') or con.get('style')}. المقاس: {br['aspect']}. العالم البصري: {con.get('world')}.
الشخصيات في السيناريو: {json.dumps(scr.get('characters', []), ensure_ascii=False)}
{('استعمل هذه الشخصيات بالضبط: ' + json.dumps(cast, ensure_ascii=False)) if cast else 'صمّم الشخصيات بأشكال وألوان متباينة.'}
{('آخر مشهد قبل هذا الجزء: ' + json.dumps(out[-1], ensure_ascii=False)[:900]) if out else 'هذا أول الفيديو: أول إطار يُظهر الموضوع وهو يتحرك.'}
النص (انقله حرفياً إلى narration، ويمكن قسم السطر على مشهدين):
{json.dumps(part, ensure_ascii=False)}
ملفات مرفوعة يمكن عرضها بوضع "media":"المعرف" في مشهد image أو clip:
{mats[:3000]}

قواعد الإخراج: x من 0 (يسار) إلى 100 (يمين). اترك 22 على الأقل بين الشخصيات. كل شخصية تفعل شيئاً يخدم الجملة، والحركة تبدأ عند كلمتها عبر "on". لقطة واحدة إلى ثلاث في المشهد وكاميرا هادئة. {"نحو نصف المشاهد story، والباقي newspaper و closeup و image أرشيفية و title زمني." if docu else "ثلاثة أرباع المشاهد story."} البطاقات (number, chart, timeline, compare, list) عندما تشرح الجملة رقماً أو مقارنة فقط. لا تكتب نصاً إنجليزياً على الشاشة.
المطابقة أهم قاعدة: قبل كل مشهد اسأل: ما المكان والشيء والفعل في هذه الجملة؟ ثم ضعها كلها. «وقف أمام مرآته» = set room + props mirror + الشخصية بجانبها. «ابتلع النفق القطار» = props tunnel و train مع to:150 و rails. ممنوع وضع أداة بديلة لا تعنيها الجملة، مثل lamp مكان ضوء قطار.
إن كان الشيء الأساسي في الجملة غير موجود في props، فاجعل المشهد {{"type":"image"}} وصفه في image.prompt بالإنجليزية بدقة. الظل الذي يتحرك شخصية kind فيها shadow. الركض يقطع مسافة: to بعيد عن x بأربعين على الأقل.
المكان: ما دامت القصة في المكان نفسه فأبقِ set.name نفسه، وغيّر اللقطة لا المكان. كل ما يذكره النص يجب أن يُرى: إن سقط شيء فضعه في props مع drop:true، وإن تراجع أحد فاستعمل dodge، وإن حمل شيئاً فاستعمل carry.
المنعطف يُرى ولا يُقال فقط: للذكرى أو المستقبل أو الطيف أضف الشخصية نفسها بمعرّف ثانٍ (مثل layla_future) مع ghost:true مقابل الأصل.
الكلام المباشر مثل «تراجعي!» اجعله مشهداً مستقلاً speaker فيه صاحب الصوت. image.prompt يصف مكاناً خالياً فقط: بلا أشخاص ولا وجوه ولا الأدوات الموجودة في props.
أعد JSON بهذه المفردات فقط:
{board.SCHEMA}{_pixels(br.get('style') or con.get('style'))}""", js=True, temp=.7, log=log, check=chk, total=300)
        except ApiError as e:
            if n == 0 and not out: raise
            log(f"الجزء {n + 1}: {e} — أكملته بالمخرج الداخلي"); b = offline({**br, "script": " ".join(x["say"] for x in part)}, cast)
        cast = cast or b["characters"]; meta = meta or b; out += b["scenes"]
        for f in b.pop("_fix", [])[:5]: log("أصلحت: " + f)
    return {"matched": 2, "title": board.text(scr.get("title"), 90) or con["title"], "style": meta["style"], "music": meta["music"], "characters": cast, "scenes": out, "facts": scr.get("facts", [])}


def _pixels(style=""):
    """أسماء مؤثرات pixelfx المثبتة، ليختار منها المخرج."""
    d = config.SKILLS / "pixelfx" / "src" / "fx"
    if style != "pixel" or not skills.enabled("pixelfx") or not d.is_dir(): return ""
    n = sorted(f"{p.parent.name}/{p.stem}" for p in d.glob("*/*.js"))[:260]
    return f'\nويمكن لمشهد واحد أو اثنين إضافة مؤثر بكسل "pixel":["اسم"] إذا ناسب النمط، من: {", ".join(n)}' if n else ""


def pack(b, br, src, log):
    say = " ".join(s["narration"] for s in b["scenes"])
    def chk(j):
        t = [board.text(x, 95) for x in j.get("titles", []) if board.text(x)]
        if len(t) < 3: raise ValueError("أريد titles فيها 5 عناوين")
        th = j.get("thumbnail") or {}; return {"titles": t[:5], "description": str(j.get("description", ""))[:2500], "tags": [board.text(x, 30) for x in j.get("tags", [])][:15], "hashtags": [("#" + board.text(x, 28).lstrip("#").replace(" ", "_")) for x in j.get("hashtags", [])][:3], "comment": board.text(j.get("comment"), 300), "thumb_text": [board.text(x, 26) for x in (th.get("texts") or []) if board.text(x)][:2], "thumb_scene": int(board.num(th.get("scene"), 1, len(b["scenes"]), 1)) - 1}
    try: return llm.ask(WHO, _head(br) + f'\nالنص الكامل:\n{say[:6000]}\n\nأعد حزمة نشر JSON: {{"titles":["5 عناوين صادقة أقل من 60 حرفاً"],"description":"أول سطرين يشدّان ثم ملخص","tags":[],"hashtags":["3"],"comment":"سؤال للتثبيت","thumbnail":{{"texts":["كلمتان إلى أربع"],"scene":1}}}}', js=True, light=True, log=log, check=chk)
    except ApiError as e: log(f"حزمة النشر بالطريقة البسيطة: {e}"); return simple_pack(b)


def simple_pack(b):
    w = [x for x in words_of(" ".join(s["narration"] for s in b["scenes"]))]; f = {}
    for x in w:
        n = re.sub(r"[^\w]", "", x)
        if len(norm(x)) > 4: f[n] = f.get(n, 0) + 1
    top = sorted(f, key=lambda k: -f[k])[:10]; first = b["scenes"][0]["narration"]
    return {"titles": list(dict.fromkeys(t for t in (b["title"], first[:60] if len(first) <= 60 else "", f"قصة {b['title']}", f"{b['title']}: ما الذي لا تعرفه؟") if t)), "description": first, "tags": top, "hashtags": ["#" + t for t in top[:3]], "comment": "ما رأيك؟ اكتب جوابك هنا.", "thumb_text": [" ".join(words_of(b["title"])[:4])], "thumb_scene": next((i for i, s in enumerate(b["scenes"]) if s["type"] == "story" and s.get("actors")), 0)}


# ---------- المخرج الداخلي: يفهم النص بالكلمات المفتاحية
KW_SET = [("space", "فضاء كوكب مريخ قمر نجوم مجرة رائد"), ("sea", "بحر محيط سفينة موج"), ("underwater", "أعماق غواص سمك"), ("shore", "شاطئ ساحل"), ("desert", "صحراء رمال قافلة بدو"), ("forest", "غابة أشجار شجر"), ("mountains", "جبل جبال قمة وادي"), ("snow", "ثلج جليد شتاء"), ("cave", "كهف مغارة نفق"), ("palace", "قصر ملك سلطان أمير عرش"), ("library", "كتاب كتب مكتبة مخطوطة"), ("lab", "مختبر تجربة عالم علماء اختراع"), ("classroom", "مدرسة صف معلم درس طلاب"), ("office", "شركة مكتب عمل موظف"), ("spaceship", "مركبة"), ("room", "بيت غرفة باب نافذة سرير نام"), ("village", "قرية سوق بغداد مدينة_قديمة قديم الزمان"), ("city", "مدينة شارع سيارة ناس")]
KW_ACT = [("run", "ركض هرب جرى أسرع"), ("walk", "مشى ذهب سار رحل وصل خرج دخل عاد"), ("think", "فكر سأل تساءل لماذا كيف ماذا حيرة"), ("scared", "خاف خوف رعب صرخ مرعب"), ("cheer", "فرح نجح انتصر فاز احتفل"), ("cry", "بكى حزن دموع مات"), ("read", "قرأ كتاب رسالة ورقة"), ("write", "كتب رسم"), ("sleep", "نام نوم حلم"), ("sit", "جلس قعد"), ("dig", "حفر دفن"), ("fight", "حارب قاتل معركة سيف"), ("point", "انظر هناك شاهد اكتشف وجد"), ("jump", "قفز"), ("raise", "ظلام مصباح ضوء فانوس"), ("laugh", "ضحك ضحكت"), ("sneak", "تسلل"), ("spin", "استدار"), ("sigh", "تنهد"), ("hug", "عانق احتضن"), ("dance", "رقص"), ("punch", "لكم"), ("kick", "ركل")]
KW_EMO = [("scared", "خوف خاف رعب مرعب صرخ"), ("sad", "حزن حزين بكى مات فقد"), ("happy", "فرح سعيد نجح ابتسم فاز"), ("angry", "غضب غاضب صرخ"), ("surprised", "فجأة مفاجأة دهشة صدمة"), ("curious", "لماذا كيف سأل فضول سر غريب"), ("determined", "قرر أصر عزم")]
KW_FX = [("rain", "مطر أمطار"), ("lightning", "برق رعد عاصفة"), ("snow", "ثلج"), ("fog", "ضباب غموض"), ("magic", "سحر سحري"), ("fireflies", "حلم"), ("embers", "نار حريق"), ("confetti", "احتفل فاز")]
KW_PROP = [("door", "باب"), ("chest", "كنز صندوق"), ("tree", "شجرة"), ("fire", "نار"), ("telescope", "تلسكوب نجوم"), ("clock", "ساعة وقت زمن"), ("rocket", "صاروخ"), ("boat", "سفينة قارب"), ("map", "خريطة"), ("key", "مفتاح"), ("lantern", "فانوس مصباح"), ("book", "كتاب"), ("bulb", "فكرة اختراع"), ("crown", "تاج"), ("coin", "مال ذهب نقود"), ("phone", "هاتف"), ("well", "بئر"), ("tent", "خيمة")]
KW_TIME = [("night", "ليل ليلة ظلام مظلمة مظلم نام قمر نجوم مساء"), ("dusk", "غروب"), ("dawn", "فجر صباح شروق"), ("storm", "عاصفة")]
KW_SFX = [("knock", "طرق طرقات"), ("door", "فتح_الباب باب"), ("thunder", "رعد"), ("hit", "فجأة سقط انفجار"), ("heartbeat", "قلب خوف"), ("bell", "جرس"), ("magic", "سحر"), ("roar", "زأر وحش"), ("splash", "ماء غرق"), ("riser", "لكن")]
_st = lambda w: re.sub(r"^(و|ف)?(ب|ل|ك)?(ال)?", "", w) if len(w) > 4 else w


def _hit(ws, table, many=False):
    N = [_st(norm(w)) for w in ws]; out = []
    for v, ks in table:
        K = {_st(norm(k)) for k in ks.replace("_", "").split()}
        for i, w in enumerate(N):
            if w in K or any(len(k) >= 3 and w.startswith(k) and len(w) - len(k) <= 2 for k in K): out.append((v, ws[i])); break
    return out if many else (out[0] if out else (None, None))


def offline(br, cast=None):
    """يحوّل نصاً مكتوباً إلى لوحة مشاهد متحركة بلا أي خدمة خارجية."""
    txt = re.sub(r"[ \t]+", " ", br.get("script") or "").strip()
    if len(words_of(txt)) < 5: raise ApiError("بلا مفتاح ذكاء أحتاج منك النص المنطوق كاملاً. اكتبه في خانة «نص جاهز»، أو أضف مفتاح Gemini المجاني", fatal=True)
    sent = [s.strip() for s in re.split(r"(?<=[.!؟?…])\s+|\n+", txt) if words_of(s)]; parts = []
    for s in sent:
        w = s.split()
        while len(w) > 24:
            c = max([i + 1 for i in range(8, 22) if re.search(r"[،؛:]$", w[i])] or [16]); parts.append(" ".join(w[:c])); w = w[c:]
        parts.append(" ".join(w))
    m = []
    for s in parts:  # الجمل القصيرة جداً تنضم إلى ما قبلها
        if m and len(words_of(s)) < 4 and len(words_of(m[-1])) < 14: m[-1] += " " + s
        else: m.append(s)
    seed = zlib.crc32(txt.encode()); pal = ["#5fa3c4", "#c7604f", "#5f9a6d", "#8a6fb8", "#d08a3f"]; fem = bool(re.search(r"\b(فتاة|بنت|امرأة|أميرة|جدة|أم)\b", txt))
    cast = cast or [{"id": "hero", "name": "البطل", "voice": "f" if fem else "m", "look": {"outfit": "dress" if fem else "shirt", "hairStyle": "long" if fem else "spiky", "lashes": fem, "top": pal[seed % 5], "scale": .8 if re.search(r"(طفل|صبي|ولد|فتاة|بنت)", txt) else 1}}, {"id": "elder", "name": "الحكيم", "look": {"outfit": "robe", "top": "#7a3b2a", "hat": "turban", "beard": "long", "hair": "#d8d4cc"}}]
    old = bool(re.search(r"(ألف سنة|قديم|القاهرة|بغداد|السلطان|الخليفة|قرون|القرن)", txt))
    if old and cast[0]["id"] == "hero" and not fem and cast[0]["look"].get("scale", 1) == 1: cast[0]["look"].update(outfit="robe", top="#8a4b3a", hat="turban", beard="short", hair="#2a1a20")
    sc, last, lt, hx, two = [], None, "day", 30, re.search(r"(قال|سأل|أجاب|صديق|رجل|شيخ|حكيم|معلم|ملك)", txt)
    for i, s in enumerate(m):
        w = words_of(s); name = _hit(w, KW_SET)[0] or last or ["village", "room", "city"][seed % 3]; name = {"city": "village", "office": "palace", "lab": "library"}.get(name, name) if old else name; tm = _hit(w, KW_TIME)[0] or (lt if name == last else "day" if i else lt); last, lt = name, tm; em = _hit(w, KW_EMO)[0] or ("curious" if "؟" in s else "neutral"); q = {"type": "story", "narration": s, "set": {"name": name, "time": tm}, "transition": ["fade", "cut", "iris", "wipe"][(seed + i) % 4] if i else "cut"}
        n = re.search(r"(?<![\d.])(\d[\d,]*(?:\.\d+)?)\s*(مليون|مليار|ألف|بالمئة|%|سنة|عام|كيلومتر|متر)?", s)
        if n and i and not (n[2] is None and len(n[1]) < 2): sc.append({"type": "number", "value": n[1].replace(",", ""), "suffix": " " + n[2] if n[2] and n[2] != "%" else n[2] or "", "year": n[2] is None and len(n[1]) == 4, "text": " ".join([x for x in s.split() if x not in (n[1], n[2])][:7]).strip("،. "), "narration": s, "set": {"name": name, "time": "night"}}); continue
        acts = [{"do": a, "on": o} for a, o in _hit(w, KW_ACT, True)[:2]]; to = 100 - hx if i % 2 else hx
        for a in acts:
            if a["do"] in ("walk", "run", "sneak"): a["to"] = 72 if hx < 50 else 28
        if not acts: acts = [[{"do": "walk", "to": 48 if hx < 50 else 52}, {"do": "look", "dir": "camera"}], [{"do": "talk"}], [{"do": "point"}], [{"do": "look", "dir": "up"}, {"do": "nod"}]][(seed + i) % 4]
        A = [{"id": "hero", "x": 8 if i == 0 else hx, "dir": "right" if hx < 50 else "left", "emotion": em, "actions": ([{"do": "walk", "to": 42, "for": 2}] if i == 0 else []) + acts}]; mv = next((a["to"] for a in acts if a.get("to")), 40 if i == 0 else hx); q["actors"] = A
        if two and i % 3 == 2: q["actors"].append({"id": "elder", "x": 78 if mv < 55 else 18, "dir": "left" if mv < 55 else "right", "actions": [{"do": "talk"}, {"do": "nod"}]})
        hx = max(20, min(80, mv)); pr = _hit(w, KW_PROP, True)[:2]; q["props"] = [{"name": p, "x": (88 if hx < 55 else 12) + (k * -14 if hx < 55 else k * 14), "on": o} for k, (p, o) in enumerate(pr)]; q["fx"] = [f for f, _ in _hit(w, KW_FX, True)[:2]] or [["dust"], ["godrays"], []][(i + seed) % 3] if tm != "night" else [f for f, _ in _hit(w, KW_FX, True)[:2]] or ["dust"]
        q["sfx"] = [{"name": f, "on": o} for f, o in _hit(w, KW_SFX, True)[:2]]; q["camera"] = [[{"shot": "wide", "move": "push"}], [{"shot": "medium", "target": "hero", "move": "still"}], [{"shot": "wide"}, {"shot": "close", "target": "hero", "at": .5}], [{"shot": "medium", "target": "hero", "move": "push"}]][i % 4]
        q["key"] = [max(w, key=lambda x: len(norm(x)))]; sc.append(q)
    if br.get("style") == "documentary" and len(sc) > 2:  # الجريدة تعلن الحدث، ثم لقطة قريبة على الدليل
        near = {"key": "key", "clock": "watch", "phone": "telephone", "scroll": "letter", "book": "letter", "chest": "lock", "door": "lock", "map": "letter"}
        for i, s in enumerate(sc[1:], 1):
            if s["type"] != "story": continue
            o = next((near[p["name"]] for p in s["props"] if p["name"] in near), None)
            if i == 1: sc[i] = {"type": "newspaper", "text": br.get("title") or " ".join(words_of(m[0])[:6]).strip("؟?!.،"), "narration": s["narration"], "object": o or "camera", "key": s["key"], "transition": "flash"}
            elif o and i % 2: sc[i] = {"type": "closeup", "object": o, "narration": s["narration"], "key": s["key"], "transition": "cut"}
    mood = "tense" if re.search(r"(خوف|رعب|مرعب|ظلام)", txt) else "happy" if re.search(r"(فرح|ضحك|نجح)", txt) else "oriental" if re.search(r"(بغداد|سلطان|قافلة|صحراء)", txt) else "wonder" if re.search(r"(فضاء|علم|اكتشف|نجوم)", txt) else "mystery"
    b, _ = board.clean({"title": br.get("title") or " ".join(words_of(m[0])[:6]).strip("؟?!.،"), "music": mood, "characters": cast, "scenes": sc}, style=br.get("style") or "cartoon"); return match.fit(b)[0]
