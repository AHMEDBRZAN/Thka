"""عقل ChatGPT عن طريق Codex، الأداة الرسمية من OpenAI. يعمل باشتراك صاحب القناة نفسه بلا مفتاح API.
الدخول يتم في صفحة OpenAI برمز مؤقت: لا كلمة سر تمر من هنا. وملف الدخول يبقى في data ولا يُرفع إلى GitHub."""
from __future__ import annotations
import base64, hashlib, os, pathlib, platform, re, shutil, signal, subprocess, tarfile, tempfile, threading, time
from . import config, net
from .net import ApiError

BOX = lambda: config.DATA / "tools" / "codex"
HOME = lambda: config.DATA / "codex_home"
# نريد عقلاً يكتب فقط: بلا أوامر على الجهاز، ولا متصفح، ولا إضافات
OFF = "shell_tool unified_exec apps plugins browser_use computer_use image_generation hooks view_image multi_agent".split()
LEVEL = {"low": "سريع", "medium": "متوسط", "high": "عميق وبطيء"}
_LOCK = threading.Lock(); _IN = {}; _SEEN = {"at": 0, "ok": False}


def native():
    """برنامج Codex نفسه، بلا Node: يوجد داخل حزمته. فإن شُغّل الاستوديو بلا node في مساره بقي الربط يعمل."""
    x = "codex.exe" if os.name == "nt" else "codex"
    L = [f for r in (BOX() / "native", BOX() / "node_modules" / "@openai") if r.is_dir() for f in r.glob(f"**/vendor/*/*/{x}") if f.is_file()]
    if not L: return None
    f = L[0]
    if os.name != "nt" and not os.access(f, os.X_OK): f.chmod(0o755)
    return str(f)
def binary():
    if n := native(): return n
    p = BOX() / "node_modules" / ".bin" / ("codex.cmd" if os.name == "nt" else "codex"); return str(p) if p.exists() and shutil.which("node") else shutil.which("codex")
def _env():
    """بيئة نظيفة: مفاتيح الاستوديو لا تصل إلى Codex."""
    HOME().mkdir(parents=True, exist_ok=True)
    try: os.chmod(HOME(), 0o700)
    except OSError: pass
    return {**clean_env(), "CODEX_HOME": str(HOME()), "NO_COLOR": "1"}
def clean_env(): return {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "TMPDIR", "SYSTEMROOT", "USERPROFILE", "APPDATA", "TEMP", "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS")}
def linked(fresh=False):
    """هل الحساب مربوط؟ نسأل الأداة نفسها مرة كل خمس دقائق."""
    b = binary()
    if not b or not HOME().exists() or not fresh and not (HOME() / "auth.json").exists(): return False
    if not fresh and time.time() - _SEEN["at"] < 300: return _SEEN["ok"]
    try: ok = subprocess.run([b, "login", "status"], capture_output=True, text=True, env=_env(), timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired): ok = False
    _SEEN.update(at=time.time(), ok=ok); return ok


def status():
    s = config.settings()["llm"]; j = _IN if _IN.get("p") and _IN["p"].poll() is None else {}
    return {"ready": bool(binary()), "linked": linked(), "when": s.get("codex", "first"), "effort": s.get("codex_effort", "low"), "url": j.get("url", ""), "code": j.get("code", ""), "why": net.COOL.why.get("llm:codex", "") if not net.COOL.ready("llm:codex") else ""}


REG = "https://registry.npmjs.org/@openai/codex/"
def fetch(log=print):
    """ينزّل برنامج Codex الرسمي من سجل npm مباشرة، ويطابق بصمته، بلا Node ولا npm."""
    o = {"Linux": "linux", "Darwin": "darwin", "Windows": "win32"}.get(platform.system()); c = {"x86_64": "x64", "amd64": "x64", "aarch64": "arm64", "arm64": "arm64"}.get(platform.machine().lower())
    if not o or not c: raise ApiError("هذا الجهاز لا تدعمه أداة OpenAI", fatal=True)
    import requests
    try:
        v = requests.get(REG + "latest", timeout=30).json()["version"]; d = requests.get(REG + f"{v}-{o}-{c}", timeout=30).json()["dist"]
        if not d["tarball"].startswith("https://registry.npmjs.org/"): raise ValueError("عنوان غير متوقع")
        box = BOX() / "native"; tmp = BOX() / "native.part"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True); h = hashlib.sha512()
        with requests.get(d["tarball"], stream=True, timeout=60) as r, open(tmp / "p.tgz", "wb") as f:
            r.raise_for_status()
            for q in r.iter_content(1 << 20): f.write(q); h.update(q)
        if "sha512-" + base64.b64encode(h.digest()).decode() not in d["integrity"].split(): raise ValueError("البصمة لا تطابق، فلم أستعمله")
        with tarfile.open(tmp / "p.tgz") as t: t.extractall(tmp, filter="data") if hasattr(tarfile, "data_filter") else t.extractall(tmp, [m for m in t.getmembers() if m.isfile() and not m.name.startswith("/") and ".." not in m.name.split("/")])
        (tmp / "p.tgz").unlink(); shutil.rmtree(box, ignore_errors=True); tmp.rename(box)
    except (requests.RequestException, ValueError, KeyError, OSError, tarfile.TarError) as e: raise ApiError(f"تعذّر تنزيل أداة OpenAI: {str(e)[:160]}", fatal=True)


def install(log=print):
    if binary(): return
    log("أثبّت Codex من OpenAI، دقيقة تقريباً"); BOX().mkdir(parents=True, exist_ok=True); npm = shutil.which("npm") if shutil.which("node") else None
    if npm:
        try: subprocess.run([npm, "install", "--silent", "--no-fund", "--no-audit", "--prefix", str(BOX()), "@openai/codex"], capture_output=True, text=True, timeout=600)
        except (OSError, subprocess.TimeoutExpired): pass
    if not binary(): fetch(log)
    if not binary(): raise ApiError("نزلت أداة OpenAI لكنها غير مكتملة. جرّب مرة ثانية", fatal=True)


def login(log=print):
    """يبدأ الدخول برمز: يعيد رابط صفحة OpenAI والرمز، ويبقى ينتظر في الخلفية حتى يوافق صاحب الحساب."""
    install(log)
    if linked(True): return status()
    with _LOCK:
        stop(); p = subprocess.Popen([binary(), "login", "--device-auth"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding="utf8", errors="ignore", env=_env(), start_new_session=True); _IN.clear(); _IN.update(p=p, out="", url="", code="")
        def read(j=_IN, q=p):
            for ln in q.stdout:
                if j.get("p") is not q: return
                ln = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", ln); j["out"] = (j["out"] + ln)[-3000:]
                if (m := re.search(r"https://[a-z.]*openai\.com/\S+", ln)) and not j["url"]: j["url"] = m[0].rstrip(".,)")
                if (m := re.search(r"\b[A-Z0-9]{4}-[A-Z0-9]{4,6}\b", ln)) and not j["code"]: j["code"] = m[0]
            q.wait(); _SEEN["at"] = 0
        threading.Thread(target=read, daemon=True).start()
    log("أطلب رمز الدخول من OpenAI")
    for _ in range(80):
        if _IN["url"] and _IN["code"]: return status()
        if p.poll() is not None: break
        time.sleep(.25)
    said = " ".join(_IN["out"].split())[-200:]; stop()
    if re.search(r"(?i)no such file|not found|cannot execute|exec format|missing optional", said): raise ApiError(f"أداة OpenAI لم تعمل على جهاز الاستوديو، والمشكلة ليست من حسابك ({said})", fatal=True)
    raise ApiError("OpenAI لم تعطِ رمزاً. افتح ChatGPT ← الإعدادات ← الأمان، وفعّل الدخول برمز الجهاز لـ Codex، ثم جرّب مرة ثانية" + (f" ({said})" if said else ""), fatal=True)


def stop():
    p = _IN.get("p")
    if p and p.poll() is None: _kill(p)
    _IN.pop("p", None)
def _kill(p):
    try: os.killpg(p.pid, signal.SIGKILL) if os.name != "nt" else p.kill()
    except (OSError, ProcessLookupError): pass
def logout():
    stop()
    if binary() and HOME().exists(): subprocess.run([binary(), "logout"], capture_output=True, env=_env(), timeout=30)
    (HOME() / "auth.json").unlink(missing_ok=True); _SEEN.update(at=0, ok=False)


def run(cmd, data, env, cwd, wait, who):
    """يشغّل أداة خارجية بمهلة، ويقتلها كاملة عند الإيقاف أو التأخر."""
    try: p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, cwd=cwd, start_new_session=True)
    except OSError as e: raise ApiError(f"{who}: تعذّر تشغيل الأداة ({e})", 404)
    end = time.monotonic() + wait
    try:
        while True:
            try: return p.communicate(data, timeout=1)[0]
            except subprocess.TimeoutExpired:
                data = None; net.cancelled()
                if time.monotonic() > end: raise ApiError(f"{who}: لم يردّ خلال {int(wait)} ثانية")
    except BaseException: _kill(p); p.wait(); raise


def ask(model, system, user, js, images, temp, wait=150):
    """سؤال واحد ← جواب نصي. يعمل في مجلد فارغ مؤقت وبصلاحية القراءة فقط."""
    s = config.settings()["llm"]
    with tempfile.TemporaryDirectory(prefix="alf-codex-") as d:
        d = pathlib.Path(d); out = d / "answer.txt"; pics = []
        for n, (m, b) in enumerate(images or []):
            if not m.startswith("image/"): raise ApiError("ChatGPT: يقبل الصور فقط")
            f = d / f"{n}.{'png' if 'png' in m else 'jpg'}"; f.write_bytes(b); pics += ["-i", str(f)]
        cmd = [binary(), "exec", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config", "--ignore-rules", "--no-subagents", "-s", "read-only", "--web-search", "disabled", "--effort", s.get("codex_effort", "low") if s.get("codex_effort") in LEVEL else "low", "--color", "never", "-C", str(d), "-o", str(out), *[x for f in OFF for x in ("--disable", f)], *(["-m", model] if model not in ("", "auto") else []), *pics, "-"]
        q = system + "\n\nأجب مباشرة من معرفتك ومما في هذه الرسالة. لا تستعمل أدوات ولا تقرأ ملفات ولا تكتب كوداً." + ("\nأعد JSON صالحاً فقط، بلا أي كلام قبله أو بعده." if js else "") + "\n\n=====\n\n" + user
        said = run(cmd, q.encode("utf8"), _env(), d, wait, "ChatGPT")
        t = out.read_text("utf8").strip() if out.exists() else ""
        if t: return t
        raise _why(said)


def _why(said):
    e = " ".join(said.decode("utf8", "ignore").split())
    if re.search(r"(?i)usage limit|usage_limit|rate limit|too many requests|quota|\b429\b", e): x = ApiError("ChatGPT: وصلت حد استعمال اشتراكك الآن. أكمل بالعقول المجانية وأرجع إليه لاحقاً", 429, 1800); x.daily = True; return x
    if re.search(r"(?i)not logged in|unauthorized|\b401\b|log ?in again|refresh token|token.{0,20}expired", e): _SEEN.update(at=0); return ApiError("ChatGPT: انتهى الدخول. اربطه من جديد من الإعدادات", 401, 3600)
    return ApiError("ChatGPT: رد فارغ " + e[-160:])


_PIC = threading.Lock(); _USED = set()
def picture(prompt, ref=None, wait=420):
    """صورة واحدة بأداة الرسم الرسمية داخل Codex، من حصة الاشتراك نفسه. لا أوامر على الجهاز: Codex يحفظها في مجلده ونأخذها منه."""
    s = config.settings()["llm"]; box = HOME() / "generated_images"; t0 = time.time() - 2
    with tempfile.TemporaryDirectory(prefix="alf-pic-") as d:
        d = pathlib.Path(d); pics = []
        if ref: f = d / "ref.jpg"; shutil.copy(ref, f); pics = ["-i", str(f)]
        cmd = [binary(), "exec", "--json", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config", "--ignore-rules", "--no-subagents", "-s", "read-only", "--web-search", "disabled", "--effort", "low", "--color", "never", "-C", str(d), "--enable", "image_generation", *[x for f in OFF if f != "image_generation" for x in ("--disable", f)], *([] if s.get("codex_model") in (None, "", "auto") else ["-m", s["codex_model"]]), *pics, "-"]
        said = run(cmd, ("Use the built-in image generation tool exactly once to create this picture. Leave the file where the tool saves it. Do not run commands or write code. Then answer with the single word: done.\n\n" + prompt).encode("utf8"), _env(), d, wait, "ChatGPT")
        m = re.search(rb'"(?:thread|session|conversation)_id"\s*:\s*"([\w-]{8,})"', said); own = box / m[1].decode() if m else None
        with _PIC:
            L = [f for f in ((own if own and own.is_dir() else box).rglob("*") if box.exists() else []) if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") and str(f) not in _USED and f.stat().st_mtime >= t0]
            if L: f = max(L, key=lambda f: f.stat().st_mtime); _USED.add(str(f)); b = f.read_bytes(); f.unlink(missing_ok=True); return b
    e = _why(said)
    if e.status in (401, 429): raise e
    raise ApiError("ChatGPT لم يولّد الصورة. الرسم داخل Codex يحتاج اشتراك Plus أو أعلى، وغير متاح في المجاني. أكمل بالرسامين المجانيين", 403, 21600, fatal=True)
