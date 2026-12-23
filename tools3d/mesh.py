"""صور شخصيات ← مجسّمات GLB بـ Hunyuan3D-2mini-Turbo على المعالج، بلا بطاقة رسوم.
كل جزء من النموذج يُحمّل مرة واحدة لكل الصور، ثم يُرمى ليأتي التالي: تكفي ذاكرة 8GB. ما اكتمل لا يُعاد.
mesh.py مجلد_الخرج صورة.png [صورة2.png …]   ·   mesh.py مجلد_الخرج cast   (كل شخصيات الاستوديو)"""
import gc, json, os, pathlib, sys, time, yaml, numpy as np, torch
from PIL import Image, ImageDraw
from huggingface_hub import snapshot_download
from safetensors import safe_open
from slim import lift
from hy3dgen.shapegen.pipelines import instantiate_from_config, retrieve_timesteps

SUB, RES, FACES = "hunyuan3d-dit-v2-mini-turbo", 192, 44000; OUT = pathlib.Path(sys.argv[1]); TMP = OUT / "_tmp"; TMP.mkdir(parents=True, exist_ok=True); T0 = time.time()
say = lambda m: print(f"[{time.time() - T0:5.0f}s] {m}", flush=True)
try: open("/proc/self/oom_score_adj", "w").write("1000")  # إن ضاقت الذاكرة يُغلق النحت لا الاستوديو
except OSError: pass


def rest():
    """فيديو صاحب القناة أولاً: إن كان الاستوديو يعمل نخرج، ويعيدنا cast.sh بعد انتهائه."""
    import urllib.request
    try: busy = any(p["status"] in ("working", "queued") for p in json.load(urllib.request.urlopen("http://127.0.0.1:7860/api/projects", timeout=20)))
    except Exception: busy = False
    if busy: say("الاستوديو يصنع فيديو، أنتظره"); sys.exit(75)


CAST = pathlib.Path(__file__).resolve().parent.parent / "cast"


def whole(i):
    """الصورة الأمامية بوجهها الكامل: الحاجبان والفم اللذان يرسمهما المحرك عادة."""
    d = CAST / i; im = Image.open(d / "front.webp").convert("RGBA"); F = json.loads((d / "meta.json").read_text())["v"]["front"].get("face")
    for k, (x, y, w, h) in enumerate((F or {}).get("brows") or []): b = Image.open(d / f"front_b{k}.webp").convert("RGBA").resize((max(1, round(2 * w)), max(1, round(2 * h)))); im.alpha_composite(b, (max(0, round(x - w)), max(0, round(y - h))))
    if F: x, y, w = F["mouth"]; ImageDraw.Draw(im).arc((x - w * .9, y - w * .75, x + w * .9, y + w * .35), 25, 155, fill=F["mc"], width=max(2, round(w * .14)))
    return im


jobs = {p.name: (lambda n=p.name: whole(n)) for p in sorted(CAST.iterdir()) if p.is_dir() and (len(sys.argv) < 4 or p.name in sys.argv[3:])} if sys.argv[2:3] == ["cast"] else {pathlib.Path(f).stem: (lambda f=f: Image.open(f).convert("RGBA")) for f in sys.argv[2:]}
jobs = {k: v for k, v in jobs.items() if not (OUT / f"{k}.glb").exists()}
if not jobs: print("كل المجسّمات جاهزة"); raise SystemExit(0)
d = os.path.join(snapshot_download("tencent/Hunyuan3D-2mini", allow_patterns=[f"{SUB}/config.yaml", f"{SUB}/*.safetensors"]), SUB); cfg = yaml.safe_load(open(f"{d}/config.yaml")); W = f"{d}/model.fp16.safetensors"; torch.set_num_threads(os.cpu_count())
# الصورة أصلاً 512، والنموذج يكبّرها قبل قراءتها فيتضاعف الحساب بلا تفاصيل جديدة: نقرؤها قرب حجمها
SEE = int(os.environ.get("SEE", 518)); E9 = cfg["conditioner"]["params"]["main_image_encoder"]["kwargs"]; say(f"حجم القراءة {E9.get('image_size')} ← {SEE}"); E9["image_size"] = SEE


def part(name, thin=False):
    torch.set_default_dtype(torch.float16)
    try: m = instantiate_from_config(cfg[name]).eval()
    finally: torch.set_default_dtype(torch.float32)
    lift(m) if thin else m.float(); gc.collect(); S = m.state_dict(); n = 0
    with safe_open(W, "pt") as f:
        for k in f.keys():
            if k.startswith(name + "."): S[k[len(name) + 1:]].copy_(f.get_tensor(k)); n += 1
    if not n: raise SystemExit(f"لا أوزان للجزء {name}")
    say(f"حمّلت {name}، الذاكرة {int(open('/proc/self/statm').read().split()[1]) * 4096 / 1e9:.1f}GB"); return m


def field(a, q):
    """شبكة خشنة أولاً، ثم لا نحسب إلا النقاط القريبة من السطح."""
    from scipy import ndimage as nd
    def ask(P): return torch.cat([a.geo_decoder(queries=torch.from_numpy(P[i:i + 16000])[None].float(), latents=q)[0, :, 0] for i in range(0, len(P), 16000)]).float().numpy()
    r = RES // 4; ax = lambda r: np.linspace(-1.01, 1.01, r + 1, dtype=np.float32); G = ask(np.stack(np.meshgrid(*[ax(r)] * 3, indexing="ij"), -1).reshape(-1, 3)).reshape([r + 1] * 3)
    while r < RES:
        r *= 2; G = nd.map_coordinates(G, np.indices([r + 1] * 3, dtype=np.float32) / 2, order=1); s = G > 0; I = np.argwhere(nd.binary_dilation(s, iterations=2) & ~nd.binary_erosion(s, iterations=2, border_value=1)); G[tuple(I.T)] = ask(ax(r)[I])
    return G


rest()
with torch.inference_mode():
    need = [k for k in jobs if not (TMP / f"{k}.z").exists()]
    if any(not (TMP / f"{k}.c").exists() for k in need):
        c = part("conditioner", True); [e.set_attn_implementation("sdpa") for e in c.modules() if hasattr(e, "set_attn_implementation")]; proc = instantiate_from_config(cfg["image_processor"])
        for k in [k for k in need if not (TMP / f"{k}.c").exists()]: rest(); x = proc(jobs[k]()); torch.save(c(image=x["image"], mask=x["mask"]), TMP / f"{k}.c"); say(f"فهمت {k}")
        del c; gc.collect()
    if need:
        m = part("model"); v = cfg["vae"]["params"]
        for k in need:
            cond = torch.load(TMP / f"{k}.c"); sch = instantiate_from_config(cfg["scheduler"]); ts, _ = retrieve_timesteps(sch, 5, "cpu", sigmas=np.linspace(0, 1, 5)); torch.manual_seed(7); z = torch.randn(1, v["num_latents"], v["embed_dim"])
            for t in ts: rest(); z = sch.step(m(z, t.expand(1).float() / sch.config.num_train_timesteps, cond, guidance=torch.tensor([5.])), t, z).prev_sample
            torch.save(z, TMP / f"{k}.z"); say(f"نحتّ {k}")
        del m; gc.collect()
    a = part("vae"); import trimesh, pymeshlab; from skimage.measure import marching_cubes
    for k in jobs:
        rest(); G = field(a, a(torch.load(TMP / f"{k}.z") / a.scale_factor)); V, F, _, _ = marching_cubes(G, 0.); mesh = trimesh.Trimesh(V / RES * 2.02 - 1.01, F[:, ::-1])
        P = max(mesh.split(only_watertight=False), key=lambda p: len(p.faces)); mesh = P if len(P.faces) > .5 * len(mesh.faces) else mesh
        s = pymeshlab.MeshSet(); s.add_mesh(pymeshlab.Mesh(mesh.vertices, mesh.faces)); s.apply_coord_taubin_smoothing(stepsmoothnum=6); s.meshing_decimation_quadric_edge_collapse(targetfacenum=FACES, preservenormal=True); q = s.current_mesh()
        mesh = trimesh.Trimesh(q.vertex_matrix().astype(np.float32), q.face_matrix()); mesh.fix_normals(); mesh.export(TMP / f"{k}.glb"); (TMP / f"{k}.glb").rename(OUT / f"{k}.glb"); say(f"تم {k}: {len(mesh.vertices)} نقطة، {len(mesh.faces)} وجه")
say("انتهت الدفعة")
