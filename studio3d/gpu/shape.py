"""صورة شخصية واحدة ← مجسّم ملوّن. python shape.py in.png out.glb [بذرة]"""
import os, sys, pathlib
R = pathlib.Path(__file__).resolve().parent / "tools/TRELLIS"; sys.path.insert(0, str(R)); os.environ["ATTN_BACKEND"] = "xformers"; os.environ["SPCONV_ALGO"] = "native"
import numpy as np, torch, trimesh
from PIL import Image
from trellis.pipelines import TrellisImageTo3DPipeline
src, out, seed = sys.argv[1], pathlib.Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 1
p = TrellisImageTo3DPipeline.from_pretrained("microsoft/TRELLIS-image-large"); p.cuda()
with torch.no_grad(): m = p.run(Image.open(src), seed=seed, formats=["mesh"])["mesh"][0]
if not m.success: sys.exit("لم يخرج مجسّم من هذه الصورة. جرّب صورة أوضح بخلفية فارغة، والشخصية كاملة ويداها بعيدتان عن جسمها")
c = (m.vertex_attrs[:, :3].clamp(0, 1).cpu().numpy() * 255).astype(np.uint8); t = trimesh.Trimesh(m.vertices.cpu().numpy(), m.faces.cpu().numpy(), vertex_colors=np.c_[c, np.full(len(c), 255, np.uint8)], process=True)
t.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))  # TRELLIS: الأعلى z، و glTF: الأعلى y
B = t.split(only_watertight=False); t = trimesh.util.concatenate([q for q in B if len(q.faces) > len(t.faces) * .002]) if len(B) > 1 else t  # نحذف الفتات الطائر
out.parent.mkdir(parents=True, exist_ok=True); t.export(out); print("SHAPE", out, len(t.vertices), "نقطة")
