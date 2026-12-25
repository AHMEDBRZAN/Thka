"""للمطوّر: هل في فيديو المشروع كلام مسموع؟ python tools/ear.py id [id...]"""
import json, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from studio import config, voice
for i in sys.argv[1:]:
    d = config.PROJECTS / i; p = json.loads((d / "project.json").read_text("utf8")); v = subprocess.run(["ffmpeg", "-i", str(d / "video.mp4"), "-af", "volumedetect", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
    h = voice.hear(d / "video.mp4"); print(i, p["title"][:30], "| voice:", p["brief"]["voice"], "|", " ".join(x.split("]")[-1].strip() for x in v.splitlines() if "_volume" in x), "| words", len(h or []), voice.ears(), voice.COOL.why, "|", " ".join(w["w"] for w in (h or [])[:14]))
