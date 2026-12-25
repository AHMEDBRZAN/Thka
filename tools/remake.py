"""للمطوّر: يعيد صنع مشاريع بالنظام الحالي ويحفظ النسخة القديمة بجانبها. python tools/remake.py list | id [id...] | wait | sheet id"""
import json, pathlib, shutil, subprocess, sys, time, urllib.request
R = pathlib.Path(__file__).resolve().parents[1]; P = R / "data/projects"; B = "http://127.0.0.1:7860/api/"
def call(p, d=None): return json.load(urllib.request.urlopen(urllib.request.Request(B + p, json.dumps(d).encode() if d is not None else None, {"Content-Type": "application/json", "X-Alf": "1"}), timeout=40))
A = sys.argv[1:]
if A == ["list"]:
    for p in call("projects"): print(p["id"], p["status"], round((p.get("progress") or 0) * 100), p["title"][:40])
elif A == ["wait"]:
    for p in call("projects"):
        if p["status"] in ("working", "queued"): print(p["id"], p["status"], f"{p.get('progress') or 0:.2f}", p.get("stage"))
    print("done")
elif A[0] == "sheet":
    from PIL import Image
    v = P / A[1] / "video.mp4"; d = float(subprocess.check_output(["ffprobe", "-v", "0", "-show_entries", "format=duration", "-of", "csv=p=0", str(v)])); n = int(A[2]) if len(A) > 2 else 32; I = []
    print(subprocess.check_output(["ffprobe", "-v", "0", "-select_streams", "v", "-show_entries", "stream=width,height,bit_rate", "-of", "csv=p=0", str(v)], text=True).strip(), round(d, 1))
    for i in range(n):
        f = R / "data/check/_f.jpg"; subprocess.run(["ffmpeg", "-y", "-v", "0", "-ss", str(min(d - .07, d * i / (n - 1))), "-i", str(v), "-frames:v", "1", "-vf", "scale=270:-2", str(f)]); I.append(Image.open(f).convert("RGB").copy())
    w, h = I[0].size; W = Image.new("RGB", (w * 8, h * -(-n // 8))); [W.paste(x, (w * (i % 8), h * (i // 8))) for i, x in enumerate(I)]; W.save(R / "data/check/sheet.jpg", quality=85); p = json.loads((P / A[1] / "project.json").read_text("utf8"))
    print("\n".join(x["m"][:170] for x in p["log"] if any(k in x["m"] for k in ("نطق", "سمعت", "معاً", "طابقت", "التحسين", "انتهى خلال", "صار ", "فأضفته")))[-1800:])
else:
    for i in A:
        v = P / i / "video.mp4"; o = P / i / "old"; o.mkdir(exist_ok=True)
        if v.exists(): shutil.copy2(v, o / f"video-{time.strftime('%m%d-%H%M')}.mp4")
        print(i, call(f"projects/{i}/make", {"draft": False}).get("status"))
