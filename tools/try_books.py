"""للمطوّر: يجرّب قسم «من الكتب» على الخادم العامل. restart: يعيد التشغيل فقط إن لم يكن مشروع يعمل."""
import json, subprocess, sys, time, urllib.request, urllib.error
B = "http://127.0.0.1:7860/api/"
def call(p, d=None):
    r = urllib.request.Request(B + p, json.dumps(d).encode() if d is not None else None, {"Content-Type": "application/json", "X-Alf": "1"})
    try: return json.load(urllib.request.urlopen(r, timeout=30))
    except urllib.error.HTTPError as e: return {"error": e.read().decode()[:200]}
def run(p, d):
    t = call(p, d); a = time.time()
    if "id" not in t: return t
    while t.get("status") == "run" and time.time() - a < 400: time.sleep(2); t = call("task/" + t["id"])
    t["sec"] = round(time.time() - a); return t
if "restart" in sys.argv:
    if any(p.get("status") in ("working", "queued") for p in call("projects")): sys.exit("BUSY")
    subprocess.run(["bash", "run.sh", "restart"])
    for _ in range(60):
        try: print(call("state")["version"], len(call("projects"))); break
        except Exception: time.sleep(1)
if "all" in sys.argv:  # يفتح كل كتاب ويعدّ حكاياته
    sys.path.insert(0, "."); from studio import books
    for b in books.library()["books"]:
        try: S = books.load(b["id"], lambda m: None); n = len(S); print("" if n == b["n"] else "!", b["id"], b["n"], n, S[0]["title"][:30], "|", S[-1]["title"][:30], flush=True)
        except Exception as e: print("X", b["id"], str(e)[:80], flush=True)
        time.sleep(1.2)
for a in sys.argv[1:]:
    if a.startswith("open:"): t = run("books/open", {"id": a[5:]}); print(a, t.get("status"), t.get("sec"), t.get("error"), [(s["ar"], s["title"], s["words"]) for s in (t.get("result") or {}).get("stories", [])[:6]])
    if a.startswith("read:"): t = run("books/read", {"key": a[5:]})
    elif a.startswith("https"): u, _, n = a.partition("#"); t = run("books/read", {"url": u, "pages": int(n or 1)})
    elif a == "surprise": t = run("books/read", {"surprise": True})
    else: continue
    print(a, t.get("status"), t.get("sec"), t.get("error"), json.dumps(t.get("result"), ensure_ascii=False)[:1100])
    if a.startswith("https") and "make" in sys.argv and t.get("result"):
        p = call("projects", {"book": t["result"]["key"], "aspect": "9:16", "seconds": 90, "approve": True}); print("project", p.get("id"), p.get("error"))
for a in sys.argv[1:]:
    if a.startswith("plan:"):  # يعيد كتابة المشاهد ويطبعها
        i = a[5:]; print(call(f"projects/{i}/plan", {}).get("error")); p = {}
        for _ in range(160):
            time.sleep(3); p = call("projects/" + i)
            if p.get("status") not in ("working", "queued"): break
        print(p["title"], p["status"], p["stage"], p["brief"]["book"]["book"]); [print("-", s["narration"]) for s in p["board"]["scenes"]]; [print("*", x["m"][:150]) for x in p["log"] if "الكتاب" in x["m"]]
