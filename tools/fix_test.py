"""يعيد صنع فيديو «فحص الأصوات» مصححاً: python tools/fix_test.py ثم يطبع سجله. مع frames: لوحة إطارات في /tmp."""
import sys, time, json, pathlib, subprocess
A = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from try_books import call
T = "ملك النجوم وطرقة الباب"
S = lambda t, n, a, **k: {"type": "story", "narration": t, "speaker": "narrator", "set": {"name": n, "time": "night"}, "actors": [{"id": "a", **a}], **k}
B = {"title": T, "style": "cartoon", "music": "mystery", "characters": [{"id": "a", "name": "الملك سالم", "look": {"hat": "crown"}}], "scenes": [
    S("كان ملك المدينة يحب علم النجوم في ليلة ممطرة", "village", {"x": 44, "dir": "right", "emotion": "happy", "actions": [{"do": "look", "dir": "up", "on": "علم", "for": 4}, {"do": "point", "dir": "up", "on": "النجوم", "for": 2.6}]}, fx=["rain"], sfx=[{"name": "thunder", "on": "ليلة"}], camera=[{"shot": "wide", "move": "push"}]),
    S("سمع طرقاً على الباب ثم ركض حصان في الخارج", "room", {"x": 60, "dir": "right", "emotion": "curious"}, sfx=[{"name": "knock", "on": "طرقا"}, {"find": "horse gallop", "on": "ركض"}])]}
old = next((p for p in call("projects") if p["title"] == T), None)
i = old["id"] if old else call("projects", {"title": T, "topic": "ملك يحب النجوم", "images": "code", "board": B})["id"]
if old:  # اللوحة نفسها من جديد، في المشروع نفسه حتى لا ينقطع رابطه
    import urllib.request
    urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:7860/api/projects/{i}/board", json.dumps(B).encode(), {"Content-Type": "application/json", "X-Alf": "1"}, method="PUT"), timeout=60).read()
if "frames" not in A:
    call(f"projects/{i}/make", {"draft": False, "images": "code"})
    while call(f"projects/{i}")["status"] in ("working", "queued"): time.sleep(5)
p = call(f"projects/{i}"); print(i, p["status"], p["stage"], json.dumps({k: p["out"][k] for k in ("dur", "size")}) if p.get("out") else p.get("error"))
for x in p["log"][-40:]: print(x["t"], x["m"][:120])
for q in (p.get("out") or {}).get("qa", []): print(q["s"], q.get("t", "")[:110])
for x in (p.get("review") or {}).get("items", []): print("*", x["who"], x["st"], x["problem"][:150])
