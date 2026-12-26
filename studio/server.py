"""الخادم: محلي افتراضياً. أي فتح على الشبكة يتطلب كلمة دخول."""
from __future__ import annotations
import hmac, ipaddress, os, pathlib, re, secrets, threading, time, traceback
from flask import Flask, Response, jsonify, request, send_file, make_response, redirect
from . import board, books, cast, channel, claudecode, codex, config, council, director, film3d, guides, inputs, learn, llm, memory, moving, net, review, pipeline as pl, skills, stills, tales, voice, voices, audio, __version__, packs, playbook
from .net import ApiError

app = Flask(__name__, static_folder=None); app.config["MAX_CONTENT_LENGTH"] = 1_600_000_000; app.json.ensure_ascii = False; app.json.sort_keys = False
WEB = config.ROOT / "web"; ACCESS = {"token": "", "hosts": set()}; TASKS = {}
_fails = []


def task(name, fn):
    """عمل قصير في الخلفية مثل تثبيت مهارة."""
    if any(t["name"] == name and t["status"] == "run" for t in TASKS.values()): raise ApiError("هذا العمل جارٍ الآن", fatal=True)
    i = secrets.token_hex(5); t = TASKS[i] = {"id": i, "name": name, "status": "run", "log": []}
    def go():
        try: t["result"] = fn(lambda m: t["log"].append(config.redact(m)[:300])); t["status"] = "ok"
        except Exception as e: t["status"] = "error"; t["error"] = config.redact(str(e) or type(e).__name__)[:400]
    threading.Thread(target=go, daemon=True).start()
    for k in list(TASKS)[:-40]: TASKS.pop(k, None)
    return jsonify(t)


def _host_ok(h):
    h = (h or "").lower(); n = h.rsplit(":", 1)[0].strip("[]") if not h.endswith("]") else h.strip("[]")
    return n in ("localhost", "127.0.0.1", "::1") or n in ACCESS["hosts"] or bool(ACCESS["token"]) or bool(ACCESS.get("open")) and n.endswith(".litng.ai")  # يمنع DNS rebinding في الوضع المحلي


@app.before_request
def guard():
    if not _host_ok(request.host): return jsonify(error="عنوان غير مسموح"), 403
    if ACCESS["token"]:
        if request.path in ("/login", "/login.css", "/login.js", "/font-bold", "/font-regular"):
            return None
        if not hmac.compare_digest(request.cookies.get("alf", "").encode(), ACCESS["token"].encode()):
            return (jsonify(error="سجّل الدخول"), 401) if request.path.startswith("/api/") else redirect("/login")
    if request.method not in ("GET", "HEAD"):  # لا يستطيع موقع آخر أن يأمر استوديوك
        if request.headers.get("X-Alf") != "1" and request.path != "/login": return jsonify(error="طلب مرفوض"), 403


@app.after_request
def headers(r):
    r.headers["X-Content-Type-Options"] = "nosniff"; r.headers["Referrer-Policy"] = "same-origin"  # no-referrer يجعل Origin فارغاً، فترفض بوابة Lightning أي إرسال
    r.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; form-action 'self'"
    if request.path.startswith("/api/"): r.headers["Cache-Control"] = "no-store"
    return r


@app.errorhandler(Exception)
def oops(e):
    code = getattr(e, "code", None)
    if isinstance(e, (ApiError, ValueError)): return jsonify(error=config.redact(str(e))), 400
    if code == 413: return jsonify(error="الملف أكبر من المسموح"), 413
    if isinstance(code, int) and code < 500: return jsonify(error="غير موجود" if code == 404 else "طلب غير صحيح"), code
    print(config.redact(traceback.format_exc())); return jsonify(error=f"خطأ داخلي: {type(e).__name__}"), 500


@app.route("/login", methods=["GET", "POST"])
def login():
    if not ACCESS["token"]: return jsonify(ok=True) if request.headers.get("X-Alf") == "1" else redirect("/")  # بلا كلمة: لا نعرض صفحة الدخول أصلاً
    if request.method == "POST":
        now = time.time(); _fails[:] = [t for t in _fails if now - t < 60]
        if len(_fails) >= 8: return "محاولات كثيرة، انتظر دقيقة", 429
        if hmac.compare_digest(request.form.get("p", "").strip().encode(), ACCESS["token"].encode()):
            r = jsonify(ok=True) if request.headers.get("X-Alf") == "1" else redirect("/"); r.set_cookie("alf", ACCESS["token"], max_age=30 * 86400, httponly=True, samesite="Strict" if not request.headers.get("X-Forwarded-Proto") else "Lax", secure=request.headers.get("X-Forwarded-Proto") == "https"); return r
        _fails.append(now)
        if request.headers.get("X-Alf") == "1": return jsonify(error="كلمة الدخول غير صحيحة. الحروف الكبيرة والصغيرة تختلف."), 403
        bad = '<p role="alert" style="color:#ff9a8a;margin:0 0 10px">كلمة الدخول غير صحيحة. انسخها كاملة من الطرفية: الحروف الكبيرة والصغيرة تختلف.</p>'
    else: bad = ""
    return '<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>الدخول</title><link rel="stylesheet" href="/login.css"><form class="login" method="post"><h1>استوديو ألف</h1><label for="p">كلمة الدخول</label><input id="p" name="p" type="password" autocomplete="current-password" autocapitalize="off" autofocus>' + bad + '<button class="btn main">دخول</button></form><script src="/login.js"></script>'


@app.get("/")
def home(): return send_file(WEB / "index.html")
@app.get("/<path:f>")
def static_(f):
    if f == "logo.png": return send_file(next(p for p in (config.DATA / "logo.png", config.ROOT / "assets/channel/logo.png") if p.exists()))
    if f in ("font-bold", "font-regular"):
        p = config.font_file("bold" in f); return send_file(p) if p else ("", 404)
    if re.fullmatch(r"styles/[a-z]{3,20}\.jpg", f): return send_file(WEB / f, max_age=86400) if (WEB / f).exists() else ("", 404)
    if f not in ("app.css", "app.js", "login.css", "login.js", "icon.png", "manifest.webmanifest"): return jsonify(error="غير موجود"), 404
    return send_file((config.ROOT / "assets/channel/avatar.png") if f == "icon.png" else WEB / ("app.css" if f == "login.css" else f))


@app.get("/api/state")
def state():
    s = config.settings(); return jsonify(version=__version__, kits={k: v[:2] for k, v in director.KITS.items()}, endings={k: v[0] for k, v in director.ENDINGS.items()}, teller=bool(film3d.talk_set()), painter=codex.linked(), channel=s["channel"], voice=s["voice"], render=s["render"], images=s["images"], learn=s["learn"], animals=s["animals"], hear=s["hear"], sound=s["sound"], why={k: v[0] for k, v in memory.WHY.items()}, claude={"when": s["llm"]["claude"], "model": s["llm"]["claude_model"]}, keys=config.key_status(), styles=board.STYLES, d3={"chars": film3d.CHARS, "kits": film3d.KITS, "seconds": film3d.SECONDS, "stories": film3d.STORIES, "talk": bool(film3d.talk_set())}, voices=voices.every(), voiceGroups=voices.groups(), moods=list(audio.MOODS), sets=board.SETS, times=board.TIMES, types=board.TYPES, actions=board.ACTIONS, emotions=board.EMOTIONS, fx=board.FX, now=pl.NOW["id"], brain=codex.linked() or claudecode.linked() or any(config.key(k) for k in ("anthropic", "gemini", "groq", "openrouter", "zai", "requesty", "pollinations", "huggingface")) or bool(config.key("cloudflare") and config.key("cloudflare_account")))
@app.get("/api/doctor")
def doctor(): return jsonify(config.doctor())
@app.post("/api/settings")
def set_settings():
    b = request.get_json() or {}; ch = b.get("channel") or {}; p = {}
    if ch: p["channel"] = {k: board.text(ch[k], 200) for k in ("name", "tagline", "cta", "topic", "audience", "dialect") if k in ch} | ({"mark": ch["mark"] is True} if "mark" in ch else {}) | ({"palette": {k: board.color(v, "#000000") for k, v in ch["palette"].items() if k in config.DEFAULTS["channel"]["palette"]}} if isinstance(ch.get("palette"), dict) else {})
    v = b.get("voice") or {}
    if v: p["voice"] = ({"engine": v["engine"]} if v.get("engine") in ("auto", *voices.ORDER, "none") else {}) | ({"name": v["name"]} if v.get("name") in voices.every() else {}) | ({"rate": v["rate"]} if re.fullmatch(r"[+-]\d{1,2}%", str(v.get("rate"))) else {})
    im = b.get("images") or {}
    if im: p["images"] = ({"watermarked": im["watermarked"] is True} if "watermarked" in im else {}) | ({"local_url": im["local_url"]} if re.fullmatch(r"(https?://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+)(:\d+)?/?)?", str(im.get("local_url", "x"))) else {})
    r = b.get("render") or {}
    if r: p["render"] = {k: int(board.num(r[k], lo, hi, d)) for k, lo, hi, d in (("fps", 24, 60, 30), ("workers", 0, 16, 0)) if k in r} | ({"quality": str(r["quality"])} if str(r.get("quality")) in ("720", "1080", "1440", "2160") else {})
    if isinstance(b.get("sound"), dict) and "real" in b["sound"]: p["sound"] = {"real": b["sound"]["real"] is True}
    if isinstance(b.get("animals"), dict) and "real" in b["animals"]: p["animals"] = {"real": b["animals"]["real"] is True}
    if isinstance(b.get("hear"), dict) and "auto" in b["hear"]: p["hear"] = {"auto": b["hear"]["auto"] is True}
    if isinstance(b.get("learn"), dict) and "auto" in b["learn"]: p["learn"] = {"auto": b["learn"]["auto"] is True}
    cl = b.get("claude") or {}
    if cl: p["llm"] = ({"claude": cl["when"]} if cl.get("when") in ("first", "review", "backup") else {}) | ({"claude_model": cl["model"]} if cl.get("model") in llm.CLAUDE else {})
    cx = b.get("codex") or {}
    if cx: p["llm"] = p.get("llm", {}) | ({"codex": cx["when"]} if cx.get("when") in ("first", "review", "backup", "off") else {}) | ({"codex_effort": cx["effort"]} if cx.get("effort") in codex.LEVEL else {})
    cc = b.get("claudecode") or {}
    if cc: p["llm"] = p.get("llm", {}) | ({"cc": cc["when"]} if cc.get("when") in ("first", "after", "review", "backup", "off") else {}) | ({"cc_model": cc["model"]} if cc.get("model") in claudecode.MODELS else {})
    gm = b.get("gemini") or {}
    if gm: p["llm"] = p.get("llm", {}) | ({"gem": gm["when"]} if gm.get("when") in ("first", "after") else {}) | ({"gem_model": gm["model"]} if gm.get("model") in llm.GEMINI else {})
    ro = b.get("roles") or {}
    if ro:
        d, L = ro.get("director"), ro.get("reviewers"); q = ({"director": d} if d == "auto" or d in llm.MAIN else {}) | ({"reviewers": [x for x in llm.MAIN if x in L]} if isinstance(L, list) else {}); s = config.settings()["llm"]
        for x, k in (("codex", "codex"), ("claudecode", "cc")):  # من اخترته لدور لا يبقى «متوقفاً»
            if s[k] == "off" and (q.get("director") == x or x in q.get("reviewers", [])): q[k] = "backup"
        p["llm"] = p.get("llm", {}) | q
    return jsonify(config.save_settings(p))
@app.get("/api/roles")
def roles_():
    """من المخرج ومن المدققون، ومن سيرد فعلاً لو بدأ العمل الآن."""
    s = config.settings()["llm"]; on = {"codex": codex.linked(), "claudecode": claudecode.linked(), "gemini": bool(config.key("gemini")), "free": any(llm.kind(p) == "free" for p in llm.available())}
    return jsonify(director=s["director"], reviewers=s["reviewers"], brains=[{"id": k, "name": n, "on": on[k]} for k, n in llm.MAIN.items()], now={"director": llm.now("director"), **{w: llm.now("review:" + w) for w in ("story", "picture", "motion", "language")}, "sound": "Gemini" if on["gemini"] else ""})
@app.get("/api/guides")
def gd_(): return jsonify(list=guides.listing(), mine=guides.mine(), most=guides.MOST)
@app.post("/api/guides/mine")
def gd_mine(): return jsonify(mine=guides.save((request.get_json() or {}).get("text")))
@app.get("/api/guides/<w>.md")
def gd_file(w):
    if w not in ("all", "director"): return jsonify(error="غير موجود"), 404
    return Response(guides.text(w), mimetype="text/markdown; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="alf-{w}-guide.md"'})
@app.get("/api/gemini")
def gm_(): s = config.settings()["llm"]; return jsonify(linked=bool(config.key("gemini")), when=s["gem"], model=s["gem_model"], models=llm.GEMINI, why="" if llm.free_now("gemini", s["gem_model"]) else net.COOL.why.get("llm:gemini:" + s["gem_model"], ""))
@app.post("/api/gemini/test")
def gm_test():
    def go(log):
        if not config.key("gemini"): raise ApiError("أضف مفتاح Gemini أولاً", fatal=True)
        m = config.settings()["llm"]["gem_model"]; llm.deadline(60); t = llm.one("gemini", m, "أجب بكلمة واحدة.", "قل: جاهز", temp=0); net.COOL.ok("llm:gemini:" + m); return t.strip()[:80]
    return task("تجربة Gemini", go)
@app.get("/api/claudecode")
def cc_(): return jsonify(claudecode.status("fresh" in request.args))
@app.post("/api/claudecode/logout")
def cc_out(): claudecode.logout(); return jsonify(claudecode.status())
@app.post("/api/claudecode/test")
def cc_test():
    def go(log):
        if not claudecode.linked(True): raise ApiError("الحساب غير مربوط بعد", fatal=True)
        m = config.settings()["llm"].get("cc_model", "sonnet"); t = claudecode.ask(m, "أجب بكلمة واحدة.", "قل: جاهز", False, (), 0, 90); net.COOL.ok("llm:claudecode"); net.COOL.ok("llm:claudecode:" + m); return t[:80]
    return task("تجربة Claude", go)
@app.get("/api/codex")
def cx_(): return jsonify(codex.status())
@app.post("/api/codex/login")
def cx_in(): return task("ربط ChatGPT", codex.login)
@app.post("/api/codex/logout")
def cx_out(): codex.logout(); return jsonify(codex.status())
@app.post("/api/codex/test")
def cx_test():
    def go(log):
        if not codex.linked(True): raise ApiError("الحساب غير مربوط بعد", fatal=True)
        t = codex.ask("auto", "أجب بكلمة واحدة.", "قل: جاهز", False, (), 0, 90); net.COOL.ok("llm:codex"); net.COOL.ok("llm:codex:auto"); return t[:80]
    return task("تجربة ChatGPT", go)
@app.post("/api/keys")
def keys(): config.save_keys(request.get_json() or {}); net.COOL.clear(); return jsonify(config.key_status())
@app.post("/api/keys/test")
def keys_test():
    from . import images, llm
    def go(log):
        out = []; net.COOL.clear()
        for p in llm.available():
            try: llm.ask("أجب بكلمة واحدة.", "قل: جاهز", log=log, temp=0); out.append("العقل يعمل"); break
            except ApiError as e: out.append(str(e)); break
        else: out.append("لا يوجد عقل مفعّل")
        c = images.get("a red clay jar on a wooden table", config.DATA / "test.jpg", asp="1:1", log=log); out.append(f"الصور تعمل عبر {c['provider']}" if c else "لم ينجح أي مولّد صور؛ الرسم بالكود يعمل")
        v = voice.speak("مرحباً بكم في القناة", config.DATA / "test.wav", name=config.settings()["voice"]["name"], log=log); out.append(f"الصوت يعمل عبر {v['engine']}" if v["file"] else "لا صوت آلي متاح"); return out
    return task("فحص المفاتيح", go)
@app.get("/api/brains")
def brains(): return jsonify(council.status())
@app.post("/api/brains/test")
def brains_test(): return task("أسأل كل العقول", lambda log: council.status(True, log))
SAMPLE = {"iraqi": "شلونكم؟ الليلة أحچيلكم قصة صارت ببيت قديم على شط دجلة.", "msa": "في تلك الليلة، توقفت ساعات المدينة كلها... إلا ساعة واحدة."}
@app.post("/api/voice/test")
def voice_test():
    """يسمعك الصوت قبل أن تختاره. تُحفظ العينة حتى لا تستهلك حدك مرتين."""
    b = request.get_json() or {}; v = str(b.get("voice")); d = b.get("dialect") if b.get("dialect") in director.DIALECT else config.settings()["channel"]["dialect"]
    if v not in voices.every(): return jsonify(error="صوت غير معروف"), 400
    if v == "auto": v = voices.narrator(voices.chain()[0]); 
    k = re.sub(r"[^\w-]", "_", v) + "_" + d; f = config.DATA / "samples" / f"{k}.wav"; f.parent.mkdir(exist_ok=True)
    def go(log):
        if not f.exists(): voice.one(SAMPLE["iraqi" if d == "iraqi" else "msa"], f, v, style=voices.style(d, mood="mystery"), dialect=d, log=log)
        return f"/api/voice/sample/{k}"
    return task("عينة صوت", go)
@app.get("/api/voice/sample/<k>")
def voice_sample(k):
    f = config.DATA / "samples" / (re.sub(r"[^\w-]", "", k) + ".wav"); return send_file(f, mimetype="audio/wav", conditional=True) if f.exists() else (jsonify(error="غير موجود"), 404)
@app.post("/api/voice/refresh")
def voice_refresh(): return task("أصوات حسابك", voices.refresh)
@app.get("/api/task/<i>")
def task_(i): return jsonify(TASKS[i]) if i in TASKS else (jsonify(error="انتهى"), 404)


@app.get("/api/books")
def bk(): return jsonify(**books.library(), done=len(books.used()))
@app.post("/api/books/open")
def bk_open(): i = str((request.get_json() or {}).get("id")); books.book(i); return task("أفتح كتاباً " + i, lambda log: books.stories(i, log))
@app.post("/api/books/read")
def bk_read():
    b = request.get_json() or {}; k, u, f = (str(b.get(x) or "").strip() for x in ("key", "url", "file"))
    if b.get("surprise"): return task("أختار حكاية", books.surprise)
    if not (k or u or f): raise ApiError("اختر حكاية أو ضع رابطاً", fatal=True)
    if u and not u.startswith("https://"): raise ApiError("الرابط يجب أن يبدأ بـ https://", fatal=True)
    return task("أقرأ حكاية " + (k or u or f), lambda log: books.digest(k=k, url=u, pages=int(board.num(b.get("pages"), 1, 8, 1)), fid=f, log=log))


@app.get("/api/skills")
def skills_():
    have = {m["id"]: m for m in skills.installed()}; import importlib.util as iu
    cat = [{**c, "installed": have.pop(c["id"], None), "lib": bool(iu.find_spec(c["pip"])) if c.get("pip") else None} for c in skills.CATALOG]; return jsonify(catalog=cat, mine=list(have.values()))
@app.post("/api/skills/install")
def sk_install():
    b = request.get_json() or {}
    if b.get("all"):
        def go(log):
            bad = []
            for c in skills.CATALOG:
                try: m = skills.install("https://github.com/" + c["repo"], log); log(f"✓ {m['title']}: {m['files']} ملف")
                except Exception as e: bad.append(c["title"]); log(f"✗ {c['title']}: {e}")
            if bad: raise ApiError(f"ثُبتت {len(skills.CATALOG) - len(bad)} وفشلت: " + "، ".join(bad))
            return "ثُبتت المهارات السبع"
        return task("تثبيت المهارات", go)
    if b.get("pip"): return task("مكتبة " + str(b["pip"]), lambda log: skills.pip_install(b["pip"], log))
    skills.parse(str(b.get("url", ""))); return task("تثبيت " + b["url"], lambda log: skills.install(b["url"], log))
@app.post("/api/skills/upload")
def sk_up(): f = request.files["file"]; return jsonify(skills.install_file(f.filename or "skill", f.stream.read(60_000_000)))
@app.get("/api/packs")
def pk(): return jsonify(packs.every())
@app.post("/api/packs/upload")
def pk_up(): f = request.files["file"]; return jsonify(packs.install(f.filename or "pack.zip", f.stream.read(150_000_000)))
@app.get("/api/packs/<i>/<int:n>")
def pk_wav(i, n):
    f = packs.path(i, n); return send_file(f, mimetype="audio/wav", conditional=True) if f.exists() else (jsonify(error="غير موجود"), 404)
@app.post("/api/packs/<i>/<a>")
def pk_act(i, a):
    if a == "remove": packs.remove(i); return jsonify(ok=True)
    if a in ("on", "off"): return jsonify(packs.toggle(i, a == "on", (request.get_json(silent=True) or {}).get("rights") is True))
    return jsonify(error="أمر غير معروف"), 400
@app.get("/api/skills/search")
def sk_seek(): return jsonify(skills.seek(request.args.get("q", "")))
@app.get("/api/skills/<i>/text")
def sk_text(i): return jsonify(text=skills.read(i))
@app.post("/api/skills/learn")
def sk_learn():
    """يشاهد فيديو ويحوّل ما فيه إلى مهارة يقرؤها المخرج."""
    b = request.get_json() or {}; url, fid = str(b.get("url") or "").strip(), str(b.get("file") or ""); learn.check(url, fid)
    if b.get("report"): return task("أحلل فيديو", lambda log: learn.report(url, fid, log))
    return task("أتعلم من فيديو", lambda log: learn.run(url, fid, str(b.get("goal") or "")[:300], log))
@app.post("/api/skills/<i>/<a>")
def sk_act(i, a):
    if a == "remove": skills.remove(i); return jsonify(ok=True)
    if a in ("on", "off"): return jsonify(skills.toggle(i, a == "on"))
    return jsonify(error="غير موجود"), 404


@app.post("/api/files")
def up(): f = request.files["file"]; return jsonify(inputs.add(f.filename or "x", f.stream, 0))
@app.post("/api/logo")
def logo():
    from PIL import Image
    im = Image.open(request.files["file"].stream).convert("RGBA"); im.thumbnail((1200, 1200)); im.save(config.DATA / "logo.png"); return jsonify(ok=True)
@app.get("/api/files/<i>")
def file_(i):
    m = inputs.get(i)
    if not m: return jsonify(error="غير موجود"), 404
    p = pathlib.Path(m["path"]); t = p.with_name(m["id"] + ".thumb.jpg"); return send_file(t if m["kind"] == "video" and t.exists() else p, conditional=True, mimetype="text/plain" if m["kind"] == "text" else None)


@app.get("/api/projects")
def projects(): return jsonify(pl.listing())
@app.post("/api/projects")
def new(): return jsonify(pl.create(request.get_json() or {}))
@app.get("/api/projects/<i>")
def one(i): p = pl.load(i); return jsonify({**p, "prompts": stills.prompts(p["board"], p["brief"])} if stills.is_(p["brief"]) and p.get("board") else p)
@app.put("/api/projects/<i>/board")
def put(i): return jsonify(pl.edit(i, request.get_json()))
@app.post("/api/projects/<i>/<a>")
def act(i, a):
    b = request.get_json(silent=True) or {}
    if a == "next": return jsonify(pl.next_part(i))
    if a == "fix": return jsonify(review.fix(i, b.get("ids") or [], b.get("make") is True))
    if a == "ignore": return jsonify(review.ignore(i, str(b.get("id"))))
    if a == "rate":
        p = pl.load(i); up = b.get("up") is True; why = [str(w) for w in b.get("why") or []][:5]; memory.rate(i, p["title"], (p.get("board") or {}).get("style", ""), up, why); t = board.text(b.get("text"), 180); t and channel.learn(t); pl.patch(i, rate={"up": up, "why": why}); return jsonify(ok=True)
    if a == "pics":
        p = pl.load(i)
        if p["status"] in ("working", "queued"): raise ApiError("انتظر انتهاء العمل الحالي", fatal=True)
        B, br = stills.place(p, [str(x) for x in b.get("files") or []][:60], b.get("at") if isinstance(b.get("at"), int) else None); return jsonify(pl.patch(i, board=B, brief=br))
    if a == "undo": return jsonify(review.undo(i))
    if a == "tell": t = board.text(b.get("text"), 600); return task("إصلاح " + i, lambda log: review.tell(i, t, log))
    if a in ("make", "plan", "review"): return jsonify(pl.go(i, a, **b))
    if a == "stop": pl.stop(i); return jsonify(ok=True)
    if a == "delete": pl.delete(i); return jsonify(ok=True)
    if a == "concept":
        p = pl.load(i); c = p["concepts"]["concepts"][int(b["n"])]; p["brief"].pop("saga", None); p["brief"]["topic"] = f"{c['title']}. {c['angle'] if 'angle' in c else ''}"; p["brief"]["notes"] = (p["brief"]["notes"] + f" التزم بهذه الفكرة: {c.get('hook', '')}").strip()[:1500]; pl.save(p); return jsonify(pl.go(i, "plan"))
    return jsonify(error="غير موجود"), 404
@app.get("/api/projects/<i>/preview/<int:n>")
def preview(i, n):
    """صورة سريعة لمشهد واحد قبل صناعة الفيديو كله."""
    from .render import Stage
    p = pl.load(i); b = p["board"]; s = b["scenes"][n]
    if s.get("tell") and film3d.talk_set(): return send_file(film3d.TALK / ("b_001.jpg" if p["brief"]["aspect"] == "9:16" else "wide.jpg"), mimetype="image/jpeg")
    V = [dict(zip(("words", "dur"), voice.silent(s["narration"])), file=None)]; s = dict(s); im = {}; W9 = pl.folder(i) / "work" / "pv"; s.get("media") and s["type"] in ("image", "product") and (W9.mkdir(parents=True, exist_ok=True), stills.dress(s, 0, W9, im)); im = {k: v.replace("/p/work/", "/p/work/pv/") for k, v in im.items()}; f, vx = board.compile({**b, "scenes": [s]}, V, images=im, aspect=p["brief"]["aspect"], palette=config.settings()["channel"]["palette"], brand=config.settings()["channel"], quality=540, end=False); f["env"] = pl.env(vx, f["dur"], b)
    with Stage(f, pl.folder(i)) as st: d = st.shot(f["dur"] * .62, .85)
    r = make_response(d); r.headers["Content-Type"] = "image/jpeg"; return r
@app.get("/api/projects/<i>/file/<f>")
def pfile(i, f):
    if f not in ("video.mp4", "captions.srt", "publish.txt", "thumb1.jpg", "thumb2.jpg"): return jsonify(error="غير موجود"), 404
    p = pl.folder(i) / f; t = re.sub(r"[^\w\- ]", "", pl.load(i)["title"])[:60].strip() or "video"
    return send_file(p, conditional=True, as_attachment="dl" in request.args, download_name=f"{t}{'' if f == 'video.mp4' else ' ' + p.stem}{p.suffix}") if p.exists() else (jsonify(error="غير موجود"), 404)


@app.get("/api/moving")
def mv(): return jsonify(list=moving.listing(), motions=moving.motions(), backs={k: v[0] for k, v in moving.BACKS.items()}, joints=moving.AR, bones=moving.BONES)
@app.post("/api/moving")
def mv_add():
    m = inputs.get((request.get_json() or {}).get("file"))
    if not m or m["kind"] != "image": raise ApiError("اختر صورة الرسمة أولاً", fatal=True)
    return task("رسمة جديدة", lambda log: moving.add(m["path"], log))
@app.post("/api/moving/<i>/make")
def mv_make(i): b = request.get_json() or {}; moving.where(i); return task("تحريك الرسمة", lambda log: moving.make(i, b, log))
@app.post("/api/moving/<i>/delete")
def mv_del(i): moving.remove(i); return jsonify(ok=True)
@app.get("/moving/<i>/<n>")
def mv_file(i, n): f = moving.file(i, n); return send_file(f, conditional=True, as_attachment="dl" in request.args, download_name="رسمتي تتحرك.mp4" if n == "out.mp4" else n) if f else (jsonify(error="غير موجود"), 404)
@app.get("/api/cast")
def cast_(): return jsonify(cast=cast.listing(), ages=cast.AGES)
@app.get("/cast/<i>/<n>")
def cast_file(i, n): f = cast.file(i, n); return send_file(f, mimetype="image/webp", max_age=3600) if f else (jsonify(error="غير موجود"), 404)
@app.post("/api/cast")
def cast_add():
    b = request.get_json() or {}; m = inputs.get(str(b.get("file") or ""))
    if not m or m["kind"] != "image": raise ApiError("ارفع صورة الشخصية أولاً", fatal=True)
    return task("شخصية جديدة", lambda log: cast.add(m["path"], b.get("name"), b.get("voice"), b.get("age"), log))
@app.post("/api/cast/<i>/delete")
def cast_del(i): cast.remove(i); return jsonify(ok=True)
@app.post("/api/memory/forget")
def mem_forget(): from_ = str((request.get_json(silent=True) or {}).get("k", "")); memory.forget(from_); return jsonify(ok=True)
@app.post("/api/lessons/<int:i>/forget")
def lesson_forget(i): channel.forget(i); return jsonify(ok=True)
@app.get("/api/picstories")
def picstories(): return jsonify(config.read_json(config.ROOT / "studio/picstories.json", []))
@app.get("/api/projects/<i>/pics.zip")
def pics_zip(i):
    """صور الفيديو بترتيبها، ومعها وصف حركة لكل صورة، ليحوّلها صاحب القناة إلى مقاطع في موقع آخر ثم يعيدها."""
    import io, zipfile
    p = pl.load(i); b = p.get("board"); w = pl.folder(i) / "work"; m = io.BytesIO(); T = []; n = 0
    with zipfile.ZipFile(m, "w") as z:
        for x in (stills.prompts(b, p["brief"]) if b else []):
            s = b["scenes"][x["scene"] - 1]; u = inputs.get(s["media"]) if s.get("media") else None; f = pathlib.Path(u["path"]) if u and u["kind"] == "image" else w / f"i_{pl.Job.pic(s, p['brief'], b['style'])}.jpg"
            if f.is_file(): n += 1; z.write(f, f"{x['n']:02d}{f.suffix}"); T.append(f"{x['n']:02d}: {x['move'] or 'Subtle natural movement, slow push in.'} Keep the face, clothes and place exactly the same. No text.")
        z.writestr("motion.txt", "\n\n".join(T))
    if not n: raise ApiError("لا توجد صور مرسومة بعد. اصنع الفيديو أولاً", 404, fatal=True)
    return Response(m.getvalue(), mimetype="application/zip", headers={"Content-Disposition": f'attachment; filename="pictures-{i}.zip"'})
@app.get("/api/stories")
def stories_(): return jsonify(tales.listing())
@app.post("/api/stories")
def tell_():
    b = request.get_json() or {}
    return jsonify(pl.tale(b))
@app.post("/api/ideas")
def ideas(): t = board.text((request.get_json() or {}).get("topic"), 200); return task("أفكار", lambda log: channel.ideas(t, log))
@app.post("/api/analytics")
def analytics(): return jsonify(channel.analyze(request.files["file"].stream.read(8_000_000).decode("utf-8-sig", "ignore")))
@app.get("/api/channel")
def ch(): m = channel.memory(); return jsonify(growth=memory.growth(), playbook=playbook.listing(), memory=memory.listing(), lessons=[x["t"] for x in m.get("lessons", [])], stats=m.get("stats"), episodes=[{k: e.get(k) for k in ("title", "style", "world", "at")} for e in m.get("episodes", [])][::-1])


def run(host="127.0.0.1", port=7860, open_browser=True):
    local = host in ("127.0.0.1", "localhost", "::1"); cs = os.environ.get("CODESPACE_NAME"); ACCESS["token"] = os.environ.get("ALF_PASSWORD", "")
    if cs: ACCESS["hosts"].add(f"{cs}-{port}.{os.environ.get('GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN', 'app.github.dev')}".lower())
    ACCESS["open"] = os.environ.get("ALF_OPEN") == "1" and not ACCESS["token"]  # بلا كلمة: الحماية من Lightning وحده، حين يكون المنفذ لصاحبه فقط
    if not local and not ACCESS["token"] and not ACCESS["open"]: ACCESS["token"] = secrets.token_urlsafe(9)
    pl.start(); url = f"http://{'127.0.0.1' if local or host == '0.0.0.0' else host}:{port}"; print(f"\n  استوديو ألف {__version__}\n  افتح: {url}")
    if ACCESS["token"] and not local: print(f"  كلمة الدخول: {ACCESS['token']}")
    print("  للإيقاف: Ctrl+C\n", flush=True)
    if open_browser and local and not cs: import webbrowser; threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    try: from waitress import serve; serve(app, host=host, port=port, threads=12, max_request_body_size=1_600_000_000, channel_timeout=900)
    except ImportError: app.run(host, port, threaded=True, debug=False)
