"""للمطوّر: provider=model,model ... يسأل كل نموذج وحده بالمفاتيح المحفوظة."""
import sys, time
sys.path.insert(0, ".")
from studio import config, llm
print([k for k in config.KEYS if config.key(k)])
for x in sys.argv[1:]:
    p, L = x.split("=", 1)
    for m in L.split(","):
        t = time.time()
        try: print("OK", p, m[-26:], round(time.time() - t, 1) if 0 else "", llm.one(p, m, "أجب بالعربية بجملة.", "ما عاصمة العراق؟", temp=0)[:40].replace("\n", " "), round(time.time() - t, 1), flush=True)
        except Exception as e: print("NO", p, m[-26:], str(e)[:150].replace("\n", " "), flush=True)
