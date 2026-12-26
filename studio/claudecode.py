"""عقل Claude باشتراك صاحب القناة، عن طريق Claude Code الرسمي من Anthropic كما هو بلا تعديل.
الدخول يتم داخل الأداة نفسها في الطرفية (tools/claude-login.sh): الاستوديو لا يرى كلمة السر ولا الرمز ولا يمررهما."""
from __future__ import annotations
import base64, json, os, pathlib, re, shutil, subprocess, tempfile, time
from . import codex, config, net
from .net import ApiError

BOX = lambda: config.DATA / "tools" / "claude"
HOME = lambda: config.DATA / "claude_home"
MODELS = {"sonnet": "Sonnet، متوازن", "opus": "Opus، أقوى ويستهلك أكثر", "haiku": "Haiku، أخف"}
LOGIN = "bash tools/claude-login.sh"
_SEEN = {"at": 0, "ok": False}


def binary():
    p = BOX() / "node_modules" / ".bin" / ("claude.cmd" if os.name == "nt" else "claude"); return str(p) if p.exists() else shutil.which("claude")
def _env():
    """مفاتيح الاستوديو لا تصل إلى الأداة، فلا تسحب من رصيد API بدل الاشتراك."""
    e = codex.clean_env(); HOME().mkdir(parents=True, exist_ok=True)
    try: os.chmod(HOME(), 0o700)
    except OSError: pass
    return {**e, "CLAUDE_CONFIG_DIR": str(HOME()), "NO_COLOR": "1", "DISABLE_AUTOUPDATER": "1"}
def linked(fresh=False):
    b = binary()
    if not b or not HOME().exists() or not fresh and os.name != "nt" and not (HOME() / ".credentials.json").exists(): return False
    if not fresh and time.time() - _SEEN["at"] < 300: return _SEEN["ok"]
    try: ok = subprocess.run([b, "auth", "status"], capture_output=True, env=_env(), timeout=25).returncode == 0
    except (OSError, subprocess.TimeoutExpired): ok = False
    _SEEN.update(at=time.time(), ok=ok); return ok


def status(fresh=False):
    s = config.settings()["llm"]
    return {"linked": linked(fresh), "when": s.get("cc", "after"), "model": s.get("cc_model", "sonnet"), "models": MODELS, "command": f"cd {config.ROOT} && {LOGIN}", "why": net.COOL.why.get("llm:claudecode", "") if not net.COOL.ready("llm:claudecode") else ""}


def logout():
    if binary() and HOME().exists(): subprocess.run([binary(), "auth", "logout"], capture_output=True, env=_env(), timeout=30)
    (HOME() / ".credentials.json").unlink(missing_ok=True); _SEEN.update(at=0, ok=False)


def ask(model, system, user, js, images, temp, wait=150):
    """سؤال واحد ← جواب نصي، بلا أي أداة وفي مجلد فارغ."""
    c = [{"type": "text", "text": user}]
    for m, b in images or []:
        if not m.startswith("image/"): raise ApiError("Claude: يقبل الصور فقط")
        c.insert(-1, {"type": "image", "source": {"type": "base64", "media_type": m, "data": base64.b64encode(b).decode()}})
    q = json.dumps({"type": "user", "message": {"role": "user", "content": c}}, ensure_ascii=False) + "\n"
    with tempfile.TemporaryDirectory(prefix="alf-claude-") as d:
        f = pathlib.Path(d) / "system.txt"; f.write_text(system + "\nأجب مباشرة من معرفتك ومما في الرسالة." + ("\nأعد JSON صالحاً فقط، بلا أي كلام قبله أو بعده." if js else ""), "utf8")
        cmd = [binary(), "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--tools", "", "--system-prompt-file", str(f), "--no-session-persistence", "--strict-mcp-config", "--setting-sources", "", "--disable-slash-commands", "--permission-prompts", "none", "--effort", "low", "--model", model if model in MODELS else "sonnet"]
        said = codex.run(cmd, q.encode("utf8"), _env(), d, wait, "Claude")
    r = {}
    for ln in said.decode("utf8", "ignore").splitlines():
        try: j = json.loads(ln)
        except ValueError: continue
        if isinstance(j, dict) and j.get("type") == "result": r = j
    t = str(r.get("result") or "").strip()
    if t and not r.get("is_error"): return t
    e = " ".join((t or said.decode("utf8", "ignore")[-600:]).split())
    if re.search(r"(?i)not logged in|/login|login (expired|reached)|authentication|oauth|\b401\b", e): _SEEN.update(at=0); raise ApiError("Claude: انتهى الدخول. اربطه من جديد من الإعدادات", 401, 3600)
    if re.search(r"(?i)hit your|usage limit|session limit|weekly limit|rate.?limit|\b429\b", e): x = ApiError("Claude: وصلت حد اشتراكك الآن. أكمل بالعقول الأخرى وأرجع إليه لاحقاً", 429, 1800); x.daily = True; raise x
    raise ApiError("Claude: رد فارغ " + e[-160:])
