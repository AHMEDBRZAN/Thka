"""المخرج: بحث ← فكرة ← سيناريو ← ناقد ← لوحة مشاهد ← حزمة نشر. وله بديل يعمل بلا ذكاء اصطناعي."""
from __future__ import annotations
import json, re, zlib
from . import board, books, channel, config, council, faith, guides, llm, match, net, skills, voices
from .net import ApiError
from .voice import DIAC, norm, words_of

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
{('نوع النهاية الذي طلبه صاحب القناة: ' + ending(br)[1]) if ending(br) else ''}
{faith.RULE if faith.about(br) else ''}
{books.told(br['book']) if br.get('book') else ''}
{guide('iraqi') if br['dialect'] == 'iraqi' else ''}
{extra}"""


def research(br, log):
    if br.get("book"): b = br["book"]; log("القصة " + books.credit(b)); return [{"title": b["original"], "url": b["url"], "text": " ".join(b["events"])[:2200]}]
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
    g, used = skills.context("concept", _about(br, mats), br.get("skills")); g += "\n\n" + guide("craft") + stars(br) + lessons() + "\n\n" + tales() + stickman(br) + ("\n\n" + guide("book") if br.get("book") else ""); past = channel.past()
    def chk(j):
        c = [x for x in j.get("concepts", []) if isinstance(x, dict) and x.get("title") and x.get("hook")]
        thin = [x["title"] for x in c if len([k for k in PLOT if len(words_of(board.text(x.get(k), 300))) >= 2]) < len(PLOT)]
        if len(c) >= 2 and len(thin) == len(c): raise llm.Weak(f"الأفكار بلا حبكة كاملة. املأ في كل فكرة: {'، '.join(PLOT)}", {"concepts": c[:3], "best": min(int(board.num(j.get("best"), 0, 2, 0)), len(c[:3]) - 1)})
        if thin: k = c[min(int(board.num(j.get("best"), 0, 2, 0)), len(c) - 1)]; c = [x for x in c if x["title"] not in thin]; j = {**j, "best": c.index(k) if k in c else 0, "concepts": j["concepts"]}
        if len(c) < 1 or len(j.get("concepts", [])) < 2: raise ValueError("أريد concepts فيها ثلاث أفكار، لكل منها title و hook و angle و world و style و score")
        return {"concepts": c[:3], "best": min(int(board.num(j.get("best"), 0, 2, 0)), len(c[:3]) - 1)}
    r = llm.ask(WHO + "\n\n" + g, _head(br, f"مواد مرفقة من صاحب القناة:\n{mats}\n\nمصادر موثوقة:\n{_src(src)}\n\nحلقات سابقة يجب ألا تكرر فكرتها أو عالمها:\n{past}") + '\nاقترح ثلاث أفكار مختلفة فعلاً. لكل فكرة سؤال مفتوح يبقي المشاهد، ومنعطف قرب النهاية، وعالم بصري واحد. أعد JSON: {"concepts":[{"title":"","hook":"أول جملة منطوقة","angle":"زاوية التناول","want":"ماذا يريد البطل بالضبط، ولماذا الآن","obstacle":"ما يمنعه، وكيف يشتد","choice":"الاختيار الصعب عند الذروة","twist":"المنعطف الذي زُرع في البداية","ending":"ماذا يحدث في آخر مشهد بالضبط، جميلاً كان أو حزيناً","meaning":"معنى القصة في جملة","world":"العالم البصري","style":"","why":"لماذا تنجح","score":8}],"best":0}', js=True, role="director", log=log, check=chk)
    _used("الفكرة", used, log); C = r["concepts"]
    r["best"], V = council.choose(f"قناة قصص عربية تختار فكرة فيديو واحدة. الموضوع: {br['topic'][:600]}\nمعايير الحكم بالترتيب: قصة لها معنى ونهاية تجيب عن السؤال، منعطف زُرع من البداية، افتتاحية توقف الإصبع، جديدة لا تشبه الحلقات السابقة ({past[:500]}).", [json.dumps({k: c.get(k) for k in ("title", "hook", *PLOT, "twist", "world")}, ensure_ascii=False)[:1500] for c in C], log, best=r["best"])
    if V: r["votes"] = [{"by": v["by"], "pick": v["pick"], "why": v["why"]} for v in V]
    return r


PLOT = ("want", "obstacle", "choice", "ending", "meaning")


def saga(br, con, log):
    """يقسم القصة أجزاء قبل كتابتها: النهاية معروفة من البداية، وكل جزء ينتهي بسؤال يجيب عنه التالي."""
    n = br["parts"]
    def chk(j):
        P = [p for p in j.get("parts", []) if isinstance(p, dict) and board.text(p.get("title")) and isinstance(p.get("beats"), list) and len(p["beats"]) >= 3]
        if len(P) != n: raise ValueError(f"أريد parts عددها {n} بالضبط، لكل جزء title و beats (ثلاثة أحداث على الأقل) و end")
        if any(not board.text(p.get("cliff")) for p in P[:-1]): raise ValueError("كل جزء ما عدا الأخير يحتاج cliff: السؤال المعلّق في آخره")
        return {"parts": [{"title": board.text(p["title"], 60), "beats": [board.text(x, 240) for x in p["beats"]][:8], "end": board.text(p.get("end"), 240), "cliff": board.text(p.get("cliff"), 240) if i < n - 1 else ""} for i, p in enumerate(P)], "characters": [c for c in j.get("characters", []) if isinstance(c, dict)][:8]}
    log(f"أخطط القصة كاملة في {n} أجزاء قبل كتابة أي جزء")
    return llm.ask(WHO + "\n\n" + tales(), _head(br, f"الفكرة: {json.dumps(con, ensure_ascii=False)}") + f'\nقسّم هذه القصة إلى {n} أجزاء. المدة أعلاه لكل جزء. الأحداث مترابطة بـ«لذلك» و«لكن». أعد JSON: {{"characters":[{{"id":"","name":"","who":"","voice":"m|f"}}],"parts":[{{"title":"","beats":["حدث يُرى"],"end":"آخر مشهد في الجزء","cliff":"السؤال المعلّق"}}]}}', js=True, role="director", log=log, check=chk)


def size(br, con, log):
    """الذكاء يقدّر: كم جزءاً تحتاج هذه القصة، وكم ثانية للجزء. القصة القصيرة لا تُمط، والكبيرة لا تُختصر."""
    A = br.get("auto") or []; top = 175 if br["aspect"] == "9:16" else 600  # الشورت حتى ثلاث دقائق
    def chk(j): return {"parts": int(board.num(j["parts"], 1, 5, 1)), "seconds": int(board.num(j["seconds"], 40, top, 90)), "why": board.text(j.get("why"), 160)}
    fixed = "" if len(A) == 2 else f"عدد الأجزاء ثابت: {br['parts']}." if "seconds" in A else f"مدة الجزء ثابتة: {br['seconds']} ثانية."
    try: r = llm.ask("أنت محرر قصص خبير بطول الحكاية المناسب للشاشة.", f"القصة: {json.dumps({k: con.get(k) for k in ('title', 'hook', *PLOT, 'twist')}, ensure_ascii=False)}\nالموضوع كما كتبه صاحبه: {br['topic'][:900]}\nالمقاس: {br['aspect']}. أقصى مدة للجزء {top} ثانية. {fixed}\nكم جزءاً تحتاج، وكم ثانية لكل جزء؟ عُدّ الأحداث التي لا تُحذف: كل حدث نحو 12 ثانية. جزء واحد إن انتهت القصة بأقل من عشرة أحداث. لا تقسم إلا إن كان لكل جزء مشكلة تخصه وتوقف مشوّق حقيقي. أعد JSON: {{\"parts\":1,\"seconds\":90,\"why\":\"جملة\"}}", js=True, light=True, temp=.2, log=log, check=chk)
    except ApiError as e: log(f"قدّرت الطول بنفسي: {str(e)[:80]}"); r = {"parts": 1, "seconds": 90, "why": ""}
    out = {k: r[k] for k in A if k in r}; n, s = out.get("parts", br["parts"]), out.get("seconds", br["seconds"]); log(f"حجم القصة: {'جزء واحد' if n == 1 else str(n) + ' أجزاء'}، نحو {s} ثانية لكل جزء" + (f". {r['why']}" if r["why"] else "")); return out


def _part(br):
    """ما يعرفه الكاتب عن موقع هذا الجزء في المسلسل."""
    s = br.get("_saga")
    if not s: return ""
    k = br["saga"]["n"] - 1; P = s["parts"]; N = len(P); old = s.get("scripts") or {}
    return f"""هذه قصة من {N} أجزاء، وأنت تكتب الجزء {k + 1}: «{P[k]['title']}» فقط.
خطة الأجزاء كلها: {json.dumps(P, ensure_ascii=False)}
الشخصيات الثابتة: {json.dumps(s['characters'], ensure_ascii=False)}
{('نص الجزء السابق كاملاً، فأكمل منه ولا تناقضه: ' + ' '.join(x['say'] for x in old[str(k)])[:3500]) if old.get(str(k)) else ''}
{'أول سطر يلخّص ما سبق في جملة واحدة مشوّقة.' if k else 'هذا أول جزء.'}
{'آخر سطرين: اللحظة المعلّقة «' + P[k]['cliff'] + '» ثم: الجواب في الجزء ' + ('الأخير.' if k + 2 == N else 'القادم.') if k + 1 < N else 'هذا الجزء الأخير: أغلق كل سؤال، وانتهِ بالمعنى كما يُرى لا كموعظة.'}"""


FEM = re.compile(r"(ة|ى|اء)$"); FEMN = {norm(x) for x in "مريم زينب نور هند سعاد أحلام شهد رهف وفاء إيمان أمل بلقيس دعاء رغد ريم سحر شمس عبير مها منال نهى هديل ياسمين جنى لين حنين زهراء فرح أم بنت جدة رنا دينا سوسن".split()}
def dialogue(txt):
    """نص ملصق فيه «نور: كلامها» يصير أصواتاً مختلفة. وما بلا اسم يقرؤه الراوي."""
    L, C = [], {}
    for p in [x.strip() for x in txt.splitlines() if x.strip()]:
        m = re.match(r"^[-–—•]?\s*([\u0621-\u064a\w]{2,14}(?: [\u0621-\u064a\w]{2,14})?)\s*[:：]\s*(.+)$", p); who = "narrator"
        if m and norm(m[1]) not in {norm(x) for x in ("الراوي", "راوي", "الراوية", "ملاحظة", "العنوان", "المشهد", "النهاية", "العبرة", "الحكمة")}: k = norm(m[1]); C.setdefault(k, {"id": f"c{len(C) + 1}", "name": m[1], "who": "شخصية متكلمة", "voice": "f" if k in FEMN or norm(m[1].split()[0]) in FEMN or (FEM.search(m[1]) and norm(m[1]) not in {norm(x) for x in ("حمزة", "أسامة", "موسى", "عيسى", "مصطفى", "يحيى", "طلحة", "عبيدة", "الخليفة")}) else "m"}); who, p = C[k]["id"], m[2]
        elif m: p = m[2]
        L += [{"speaker": who, "say": s.strip()} for s in re.split(r"(?<=[.!؟?…])\s+", p) if words_of(s)]
    return L, list(C.values())


def voices_of(b, lines):
    """من قال كل جملة في السيناريو يقولها في المشهد. وإن جمع مشهد كلام شخصين يُقسم، فلا يقرأ واحد كلام الآخر."""
    ids = {c["id"]: c["id"] for c in b["characters"]} | {norm(c["name"]): c["id"] for c in b["characters"]}; flat = [(norm(w), ids.get(l.get("speaker"), ids.get(norm(str(l.get("name") or l.get("speaker") or "")), "narrator"))) for l in lines for w in words_of(l["say"])]; p, out = 0, []
    for s in b["scenes"]:
        W = words_of(s["narration"]); own = []
        for w in W:
            j = next((j for j in range(p, min(len(flat), p + 14)) if flat[j][0] == norm(w)), None)
            if j is not None: p = j + 1
            own.append(flat[j][1] if j is not None else own[-1] if own else None)
        first = next((o for o in own if o), None)
        if first is None: out.append(s); continue
        own = [o or first for o in own]; runs = []
        for i, o in enumerate(own):
            if runs and runs[-1][0] == o: runs[-1][2] = i + 1
            else: runs.append([o, i, i + 1])
        toks = [t for t in s["narration"].split()]; vi = [i for i, t in enumerate(toks) if norm(t)]
        for n, (o, a, z) in enumerate(runs):
            q = json.loads(json.dumps(s)) if len(runs) > 1 else s; q["speaker"] = o
            if len(runs) > 1:
                q["narration"] = " ".join(toks[0 if a == 0 else vi[a]:vi[z] if z < len(vi) else len(toks)]); q.pop("sid", None); has = lambda x: not x.get("on") or board.find_word(x["on"], words_of(q["narration"])) is not None
                for A in q.get("actors", []):
                    if n: A["x"] = next((v["to"] for v in reversed(A["actions"]) if "to" in v and not has(v)), A["x"])
                    A["actions"] = [v for v in A["actions"] if has(v) and (n == 0 or v.get("on") or "to" not in v)]
                q["sfx"] = [v for v in q.get("sfx", []) if has(v)]; q["camera"] = [v for v in q.get("camera", []) if has(v)][:2]
                if n: q["transition"] = "cut"
            if o != "narrator" and q["type"] == "story":
                A = next((x for x in q["actors"] if x["id"] == o), None)
                if A is None: A = {"id": o, "x": 30 if not any(x["x"] < 48 for x in q["actors"]) else 72, "y": 0, "dir": "right", "emotion": "neutral", "actions": []}; q["actors"].append(A)
                if not any(v["do"] == "talk" for v in A["actions"]): A["actions"].insert(0, {"do": "talk"})
            out.append(q)
    b["scenes"] = out; return board.number(b)


def _about(br, mats="", con=None):
    """وصف مختصر للفيديو تُختار به المهارات."""
    c = con or {}; st = br.get("style") or c.get("style") or ""
    return " ".join(str(x) for x in (br["topic"], br.get("notes") or "", c.get("title", ""), c.get("angle", ""), c.get("world", ""), st, board.STYLES.get(st, ""), "فيديو مرفق" if 'النوع="video"' in (mats or "") else ""))


def _used(stage, used, log):
    if used: log(f"مهارات {stage}: " + "، ".join(u.split(" — ")[0] for u in used))


def stars(br):
    from . import cast
    return '\n\n# الممثلون المصوّرون (أسلوب stars)\nاختر الشخصيات منهم فقط، وضع معرّف الممثل في look.puppet و kind="puppet". اسم الشخصية في القصة حرّ. ارسم الأماكن بروح فيلم عائلي مجسّم.\n' + cast.guide() if br.get('style') == 'stars' else ''


STICK = re.compile(r"ستيك ?مان|ستك ?مان|رجل العصا|شخصيات العصا|stick ?man|stick ?figure|«ألوف»|بطل\w* ألوف|شخصية ألوف|\balouf\b", re.I)
def stick(br): return br.get("kit") == "stick" and br.get("style") in (None, "", "stars") or bool(STICK.search(f"{br.get('topic') or ''} {br.get('notes') or ''} {br.get('title') or ''} {(br.get('script') or '')[:600]}")) and br.get("style") in (None, "", "stars")
def stickman(br): return "\n\n" + guide("stickman") if stick(br) else ""


KITS = {  # أزرار «ابدأ بشكل جاهز»: العنوان، مثال، الأدلة المضافة، وما يُطلب من المخرج
    "photos": ("فيديو بتوليد الصور", "قصة ساعاتي عجوز اكتشف أن ساعات المدينة تتأخر دقيقة كل ليلة", ["photos"], "كل المشاهد image. إن كانت الصور من توليد الذكاء فثلث الجمل على الأقل تقولها الشخصيات بصوتها."),
    "product": ("عرض منتج", "عطر رجالي برائحة العود، زجاجة سوداء، ثباته طويل", ["product"], "كل المشاهد product كما في الدليل، والراوي وحده يتكلم. لا معلومة عن المنتج غير ما كتبه صاحبه."),
    "whatif": ("شنو لو؟", "ماذا لو اختفى القمر؟", ["whatif"], ""),
    "breakdown": ("فكّكه قطعة قطعة", "ماذا في داخل ساعة الجيب؟", ["explainer"], "أول الفيديو مجسم blender مع template: model و shot: explode، ثم مشهد لكل قطعة مهمة: ما اسمها، وماذا تفعل، وماذا يحدث لو تعطلت. مشهد blender واحد يكفي. لا اسم شركة ولا شعارها."),
    "route": ("رحلة على الخريطة", "طريق القوافل من بغداد إلى سمرقند", ["map"], "ابدأ بمشهد map مع route: true ووسيلة السفر، وارجع إليه بين المحطات. لكل محطة مشهد story فيه ما رآه المسافر أو واجهه."),
    "timeline": ("خط زمني", "تاريخ الساعات من الظل إلى المعصم", ["evolve"], "افتح بالحاضر ثم ارجع إلى البداية. مشهد timeline واحد فيه أهم التواريخ من المصادر، ولكل محطة كبيرة مشهد يُري كيف عاش الناس وقتها. لا تاريخ بلا مصدر."),
    "before": ("قبل وبعد", "كيف تغيّر الغرفة نفسها مزاج صاحبها", ["explainer"], "استعمل beforeafter مرة أو مرتين: المكان نفسه بوقت أو أشياء أو شعور مختلف، و on الكلمة التي ينكشف عندها الجديد. بينهما مشاهد story تشرح ما الذي غيّره."),
    "graph": ("أرقام تتحرك", "أكثر خمس مدن عربية سكاناً", ["explainer"], "الأرقام من المصادر فقط: number للرقم الصادم أولاً، ثم chart للمقارنة، وبعد كل رقم مشهد story يقول ماذا يعني في حياة الناس. لا رقم بلا مصدر."),
    "countdown": ("عدّ تنازلي", "آخر عشر ثوانٍ قبل إطلاق الصاروخ", [], "ابنِ التوتر نحو لحظة واحدة، ومشهد countdown قبلها مباشرة ثم مشهد اللحظة نفسها. العد مرة واحدة في الفيديو."),
    "stick": ("ستيك مان", "يوم ألوف الأول في العمل", [], "البطل ألوف في موقف يومي واحد يزداد سوءاً ثم ينقلب."),
}


def kit(br): return KITS.get((br or {}).get("kit") or "")


MODES = {  # موضوع الفيديو أو أسلوبه ← الدليل الذي يقرؤه الكاتب والمخرج
    "history": re.compile(r"كرتون (ال)?تاريخ|تاريخ(ي|ية)? كرتون"),
    "whatif": re.compile(r"(ماذا|شنو|وش|كيف|ايش|إيش) (يحدث |يصير |يصبح |سيحدث )?لو\b"),
    "rule": re.compile(r"قانون (واحد|غريب|عجيب)|(مدينة|عالم|قرية|هالمدينة)[^.؟]{0,30}(قانون|يمنع|ممنوع|لا أحد (فيها|يستطيع)|كل من يكذب)"),
    "evolve": re.compile(r"(كيف|شلون)[^.؟]{0,30}(تحو[ّ]?ل|يتحول|تتحول|تطور|صار|أصبح)"),
    "city": re.compile(r"(تاريخ|قصة) (مدينة|بغداد|البصرة|الموصل|دمشق|القاهرة|دبي|الرياض)|مدينة[^.؟]{0,20}(عبر الزمن|قبل)|كيف كانت"),
    "map": re.compile(r"خريط[ةه]|خرائط|رحل[ةه] |رحالة|ابن بطوطة|ابن جبير|حدود|أكبر[^.؟]{0,12}دول|دول[ةه]? (العالم|العرب|الخليج|أفريقيا|أوروبا)|قاف(لة|له)|طريق الحرير|نهر "),
    "evidence": re.compile(r"لغز|ألغاز|الغاز|جريم[ةه]|اختف(ى|ت|اء)|مفقود|تحقيق|غامض|غموض|سرق[ةه]|لوح[ةه] (ال)?أدل[ةه]"),
    "twist": re.compile(r"الوجه الآخر|القصة (الحقيقية|التي لم)[^.؟]{0,12}(وراء|ل|ترو|تسمع)|ظلمنا|وجهة نظر|ماذا لو كان[^.؟]{0,20}مظلوم|(السلحفاة|الأرنب|ليلى والذئب|الذئب والحملان|النملة والصرصور|الجندب والنملة|الراعي الكذاب|سندريلا|الغراب والثعلب)"),
    "myth": re.compile(r"خراف[ةه] (أم|ام|أو)|خرافات|هل (صحيح|حق[اًا]+|يسبب|تسبب|يضر|تضر)|حقيقة (أم|ام) |معلوم(ة|ات) خاطئ|كلنا صد[ّ]?ق|سمعناه? (منذ|من) "),
    "funny": re.compile(r"(تاريخ|حادث|قص[ةص]|موقف|حرب)[^.؟]{0,25}(طريف|مضحك|ساخر|سخيف)|طرائف|أغرب (حادث|حرب|موقف|قص)"),
    "explainer": re.compile(r"(^|\s)(كيف|لماذا|ليش|شلون)\b|شرح|خطوات|نصائح|طريق[ةه] |أخطاء|عادات|الفرق بين"),
    "reminder": re.compile(r"تذكير|خاطر[ةه]|دعاء|أدعي[ةه]|حديث (شريف|نبوي|قدسي)|استغفار|أذكار")}
def modes(br, con=None):
    t = f"{br.get('topic') or ''} {br.get('notes') or ''} {br.get('title') or ''}"; st = br.get("style") or (con or {}).get("style")
    M = [m for m, r in MODES.items() if (r.search(t) if m != "history" else st == "history" or not st and r.search(t))]
    M = [m for m in M if not ("reminder" in M and m != "reminder" and m != "history") and not (m == "explainer" and {"whatif", "evolve"} & set(M))]
    M = [m for m in (kit(br) or ("", "", []))[2] if m not in M] + M
    if br.get("book"): M = [m for m in M if m in ("history", "funny", "map")]  # الحكاية لها دليلها، ولا تصير شرحاً أو لغزاً بسبب كلمة عابرة
    return M[:3]  # أكثر من ثلاثة أدلة يشتت الكاتب
def mode_guides(br, con=None): return ("\n\n" + guide("teller") if br.get("teller") else "") + ("\n\n" + guide("book") if br.get("book") else "") + "".join("\n\n" + guide(m) for m in modes(br, con)) + (f"\n\n# الشكل الذي اختاره صاحب القناة: {kit(br)[0]}\n{kit(br)[3]}" if kit(br) else "")


def lessons():
    """ما طلبت أنت إصلاحه في فيديوهات سابقة، حتى لا يتكرر الخطأ."""
    from . import memory, playbook
    L = list(dict.fromkeys(memory.rules() + channel.lessons())); return "\n\n# أخطاء سبق اكتشافها وإصلاحها، ودروس من صاحب القناة: لا تكررها\n" + "\n".join("- " + x for x in L) + "\n\n# دليل العقول: امنع الخطأ قبل أن يقع\n" + playbook.prevent() + guides.rules() if L else guides.rules()


ENDINGS = {  # نوع النهاية الذي يختاره صاحب القناة: الاسم، وما يُطلب من الكاتب
    "full": ("نهاية كاملة", "مغلقة: كل سؤال يُجاب ونعرف مصير البطل."), "sweet": ("حلوة مُرّة", "حلوة مُرّة: يربح شيئاً ويخسر شيئاً يحبه."), "sad": ("حزينة", "حزينة، سببها اختيار البطل نفسه، وعلاماتها ظهرت من قبل."), "twist": ("مفاجأة", "مفاجأة عادلة: زرعنا دليلها مرتين أمام عين المشاهد."),
    "circle": ("ترجع للبداية", "دائرية: صورة البداية نفسها وقد تغيّر معناها."), "open": ("مفتوحة", "مفتوحة: المعنى مكتمل، والجواب بين احتمالين لكل منهما دليل."), "cliff": ("مشوّقة، والبقية لاحقاً", "معلّقة: تتوقف قبل النتيجة بلحظة، ويُقال صراحة إن البقية في الحلقة القادمة.")}
def ending(br): return ENDINGS.get(br.get("ending") or "") if (br.get("saga") or {}).get("of", 1) == (br.get("saga") or {}).get("n", 1) else None
def tales(): return guide("story") + "\n\n" + guide("telling") + "\n\n" + guide("endings")


def fronted(L):
    """أسطر الراوي أمام الكاميرا: في أول القصة وآخرها فقط، ولو نسي الكاتب تعليمها. tell: open أو end."""
    for x in L:
        t = str(x.get("speaker") or "").strip() in ("teller", "الراوي") or bool(x.get("tell")); x.pop("tell", None)
        if t: x.update(speaker="narrator", tell="open")
    n = len(L); own = lambda i, k: L[i].get("tell") if k else (L[i].get("speaker") or "narrator") == "narrator"
    def run(ix, most, k):
        c = 0
        for i in ix:
            if c >= most or not own(i, k): break
            c += 1
        return c
    a = run(range(n), 4, True) or run(range(n), 2, False); z = run(range(n - 1, -1, -1), 5, True) or run(range(n - 1, -1, -1), 3, False)
    while a + z > max(0, n - 3) and a + z: a, z = (a - 1, z) if a >= z else (a, z - 1)  # يبقى للقصة نفسها وسط
    for i, x in enumerate(L):
        x.pop("tell", None)
        if i < a: x["tell"] = "open"
        elif i >= n - z: x["tell"] = "end"
    return L


def front(b):
    """لوحة كتبها المخرج الداخلي: أول مشهدين للراوي وآخر مشهدين يصيران أمام الكاميرا."""
    S = b["scenes"]; L = fronted([{"speaker": s.get("speaker"), "say": s["narration"]} if words_of(s["narration"]) else {"speaker": "-", "say": ""} for s in S])
    for i, x in enumerate(L):
        if x.get("tell"): S[i] = {**face(x, i), **({"sid": S[i]["sid"]} if S[i].get("sid") else {})}
    return b


def face(x, i=0): return {"type": "image", "tell": x["tell"], "speaker": "narrator", "narration": board.text(x["say"], 400), "text": "", "fx": [], "transition": "fade" if x["tell"] == "open" and not i else "cut" if i else "fade"}


def guide(name): f = skills.BUILTIN / f"{name}.md"; return f.read_text("utf8") if f.exists() else ""


def style_note(style):
    """الجزء الخاص بهذا الأسلوب من دليل الأساليب."""
    m = re.search(rf"(?ms)^## {re.escape(style or '-')}\b.*?(?=^## |\Z)", guide("styles")); return "\n\n# كيف يُخرج هذا الأسلوب\n" + m[0] if m else ""


def script(br, con, src, mats, log):
    g, used = skills.context("script", _about(br, mats, con), br.get("skills")); g += "\n\n" + tales() + stickman(br) + mode_guides(br, con) + guides.rules(); _used("السيناريو", used, log); g += "\n\n" + guide("documentary") if (br.get("style") or con.get("style")) == "documentary" else ""; lo = int(br["seconds"] * pace(br) * .85)
    def chk(j):
        S = [x for x in j.get("lines", []) if isinstance(x, dict) and board.text(x.get("say"))]
        n = sum(len(words_of(x["say"])) for x in S); j["lines"] = S; lazy = br.get("teller") and not any(x.get("speaker") in ("teller", "الراوي") or x.get("tell") for x in S); br.get("teller") and fronted(S)
        if len(S) < 3: raise ValueError("أريد lines فيها ثلاثة أسطر على الأقل")
        talk = sum(board.text(x.get("speaker")) not in ("", "narrator") for x in S)
        if lazy: raise llm.Weak("لا أسطر للراوي أمام الكاميرا. اجعل speaker يساوي teller في أول سطرين إلى أربعة، وفي آخر ثلاثة إلى خمسة", j)
        if br.get("style") != "documentary" and len(j.get("characters") or []) and talk < max(2, len(S) * .2): raise llm.Weak(f"{talk} أسطر فقط بأصوات الشخصيات. اجعل ثلث الأسطر حواراً مباشراً، speaker فيه معرّف الشخصية", j)
        if bad := match.mouths([{**x, "speaker": "teller"} if x.get("tell") else x for x in S]): raise llm.Weak(f"الأسطر {bad[:8]} كلام مباشر لشخصية، وspeaker فيها الراوي. اجعل speaker صاحب الكلام، وأضفه إلى characters إن غاب", j)
        if n < lo: raise llm.Weak(f"النص {n} كلمة فقط؛ المطلوب بين {lo} و{int(lo * 1.4)} كلمة موزعة على جمل", j)
        return j
    j = llm.ask(WHO + "\n\n" + g, _head(br, f"الفكرة المختارة: {json.dumps(con, ensure_ascii=False)}\n\n{_part(br)}\n\nمصادر (لا تذكر حقيقة إلا منها أو مما هو مستقر ومعروف):\n{_src(src)}\n\nمواد مرفقة:\n{mats}") + '\nاكتب السيناريو. كل سطر جملة واحدة من 6 إلى 16 كلمة، فيها شيء واحد يُرى. أول سطر أقل من 12 كلمة وفيه الشخصية أو الشيء الأهم. اكتب بأشياء وأفعال تُرسم، لا بأفكار مجردة مثل «الزمن سجن». أعد JSON: {"title":"","characters":[{"id":"","name":"","who":"وصف","voice":"m|f"}],"lines":[{"speaker":"narrator|id","say":"","see":"المكان بالضبط، ومن فيه، وماذا يفعل، والشيء المهم الذي يظهر"}],"facts":[{"claim":"","source":1}]}', js=True, role="director", log=log, check=chk)
    book = lambda x: faithful(br, x, chk, log) if br.get("book") and (br.get("saga") or {}).get("n", 1) >= (br.get("saga") or {}).get("of", 1) else x
    ok, V = panel(br, con, j, log)
    if ok is None:  # المجلس لم يكتمل: ناقد واحد كما كان
        g, used = skills.context("critic", _about(br, mats, con), br.get("skills")); _used("النقد", used, log)
        try:
            k = llm.ask(WHO + "\nأنت الآن ناقد صارم.\n" + g, f"{_head(br)}\nالحبكة المتفق عليها: {json.dumps(con, ensure_ascii=False)}\n{_part(br)}\nالسيناريو:\n{json.dumps(j, ensure_ascii=False)}\n\nالمصادر:\n{_src(src)}\n\nأصلح: افتتاحية ضعيفة، تكرار، حشو، حقيقة بلا مصدر، لغة مترجمة، نهاية بلا جواب، حدث لا يربطه بما قبله «لذلك» أو «لكن»، حلّ جاء بالصدفة، شخصية أو شيء ظهر ولم يُستعمل، راوٍ يحكي ما يجب أن تقوله الشخصية بصوتها. أعد السيناريو كاملاً محسّناً بالصيغة نفسها، وأضف \"notes\":[\"ما غيّرته\"].", js=True, role="director", temp=.5, log=log, check=chk)
            for n in (k.get("notes") or [])[:4]: log(f"الناقد: {board.text(n)}")
            j = {**j, **{x: y for x, y in k.items() if y}}
        except ApiError as e: log(f"تخطيت الناقد: {e}")
        return book(j)
    if ok and all(v["ok"] for v in V): return book(j)
    k = book(rework(br, con, src, j, V, chk, log)); ok2, V2 = panel(br, con, k, log)
    if ok2 is None or sum(v["ok"] for v in V2) * len(V) >= sum(v["ok"] for v in V) * len(V2): 
        if ok2 is False: log("لم يتفق المجلس بعد التعديل؛ أبقيت النسخة الأحسن. راجع النص بنفسك قبل الصنع")
        return k
    log("النسخة الأولى نالت أصواتاً أكثر، فأبقيتها"); return book(j)


def panel(br, con, j, log):
    """المجلس يقرأ السيناريو كاملاً ويصوّت: يُنشر أو يُعدّل."""
    L = "\n".join(f"{i}. {'الراوي' if x.get('speaker') in ('', None, 'narrator') else x.get('speaker')}: {board.text(x.get('say'), 300)}" for i, x in enumerate(j["lines"], 1))
    return council.approve("هل هذا السيناريو جاهز لفيديو عربي مدته " + f"{br['seconds']} ثانية؟ ارفض فقط إن وجدت: نهاية ناقصة أو سؤالاً بلا جواب، حدثاً غير مفهوم أو بلا سبب، افتتاحية باهتة، تكراراً، خطأ لغوياً واضحاً، أو مخالفة لأحداث الكتاب.", f"العنوان: {j.get('title')}\nالحبكة: {json.dumps({k: con.get(k) for k in (*PLOT, 'twist')}, ensure_ascii=False)[:1200]}\n{books.told(br['book'])[:2400] + chr(10) + 'اختصار أحداث من الكتاب مقبول، وتغيير ما حدث أو نهايته مرفوض.' if br.get('book') else ''}\nالسيناريو:\n{L}", log)


def rework(br, con, src, j, V, chk, log):
    """الكاتب يصلح ما اعترض عليه المجلس، ولا يلمس غيره."""
    N = "\n".join(f"- {v['by']}: {v['why']} {('← ' + v['fix']) if v['fix'] else ''}" for v in V if not v["ok"]); log("الكاتب يعدّل السيناريو حسب اعتراضات المجلس")
    try: k = llm.ask(WHO + "\n\n" + tales() + mode_guides(br, con), f"{_head(br)}\nالحبكة: {json.dumps(con, ensure_ascii=False)}\n{_part(br)}\nالسيناريو:\n{json.dumps(j, ensure_ascii=False)}\n\nالمصادر:\n{_src(src)}\n\nاعتراضات المجلس:\n{N}\n\nخذ بالاعتراض الصحيح، وتجاهل ما يخالف المصدر أو يضيف حشواً. أعد السيناريو كاملاً بالصيغة نفسها، وأضف \"notes\":[\"ما غيّرته\"].", js=True, role="director", temp=.5, log=log, check=chk, total=330)
    except ApiError as e: log(f"تعذّر التعديل: {e}"); return j
    for n in board.L(k.get("notes"))[:4]: log(f"عُدّل: {board.text(n)}")
    return {**j, **{x: y for x, y in k.items() if y}}


def faithful(br, j, chk, log):
    """السيناريو بجانب حكاية الكتاب: النهاية تُحكى، والأسماء والأرقام كما وردت."""
    def ok(k):
        chk(k); n = len(k["lines"]); e = int(board.num(k.get("ending_line"), 0, n, 0))
        if e < n * .6: raise ValueError(f"السيناريو يجب أن يحكي نهاية الكتاب في آخره. أضف سطراً أو سطرين يقولان ما حدث في النهاية، وضع رقم السطر في ending_line. الأسطر الآن {n}")
        return k
    try:
        k = llm.ask(WHO + "\nأنت الآن مدقق أمانة: تقارن السيناريو بحكاية الكتاب وتصلح ما خالفها فقط.", f"""{books.told(br['book'])}

السيناريو:
{json.dumps({x: j[x] for x in ("title", "characters", "lines") if x in j}, ensure_ascii=False)}

افحص بالترتيب:
1. النهاية: هل يحكي آخر سطرين «{br['book']['ending']}»؟ إن توقف السيناريو قبلها فأضف سطراً أو سطرين للراوي.
2. الأسماء: كما في القائمة تماماً. اسم طويل؟ استعمل أوله أو لقبه («الأمير عبيد الله»)، ولا تركّب منه اسم شخص آخر.
3. الأرقام: الكميات والأسعار متسقة من أول سطر إلى آخره، وكما في الأحداث.
4. لا حدث ولا دافع يخالف الكتاب.
لا تغيّر الأسطر السليمة. أعد JSON كاملاً: {{"title":"","characters":[…],"lines":[{{"speaker":"","say":"","see":""}}],"ending_line":رقم السطر الذي يحكي النهاية (الأول رقمه 1),"notes":["ما أصلحته"]}}""", js=True, role="director", temp=.2, log=log, check=ok)
        for n in (k.get("notes") or [])[:4]: log(f"مدقق الكتاب: {board.text(n)}")
        return {**j, **{x: k[x] for x in ("title", "characters", "lines") if k.get(x)}}
    except ApiError as e: log(f"لم أستطع مطابقة السيناريو بالكتاب، فراجع النهاية بنفسك: {e}"); return j


PAD = [(r"ذ[\u064b-\u0652]*ر[\u064b-\u0652]*ت[\u064b-\u0652]* حبوب", "نُثرت حبوب"), (r"(دخل|يدخل|تدخل|ادخل|دخلت|ندخل|ادخلي|ادخلوا)( \S+)? إلى الداخل", r"\1\2"), (r"(خرج|يخرج|تخرج|اخرج|خرجت|نخرج)( \S+)? إلى الخارج", r"\1\2"), (r"(صعد|يصعد|تصعد|صعدت|ارتفع|يرتفع)( \S+)? إلى (الأعلى|الاعلى|فوق)", r"\1\2"), (r"(نزل|ينزل|تنزل|نزلت|هبط|يهبط)( \S+)? إلى الأسفل", r"\1\2"), (r"(عاد|رجع|يعود|يرجع|عادت|رجعت)( \S+)? مرة أخرى مجدداً", r"\1\2 مجدداً")]
def unpad(t):
    """يحذف الحشو الذي لا يضيف معنى: «ادخل إلى الداخل» تكفيها «ادخل»."""
    for a, b in PAD: t = re.sub(a, b, t)
    return t


def proof(scr, log, dialect="msa"):
    """تدقيق العربية قبل الصوت: عقل يقترح التصحيح، وعقلان من شركتين أخريين يؤكدانه. تُصحح الكلمة وحدها، ولا يُعاد كتابة السطر."""
    L = scr["lines"]
    for i, x in enumerate(L, 1):
        if (u := unpad(str(x.get("say") or ""))) != str(x.get("say") or ""): x["say"] = u; log(f"حذفت حشواً من السطر {i}")
    T = "\n".join(f"{i}. {board.text(x.get('say'), 300)}" for i, x in enumerate(L, 1)); by = {}
    def ok(j):
        if not isinstance(j.get("fixes"), list): raise ValueError("أعد fixes")
        out = []
        for x in j["fixes"][:24]:
            n, w, r = int(board.num(x.get("line"), 1, len(L), 0)), board.text(x.get("wrong"), 90), board.text(x.get("right"), 110)
            if n and w and r and w != r and w in str(L[n - 1]["say"]) and len(words_of(w)) <= 5 and len(words_of(r)) <= len(words_of(w)) + 2: out.append((n, w, r, board.text(x.get("why"), 90)))
        return {"fixes": out}
    def note(m):
        if m.startswith("العقل: "): by["m"] = m[7:]
        log(m)
    try: F = llm.ask("أنت مدقق لغة عربية فصحى لنصوص تُقرأ بصوت عالٍ." if dialect == "msa" else f"أنت من أهل {DIALECT[dialect]} وتدقق نصوصاً مكتوبة بها تُقرأ بصوت عالٍ.", f"""<نص>\n{T}\n</نص>
{"" if dialect == "msa" else f"النص مكتوب بـ{DIALECT[dialect]} عمداً. لا تحوّل أي كلمة عامية إلى فصحى. صحّح فقط ما لا يقوله أهلها، وخطاب المذكر والمؤنث والجماعة." + chr(10)}ابحث عن الخطأ اللغوي الواضح فقط: فعل لا يوافق فاعله («أنتِ لا تغزي» صوابها «لا تغزلين»)، تذكير وتأنيث، كلمة في غير معناها («منسوجة ماهرة» صوابها «نسّاجة ماهرة»)، جمع أو عدد خاطئ، كلمة غير عربية الصياغة، حشو يكرر معناه («ادخل إلى الداخل»)، جملة ناقصة لا يكتمل معناها («تتجه العجلات مباشرة»). لا تغيّر الأسلوب ولا الأسماء ولا التشكيل، ولا تلمس جملة سليمة.
أعد JSON: {{"fixes":[{{"line":1,"wrong":"الكلمات كما هي في النص","right":"الصواب","why":"السبب"}}]}} و fixes فارغة إن كان سليماً.""", js=True, role="review:language", temp=.1, log=note, check=ok, total=150)["fixes"]
    except (ApiError, ValueError) as e: log(f"تدقيق اللغة: {str(e)[:120]}"); return scr
    if not F: log("مدقق اللغة: النص سليم"); return scr
    try: k = council.confirm("سيناريو عربي:\n" + T[:7000], [f"السطر {n}: «{w}» خطأ لغوي صوابه «{r}» ({why})" for n, w, r, why in F], log, by=by.get("m", ""))
    except ApiError: k = None
    done = 0
    for i, (n, w, r, _) in enumerate(F):
        if k is None or i not in k: continue
        L[n - 1]["say"] = str(L[n - 1]["say"]).replace(w, r, 1); done += 1; log(f"صححت اللغة، السطر {n}: «{w}» ← «{r}»")
    log(f"مدقق اللغة: اقترح {len(F)} واعتُمد {done}" if k is not None else "مدقق اللغة: لم يتأكد المجلس من التصحيحات، فتركت النص كما هو. راجعه قبل الصنع"); return scr


def lead_stick(j):
    """في فيديو الستيك مان يكون البطل «ألوف» ولو نسيه المخرج."""
    C = [c for c in j.get("characters") or [] if isinstance(c, dict) and c.get("id") != "narrator"]
    if C and not any((c.get("look") or {}).get("puppet") == "alouf" for c in C): C[0]["look"] = {**(C[0].get("look") or {}), "kind": "puppet", "puppet": "alouf"}
    return j


def storyboard(br, con, scr, mats, log, tick=None):
    docu = (br.get("style") or con.get("style")) == "documentary"; g, used = skills.context("board", _about(br, mats, con), br.get("skills"), 7500); _used("المشاهد", used, log); g += stars(br) + lessons() + stickman(br) + mode_guides(br, con); L, out, cast = scr["lines"], [], json.loads(json.dumps((br.get("_saga") or {}).get("cast") or []))
    if docu: g += "\n\n" + guide("documentary")
    g += style_note(br.get("style") or con.get("style"))
    front = [x for x in L if x.get("tell")] if br.get("teller") else []; L = [x for x in L if x not in front]; batch = [L[i:i + 5] for i in range(0, len(L), 5)]; meta = {}
    for n, part in enumerate(batch):
        log(f"أوزّع المشاهد: الجزء {n + 1} من {len(batch)}")
        if tick: tick(f"أوزّع المشاهد والحركة {n + 1}/{len(batch)}", .62 + .26 * n / len(batch))
        def chk(j, part=part, n=n):
            if cast: j["characters"] = cast
            elif stick(br): lead_stick(j)
            b, fx = board.clean(j, style=br.get("style") or None); said = {norm(w) for s in b["scenes"] for w in words_of(s["narration"])}; want = [norm(w) for x in part for w in words_of(x["say"])]; miss = [w for w in want if w not in said]
            if len(miss) > len(want) * .25: raise ValueError(f"أسقطت جزءاً من النص المنطوق. انقل كل الجمل حرفياً إلى narration. كلمات ناقصة: {' '.join(miss[:15])}")
            own = set(want); keep = [s for s in b["scenes"] if not words_of(s["narration"]) or sum(norm(w) in own for w in words_of(s["narration"])) >= .6 * len(words_of(s["narration"]))]
            if keep: b["scenes"] = keep  # لا تتكرر جمل من جزء آخر
            for s in b["scenes"]:  # وصف الكاتب لما يُرى يبقى مع مشهده
                w9 = {norm(w) for w in words_of(s["narration"])}; ln = max(part, key=lambda x: len(w9 & {norm(w) for w in words_of(x["say"])}))
                if w9 and board.text(ln.get("see")): s["see"] = board.text(ln["see"], 300)
            b = voices_of(b, part); lost = match.gaps(b); b2, done = match.fit(b); fx = fx + done; b.update(b2)
            nt = [x for x in board.review(b) if "حركة" in x or "بطاقات" in x or "المكان" in x or "حوار" in x]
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
{board.SCHEMA}{_pixels(br.get('style') or con.get('style'))}""", js=True, role="director", temp=.7, log=log, check=chk, total=300)
        except ApiError as e:
            if n == 0 and not out: raise
            log(f"الجزء {n + 1}: {e} — أكملته بالمخرج الداخلي"); b = voices_of(offline({**br, "script": " ".join(x["say"] for x in part)}, cast), part)
        cast = cast or b["characters"]; meta = meta or b; out += b["scenes"]
        for f in b.pop("_fix", [])[:5]: log("أصلحت: " + f)
    if front:  # الراوي يفتتح ويختم، والقصة بينهما
        A, Z = ([x for x in front if x["tell"] == k] for k in ("open", "end")); out[0]["transition"] = "flash" if A else out[0].get("transition", "fade"); out = [face(x, i) for i, x in enumerate(A)] + out + [face(x, i) for i, x in enumerate(Z)]
    return {"matched": 5, "title": board.text(scr.get("title"), 90) or con["title"], "style": meta["style"], "music": meta["music"], "characters": cast, "scenes": out, "facts": scr.get("facts", [])}


# ---------- التشكيل: علامة واحدة على الكلمة التي قد يخطئ الصوت في قراءتها
def marked(s): m = s.get("say") or {}; return m.get("w") if m.get("of") == s["narration"] else None


def _join(a, b):
    """«ملِك» و«مَلك» قراءة واحدة فتصير «مَلِك»؛ و«عِلم» و«عَلم» قراءتان فلا يُؤخذ بهما."""
    P = [re.findall(r"([^\u064b-\u0652])([\u064b-\u0652]*)", w) for w in (a, b)]
    if [x[0] for x in P[0]] != [x[0] for x in P[1]] or any(x[1] and y[1] and set(x[1]) != set(y[1]) for x, y in zip(*P)): return None
    return "".join(x[0] + (x[1] or y[1]) for x, y in zip(*P))


def mark(b, br, log):
    """ثلاثة عقول تحدد الكلمات التي تُقرأ بمعنيين، ولا يُعتمد إلا ما اتفق عليه عقلان. الشاشة تبقى بلا تشكيل. يعيد True إن تغيّرت اللوحة."""
    S = [(i, s) for i, s in enumerate(b["scenes"], 1) if s.get("narration") and (s.get("say") or {}).get("of") != s["narration"]][:60]
    if not S: return False
    N = {i: [norm(w) for w in words_of(s["narration"])] for i, s in S}
    def ok(j):
        out = set()
        for x in j["words"]:
            i, w = int(x["s"]), re.sub(r"[^\w\u064b-\u0652]", "", str(x["w"])); n = norm(w); k = DIAC.findall(w)
            if len(n) > 1 and 1 <= len(k) <= 2 and not set(k) & set("\u064b\u064c\u064d\u0640") and N.get(i, []).count(n) == 1: out.add((i, n, w))
        return {"w": out}
    V = council._poll("نص يقرؤه صوت آلي. جد الكلمات التي قد يقرؤها بمعنى آخر، مثل: مُلك ومَلِك، عِلم وعَلَم، كُتب وكَتب. ضع على كل كلمة منها علامة واحدة أو اثنتين على الحرف الذي يحسم المعنى فقط، ولا تشكّل الكلمة كلها، ولا تذكر كلمة واضحة. أغلب الجمل لا تحتاج شيئاً.\n\n" + "\n".join(f"{i}. {s['narration']}" for i, s in S) + '\n\nأعد JSON: {"words":[{"s":رقم الجملة,"w":"الكلمة بعلامتها"}]}', ok, 3, (), log)
    from . import tashkeel
    if len(V) < 2: return False
    odd = {(i, n) for v in V for u in V for i, n, w in v["w"] for k, m, x in u["w"] if (i, n) == (k, m) and w != x and not _join(w, x)}  # اختلف عقلان: لا يحسمها النموذج الصغير
    if tashkeel.ready():  # النموذج المحلي صوت إضافي، على ما ذكره العقول فقط
        W9 = {x[:2] for v in V for x in v["w"]}; Z = {i: {norm(a): tashkeel.soften(c) for a, c in tashkeel.words(s["narration"])} for i, s in S if any(i == k for k, _ in W9)}
        V = V + [{"w": {(i, n, Z[i][n]) for i, n in W9 if DIAC.search(Z.get(i, {}).get(n, ""))}}]
    both = set(); W = {}
    for v in V:
        for i, n, w in v["w"]: W.setdefault((i, n), []).append(w)
    for (i, n), L in W.items():
        G = [j for k, x in enumerate(L) for y in L[k + 1:] if (j := _join(x, y))]
        if (i, n) not in odd and G and all(_join(G[0], g) for g in G): both.add((i, n, G[0]))
    for i, s in S: s["say"] = {"of": s["narration"], "w": {n: w for k, n, w in sorted(both) if k == i}}
    if both: log("تشكيل اتفق عليه عقلان: " + "، ".join(w for _, _, w in sorted(both))[:200])
    return True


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
    try: k = llm.ask(WHO, _head(br) + f'\nالنص الكامل:\n{say[:6000]}\n\nأعد حزمة نشر JSON: {{"titles":["5 عناوين صادقة أقل من 60 حرفاً"],"description":"أول سطرين يشدّان ثم ملخص","tags":[],"hashtags":["3"],"comment":"سؤال للتثبيت","thumbnail":{{"texts":["نصّان مختلفان، كل واحد كلمتان إلى أربع: مَن أو ماذا + ما حدث له. يفهمه من لم يسمع بالقصة، ولا يكرر العنوان، ولا كلام عام مثل «سر غامض»"],"scene":1}}}}', js=True, light=True, log=log, check=chk)
    except ApiError as e: log(f"حزمة النشر بالطريقة البسيطة: {e}"); return simple_pack(b)
    w, _ = council.choose(f"اختر عنوان الفيديو على يوتيوب: صادق مع القصة، يثير الفضول، وواضح لأول نظرة. القصة: {say[:1500]}", k["titles"], log, want=3); k["titles"].insert(0, k["titles"].pop(w)); return k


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
    L9, C9 = ([], []) if cast else dialogue(br.get("script") or "")
    if C9:  # نص فيه حوار: كل متكلم شخصية بصوتها
        b = offline({**br, "script": "\n".join(x["say"] for x in L9)}); tone = ["#5fa3c4", "#c7604f", "#5f9a6d", "#8a6fb8", "#d08a3f"]
        b["characters"] += board.clean({"characters": [{**c, "look": {"outfit": "dress" if c["voice"] == "f" else "robe", "hairStyle": "long" if c["voice"] == "f" else "short", "lashes": c["voice"] == "f", "top": tone[i % 5]}} for i, c in enumerate(C9)], "scenes": [{"narration": "س"}]})[0]["characters"]; return voices_of(b, L9)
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
