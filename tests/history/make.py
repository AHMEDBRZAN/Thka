"""يصنع القصة التجريبية «الجاحظ» في الاستوديو العامل على هذا الجهاز: python tests/history/make.py"""
import json, sys, time, urllib.request
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from jahiz import BOARD
def call(path, body=None):
    r = urllib.request.Request("http://127.0.0.1:7860/api/" + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json", "X-Alf": "1"}); return json.load(urllib.request.urlopen(r, timeout=60))
for old in sys.argv[2:]:  # يستبدل تجربة سابقة صنعها هذا الملف
    q = call("projects/" + old); assert q["title"] == BOARD["title"]; call(f"projects/{old}/stop", {}); time.sleep(8); call(f"projects/{old}/delete", {})
p = call("projects", {"board": BOARD, "topic": BOARD["title"], "style": "history", "aspect": "9:16", "seconds": 70, "voice": sys.argv[1] if len(sys.argv) > 1 else "auto", "dialect": "msa"})
i = p.get("id") or p["project"]["id"]; call(f"projects/{i}/make", {}); print("ID", i)
if sys.argv[2:]:  # دروس خاطئة سجّلتها التجربة الأولى: «أعد توليد الصورة» لا معنى لها في رسم بالكود
    sys.path.insert(0, __file__.rsplit("/", 3)[0] if __file__.count("/") > 2 else "."); from studio import memory
    bad = [x for x in memory.book()["notes"] if "توليد" in x.get("fix", "") and any(w in x["t"] for w in ("كقصر", "«التسعين»", "البصرة", "الفتى مقطوع"))]
    memory._edit(lambda m: m.update(notes=[x for x in m["notes"] if x not in bad])); print("CLEANED", len(bad))
