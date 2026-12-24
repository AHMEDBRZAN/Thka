"""للمطوّر: ينتظر حتى يفرغ الاستوديو، يعيد تشغيله، يسأل كل العقول، ثم يكتب مشاهد حكاية ويطبع ما قرره المجلس."""
import subprocess, sys, time
sys.path.insert(0, "tools"); from try_books import call, run
for _ in range(200):
    if not any(p.get("status") in ("working", "queued") for p in call("projects")): break
    time.sleep(6)
else: sys.exit("BUSY")
print([(p["title"], p["status"]) for p in call("projects")][:1]); subprocess.run(["bash", "run.sh", "restart"], stdout=subprocess.DEVNULL)
for _ in range(60):
    try: print(call("state")["version"], len(call("projects"))); break
    except Exception: time.sleep(1)
s = call("state")["keys"]; print("KEYS", [k for k, v in s.items() if v["set"]])
for x in run("brains/test", {}).get("result") or []: print("+" if x["ok"] else "-", x["by"], x["model"].split("/")[-1][:26], x["wait"] or "")
if "surprise" in sys.argv: d = run("books/read", {"surprise": True}); r = d.get("result") or {}; print("STORY", r.get("title"), "|", r.get("book"), d.get("error")); sys.argv[1] = r.get("key", "")
if len(sys.argv) > 1 and sys.argv[1]:
    p = {"id": sys.argv[1][5:], "error": call(f"projects/{sys.argv[1][5:]}/plan", {}).get("error")} if sys.argv[1].startswith("redo:") else call("projects", {"book": sys.argv[1], "aspect": "9:16", "seconds": 90, "approve": True}); i = p.get("id"); print(i, p.get("error"))
    for _ in range(200):
        time.sleep(3); p = call("projects/" + i)
        if p["status"] not in ("working", "queued"): break
    print(p["title"], p["status"]); [print(x["t"], x["m"][:230]) for x in p["log"] if any(k in x["m"] for k in ("المجلس", "مجلس", "رافض", "عُدّل", "العقل:", "الكاتب", "حصة", "429")) or x["m"].split(":")[0] in ("Qwen", "GPT-OSS", "Gemini", "GLM", "Nemotron", "Gemma")]
    print("LINES"); [print("-", s["narration"][:170]) for s in (p.get("board") or {}).get("scenes", [])]; print("ERR", str(p.get("error"))[:300])
