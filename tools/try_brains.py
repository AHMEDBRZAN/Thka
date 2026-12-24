"""للمطوّر: يسأل كل عقل مجاني سؤالاً صغيراً ويعرض من ردّ وبكم ثانية. لا يطبع مفتاحاً ولا يستعمل Claude المدفوع."""
import json, sys, time
sys.path.insert(0, ".")
from studio import config, llm, net
C = {"gemini": "gemini-4-argon gemini-3.8-flash gemini-3.6-flash gemini-3-flash-preview gemini-3.5-flash-lite gemini-3.1-flash-lite gemma-4-31b-it gemma-4-26b-a4b-it",
     "groq": "openai/gpt-oss-120b qwen/qwen3.8-27b",
     "openrouter": "z-ai/glm-5.3:free nvidia/nemotron-3-ultra-550b-a55b:free nvidia/nemotron-3.5-super-vl:free prime-intellect/intellect-4:free",
     "cloudflare": "@cf/google/gemma-4-26b-a4b-it @cf/qwen/qwen3-30b-a3b-fp8 @cf/openai/gpt-oss-120b @cf/zai-org/glm-4.7-flash"}
Q = 'سيناريو: «كان في بغداد بائع ثلج فقير. اشتد الحر ومرضت جارية الأمير. باع الرطل بخمسة آلاف درهم، ثم الثاني بعشرة.» والقصة في الكتاب تنتهي بأنه صار غنياً. هل السيناريو كامل؟ أعد JSON فقط: {"ok":true أو false,"why":"السبب في جملة عربية"}'
if "list" in sys.argv:
    L = net.call("GET", "https://generativelanguage.googleapis.com/v1beta/models?pageSize=300", "Gemini", headers={"x-goog-api-key": config.key("gemini")}).json()["models"]
    print(" ".join(m["name"][7:] for m in L if "generateContent" in m.get("supportedGenerationMethods", m.get("supportedActions", [])) or "supportedGenerationMethods" not in m))
for p, L in C.items():
    for m in L.split():
        t = time.time()
        try: r = llm.one(p, m, "أنت ناقد سيناريو دقيق.", Q, js=True, temp=.2); j = llm.parse_json(r); print("OK ", m, round(time.time() - t, 1), j.get("ok"), str(j.get("why"))[:70], flush=True)
        except Exception as e: print("NO ", m, round(time.time() - t, 1), str(e)[:170].replace("\n", " "), flush=True)
