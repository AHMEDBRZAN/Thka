"""العقل: عدة نماذج بالتتابع. إذا توقف واحد أكمل الذي بعده."""
from __future__ import annotations
import base64, json, re
from . import config, net
from .net import ApiError, COOL


def available():
    s = config.settings()["llm"]; out = []
    for p in s["order"]:
        if p == "cloudflare" and config.key("cloudflare") and config.key("cloudflare_account"): out.append(p)
        elif p in ("gemini", "groq", "openrouter") and config.key(p): out.append(p)
        elif p == "ollama" and _ollama(s["ollama_url"]): out.append(p)
    return out


def _ollama(url):
    import requests
    try: return requests.get(url + "/api/tags", timeout=.6).ok
    except requests.RequestException: return False


def _gemini(model, system, user, js, images, temp):
    parts = [{"text": user}] + [{"inlineData": {"mimeType": m, "data": base64.b64encode(b).decode()}} for m, b in images]
    body = {"contents": [{"role": "user", "parts": parts}], "systemInstruction": {"parts": [{"text": system}]},
            "generationConfig": {"temperature": temp, "maxOutputTokens": 32000, **({"responseMimeType": "application/json"} if js else {})}}
    r = net.call("POST", f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", "Gemini", timeout=240,
                 headers={"x-goog-api-key": config.key("gemini")}, json=body).json()
    c = (r.get("candidates") or [{}])[0]
    t = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []) if not p.get("thought"))
    if not t: raise ApiError(f"Gemini: رد فارغ ({c.get('finishReason') or r.get('promptFeedback', {}).get('blockReason') or '؟'})")
    return t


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
    r = net.call("POST", base + "/chat/completions", who, timeout=240, headers={"Authorization": "Bearer " + key} if key else {}, json=body).json()
    r = r.get("result", r)
    t = ((r.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    if not t: raise ApiError(f"{who}: رد فارغ")
    return t


def ask(system, user, *, js=False, images=(), temp=.8, log=None, check=None, _again=False):
    """check: دالة تفحص الرد؛ إن رفضته يُجرَّب مرة أخرى مع شرح الخطأ ثم النموذج التالي."""
    s, errs = config.settings()["llm"], []
    order = available()
    if not order: raise ApiError("لا يوجد عقل ذكاء اصطناعي مفعّل. أضف مفتاح Gemini المجاني من الإعدادات", fatal=True)
    for p in order:
        names = [m.strip() for m in s["models"].get(p, "").split(",") if m.strip()]
        if p == "gemini" and all("404" in COOL.why.get(f"llm:{p}:{m}", "") for m in names): names = _newest()
        for model in names:
            k = f"llm:{p}:{model}"
            if not COOL.ready(k): errs.append(COOL.why.get(k, "")); continue
            if images and p in ("groq", "ollama", "cloudflare"): continue
            note = ""
            for attempt in range(2):
                try:
                    a = (model, system, user + note, js, images, temp)
                    if p == "gemini": t = _gemini(*a)
                    elif p == "groq": t = _openai("https://api.groq.com/openai/v1", config.key(p), "Groq", *a)
                    elif p == "openrouter": t = _openai("https://openrouter.ai/api/v1", config.key(p), "OpenRouter", *a)
                    elif p == "cloudflare": t = _openai(f"https://api.cloudflare.com/client/v4/accounts/{config.key('cloudflare_account')}/ai/v1", config.key(p), "Cloudflare", *a, {"max_tokens": 16000})
                    else: t = _openai(s["ollama_url"] + "/v1", "", "Ollama", *a)
                except ApiError as e:
                    COOL.fail(k, e); errs.append(str(e)); break
                try:
                    out = parse_json(t) if js else t.strip()
                    if check: out = check(out) or out
                    COOL.ok(k)
                    if log: log(f"العقل: {p} / {model}")
                    return out
                except ValueError as e:
                    errs.append(f"{p}: {e}"); note = f"\n\nردك السابق رُفض للسبب التالي، أصلحه وأعد الرد كاملاً:\n{str(e)[:900]}"
    if "gemini" in order and not _again and all("404" in COOL.why.get(f"llm:gemini:{m.strip()}", "") for m in s["models"]["gemini"].split(",")): return ask(system, user, js=js, images=images, temp=temp, log=log, check=check, _again=True)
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
