"""للمطوّر: يعيد تدقيق آخر فيديو مكتمل، ويطبع من فحص وبأي عقل وكم أخذ."""
import sys, time
sys.path.insert(0, "tools"); A = sys.argv[1:]; sys.argv = sys.argv[:1]
from try_books import call
P = [p for p in call("projects") if p["status"] == "done"]; i = P[0]["id"]; print(P[0]["title"], [(t["who"], t["seen"], t["by"]) for t in (call("projects/" + i).get("review") or {}).get("team", [])])
if "go" in A:
    t = time.time(); print(call(f"projects/{i}/review", {}).get("error"))
    for _ in range(300):
        time.sleep(3); p = call("projects/" + i)
        if p["status"] not in ("working", "queued"): break
    print(p["status"], round(time.time() - t)); [print("+" if x["seen"] else "-", x["who"], x["by"], x["say"][:70]) for x in p["review"]["team"]]; [print(x["t"], x["m"][:120]) for x in p["log"][-22:] if "مجلس" in x["m"] or "429" in x["m"] or "لم يردّ" in x["m"]]
