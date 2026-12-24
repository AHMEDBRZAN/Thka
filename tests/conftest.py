import os, sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); os.environ["ALF_DATA"] = tempfile.mkdtemp(prefix="alf-test-")
for k in ("GEMINI_API_KEY", "GROQ_API_KEY", "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", "POLLINATIONS_API_KEY", "HF_TOKEN", "OPENROUTER_API_KEY", "ZAI_API_KEY", "REQUESTY_API_KEY", "AI_HORDE_KEY", "ALF_PASSWORD"): os.environ.pop(k, None)
