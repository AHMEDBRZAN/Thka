"""الإعدادات والمسارات والمفاتيح. المفاتيح تبقى على جهازك ولا تُرفع إلى GitHub."""
from __future__ import annotations
import json, os, pathlib, secrets, shutil, sys, threading, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = pathlib.Path(os.environ.get("ALF_DATA", ROOT / "data")).resolve()
PROJECTS, SKILLS, UPLOADS, FONTS = DATA / "projects", DATA / "skills", DATA / "uploads", DATA / "fonts"
for _p in (PROJECTS, SKILLS, UPLOADS, FONTS):
    _p.mkdir(parents=True, exist_ok=True)
_LOCK = threading.RLock()

KEYS = {  # الاسم: (متغير البيئة، الوصف، رابط الحصول عليه)
    "anthropic": ("ANTHROPIC_API_KEY", "عقل Claude، مدفوع بالرصيد", "https://platform.claude.com/settings/keys"),
    "gemini": ("GEMINI_API_KEY", "العقل المفكر + ثلاثون صوتاً", "https://aistudio.google.com/apikey"),
    "groq": ("GROQ_API_KEY", "ستة أصوات سعودية + مزامنة الكلمات + عضوان في مجلس العقول: Qwen و GPT-OSS", "https://console.groq.com/keys"),
    "hamsa": ("HAMSA_API_KEY", "أصوات عراقية حقيقية، اختياري", "https://dashboard.tryhamsa.com/"),
    "eleven": ("ELEVENLABS_API_KEY", "أصوات تمثيلية، اختياري؛ المجاني ليس للاستعمال التجاري", "https://elevenlabs.io/app/settings/api-keys"),
    "zai": ("ZAI_API_KEY", "عقل GLM مجاني دائماً من Z.ai، يقرأ ويرى الصور", "https://z.ai/manage-apikey/apikey-list"),
    "requesty": ("REQUESTY_API_KEY", "أربعة عقول مجانية، منها Nemotron Ultra الكبير و Gemma 31B", "https://app.requesty.ai/api-keys"),
    "sambanova": ("SAMBANOVA_API_KEY", "عقلان كبيران مجانيان بلا بطاقة: GPT-OSS 120B و Llama 70B، عشرون سؤالاً لكل منهما في اليوم", "https://cloud.sambanova.ai/apis"),
    "openrouter": ("OPENROUTER_API_KEY", "عضوان في مجلس العقول: GLM و Nemotron", "https://openrouter.ai/keys"),
    "cloudflare_account": ("CLOUDFLARE_ACCOUNT_ID", "رقم حساب Cloudflare", "https://dash.cloudflare.com/"),
    "cloudflare": ("CLOUDFLARE_API_TOKEN", "صور FLUX مجانية كل يوم + عضوان في مجلس العقول", "https://dash.cloudflare.com/profile/api-tokens"),
    "pollinations": ("POLLINATIONS_API_KEY", "صور برصيد مجاني صغير + عقل احتياطي", "https://enter.pollinations.ai/"),
    "huggingface": ("HF_TOKEN", "صور احتياطية + عقل احتياطي (رصيد شهري صغير)", "https://huggingface.co/settings/tokens"),
    "horde": ("AI_HORDE_KEY", "صور من متطوعين؛ يعمل بلا مفتاح لكن ببطء", "https://aihorde.net/register"),
}
DEFAULTS = {
    "channel": {"name": "ألف قصة وفكرة", "tagline": "قصص · أفلام · علم", "cta": "اشترك في القناة",
                "topic": "قصص وأفكار وعلوم بأسلوب كرتوني وسينمائي", "audience": "شباب وعائلات عرب", "dialect": "msa",
                "mark": True,
                "palette": {"bg": "#170d30", "text": "#fff4dc", "accent": "#ffcf57", "spare": "#ff6b57", "ink": "#0d0818"}},
    "voice": {"engine": "auto", "name": "auto", "rate": "+0%"},
    "render": {"quality": "1080", "fps": 30, "workers": 0},
    "images": {"order": ["cloudflare", "pollinations", "huggingface", "horde", "commons", "openverse"],
               "watermarked": False, "local_url": "", "painters": 3},
    "sound": {"real": True},  # أصوات مسجلة من Openverse بدل المولّدة، ملك عام فقط
    "animals": {"real": True},  # الحيوانات المجسّمة بدل المرسومة باليد
    "hear": {"auto": True},  # يسمع كل جملة بعد تسجيلها ويعيد الكلمة المغلوطة قبل تركيب الفيديو
    "learn": {"auto": True},  # جولة تحسين واحدة بلا طلب
    "llm": {"director": "auto", "reviewers": [], "codex": "first", "codex_effort": "low", "codex_model": "auto", "gem": "after", "gem_model": "gemini-4-hydrogen", "cc": "after", "cc_model": "sonnet", "claude": "first", "claude_model": "claude-haiku-5-5", "order": ["gemini", "groq", "zai", "requesty", "cloudflare", "sambanova", "openrouter", "pollinations", "huggingface", "ollama"], "ollama_url": "http://127.0.0.1:11434",
            "models": {"gemini": "gemini-3.8-flash,gemini-4-hydrogen,gemini-3-flash-preview,gemini-3.6-flash,gemini-3.5-flash-lite,gemini-3.1-flash-lite",
                       "groq": "openai/gpt-oss-120b,qwen/qwen3.8-27b,openai/gpt-oss-20b",
                       "cloudflare": "@cf/openai/gpt-oss-120b,@cf/google/gemma-4-26b-a4b-it,@cf/mistralai/mistral-small-3.1-24b-instruct,@cf/zai-org/glm-4.7-flash",
                       "openrouter": "z-ai/glm-5.3:free,nvidia/nemotron-3.5-super-vl:free,nvidia/nemotron-3.5-lightning:free,openrouter/free", "zai": "glm-4.7-flash,glm-4.5-flash", "requesty": "nvidia/nemotron-3-ultra-550b-a55b,google/gemma-4-31b-it,nvidia/nemotron-3.5-lightning-30b-a3b", "sambanova": "gpt-oss-120b,Meta-Llama-3.3-70B-Instruct", "pollinations": "openai", "huggingface": "openai/gpt-oss-120b", "ollama": "qwen3:8b"},
            # أعضاء مجلس التصويت بالترتيب، عضو من كل شركة أولاً
            "council": ["groq|qwen/qwen3.8-27b", "groq|openai/gpt-oss-120b", "gemini|gemini-3.5-flash-lite", "requesty|nvidia/nemotron-3-ultra-550b-a55b", "requesty|google/gemma-4-31b-it", "zai|glm-4.7-flash", "sambanova|Meta-Llama-3.3-70B-Instruct", "openrouter|z-ai/glm-5.3:free", "openrouter|nvidia/nemotron-3.5-super-vl:free", "cloudflare|@cf/google/gemma-4-26b-a4b-it", "cloudflare|@cf/mistralai/mistral-small-3.1-24b-instruct", "cloudflare|@cf/meta/llama-4-scout-17b-16e-instruct", "cloudflare|@cf/zai-org/glm-4.7-flash", "gemini|gemini-3.1-flash-lite", "cloudflare|@cf/openai/gpt-oss-120b", "zai|glm-4.6v-flash", "gemini|gemini-3-flash-preview", "gemini|gemini-3.6-flash"]},
}


def read_json(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text("utf-8"))
    except (OSError, ValueError):
        return default


def write_json(path, obj, private=False):
    """كتابة ذرّية: لا يبقى ملف نصف مكتوب إن انقطع البرنامج."""
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{secrets.token_hex(4)}.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), "utf-8")
    if private:
        try: os.chmod(tmp, 0o600)
        except OSError: pass
    os.replace(tmp, path)


def _merge(a, b):
    out = dict(a)
    for k, v in (b or {}).items():
        out[k] = _merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return out


def settings():
    with _LOCK:
        return _merge(DEFAULTS, read_json(DATA / "settings.json", {}))


def save_settings(patch):
    with _LOCK:
        cur = _merge(read_json(DATA / "settings.json", {}) or {}, {k: v for k, v in patch.items() if k in DEFAULTS})
        write_json(DATA / "settings.json", cur)
        return settings()


def key(name):
    env = KEYS[name][0]
    return (os.environ.get(env) or (read_json(DATA / "keys.json", {}) or {}).get(name) or "").strip()


def save_keys(patch):
    with _LOCK:
        cur = read_json(DATA / "keys.json", {}) or {}
        for k, v in patch.items():
            if k in KEYS and isinstance(v, str):
                v = v.strip()
                if v: cur[k] = v
                else: cur.pop(k, None)
        write_json(DATA / "keys.json", cur, private=True)


def key_status():
    return {k: {"set": bool(key(k)), "tail": key(k)[-4:] if len(key(k)) > 11 else "", "env": bool(os.environ.get(v[0])),
                "about": v[1], "url": v[2]} for k, v in KEYS.items()}


def redact(text):
    """يمنع ظهور أي مفتاح في السجل أو رسائل الخطأ."""
    text = str(text)
    for k in KEYS:
        v = key(k)
        if len(v) > 7:
            text = text.replace(v, "•••")
    return text


def font_file(bold=True):
    names = ("bold", "regular") if bold else ("regular", "bold")
    for n in names:
        for ext in ("ttf", "otf", "woff2"):
            for d in (FONTS, ROOT / "assets" / "fonts"):
                p = d / f"{n}.{ext}"
                if p.exists(): return p
    for p in (["DejaVuSans-Bold.ttf", "DejaVuSans.ttf"] if bold else ["DejaVuSans.ttf"]):
        q = pathlib.Path("/usr/share/fonts/truetype/dejavu") / p
        if q.exists(): return q
    return None


def tool(name):
    return shutil.which(name)


def doctor():
    """فحص البيئة، مع الحل لكل نقص."""
    import importlib.util as iu
    out = []
    def add(name, ok, fix, need=True): out.append({"name": name, "ok": bool(ok), "fix": "" if ok else fix, "required": need})
    add("Python 3.10+", sys.version_info >= (3, 10), "ثبّت Python 3.10 أو أحدث من python.org")
    add("ffmpeg", tool("ffmpeg") and tool("ffprobe"), "Windows: winget install ffmpeg ‏— Mac: brew install ffmpeg ‏— Linux: sudo apt install ffmpeg")
    from . import render
    add("متصفح الرسم Chromium", render.find_browser(), "python -m playwright install chromium")
    f = font_file(True)
    add("خط عربي للعناوين", f and "DejaVu" not in f.name, "python -m studio setup  (ينزّل خط Cairo المجاني) أو ارفع خطك من الإعدادات", False)
    add("الصوت المجاني edge-tts", iu.find_spec("edge_tts"), "python -m pip install edge-tts", False)
    add("عقل ذكاء اصطناعي", any(key(k) for k in ("anthropic", "gemini", "groq", "openrouter")) or (key("cloudflare") and key("cloudflare_account")),
        "أضف مفتاح Gemini المجاني من الإعدادات. بدونه يعمل المخرج البسيط من نص تكتبه أنت", False)
    add("مولّد صور بمفتاح", (key("cloudflare") and key("cloudflare_account")) or key("pollinations") or key("huggingface"),
        "أضف مفتاح Cloudflare المجاني. بدونه: AI Horde البطيء وصور مرخّصة، والرسم بالكود يعمل دائماً", False)
    add("librosa (إيقاع الموسيقى)", iu.find_spec("librosa"), "python -m pip install librosa — ويوجد بديل داخلي أبسط", False)
    add("Manim (رسوم رياضية)", iu.find_spec("manim"), "python -m pip install manim — مطلوب لمشاهد manim فقط", False)
    add("Node (مؤثرات pixelfx)", tool("node"), "ثبّت Node 18+ من nodejs.org — مطلوب لمؤثرات البكسل فقط", False)
    add("Blender (ثلاثي الأبعاد)", tool("blender"), "اكتب في الطرفية: bash run.sh blender — مطلوب للعناوين المجسمة والكوكب فقط", False)
    free = shutil.disk_usage(DATA).free / 1e9
    add(f"مساحة فارغة ({free:.1f} GB)", free > 1.5, "فرّغ مساحة؛ كل فيديو يحتاج نحو 0.5 GB أثناء العمل")
    return out


def cleanup(days=14):
    old = time.time() - days * 86400
    for p in PROJECTS.glob("*/work"):
        if p.stat().st_mtime < old: shutil.rmtree(p, ignore_errors=True)
