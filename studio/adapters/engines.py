"""محرّكات خارجية اختيارية: Manim و Blender و pixelfx. القوالب مكتوبة هنا، ولا يُنفَّذ أي كود يكتبه الذكاء."""
from __future__ import annotations
import ast, json, os, pathlib, re, shutil, subprocess, sys
from .. import config, skills
from ..net import ApiError
FN = {"sin", "cos", "tan", "exp", "sqrt", "abs", "log"}


def safe_env():
    """بيئة بلا مفاتيحك عند تشغيل أداة خارجية."""
    bad = {v[0] for v in config.KEYS.values()}; return {k: v for k, v in os.environ.items() if k not in bad and not re.search(r"(?i)(token|secret|api_?key|password)", k)}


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
P=json.load(open(sys.argv[sys.argv.index("--")+1],encoding="utf8"));bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;n=int(P["dur"]*24)
rgb=lambda h:[((int(h[i:i+2],16)/255)**2.2) for i in(1,3,5)]+[1]
def mat(c,r=.4,e=0):
    m=bpy.data.materials.new("m");m.use_nodes=True;b=m.node_tree.nodes.get("Principled BSDF");b.inputs["Base Color"].default_value=rgb(c);b.inputs["Roughness"].default_value=r
    return m
if P["template"]=="planet":
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=1.5);o=bpy.context.object;bpy.ops.object.shade_smooth();o.data.materials.append(mat(P["spare"],.8));bpy.ops.mesh.primitive_torus_add(major_radius=2.5,minor_radius=.09);r=bpy.context.object;r.data.materials.append(mat(P["text"]));r.rotation_euler=(.4,.2,0)
else:
    bpy.ops.object.text_add();o=bpy.context.object;o.data.body=P["text3d"];o.data.align_x="CENTER";o.data.align_y="CENTER";o.data.extrude=.18;o.data.bevel_depth=.02
    if P.get("font"):o.data.font=bpy.data.fonts.load(P["font"])
    o.rotation_euler=(math.pi/2,0,0);o.data.materials.append(mat(P["accent"],.3));bpy.context.view_layer.update();k=5.4/max(.1,o.dimensions.x);o.scale=(k,k,k)
a=o.rotation_euler[2];o.rotation_euler[2]=a-.35;o.keyframe_insert("rotation_euler",frame=1);o.rotation_euler[2]=a+.35;o.keyframe_insert("rotation_euler",frame=n)
for loc,en in(((4,-4,5),700),((-5,-3,2),250),((0,5,4),400)):
    l=bpy.data.lights.new("l","AREA");l.energy=en;l.size=4;q=bpy.data.objects.new("l",l);q.location=loc;s.collection.objects.link(q);d=-q.location;q.rotation_euler=d.to_track_quat("-Z","Y").to_euler()
w=bpy.data.worlds.new("w");s.world=w;w.use_nodes=True;w.node_tree.nodes["Background"].inputs[0].default_value=rgb(P["bg"])
c=bpy.data.cameras.new("c");q=bpy.data.objects.new("c",c);q.location=(0,-9,.8);q.rotation_euler=(math.radians(85),0,0);s.collection.objects.link(q);s.camera=q
s.render.engine="CYCLES";s.cycles.samples=24;s.cycles.use_denoising=True;s.render.resolution_x,s.render.resolution_y=P["w"],P["h"];s.render.fps=24;s.frame_start=1;s.frame_end=n;s.render.image_settings.file_format="PNG";s.render.filepath=P["out"];bpy.ops.render.render(animation=True)
'''


def scene(kind, s, folder, dur, pal, wh, font=None):
    """يعيد ملف فيديو أو تسلسل صور. أي فشل يعالجه المستدعي ببطاقة مرسومة."""
    folder = pathlib.Path(folder); folder.mkdir(parents=True, exist_ok=True); W, H = wh
    if kind == "manim":
        import importlib.util as iu
        if not iu.find_spec("manim"): raise ApiError("Manim غير مثبت")
        (folder / "scene.py").write_text(MANIM, "utf8"); config.write_json(folder / "params.json", {"template": s.get("template") or "function", "expression": expression(s.get("expression")), "dur": max(2, dur), **pal})
        r = subprocess.run([sys.executable, "-m", "manim", "render", "-r", f"{W},{H}", "--fps", "30", "--media_dir", str(folder / "media"), "-o", "out.mp4", "scene.py", "Alf"], cwd=folder, env=safe_env(), capture_output=True, text=True, timeout=900); f = next(iter((folder / "media").rglob("out.mp4")), None)
        if r.returncode or not f: raise ApiError(f"Manim فشل: {(r.stderr or r.stdout)[-200:]}")
        return f
    if not shutil.which("blender"): raise ApiError("Blender غير مثبت")
    (folder / "s.py").write_text(BLENDER, "utf8"); config.write_json(folder / "p.json", {"template": s.get("template") or "text3d", "text3d": s.get("text", "")[:40], "dur": min(8, max(2, dur)), "w": W // 2, "h": H // 2, "out": str(folder / "f_"), "font": font, **pal})
    r = subprocess.run(["blender", "-b", "--factory-startup", "-P", str(folder / "s.py"), "--", str(folder / "p.json")], env=safe_env(), capture_output=True, text=True, timeout=2400)
    if not list(folder.glob("f_*.png")): raise ApiError(f"Blender فشل: {(r.stderr or r.stdout)[-200:]}")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "24", "-start_number", "1", "-i", str(folder / "f_%04d.png"), "-pix_fmt", "yuv420p", "-crf", "16", str(folder / "out.mp4")], check=True); return folder / "out.mp4"


def pixel(eid, out):
    """يصدّر مؤثر pixelfx كورقة صور شفافة."""
    d = config.SKILLS / "pixelfx"; node = shutil.which("node")
    if not node or not skills.enabled("pixelfx"): raise ApiError("مؤثرات pixelfx تحتاج تثبيت المهارة و Node")
    if not re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", eid) or not (d / "src/fx" / f"{eid}.js").exists(): raise ApiError(f"لا يوجد مؤثر باسم {eid}")
    r = subprocess.run([node, "tools/render.mjs", eid, "--sheet"], cwd=d, env=safe_env(), capture_output=True, text=True, timeout=120); n = eid.split("/")[1]; b = d / "records" / eid; j = config.read_json(b / f"{n}.json"); p = b / f"{n}.png"
    if not j or not p.exists(): raise ApiError(f"pixelfx فشل: {(r.stderr or r.stdout)[-160:]}")
    F = j["frames"]; F = list(F.values()) if isinstance(F, dict) else F; f = F[0]["frame"]; m = j["meta"].get("pixelfx", {}); piv = m.get("pivot") or {}; piv = {"x": piv[0], "y": piv[1]} if isinstance(piv, list) else piv
    shutil.copy(p, out); return {"w": f["w"], "h": f["h"], "cols": max(1, j["meta"]["size"]["w"] // f["w"]), "count": len(F), "fps": m.get("fps", 12), "loop": bool(m.get("loop")), "px": piv.get("x", f["w"] / 2), "py": piv.get("y", f["h"])}
