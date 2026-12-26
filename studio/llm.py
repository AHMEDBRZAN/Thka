"""العقل: عدة نماذج بالتتابع. إذا توقف واحد أكمل الذي بعده."""
from __future__ import annotations
import base64, json, re
from . import claudecode, codex, config, net
from .net import ApiError, COOL


CALL, TOTAL = 90, 210  # أقصى انتظار لردّ واحد، ولكل الأسئلة في الخطوة الواحدة
_DL = net.threading.local(); _ZAI = net.threading.Lock()
def _left(): return max(10, min(getattr(_DL, "cap", CALL), int(getattr(_DL, "end", 1e18) - net.time.monotonic())))


class Weak(ValueError):
    """ردّ مقبول لكنه دون المطلوب: نطلب تحسينه مرة واحدة، ثم نأخذ أفضل ما لدينا."""
    def __init__(self, msg, value): super().__init__(msg); self.value = value


VISION = ["@cf/google/gemma-4-26b-a4b-it", "@cf/mistralai/mistral-small-3.1-24b-instruct", "@cf/meta/llama-4-scout-17b-16e-instruct"]  # نماذج ترى الصور على Cloudflare، حين ينشغل Gemini
CLAUDE = {"claude-haiku-5-5": (.1, .5), "claude-sonnet-5-6": (2, 10), "claude-opus-5-6": (4, 20)}  # دولار لكل مليون وحدة: دخل، خرج

SUBS = ("codex", "claudecode")  # اشتراكات صاحب القناة
MAIN = {"codex": "ChatGPT", "claudecode": "Claude", "gemini": "Gemini", "free": "العقول المجانية الأخرى"}  # من يصلح مخرجاً أو مدققاً
TEAM = ("story", "picture", "sound", "motion", "language")


def picks(role, s=None):
    """من اختاره صاحب القناة لهذا الدور، بالترتيب. إن اختار عدة مدققين توزعوا: لكل فحص عقل مختلف أولاً."""
    s = s or config.settings()["llm"]
    if role == "director": return [s["director"]] if s.get("director") in MAIN else []
    if not role.startswith("review"): return []
    L = [x for x in s.get("reviewers") or [] if x in MAIN]; w = role.partition(":")[2]; i = TEAM.index(w) % len(L) if L and w in TEAM else 0; return L[i:] + L[:i]
def kind(p): return p if p in MAIN else "" if p == "claude" else "free"


def available(role=""):
    s = config.settings()["llm"]; out = []; want = picks(role, s); role = role.partition(":")[0]
    for p in s["order"]:
        if p == "cloudflare" and config.key("cloudflare") and config.key("cloudflare_account"): out.append(p)
        elif p in ("gemini", "groq", "openrouter", "zai", "requesty", "sambanova", "pollinations", "huggingface") and config.key(p): out.append(p)
        elif p == "ollama" and _ollama(s["ollama_url"]): out.append(p)
    if config.key("anthropic"):  # أولاً في كل شيء، أو للمدققين فقط، أو احتياطي
        w = s.get("claude", "first")
        if w == "first" or (w == "review" and role == "review"): out.insert(0, "claude")
        elif w == "backup": out.append("claude")
    for p, w, on in (("claudecode", s.get("cc", "after"), claudecode.linked), ("codex", s.get("codex", "first"), codex.linked)):  # اشتراكاك في Claude و ChatGPT
        if w != "off" and (w != "review" or role == "review" or p in want) and on(): out.append(p) if w == "backup" else out.insert(0, p)
    return out


def _ollama(url):
    import requests
    try: return requests.get(url + "/api/tags", timeout=.6).ok
    except requests.RequestException: return False


def _gemini(model, system, user, js, images, temp):
    parts = [{"text": user}] + [{"inlineData": {"mimeType": m, "data": base64.b64encode(b).decode()}} for m, b in images]
    body = {"contents": [{"role": "user", "parts": parts}], "systemInstruction": {"parts": [{"text": system}]},
            "generationConfig": {"temperature": temp, "maxOutputTokens": 32000, **({"responseMimeType": "application/json"} if js else {})}}
    r = net.call("POST", f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", "Gemini", timeout=_left(), tries=1,
                 headers={"x-goog-api-key": config.key("gemini")}, json=body).json()
    c = (r.get("candidates") or [{}])[0]
    t = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []) if not p.get("thought"))
    if not t: raise ApiError(f"Gemini: رد فارغ ({c.get('finishReason') or r.get('promptFeedback', {}).get('blockReason') or '؟'})")
    return t


def _claude(model, system, user, js, images, temp):
    parts = [{"type": "image", "source": {"type": "base64", "media_type": m, "data": base64.b64encode(b).decode()}} for m, b in images] + [{"type": "text", "text": user}]
    body = {"model": model, "max_tokens": 20000, "system": system + ("\nأعد JSON صالحاً فقط، بلا أي كلام قبله أو بعده." if js else ""), "messages": [{"role": "user", "content": parts}], "output_config": {"effort": "low"}}
    try: r = net.call("POST", "https://api.anthropic.com/v1/messages", "Claude", timeout=_left(), tries=1, headers={"x-api-key": config.key("anthropic"), "anthropic-version": "2023-06-01"}, json=body).json()
    except ApiError as e:
        if "credit balance" in str(e): raise ApiError("Claude: لا يوجد رصيد في حسابك. اشحنه من platform.claude.com أو أكمل بالعقول المجانية", 402, fatal=True)
        raise
    u = r.get("usage") or {}; a, b = CLAUDE.get(model, (0, 0)); n = u.get("input_tokens", 0); k = 5 if model == "claude-haiku-5-5" and n > 100_000 else 1
    _DL.usd = getattr(_DL, "usd", 0) + (n * a + u.get("output_tokens", 0) * b) * k / 1e6
    t = "".join(p.get("text", "") for p in r.get("content", []) if p.get("type") == "text")
    if not t: raise ApiError(f"Claude: رد فارغ ({r.get('stop_reason') or '؟'})")
    return t


def spent():
    """كلفة Claude التقريبية منذ آخر سؤال عنها."""
    v = getattr(_DL, "usd", 0); _DL.usd = 0; return v


def _newest():
    """إذا أُوقفت كل النماذج المحفوظة، يسأل Gemini عن المتاح اليوم ويختار منه."""
    try: L = net.call("GET", "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", "Gemini", headers={"x-goog-api-key": config.key("gemini")}).json().get("models", [])
    except ApiError: return []
    n = [m["name"].split("/")[-1] for m in L if "generateContent" in m.get("supportedGenerationMethods", [])]
    return sorted((x for x in n if re.fullmatch(r"gemini-[\d.]+-flash(-lite)?", x)), key=lambda x: ("lite" in x, [-float(v) for v in re.findall(r"[\d.]+", x)]))[:3]


def _openai(base, key, who, model, system, user, js, images, temp, extra=None):
    content = user if not images else [{"type": "text", "text": user}] + [
        {"type": "image_url", "image_url": {"url": f"data:{m};base64," + base64.b64encode(b).decode()}} for m, b in images]
    body = {"model": model, "temperature": temp, "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}], **(extra or {})}
    if js: body["response_format"] = {"type": "json_object"}
    r = net.call("POST", base + "/chat/completions", who, timeout=_left(), tries=1, headers={"Authorization": "Bearer " + key} if key else {}, json=body).json()
    r = r.get("result", r)
    t = ((r.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    if not t: raise ApiError(f"{who}: رد فارغ")
    if len(t) < 400 and re.search(r"(?i)paid balance only|insufficient (balance|credit)", t): raise ApiError(f"{who}: هذا النموذج للرصيد المدفوع فقط", 402)
    return t


GEMINI = {"gemini-4-hydrogen": "Gemini 4 Hydrogen، الأحدث", "gemini-3.8-flash": "Gemini 3.8 Flash، سريع"}  # المجاني القوي اليوم للكتابة
WEAK = re.compile(r"lite|20b|haiku|nano|llama")
def deadline(sec): _DL.end = net.time.monotonic() + sec
def free_now(p, model): return COOL.ready(f"llm:{p}:{model}") and COOL.ready(f"llm:{p}")


def failed(p, model, e):
    """حصة اليوم عند OpenRouter و Cloudflare للحساب كله، فنترك المزوّد كاملاً حتى تتجدد."""
    if "لم يردّ خلال" in str(e): COOL.slow[f"{p}:{model}"] = net.time.time(); e.retry_after = max(getattr(e, "retry_after", 0) or 0, 300)
    if getattr(e, "status", 0) == 402: e.retry_after = 43200  # رصيد منتهٍ: لا نسأل كل ساعة
    COOL.fail(f"llm:{p}:{model}", e)
    if getattr(e, "daily", False) and p in ("openrouter", "cloudflare", "requesty", *SUBS): COOL.fail(f"llm:{p}", e)


def line(order, s, light, images, role=""):
    """كل النماذج بالترتيب: الأقوى عند كل المزوّدين قبل الأخف، والعكس في الأسئلة السهلة. ما ضبطه صاحب القناة أولاً يبقى أولاً."""
    out = []
    for p in order:
        names = [m.strip() for m in (s.get("claude_model", "") if p == "claude" else s.get("codex_model") or "auto" if p == "codex" else s.get("cc_model") or "sonnet" if p == "claudecode" else s["models"].get(p, "")).split(",") if m.strip()]
        if p == "gemini" and not light and not images and s.get("gem_model") in GEMINI: names = list(dict.fromkeys([s["gem_model"], *names]))
        if p == "cloudflare" and images: names = VISION if all(m.startswith("image/") for m, _ in images) else []
        if p in SUBS and images and not all(m.startswith("image/") for m, _ in images): names = []
        if p == "zai" and images: names = ["glm-4.6v-flash"] if all(m.startswith("image/") for m, _ in images) else []
        if p == "requesty" and images: names = [m for m in names if "gemma" in m] if all(m.startswith("image/") for m, _ in images) else []
        if p in ("pollinations", "huggingface", "sambanova") and images: names = []
        if p == "openrouter" and images: names = [m for m in names if "-vl" in m or m == "openrouter/free"] if all(m.startswith("image/") for m, _ in images) else []
        if p == "gemini" and all("404" in COOL.why.get(f"llm:{p}:{m}", "") for m in names): names = _newest()
        out += [(p, m) for m in names]
    pos = {x: i for i, x in enumerate(out)}
    def rank(x):
        """العقل الجاهز القوي أولاً، ثم الخفيف السريع، ثم OpenRouter المزدحم في الآخر. ومن تأخر قبل قليل يؤخَّر."""
        p, m = x; weak = bool(WEAK.search(m)); t = COOL.slow.get(f"{p}:{m}", 0)
        if p in SUBS: w = s.get("codex", "first") if p == "codex" else s.get("cc", "after"); b = bool(images) or light or w == "backup"; return (b, False, False, 2 * b, -3 if p == "claudecode" and w == "first" else -2 if p == "codex" else -1)  # للكتابة والتخطيط أولاً؛ الأسئلة الصغيرة لغيره حتى لا تنفد حصة الاشتراك
        if p == "gemini" and s.get("gem") == "first" and not images and not light and not weak and net.time.time() - t >= 1800: return (False, False, False, 0, -9 + (m != s.get("gem_model")))
        return (p != "claude", net.time.time() - t < 1800, p in ("openrouter", "pollinations", "huggingface", "sambanova"), 0 if images else weak != light, pos[x])
    out = sorted(out, key=rank); want = [] if light else picks(role, s)
    return sorted(out, key=lambda x: want.index(kind(x[0])) if kind(x[0]) in want else 9) if want else out  # اختيارك أولاً، والبقية احتياط إن توقف


def now(role):
    """من سيرد لو بدأ العمل الآن."""
    s = config.settings()["llm"]; return next((MAIN.get(kind(p), "Claude بمفتاح") if kind(p) != "free" else p for p, m in line(available(role), s, False, (), role) if free_now(p, m)), "")


def one(p, model, system, user, *, js=False, images=(), temp=.8):
    """سؤال واحد لعقل واحد بعينه."""
    a = (model, system, user, js, images, temp)
    if p == "gemini": return _gemini(*a)
    if p == "claude": return _claude(*a)
    if p in SUBS: return (codex if p == "codex" else claudecode).ask(*a, wait=max(_left(), 60))
    if p == "groq": return _openai("https://api.groq.com/openai/v1", config.key(p), "Groq", *a)
    if p == "zai":  # يقبل طلباً واحداً في اللحظة، ويزدحم لثوانٍ
        with _ZAI:
            for n in range(3):
                try: return _openai("https://api.z.ai/api/paas/v4", config.key(p), "Z.ai", *a, {"max_tokens": 16000, "thinking": {"type": "disabled"}})
                except ApiError as e:
                    if n == 2 or e.status != 429 or not re.search(r"130[25]", str(e)): raise
                    net.nap(4)
    if p == "requesty": return _openai("https://router.requesty.ai/v1", config.key(p), "Requesty", *a, {"max_tokens": 16000})
    if p == "sambanova": return _openai("https://api.sambanova.ai/v1", config.key(p), "SambaNova", *a, {"max_tokens": 7000})
    if p == "pollinations": return _openai("https://gen.pollinations.ai/v1", config.key(p), "Pollinations", *a)
    if p == "huggingface": return _openai("https://router.huggingface.co/v1", config.key(p), "Hugging Face", *a)
    if p == "openrouter": return _openai("https://openrouter.ai/api/v1", config.key(p), "OpenRouter", *a)
    if p == "cloudflare": return _openai(f"https://api.cloudflare.com/client/v4/accounts/{config.key('cloudflare_account')}/ai/v1", config.key(p), "Cloudflare", *a, {"max_tokens": 16000})
    return _openai(config.settings()["llm"]["ollama_url"] + "/v1", "", "Ollama", *a)


def ask(system, user, *, js=False, images=(), temp=.8, log=None, check=None, role="", only=None, total=None, light=False, _again=False):
    """check: دالة تفحص الرد. الرد الخاطئ يُعاد مرة مع شرح الخطأ، ثم ننتقل للنموذج التالي، ضمن مهلة إجمالية."""
    s, errs, best, say = config.settings()["llm"], [], None, log or (lambda m: None)
    order = [p for p in available(role) if not only or p in only]
    if only and not order: raise ApiError("لا يوجد نموذج مناسب لهذا العمل")
    if not order: raise ApiError("لا يوجد عقل ذكاء اصطناعي مفعّل. أضف مفتاح Gemini المجاني من الإعدادات", fatal=True)
    _DL.end = net.time.monotonic() + (total or TOTAL)
    Q = [x for x in line(order, s, light, images, role) if free_now(*x)]; errs += [w for w in (COOL.why.get(f"llm:{p}:{m}") or COOL.why.get(f"llm:{p}", "") for p, m in line(order, s, light, images) if not free_now(p, m)) if w]
    for n, (p, model) in enumerate(Q):
        _DL.cap = CALL if n == len(Q) - 1 else 35 if p == "openrouter" else min(150, (total or TOTAL) * .65) if p in SUBS else 60 if (total or TOTAL) > 150 else 45  # لا ينتظر واحداً وغيره جاهز
        k = f"llm:{p}:{model}"
        if not free_now(p, model): errs.append(COOL.why.get(k) or COOL.why.get(f"llm:{p}", "")); continue
        if images and p in ("groq", "ollama"): continue
        note = ""
        for attempt in range(2):
            net.cancelled()
            if net.time.monotonic() > _DL.end:
                if best is not None: say("انتهت المهلة؛ أخذت أفضل رد متاح"); return best
                raise ApiError("لم يصل رد صالح خلال المهلة. " + " | ".join(dict.fromkeys(x for x in errs if x))[:300])
            try:
                t = one(p, model, system, user + note, js=js, images=images, temp=temp)
            except ApiError as e:
                failed(p, model, e); errs.append(str(e)); say(f"{model}: {str(e)[:110]}"); break
            try:
                out = parse_json(t) if js else t.strip()
                if js and check and isinstance(out, list) and len(out) == 1 and isinstance(out[0], dict): out = out[0]
                try: out = (check(out) or out) if check else out
                except (AttributeError, TypeError, KeyError, IndexError): raise ValueError("شكل JSON مختلف عن المطلوب. أعد كائناً واحداً بالحقول المطلوبة وأسمائها نفسها") from None
                COOL.ok(k); say(f"العقل: {p} / {model}"); return out
            except Weak as e:
                if best is not None or attempt: COOL.ok(k); say(f"قبلت الرد مع ملاحظة: {str(e)[:90]}"); return e.value
                best = e.value; say(f"{model}: أطلب تحسيناً ({str(e)[:90]})"); note = f"\n\nردك جيد لكن حسّنه وأعده كاملاً:\n{str(e)[:900]}"
            except ValueError as e:
                errs.append(f"{p}: {e}"); say(f"{model}: رد غير صالح، أعيد السؤال ({str(e)[:90]})"); note = f"\n\nردك السابق رُفض للسبب التالي، أصلحه وأعد الرد كاملاً:\n{str(e)[:900]}"
    if best is not None: say("أخذت أفضل رد متاح"); return best
    if "gemini" in order and not _again and all("404" in COOL.why.get(f"llm:gemini:{m.strip()}", "") for m in s["models"]["gemini"].split(",")): return ask(system, user, js=js, images=images, temp=temp, log=log, check=check, role=role, only=only, total=total, light=light, _again=True)
    raise ApiError("لم يردّ أي نموذج بشكل صالح. " + " | ".join(dict.fromkeys(x for x in errs if x)))


def parse_json(t):
    """يستخرج JSON حتى لو أحاطه النموذج بكلام أو ترك فاصلة زائدة أو قطعه في النهاية."""
    t = re.sub(r"<think>.*?</think>", "", t, flags=re.S).strip()
    t = re.sub(r"^```(?:json)?|```$", "", t, flags=re.M).strip()
    i = min([x for x in (t.find("{"), t.find("[")) if x >= 0], default=-1)
    if i < 0: raise ValueError("الرد لا يحتوي JSON")
    t = t[i:]
    try: return json.JSONDecoder().raw_decode(t)[0]
    except ValueError: pass
    u = re.sub(r",\s*([}\]])", r"\1", t.replace("\u201c", '"').replace("\u201d", '"'))
    try: return json.JSONDecoder().raw_decode(u)[0]
    except ValueError: pass
    stack, instr, esc, cut = [], False, False, 0
    for n, ch in enumerate(u):
        if instr:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': instr = False
        elif ch == '"': instr = True
        elif ch in "{[": stack.append("}" if ch == "{" else "]")
        elif ch in "}]":
            if stack: stack.pop()
            if len(stack) <= 2: cut, keep = n + 1, list(stack)
    if cut:
        try: return json.loads(u[:cut] + "".join(reversed(keep)))
        except ValueError: pass
    raise ValueError("JSON غير صالح أو مقطوع")
