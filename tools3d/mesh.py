"""صورة شخصية واحدة ← مجسّم GLB بـ Hunyuan3D-2mini-Turbo على المعالج، بلا بطاقة رسوم.
الأجزاء تُحمّل واحداً بعد الآخر حتى تكفي ذاكرة 8GB.  mesh.py صورة.png خرج.glb [الدقة=128]"""
import gc, os, sys, time, yaml, numpy as np, torch
from PIL import Image
from huggingface_hub import snapshot_download
from safetensors import safe_open
from hy3dgen.shapegen.pipelines import instantiate_from_config, export_to_trimesh, retrieve_timesteps
from hy3dgen.shapegen.models.autoencoders.volume_decoders import HierarchicalVolumeDecoding, VanillaVolumeDecoder
from hy3dgen.shapegen.models.autoencoders.surface_extractors import MCSurfaceExtractor

SUB = "hunyuan3d-dit-v2-mini-turbo"; src, out = sys.argv[1:3]; res = int(sys.argv[3]) if len(sys.argv) > 3 else 128; T0 = time.time()
say = lambda m: print(f"[{time.time() - T0:5.0f}s] {m}", flush=True)
d = os.path.join(snapshot_download("tencent/Hunyuan3D-2mini", allow_patterns=[f"{SUB}/config.yaml", f"{SUB}/*.safetensors"]), SUB); say("النموذج جاهز")
cfg = yaml.safe_load(open(f"{d}/config.yaml")); W = f"{d}/model.fp16.safetensors"; torch.manual_seed(7)


def slim(m):
    """الطبقات الخطية تُخزّن بنصف الدقة، وتُوسّع لحظة حسابها فقط: نصف الذاكرة تقريباً."""
    def up(l, _): l._half = [p.data for p in l.parameters(recurse=False)]; [setattr(p, "data", p.data.float()) for p in l.parameters(recurse=False)]
    def down(l, _, o): [setattr(p, "data", h) for p, h in zip(l.parameters(recurse=False), l._half)]; l._half = None
    for l in m.modules():
        if isinstance(l, torch.nn.Linear): l.half(); l.register_forward_pre_hook(up); l.register_forward_hook(down)
    return m


def part(name):
    torch.set_default_dtype(torch.float16)  # البناء نفسه بنصف الحجم
    try: m = instantiate_from_config(cfg[name]).eval()
    finally: torch.set_default_dtype(torch.float32)
    for l in m.modules():
        if not isinstance(l, torch.nn.Linear):
            for p in l.parameters(recurse=False): p.data = p.data.float()
            for k, b in l.named_buffers(recurse=False):
                if b.is_floating_point(): l._buffers[k] = b.float()
    slim(m); gc.collect(); S = m.state_dict(); n = 0
    with safe_open(W, "pt") as f:
        for k in f.keys():
            if k.startswith(name + "."): S[k[len(name) + 1:]].copy_(f.get_tensor(k)); n += 1
    if not n: raise SystemExit(f"لا أوزان للجزء {name}")
    say(f"حمّلت {name}: {n} طبقة، الذاكرة {int(open('/proc/self/statm').read().split()[1]) * 4096 / 1e9:.1f}GB"); return m


with torch.inference_mode():
    im = Image.open(src).convert("RGBA"); x = instantiate_from_config(cfg["image_processor"])(im)
    c = part("conditioner"); [e.set_attn_implementation("sdpa") for e in c.modules() if hasattr(e, "set_attn_implementation")]; cond = c(image=x["image"], mask=x["mask"]); del c; gc.collect(); say("فهمت الصورة")
    m = part("model"); sch = instantiate_from_config(cfg["scheduler"]); N = 5; ts, N = retrieve_timesteps(sch, N, "cpu", sigmas=np.linspace(0, 1, N)); v = cfg["vae"]["params"]; z = torch.randn(1, v["num_latents"], v["embed_dim"]); g = torch.tensor([5.])
    for t in ts: z = sch.step(m(z, t.expand(1).float() / sch.config.num_train_timesteps, cond, guidance=g), t, z).prev_sample; say("خطوة نحت")
    del m, cond; gc.collect(); a = part("vae"); q = a(z / a.scale_factor); say("أستخرج السطح"); a.surface_extractor = MCSurfaceExtractor(); a.volume_decoder = (HierarchicalVolumeDecoding if res > 128 else VanillaVolumeDecoder)()
    mesh = export_to_trimesh(a.latents2mesh(q, bounds=1.01, mc_level=0., num_chunks=20000, octree_resolution=res, mc_algo="mc", enable_pbar=False))[0]
P = max(mesh.split(only_watertight=False), key=lambda p: len(p.faces)); mesh = P if len(P.faces) > .5 * len(mesh.faces) else mesh
# لون تقريبي: إسقاط الصورة من الأمام
A = np.asarray(im); ys, xs = np.nonzero(A[..., 3] > 128); V = mesh.vertices; lo, hi = V.min(0), V.max(0); px = xs.min() + (V[:, 0] - lo[0]) / (hi[0] - lo[0]) * (np.ptp(xs)); py = ys.min() + (hi[1] - V[:, 1]) / (hi[1] - lo[1]) * np.ptp(ys)
from scipy.ndimage import distance_transform_edt as edt
ix = edt(A[..., 3] <= 200, return_distances=False, return_indices=True); r, k = np.clip(py.astype(int), 0, A.shape[0] - 1), np.clip(px.astype(int), 0, A.shape[1] - 1); mesh.visual.vertex_colors = A[ix[0][r, k], ix[1][r, k]]
mesh.export(out); say(f"تم: {len(mesh.vertices)} نقطة، {len(mesh.faces)} وجه ← {out}")
