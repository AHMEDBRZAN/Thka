"""يصنع القصة التجريبية «الجاحظ» في الاستوديو العامل على هذا الجهاز: python tests/history/make.py"""
import json, sys, time, urllib.request
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from jahiz import BOARD
def call(path, body=None):
    r = urllib.request.Request("http://127.0.0.1:7860/api/" + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json", "X-Alf": "1"}); return json.load(urllib.request.urlopen(r, timeout=60))
p = call("projects", {"board": BOARD, "topic": BOARD["title"], "style": "history", "aspect": "9:16", "seconds": 70, "voice": sys.argv[1] if len(sys.argv) > 1 else "auto", "dialect": "msa"})
i = p.get("id") or p["project"]["id"]; call(f"projects/{i}/make", {}); print("ID", i)
