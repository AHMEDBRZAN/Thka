"""محرّكات خارجية اختيارية: Manim و Blender و pixelfx. القوالب مكتوبة هنا، ولا يُنفَّذ أي كود يكتبه الذكاء."""
from __future__ import annotations
import ast, json, os, pathlib, re, shutil, subprocess, sys, unicodedata
from .. import config, models3d, skills, webgl
from ..net import ApiError
FN = {"sin", "cos", "tan", "exp", "sqrt", "abs", "log"}


def safe_env():
    """بيئة بلا مفاتيحك عند تشغيل أداة خارجية."""
    bad = {v[0] for v in config.KEYS.values()}; return {k: v for k, v in os.environ.items() if k not in bad and not re.search(r"(?i)(token|secret|api_?key|password)", k)}


def _forms():
    """أشكال كل حرف عربي (منفصل، أول، وسط، آخر) من جدول Unicode نفسه."""
    F = {}
    for c in [*range(0xFB50, 0xFBFF), *range(0xFE80, 0xFEFD)]:
        d = unicodedata.decomposition(chr(c)).split()
        if d and d[0] in ("<isolated>", "<initial>", "<medial>", "<final>"): F.setdefault("".join(chr(int(x, 16)) for x in d[1:]), {}).setdefault(d[0][1:-1], chr(c))
    return F
FORMS = _forms()


def shaped(s):
    """Blender لا يصل الحروف العربية ولا يعرف اليمين لليسار؛ نعطيه الحروف موصولة وبترتيب العين."""
    s = "".join(c for c in unicodedata.normalize("NFC", s or "") if unicodedata.category(c) not in ("Mn", "Cf") and c != "ـ")
    if not re.search(r"[\u0600-\u06ff]", s): return s
    L = re.findall("ل[اأإآ]|.", s, re.S); out = []
    joins = lambda i, a: 0 <= i < len(L) and a in FORMS.get(L[i], {})  # initial: يتصل بما بعده، final: يتصل بما قبله
    for i, c in enumerate(L):
        f = FORMS.get(c)
        if not f: out.append(c); continue
        a, z = joins(i - 1, "initial") and "final" in f, "initial" in f and joins(i + 1, "final")
        out.append(f.get("medial" if a and z else "final" if a else "initial" if z else "isolated", c))
    v = "".join(out)[::-1].translate(str.maketrans("()[]{}«»<>", ")(][}{»«><"))
    return re.sub(r"[A-Za-z0-9\u0660-\u0669](?:[A-Za-z0-9\u0660-\u0669 .,:/%'+-]*[A-Za-z0-9\u0660-\u0669%])?", lambda m: m[0][::-1], v)


def font_for(s, first):
    """أول خط فيه كل الحروف الموصولة؛ بعض الخطوط لا تحوي هذه الأشكال فتظهر مربعات."""
    from PIL import ImageFont
    for f in [first, "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if not f or not os.path.exists(f) or str(f).endswith("woff2"): continue
        try:
            t = ImageFont.truetype(str(f), 40); no = bytes(t.getmask("\U0010fffd"))
            if all(c.isspace() or bytes(t.getmask(c)) != no for c in s): return str(f)
        except OSError: continue
    raise ApiError("لا يوجد خط فيه حروف العنوان المجسم")


def expression(s):
    """يقبل معادلة رياضية في x فقط."""
    s = (s or "sin(x)").replace("^", "**").replace("×", "*")[:80]
    try: t = ast.parse(s, mode="eval")
    except SyntaxError: raise ApiError(f"معادلة غير مفهومة: {s}")
    for n in ast.walk(t):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FN and not n.keywords: continue
        if isinstance(n, ast.Name) and n.id in FN | {"x", "pi", "e"}: continue
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and abs(n.value) < 1000: continue
        if isinstance(n, (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub, ast.UAdd, ast.Load)): continue
        raise ApiError(f"المعادلة تحتوي شيئاً غير مسموح: {s}")
    return s


MANIM = r'''
import json,sys,math
import numpy as np
from manim import *
P=json.load(open("params.json",encoding="utf8"))
G={k:getattr(np,k) for k in ("sin","cos","tan","exp","sqrt","abs","log")};G.update(pi=math.pi,e=math.e)
class Alf(Scene):
    def construct(self):
        self.camera.background_color=P["bg"];d=P["dur"]
        if P["template"]=="circle_wave":
            v=ValueTracker(0);o=LEFT*3.6;w=lambda a:RIGHT*(a*.55-.6)+UP*1.4*math.sin(a)
            c=Circle(1.4,color=P["text"]).move_to(o);dot=always_redraw(lambda:Dot(o+1.4*np.array([math.cos(v.get_value()),math.sin(v.get_value()),0]),color=P["accent"],radius=.12))
            l=always_redraw(lambda:DashedLine(dot.get_center(),w(v.get_value()),color=P["spare"]));g=always_redraw(lambda:ParametricFunction(w,t_range=[0,max(.02,v.get_value()),.05],color=P["accent"],stroke_width=7))
            self.add(c,dot,l,g);self.play(v.animate.set_value(3*PI),run_time=d-.2,rate_func=linear)
        else:
            f=lambda x:float(eval(compile(P["expression"],"e","eval"),{"__builtins__":{}},{**G,"x":x}))
            X=np.linspace(-6,6,400);Y=np.array([f(x) for x in X]);Y=Y[np.isfinite(Y)];m=min(20,max(1,float(np.percentile(np.abs(Y),96)))) if len(Y) else 1
            a=Axes(x_range=[-6,6,1],y_range=[-m*1.2,m*1.2,m/2],x_length=12,y_length=6,axis_config={"color":P["text"],"include_tip":False})
            g=a.plot(lambda x:max(-m*1.2,min(m*1.2,f(x))),color=P["accent"],stroke_width=8);self.play(Create(a),run_time=min(1,d*.2));self.play(Create(g),run_time=d*.65);self.wait(max(.1,d*.12))
'''
BLENDER = r'''
import bpy,sys,json,math
P=json.load(open(sys.argv[sys.argv.index("--")+1],encoding="utf8"));bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;n=int(P["dur"]*12)
rgb=lambda h:[((int(h[i:i+2],16)/255)**2.2) for i in(1,3,5)]+[1]
def mat(c,r=.4,e=0):
    m=bpy.data.materials.new("m");m.use_nodes=True;b=m.node_tree.nodes.get("Principled BSDF");b.inputs["Base Color"].default_value=rgb(c);b.inputs["Roughness"].default_value=r
    return m
if P["template"]=="planet":
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=1.5);o=bpy.context.object;bpy.ops.object.shade_smooth();o.data.materials.append(mat(P["spare"],.8));bpy.ops.mesh.primitive_torus_add(major_radius=2.5,minor_radius=.09);r=bpy.context.object;r.data.materials.append(mat(P["text"]));r.rotation_euler=(.4,.2,0)
else:
    bpy.ops.object.text_add();o=bpy.context.object;o.data.body=P["text3d"];o.data.align_x="CENTER";o.data.align_y="CENTER";o.data.extrude=.18;o.data.bevel_depth=.02
    if P.get("font"):o.data.font=bpy.data.fonts.load(P["font"])
    o.rotation_euler=(math.pi/2,0,0);o.data.materials.append(mat(P["accent"],.3));bpy.context.view_layer.update();k=min(5.2/max(.1,o.dimensions.x),5.2*min(1,P["h"]/P["w"])/max(.1,o.dimensions.y)*.8);o.scale=(k,k,k)
a=o.rotation_euler[2];o.rotation_euler[2]=a-.35;o.keyframe_insert("rotation_euler",frame=1);o.rotation_euler[2]=a+.35;o.keyframe_insert("rotation_euler",frame=n)
for loc,en in(((4,-4,5),700),((-5,-3,2),250),((0,5,4),400)):
    l=bpy.data.lights.new("l","AREA");l.energy=en;l.size=4;q=bpy.data.objects.new("l",l);q.location=loc;s.collection.objects.link(q);d=-q.location;q.rotation_euler=d.to_track_quat("-Z","Y").to_euler()
w=bpy.data.worlds.new("w");s.world=w;w.use_nodes=True;w.node_tree.nodes["Background"].inputs[0].default_value=rgb(P["bg"])
c=bpy.data.cameras.new("c");c.sensor_fit="HORIZONTAL";q=bpy.data.objects.new("c",c);q.location=(0,-9,.8);q.rotation_euler=(math.radians(85),0,0);s.collection.objects.link(q);s.camera=q
s.render.engine="CYCLES"
try:s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.use_denoising=True;s.cycles.samples=8
except TypeError:s.cycles.use_denoising=False;s.cycles.samples=32
s.render.use_persistent_data=True;s.cycles.max_bounces=3;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.05;s.cycles.adaptive_min_samples=4;s.cycles.caustics_reflective=s.cycles.caustics_refractive=False
if P.get("still"):s.frame_set(max(1,n//2))
s.render.resolution_x,s.render.resolution_y=P["w"],P["h"];s.render.fps=12;s.frame_start=1;s.frame_end=n;s.render.image_settings.file_format="PNG";s.render.filepath=P["out"];bpy.ops.render.render(animation=not P.get("still"),write_still=True)
'''


def scene(kind, s, folder, dur, pal, wh, font=None, still=False):
    """يعيد ملف فيديو أو تسلسل صور. أي فشل يعالجه المستدعي ببطاقة مرسومة."""
    folder = pathlib.Path(folder); folder.mkdir(parents=True, exist_ok=True); W, H = wh
    if kind == "manim":
        import importlib.util as iu
        if not iu.find_spec("manim"): raise ApiError("Manim غير مثبت")
        (folder / "scene.py").write_text(MANIM, "utf8"); config.write_json(folder / "params.json", {"template": s.get("template") or "function", "expression": expression(s.get("expression")), "dur": max(2, dur), **pal})
        r = subprocess.run([sys.executable, "-m", "manim", "render", "-r", f"{W},{H}", "--fps", "30", "--media_dir", str(folder / "media"), "-o", "out.mp4", "scene.py", "Alf"], cwd=folder, env=safe_env(), capture_output=True, text=True, timeout=900); f = next(iter((folder / "media").rglob("out.mp4")), None)
        if r.returncode or not f: raise ApiError(f"Manim فشل: {(r.stderr or r.stdout)[-200:]}")
        return f
    if s.get("template") == "model" and (m := models3d.clean(s.get("model"))): return model(m, folder, dur, pal, wh, still)
    if not shutil.which("blender"): raise ApiError("Blender غير مثبت")
    # في العمودي يُقسم العنوان أسطراً قصيرة ليملأ العرض بدل سطر صغير
    rows = [""]
    for x in s.get("text", "")[:40].split():
        if H >= W and rows[-1] and len(rows[-1]) + len(x) > 9: rows.append(x)
        else: rows[-1] = (rows[-1] + " " + x).strip()
    words = "\n".join(shaped(r) for r in rows)
    if s.get("template") != "planet":
        if not words: raise ApiError("العنوان المجسم بلا نص")
        font = font_for(words, font)
    for old in folder.glob("f_*.png"): old.unlink()
    (folder / "s.py").write_text(BLENDER, "utf8"); config.write_json(folder / "p.json", {"template": s.get("template") or "text3d", "text3d": words, "still": still, "dur": min(8, max(2, dur)), "w": W // 2, "h": H // 2, "out": str(folder / ("f_0001.png" if still else "f_")), "font": font, **pal})
    r = subprocess.run(["blender", "-b", "--factory-startup", "-P", str(folder / "s.py"), "--", str(folder / "p.json")], env=safe_env(), capture_output=True, text=True, timeout=2400)
    if not list(folder.glob("f_*.png")): raise ApiError(f"Blender فشل: {(r.stderr or r.stdout)[-200:]}")
    if still: return folder / "f_0001.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "12", "-start_number", "1", "-i", str(folder / "f_%04d.png"), "-vf", "tpad=stop_mode=clone:stop=4,hqdn3d=2:1:3:3,minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1", "-t", str(min(8, max(2, dur))), "-pix_fmt", "yuv420p", "-crf", "16", str(folder / "out.mp4")], check=True); return folder / "out.mp4"


def model(m, folder, dur, pal, wh, still=False, at=.8):
    """مجسم من قطع: يُفكك أو يُجمع أو تدور حوله الكاميرا. الرسم بـ Three.js (دقائق)، وBlender احتياط إن فشل. المرسوم من قبل لا يُعاد."""
    W, H = wh; full = dur; dur = min(8, max(3, round(dur, 1))); q = .75; out = folder / "out.mp4"; spec = models3d.spec(m)
    p = {"by": "three", "model": spec, "fps": 30, "dur": dur, "w": int(W * q) // 2 * 2, "h": int(H * q) // 2 * 2, "floor": pal["bg"]}
    if not still and out.exists() and config.read_json(folder / "done.json") == p: return out
    try:
        if still: return webgl.still(p, at, folder / "f_0001.jpg")
        webgl.video(p, out, wh); config.write_json(folder / "done.json", p); return out
    except Exception as e:
        if not shutil.which("blender"): raise ApiError(f"تعذّر رسم المجسم: {str(e)[:200]}")
    dur = min(5, max(3, round(full, 1))); q = .5 if still else .45
    p = {"model": spec, "still": still, "at": at, "fps": 10, "dur": dur, "w": int(W * q) // 2 * 2, "h": int(H * q) // 2 * 2, "floor": pal["bg"], "out": str(folder / ("f_0001.png" if still else "f_"))}
    if not still and out.exists() and config.read_json(folder / "done.json") == p: return out
    [f.unlink() for f in folder.glob("f_*.png")]; (folder / "s.py").write_text(models3d.BLENDER, "utf8"); config.write_json(folder / "p.json", p)
    r = subprocess.run(["blender", "-b", "--factory-startup", "-P", str(folder / "s.py"), "--", str(folder / "p.json")], env=safe_env(), capture_output=True, text=True, timeout=3000)
    if len(list(folder.glob("f_*.png"))) < (1 if still else int(dur * 10)): raise ApiError(f"Blender فشل: {(r.stderr or r.stdout)[-300:]}")
    if still: return folder / "f_0001.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "10", "-start_number", "1", "-i", str(folder / "f_%04d.png"), "-vf", f"tpad=stop_mode=clone:stop=4,hqdn3d=3:2:4:4,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,scale={W}:-2:flags=lanczos,unsharp=5:5:.5", "-t", str(dur), "-pix_fmt", "yuv420p", "-crf", "15", str(out)], check=True)
    config.write_json(folder / "done.json", p); return out


def pixel(eid, out):
    """يصدّر مؤثر pixelfx كورقة صور شفافة."""
    d = config.SKILLS / "pixelfx"; node = shutil.which("node")
    if not node or not skills.enabled("pixelfx"): raise ApiError("مؤثرات pixelfx تحتاج تثبيت المهارة و Node")
    if not re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", eid) or not (d / "src/fx" / f"{eid}.js").exists(): raise ApiError(f"لا يوجد مؤثر باسم {eid}")
    r = subprocess.run([node, "tools/render.mjs", eid, "--sheet"], cwd=d, env=safe_env(), capture_output=True, text=True, timeout=120); n = eid.split("/")[1]; b = d / "records" / eid; j = config.read_json(b / f"{n}.json"); p = b / f"{n}.png"
    if not j or not p.exists(): raise ApiError(f"pixelfx فشل: {(r.stderr or r.stdout)[-160:]}")
    F = j["frames"]; F = list(F.values()) if isinstance(F, dict) else F; f = F[0]["frame"]; m = j["meta"].get("pixelfx", {}); piv = m.get("pivot") or {}; piv = {"x": piv[0], "y": piv[1]} if isinstance(piv, list) else piv
    shutil.copy(p, out); return {"w": f["w"], "h": f["h"], "cols": max(1, j["meta"]["size"]["w"] // f["w"]), "count": len(F), "fps": m.get("fps", 12), "loop": bool(m.get("loop")), "px": piv.get("x", f["w"] / 2), "py": piv.get("y", f["h"])}
