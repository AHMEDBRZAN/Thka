"""يجرب الأصوات الحقيقية كلها: ماذا وجد، ومن أين، وكم ثانية. python tools/try_sounds.py [اسم صوت بالإنجليزية…]"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from studio import sounds, voice
J = [(q, "", False) for q in sys.argv[1:]] or [(*v, False) for v in sounds.HITS.values()] + [(*v, True) for v in sounds.BEDS.values()]
for q, m, bed in J:
    try: r = sounds.get(q, m, bed, log=lambda t: t.startswith("صوت لا") and print("  -", t))
    except Exception as e: r = None; print("  !", str(e)[:120])
    print("+" if r else "x", q, f"{len(r[0]) / voice.SR:.1f}s {r[1]['source'][:70]} {r[1]['license']}" if r else "")
