"""ورقة فحص: كل إطار مرسوم مع أشكال فمه الأربعة. python tools/talk_sheet.py out/talk خروج.jpg [أقصى عدد]"""
import json, pathlib, sys
from PIL import Image
D = pathlib.Path(sys.argv[1]); box = json.loads((D / "box.json").read_text()); F = sorted(box, key=int)[-int(sys.argv[3]) if len(sys.argv) > 3 else None:]; T = []
for n, f in enumerate(F):
    b = Image.open(D / f"b_{int(f):03}.jpg")
    for k in [None, *"AEOS"] if len(F) < 5 else ["AEOS"[n % 4]]:
        q = b.copy(); k and q.paste(Image.open(D / f"m_{int(f):03}_{k}.jpg"), tuple(box[f][:2])); T.append(q)
w, h = T[0].size; c = min(len(T), 10); s = Image.new("RGB", (w * c, h * -(-len(T) // c))); [s.paste(q, (i % c * w, i // c * h)) for i, q in enumerate(T)]; s.thumbnail((2600, 1500)); s.save(sys.argv[2], quality=92)
