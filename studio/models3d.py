"""ورشة المجسمات: قطع بسيطة توصف بأرقام، يبنيها Blender ويفككها ويدور حولها. لا يُنفَّذ أي كود يكتبه الذكاء."""
from __future__ import annotations
import re
SHAPES = "box cylinder sphere cone torus tube gear".split()
MATS = "matte metal gold glass glow wood rubber".split()
SHOTS = "explode assemble orbit push".split()


def num(v, d, lo, hi):
    try: v = float(v)
    except (TypeError, ValueError): return d
    return max(lo, min(hi, v)) if v == v else d


def vec(v, d, lo, hi):
    v = v if isinstance(v, (list, tuple)) else [v] * 3 if isinstance(v, (int, float)) else []
    return [num(v[i] if i < len(v) else None, d[i], lo, hi) for i in range(3)]


def clean(m):
    """وصف المجسم بعد الفحص: أشكال معروفة، ومقاسات وألوان معقولة، وعدد محدود. لا شيء إن لم تبقَ قطعة."""
    if isinstance(m, str): m = {"use": m}
    if not isinstance(m, dict): return None
    out = {"shot": m.get("shot") if m.get("shot") in SHOTS else "explode"}
    if m.get("use") in LIBRARY: return {"use": m["use"], **out}
    P = []; total = 0
    for p in (m.get("parts") or [])[:40]:
        if not isinstance(p, dict) or p.get("shape") not in SHAPES: continue
        q = {"shape": p["shape"], "size": vec(p.get("size"), [1, 1, 1], .01, 8), "at": vec(p.get("at"), [0, 0, 0], -8, 8), "rot": vec(p.get("rot"), [0, 0, 0], -360, 360),
             "color": p["color"] if re.fullmatch(r"#[0-9a-fA-F]{6}", str(p.get("color"))) else "#c9ced6", "mat": p.get("mat") if p.get("mat") in MATS else "matte", "lift": num(p.get("lift"), 0, -6, 6), "spin": num(p.get("spin"), 0, -2, 2)}
        if p.get("ring"): q["ring"] = [int(num((p["ring"] + [0, 0])[0], 1, 1, 60)), num((p["ring"] + [0, 0])[1], 1, .05, 6)] if isinstance(p["ring"], list) else [1, 1]
        elif isinstance(p.get("grid"), list) and len(p["grid"]) >= 4: q["grid"] = [int(num(p["grid"][0], 1, 1, 20)), int(num(p["grid"][1], 1, 1, 12)), num(p["grid"][2], 1, .02, 4), num(p["grid"][3], 1, .02, 4)]
        n = q["ring"][0] if "ring" in q else q["grid"][0] * q["grid"][1] if "grid" in q else 1
        if total + n > 260: continue
        total += n; P.append(q)
    return {"parts": P, **out} if len(P) >= 2 else None


def P(shape, size, at=(0, 0, 0), color="#c9ced6", mat="matte", lift=0, **k): return {"shape": shape, "size": list(size), "at": list(at), "color": color, "mat": mat, "lift": lift, **k}


# مجسمات جاهزة من تصميمنا. المحور z إلى الأعلى، والقطع مرتبة من الأسفل إلى الأعلى، و lift ارتفاع القطعة حين يُفكك المجسم
LIBRARY = {
    "watch": [
        P("cylinder", (4, 4, .16), (0, 0, .08), "#b98a35", "gold"), P("tube", (4.2, 4.2, .62), (0, 0, .33), "#d6a441", "gold", .55),
        P("tube", (.7, .7, .16), (0, 2.5, .33), "#d6a441", "gold", .55, rot=[0, 90, 0]), P("cylinder", (.34, .34, .4), (0, 2.18, .33), "#d6a441", "gold", .55, rot=[90, 0, 0]),
        P("cylinder", (3.5, 3.5, .07), (0, 0, .2), "#8b909a", "metal", 1.15),
        P("gear", (1.7, 1.7, .1), (-.72, .42, .31), "#caa24a", "gold", 1.75, spin=.10, teeth=28), P("gear", (1.05, 1.05, .1), (.58, .78, .31), "#b9bec8", "metal", 1.75, spin=-.16, teeth=18),
        P("gear", (1.25, 1.25, .1), (.72, -.5, .31), "#c77f4a", "metal", 1.75, spin=.135, teeth=21), P("gear", (.72, .72, .1), (-.3, -.95, .31), "#b9bec8", "metal", 1.75, spin=-.24, teeth=13),
        P("cylinder", (.16, .16, .26), (-.72, .42, .36), "#c0392f", "glass", 1.75), P("cylinder", (.13, .13, .26), (.58, .78, .36), "#c0392f", "glass", 1.75), P("cylinder", (.14, .14, .26), (.72, -.5, .36), "#c0392f", "glass", 1.75),
        P("cylinder", (3.62, 3.62, .05), (0, 0, .46), "#f6efdd", "matte", 2.55), P("box", (.09, .34, .03), (0, 0, .50), "#2a2140", "matte", 2.55, ring=[12, 1.48]), P("box", (.03, .12, .02), (0, 0, .50), "#8a7f96", "matte", 2.55, ring=[60, 1.68]),
        P("box", (.11, .98, .035), (.0, .0, .55), "#1f2b5a", "metal", 3.05, rot=[0, 0, -58], pivot=[0, .4], spin=.02), P("box", (.075, 1.42, .035), (0, 0, .59), "#1f2b5a", "metal", 3.05, rot=[0, 0, 62], pivot=[0, .6], spin=.10), P("cylinder", (.24, .24, .07), (0, 0, .62), "#d6a441", "gold", 3.05),
        P("cylinder", (3.7, 3.7, .06), (0, 0, .70), "#dff1ff", "glass", 3.75)],
    "phone": [
        P("box", (2.5, 5.1, .14), (0, 0, .07), "#2f6fb5", "metal", 0, round=.42), P("box", (.95, 1.0, .1), (-.62, 1.85, -.03), "#24568f", "metal", -.35, round=.25), P("cylinder", (.36, .36, .1), (-.8, 2.08, -.11), "#0d1220", "glass", -.35), P("cylinder", (.36, .36, .1), (-.42, 1.62, -.11), "#0d1220", "glass", -.35),
        P("box", (1.5, 2.6, .12), (-.28, -.75, .2), "#e9b949", "matte", .85, round=.08), P("box", (.62, 3.3, .07), (.82, -.2, .2), "#1d7a5a", "matte", .85, round=.05), P("box", (1.9, .85, .07), (.05, 1.5, .2), "#1d7a5a", "matte", .85, round=.05),
        P("box", (.42, .42, .07), (.1, 1.5, .26), "#2b2f3a", "metal", 1.05, round=.03), P("box", (.3, .3, .06), (.65, 1.55, .26), "#8d96a5", "metal", 1.05, round=.03), P("box", (.2, .12, .05), (.82, -.9, .25), "#c9a44a", "gold", 1.05, grid=[1, 6, 0, .34]),
        P("box", (2.34, 4.92, .05), (0, 0, .3), "#8b93a3", "metal", 1.75, round=.36), P("box", (2.34, 4.92, .05), (0, 0, .36), "#5a4be0", "glow", 2.5, round=.36), P("box", (.46, .46, .03), (0, 0, .40), "#ffcf57", "glow", 2.5, grid=[3, 5, .68, .74], round=.12), P("box", (2.44, 5.04, .05), (0, 0, .44), "#dff1ff", "glass", 3.25, round=.4)],
    "astrolabe": [
        P("cylinder", (4.2, 4.2, .2), (0, 0, .1), "#b98a35", "gold"), P("tube", (4.3, 4.3, .34), (0, 0, .2), "#d6a441", "gold", .4), P("box", (.05, .22, .04), (0, 0, .39), "#3a2a18", "matte", .4, ring=[36, 1.98]),
        P("tube", (.8, .8, .16), (0, 2.6, .2), "#d6a441", "gold", .4, rot=[0, 90, 0]), P("cylinder", (3.5, 3.5, .06), (0, 0, .25), "#e4bd62", "gold", 1.1), P("torus", (2.6, 2.6, .035), (0, .15, .29), "#6b4a1a", "matte", 1.1), P("torus", (1.7, 1.7, .035), (0, .4, .29), "#6b4a1a", "matte", 1.1), P("torus", (.9, .9, .035), (0, .6, .29), "#6b4a1a", "matte", 1.1),
        P("tube", (3.3, 3.3, .07), (0, 0, .38), "#f0cf7a", "gold", 1.9, spin=.05), P("tube", (2.0, 2.0, .07), (0, .55, .38), "#f0cf7a", "gold", 1.9, spin=.05), P("box", (3.2, .1, .05), (0, 0, .375), "#f0cf7a", "gold", 1.9, spin=.05), P("cone", (.13, .13, .36), (0, 0, .5), "#3fc1b8", "glow", 1.9, ring=[9, 1.35], spin=.05),
        P("box", (.24, 3.9, .07), (0, 0, .5), "#d08a3c", "metal", 2.7, spin=-.06), P("cylinder", (.34, .34, .3), (0, 0, .5), "#c0392f", "metal", 3.2)],
}
NAMES = {"watch": "ساعة جيب بتروسها", "phone": "هاتف بقطعه الداخلية", "astrolabe": "أسطرلاب نحاسي"}


def spec(m): return {"parts": LIBRARY[m["use"]], "shot": m["shot"]} if m.get("use") else m


# يعمل داخل Blender، ويقرأ الوصف المفحوص من ملف
BLENDER = r'''
import bpy,sys,json,math
from mathutils import Vector
P=json.load(open(sys.argv[sys.argv.index("--")+1],encoding="utf8"));M=P["model"];bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;FPS=P["fps"];n=max(2,int(P["dur"]*FPS));PI=math.pi
rgb=lambda h:[((int(h[i:i+2],16)/255)**2.2) for i in(1,3,5)]+[1]
MC={}
def mat(c,k):
    if (c,k) in MC:return MC[c,k]
    m=bpy.data.materials.new("m");m.use_nodes=True;b=m.node_tree.nodes.get("Principled BSDF");I=b.inputs
    def put(v,*N):
        for x in N:
            if x in I:I[x].default_value=v;return
    put(rgb(c),"Base Color");put({"metal":.28,"gold":.24,"glass":.05,"glow":.4,"rubber":.8,"wood":.6}.get(k,.45),"Roughness");put({"metal":.9,"gold":1}.get(k,0),"Metallic")
    if k=="glass":put(.22,"Alpha");put(.6,"Specular IOR Level","Specular")
    if k=="glow":put(rgb(c),"Emission Color","Emission");put(.8,"Emission Strength")
    MC[c,k]=m;return m
def gear(T,h):
    V=[];F=[];r1,r0=.5,.5*(1-3.2/T);N=T*4
    for z in(-h/2,h/2):
        for i in range(N):
            a=2*PI*(i+(.18 if i%4==1 else -.18 if i%4==2 else 0))/N;r=r1 if i%4 in(1,2) else r0;V.append((math.cos(a)*r,math.sin(a)*r,z))
    q=.13
    for z in(-h/2,h/2):
        for i in range(N):a=2*PI*i/N;V.append((math.cos(a)*q,math.sin(a)*q,z))
    for i in range(N):
        j=(i+1)%N;F+=[(i,j,N+j,N+i),(2*N+j,2*N+i,3*N+i,3*N+j),(N+i,N+j,3*N+j,3*N+i),(j,i,2*N+i,2*N+j)]
    m=bpy.data.meshes.new("g");m.from_pydata(V,[],F);m.update();o=bpy.data.objects.new("g",m);s.collection.objects.link(o);return o
def tube(h,wall=.075):
    V=[];F=[];N=96
    for r,z in((.5,-h/2),(.5,h/2),(.5-wall,h/2),(.5-wall,-h/2)):
        for i in range(N):a=2*PI*i/N;V.append((math.cos(a)*r,math.sin(a)*r,z))
    for k in range(4):
        for i in range(N):j=(i+1)%N;l=(k+1)%4;F.append((k*N+i,k*N+j,l*N+j,l*N+i))
    m=bpy.data.meshes.new("t");m.from_pydata(V,[],F);m.update();o=bpy.data.objects.new("t",m);s.collection.objects.link(o);return o
def smooth(o,ang=.6):
    for f in o.data.polygons:f.use_smooth=True
    b=o.modifiers.new("n","EDGE_SPLIT");b.split_angle=ang
def make(p):
    k=p["shape"];x,y,z=p["size"];A=bpy.ops.mesh
    if k=="box":
        A.primitive_cube_add(size=1);o=bpy.context.object;o.scale=(x,y,z);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        r=min(p.get("round",0),x*.49,y*.49)
        if r>.01:
            v=o.data.vertices;ed=[e for e in o.data.edges if abs(v[e.vertices[0]].co.z-v[e.vertices[1]].co.z)>z*.5]
            at=o.data.attributes.get("bevel_weight_edge") or (o.data.attributes.new("bevel_weight_edge","FLOAT","EDGE") if bpy.app.version>=(4,0,0) else None)
            for e in ed:
                if at:at.data[e.index].value=1
                else:e.bevel_weight=1
            b=o.modifiers.new("r","BEVEL");b.limit_method="WEIGHT";b.width=r;b.segments=10
        b=o.modifiers.new("b","BEVEL");b.width=min(x,y,z)*.14;b.segments=3;b.limit_method="ANGLE";b.angle_limit=.9;smooth(o,.9)
    elif k=="sphere":A.primitive_uv_sphere_add(segments=48,ring_count=24,radius=.5);o=bpy.context.object;o.scale=(x,y,z);smooth(o,3)
    elif k=="cone":A.primitive_cone_add(vertices=40,radius1=.5,depth=1);o=bpy.context.object;o.scale=(x,y,z);smooth(o)
    elif k=="torus":A.primitive_torus_add(major_segments=96,minor_segments=12,major_radius=x/2,minor_radius=min(z,x*.2));o=bpy.context.object;smooth(o,3)
    elif k=="tube":o=tube(z);o.scale=(x,y,1);b=o.modifiers.new("b","BEVEL");b.width=.012;b.segments=2;b.limit_method="ANGLE";smooth(o)
    elif k=="gear":o=gear(int(p.get("teeth",max(10,int(x*16)))),z);o.scale=(x,y,1);b=o.modifiers.new("b","BEVEL");b.width=.008;b.segments=2;b.limit_method="ANGLE";smooth(o,.5)
    else:
        A.primitive_cylinder_add(vertices=96,radius=.5,depth=1);o=bpy.context.object;o.scale=(x,y,z);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);b=o.modifiers.new("b","BEVEL");b.width=min(x,y,z)*.12;b.segments=3;b.limit_method="ANGLE";smooth(o)
    if p.get("pivot"):
        for v in o.data.vertices:v.co.x+=p["pivot"][0];v.co.y+=p["pivot"][1]
    o.data.materials.append(mat(p["color"],p["mat"]));return o
root=bpy.data.objects.new("root",None);s.collection.objects.link(root);shot=M["shot"];hi=0;R=0;H1=0;ez=lambda u:u*u*(3-2*u)
def level(f):  # كم المجسم مفكك في هذا الوقت
    u=(f-1)/max(1,n-1)
    if shot=="explode":return ez(min(1,max(0,(u-.16)/.42)))
    if shot=="assemble":return 1-ez(min(1,max(0,(u-.18)/.5)))
    return 0
for p in M["parts"]:p["lift"]=p.get("lift",0)*(1.4 if P["h"]>P["w"] else 1)
for p in M["parts"]:
    C=[(0,0,0)]
    if p.get("ring"):q,r=p["ring"];C=[(r*math.sin(2*PI*i/q),r*math.cos(2*PI*i/q),-2*PI*i/q) for i in range(int(q))]
    if p.get("grid"):a,b,dx,dy=p["grid"];C=[((i-(a-1)/2)*dx,(j-(b-1)/2)*dy,0) for i in range(int(a)) for j in range(int(b))]
    g=bpy.data.objects.new("p",None);s.collection.objects.link(g);g.parent=root;x,y,z=p["at"];first=None
    for cx,cy,cr in C:
        if first is None:o=first=make(p)
        else:o=first.copy();s.collection.objects.link(o)
        o.parent=g;o.location=(cx,cy,0);o.rotation_euler=[math.radians(v) for v in p.get("rot",(0,0,0))];o.rotation_euler[2]+=cr;R=max(R,math.hypot(x+cx,y+cy)+max(p["size"][0],p["size"][1])*.5)
    H1=max(H1,z+p["size"][2]);hi=max(hi,z+p.get("lift",0)+p["size"][2])
    if P.get("still"):f=max(1,int(n*P.get("at",.8)));g.location=(x,y,z+p.get("lift",0)*level(f));g.rotation_euler[2]=2*PI*p.get("spin",0)*f/FPS
    else:
        for f in range(1,n+1,2 if n>24 else 1):g.location=(x,y,z+p.get("lift",0)*level(f));g.keyframe_insert("location",frame=f)
        if p.get("spin"):
            for f in(1,n):
                g.rotation_euler[2]=2*PI*p["spin"]*f/FPS;g.keyframe_insert("rotation_euler",frame=f)
            for c in (g.animation_data.action.fcurves if hasattr(g.animation_data.action,"fcurves") else []):
                if c.data_path=="rotation_euler":
                    for kp in c.keyframe_points:kp.interpolation="LINEAR"
lo=min([0]+[p["at"][2]+min(0,p.get("lift",0)) for p in M["parts"]])
# الأرضية والضوء والخلفية
bpy.ops.mesh.primitive_plane_add(size=900,location=(0,0,lo-.35));bpy.context.object.data.materials.append(mat(P["floor"],"rubber"))
for loc,en,sz in(((5,-5,8),900,4),((-6,-3,4),420,5),((-2,6,6),700,4)):
    l=bpy.data.lights.new("l","AREA");l.energy=en*(R/2.1)**2;l.size=sz;q=bpy.data.objects.new("l",l);q.location=Vector(loc)*(R/2.1);s.collection.objects.link(q);q.rotation_euler=(Vector((0,0,hi*.4))-q.location).to_track_quat("-Z","Y").to_euler()
w=bpy.data.worlds.new("w");s.world=w;w.use_nodes=True;w.node_tree.nodes["Background"].inputs[0].default_value=[.35+.5*v for v in rgb(P["floor"])[:3]]+[1];w.node_tree.nodes["Background"].inputs[1].default_value=.55
s.view_settings.view_transform="Standard" if "Standard" in [i.identifier for i in s.view_settings.bl_rna.properties["view_transform"].enum_items] else s.view_settings.view_transform
c=bpy.data.cameras.new("c");c.lens=60;c.clip_end=2000;c.sensor_width=36;c.sensor_fit="HORIZONTAL";q=bpy.data.objects.new("c",c);s.collection.objects.link(q);s.camera=q;asp=P["h"]/P["w"];hx=math.atan(18/60);hy=math.atan(18/60*asp)
def cam(f):
    u=(f-1)/max(1,n-1);L=level(f);top=H1+(hi-H1)*L;el=math.radians({"push":48}.get(shot,40)-(4 if asp>1 else 14)*L);az=math.radians(-28+ (150 if shot=="orbit" else 46)*u)
    half=top*.5*math.cos(el)+R*math.sin(el);d=max(R*1.1/math.tan(hx),half*1.34/math.tan(hy))+R*.12;d*={"push":1.12-.42*ez(u)}.get(shot,1.0);t=Vector((0,0,top*.5-half*.10))
    q.location=t+Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))*d;q.rotation_mode="QUATERNION";q.rotation_quaternion=(t-q.location).to_track_quat("-Z","Y")
if P.get("still"):cam(max(1,int(n*P.get("at",.8))))
else:
    for f in range(1,n+1,2 if n>24 else 1):cam(f);q.keyframe_insert("location",frame=f);q.keyframe_insert("rotation_quaternion",frame=f)
s.render.engine="CYCLES"
try:s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.use_denoising=True;s.cycles.samples=P.get("samples",14)
except TypeError:s.cycles.use_denoising=False;s.cycles.samples=26
s.render.use_persistent_data=True;s.cycles.max_bounces=3;s.cycles.sample_clamp_indirect=1.5;s.cycles.sample_clamp_direct=6;s.cycles.transparent_max_bounces=6;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.05;s.cycles.adaptive_min_samples=6;s.cycles.caustics_reflective=s.cycles.caustics_refractive=False
s.render.resolution_x,s.render.resolution_y=P["w"],P["h"];s.render.fps=FPS;s.frame_start=1;s.frame_end=n;s.render.image_settings.file_format="PNG";s.render.filepath=P["out"];bpy.ops.render.render(animation=not P.get("still"),write_still=True)
'''
