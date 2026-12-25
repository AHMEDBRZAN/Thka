"""يعيد صنع قصة من المكتبة في مشروعها نفسه بآخر إخراج: python tools/remake.py baker. ومع sheet: لوحة إطارات من فيديو جاهز في data/check."""
import sys, time, json, pathlib, subprocess, urllib.request, urllib.error
A = sys.argv[1:]; sys.argv = ["x"]; sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[1])]
from try_books import call
from studio import tales
def sheet(title, name, n=40):
    p = next(p for p in call("projects") if p["title"].startswith(title)); f = pathlib.Path("data/projects") / p["id"] / "video.mp4"; d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout)
    pathlib.Path("data/check").mkdir(exist_ok=True); subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-vf", f"fps={n / d:.4f},scale=240:-1,tile=10x{-(-n // 10)}", "-frames:v", "1", f"data/check/{name}.jpg"], check=True); print("sheet", name, round(d, 1))
if A[0] == "sheet": sheet(*A[1:3]); sys.exit()
if A[0].endswith(".json"):  # لوحة جاهزة: مشروعها نفسه إن وُجد
    b = json.loads(pathlib.Path(A[0]).read_text("utf8")); o = next((p for p in call("projects") if p["title"] == b["title"]), None); i = o["id"] if o else call("projects", {"title": b["title"], "topic": b["title"], "aspect": "9:16", "images": "code", "board": b})["id"]
    if o: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:7860/api/projects/{i}/board", json.dumps(b).encode(), {"Content-Type": "application/json", "X-Alf": "1"}, method="PUT"), timeout=60).read()
    call(f"projects/{i}/make", {"draft": False, "images": "code", "aspect": "9:16"}); time.sleep(3)
    while (p := call(f"projects/{i}"))["status"] in ("working", "queued"): time.sleep(5)
    print(i, p["status"], p["stage"], (p.get("out") or {}).get("dur"), p.get("error")); [print(x["t"], x["m"][:110]) for x in p["log"][-25:]]; [print("*", x["who"], x["st"], x["problem"][:140]) for x in (p.get("review") or {}).get("items", [])]; sys.exit()
T = tales.every().get(A[0]) or tales.parse(pathlib.Path(A[0]).read_text("utf8")); b, bad = tales.build(T, 0); assert not bad, bad
old = next((p for p in call("projects") if p["title"] == b["title"] or A[1:] and p["title"].startswith(A[1])), None)
if old and A[1:]:  # الشخصيات والعنوان كما هما في المشروع
    P = json.loads((pathlib.Path("data/projects") / old["id"] / "project.json").read_text("utf8")); L = {c["id"]: c["look"] for c in P["board"]["characters"]}; b["title"] = P["title"]
    for c in b["characters"]: c["look"] = {**c["look"], **(L.get(c["id"]) or L.get(c.get("voiceAs")) or {})} | ({"cloak": True} if c["look"].get("cloak") else {})
i = old["id"] if old else call("projects", {"title": b["title"], "topic": T["about"], "aspect": "9:16", "images": "code", "board": b})["id"]
def idle():
    while call(f"projects/{i}")["status"] in ("working", "queued"): time.sleep(5)
if old:
    idle(); rq = urllib.request.Request(f"http://127.0.0.1:7860/api/projects/{i}/board", json.dumps(b).encode(), {"Content-Type": "application/json", "X-Alf": "1"}, method="PUT")
    try: urllib.request.urlopen(rq, timeout=60).read()
    except urllib.error.HTTPError as e: sys.exit("لم تُحفظ اللوحة: " + e.read().decode()[:300])
r = call(f"projects/{i}/make", {"draft": False, "images": "code", "aspect": "9:16"}); assert "error" not in r or not r["error"], r["error"]
time.sleep(3); idle()
p = call(f"projects/{i}"); print(i, p["status"], p["stage"], (p.get("out") or {}).get("dur"), p.get("error"))
for x in p["log"][-25:]: print(x["t"], x["m"][:110])
for q in (p.get("out") or {}).get("qa", []): print(q["s"], q.get("t", "")[:90])
for x in (p.get("review") or {}).get("items", []): print("*", x["who"], x["st"], x["problem"][:140])
