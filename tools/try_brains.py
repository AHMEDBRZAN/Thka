"""للمطوّر: يسأل كل عقل مجاني سؤالاً صغيراً ويعرض من ردّ وبكم ثانية. لا يطبع مفتاحاً ولا يستعمل Claude المدفوع."""
import json, sys, time
sys.path.insert(0, ".")
from studio import config, llm, net
C = {"gemini": "gemini-4-hydrogen gemini-4-helium gemini-helium gemini-4-flash gemini-2.5-flash-lite gemini-2.5-flash gemma-4-31b-it gemma-4-26b-a4b-it gemini-3.5-flash-lite gemini-3.1-flash-lite",
     "groq": "openai/gpt-oss-120b qwen/qwen3.8-27b",
     "openrouter": "google/gemma-4-31b-it:free nvidia/nemotron-3.5-lightning:free particle-ai/particle-1:free recursive/flint-v1.1:free nvidia/nemotron-3.5-super-vl:free",
     "cloudflare": "@cf/qwen/qwen3.8-27b @cf/nvidia/nemotron-3-120b-a12b @cf/zai-org/glm-4.7-flash @cf/mistralai/mistral-small-3.1-24b-instruct @cf/moonshotai/kimi-k2.5 @cf/meta/llama-4-scout-17b-16e-instruct"}
for x in sys.argv[1:]:  # provider=model,model
    if "=" in x: C = {**({} if not getattr(sys, "_c", 0) else C), x.split("=")[0]: x.split("=")[1].replace(",", " ")}; sys._c = 1
Q = 'سيناريو: «كان في بغداد بائع ثلج فقير. اشتد الحر ومرضت جارية الأمير. باع الرطل بخمسة آلاف درهم، ثم الثاني بعشرة.» والقصة في الكتاب تنتهي بأنه صار غنياً. هل السيناريو كامل؟ أعد JSON فقط: {"ok":true أو false,"why":"السبب في جملة عربية"}'
if "list" in sys.argv:
    L = net.call("GET", "https://generativelanguage.googleapis.com/v1beta/models?pageSize=300", "Gemini", headers={"x-goog-api-key": config.key("gemini")}).json()["models"]
    print(" ".join(m["name"][7:] for m in L if "generateContent" in m.get("supportedGenerationMethods", m.get("supportedActions", [])) or "supportedGenerationMethods" not in m))
for p, L in C.items():
    for m in L.split():
        t = time.time()
        try: r = llm.one(p, m, "أنت ناقد سيناريو دقيق.", Q, js=True, temp=.2); j = llm.parse_json(r); print("OK ", m, round(time.time() - t, 1), j.get("ok"), str(j.get("why"))[:70], flush=True)
        except Exception as e: print("NO ", m, round(time.time() - t, 1), str(e)[:170].replace("\n", " "), flush=True)
