"""صورة لأي مجسّم من أربع جهات عبر Blender:  xvfb-run -a blender -b --factory-startup -P look.py -- ملف.glb خرج.png"""
import bpy, sys, math
from mathutils import Vector
f, out = sys.argv[sys.argv.index("--") + 1:][:2]; bpy.ops.wm.read_factory_settings(use_empty=True); (bpy.ops.wm.ply_import if f.endswith(".ply") else bpy.ops.import_scene.gltf)(filepath=f); O = [o for o in bpy.data.objects if o.type == "MESH"]
B = [o.matrix_world @ Vector(c) for o in O for c in o.bound_box]; lo, hi = (Vector([g(b[i] for b in B) for i in range(3)]) for g in (min, max)); mid, R = (lo + hi) / 2, (hi - lo).length
S = bpy.context.scene; S.render.engine = "BLENDER_WORKBENCH"; S.display.shading.light = "STUDIO"; S.display.shading.color_type = "VERTEX"; S.display.shading.show_cavity = True; S.render.resolution_x = S.render.resolution_y = 480
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = R * .85
for i, a in enumerate((0, 45, 90, 180)): d = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), .12)); cam.location = mid + d * R * 2; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); S.render.filepath = f"{out[:-4]}_{i}.png"; bpy.ops.render.render(write_still=True)
