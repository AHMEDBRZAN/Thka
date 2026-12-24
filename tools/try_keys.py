"""للمطوّر: أي الخدمات لها مفتاح، وأي العقول يردّ. لا يطبع أي مفتاح."""
import sys
sys.path.insert(0, "tools"); sys.argv = sys.argv[:1]
from try_books import call, run
s = call("state"); print(s["version"], "KEYS", [k for k, v in s["keys"].items() if v["set"]])
for x in run("brains/test", {}).get("result") or []: print("+" if x["ok"] else "-", x["by"], x["via"], x["model"].split("/")[-1][:24], "" if x["ok"] else f"{x['wait']}m {x['why'][:75]}")
print([(p["title"][:24], p["status"]) for p in call("projects")][:4]); m = call("skills")["mine"]; print("SKILLS", len(m))
