"""صور مكان ← سحابة نقاط مجسّمة بـ MapAnything (نسخة Apache).  world.py خرج.ply صورة1 [صورة2 ...]"""
import sys, time, numpy as np, torch, trimesh
from slim import lift
from mapanything.models import MapAnything
from mapanything.utils.image import load_images
T0 = time.time(); say = lambda m: print(f"[{time.time() - T0:5.0f}s] {m}", flush=True); out, pics = sys.argv[1], sys.argv[2:]
torch.set_default_dtype(torch.float16); m = MapAnything.from_pretrained("facebook/map-anything-apache").eval(); torch.set_default_dtype(torch.float32); lift(m); say("النموذج جاهز"); V = load_images(pics, resize_mode="longest_side", size=294)
with torch.inference_mode(): R = m.infer(V, memory_efficient_inference=True, minibatch_size=1, use_amp=False, apply_mask=True, mask_edges=True)
P, C = [], []
for r in R: k = r["mask"][0, ..., 0].bool(); P.append(r["pts3d"][0][k].numpy()); C.append((r["img_no_norm"][0][k].numpy() * 255).astype(np.uint8))
trimesh.PointCloud(np.concatenate(P) * [1, -1, -1], np.concatenate(C)).export(out); say(f"تم: {sum(map(len, P))} نقطة ← {out}")
