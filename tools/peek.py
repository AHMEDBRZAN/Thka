"""للمطوّر: ملاحظات المراجعة وآخر السجل لمشروع، وهل فيديوه موجود."""
import json, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[1] / "data/projects"
for i in sys.argv[1:]:
    p = json.loads((R / i / "project.json").read_text("utf8")); v = p.get("review") or {}
    print("==", p.get("title"), p.get("status"), "video:", (R / i / "video.mp4").exists(), "| review:", type(v).__name__, json.dumps(v, ensure_ascii=False)[:1500])
    print("\n".join(str(x)[:170] for x in (p.get("log") or [])[-12:]))
