"""الولد يحكي: حلقة 40 إطاراً (12 في الثانية) يحرك فيها ذراعيه وكفيه، ولكل إطار أربعة أشكال للفم تُرسم وحدها في مربع صغير.
blender -b -P scenes/talk.py -- still 1,2,3 out/talk 50 16  |  الناتج: b_001.jpg للجسم، و m_001_A.jpg للفم، و box.json لمكان الفم."""
import sys, pathlib, json, math; HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
SRC = (HERE / "boy.py").read_text("utf8"); cut = lambda a, b: SRC[SRC.index(a):SRC.index(b)]
exec(compile(SRC[:SRC.index("# ---- الجسم")], "boy_head", "exec"))  # الرأس نفسه تماماً
from bpy_extras.object_utils import world_to_camera_view
L = 40; smile = [o for o in part if o.name.startswith(("mouth", "lower_lip"))]
# ---- أشكال الفم: رقعة تلتصق بسطح الوجه فيها شفة وأسنان ولسان
inside = mat("mouth_in", (1, 1, 1), .38, vcol="m"); lipm = mat("lip_open", (.42, .085, .07), .42, sss=.15)
def mouth(name, w, up, dn, cy=-.50, R=26, G=84):
    edge = lambda a: (w * math.cos(a), (up if math.sin(a) > 0 else dn) * math.sin(a)); lift = lambda x: .95 * x * x * .6
    V, F, K = [], [], []; DARK, TEETH, TONG = (.030, .006, .008), (.80, .76, .70), (.52, .12, .11); H9 = up + dn
    for i in range(R + 1):
        for j in range(G):
            a = j / G * math.tau; x, z = [q * i / R for q in edge(a)]; V.append(on(x, cy + z + lift(x), .016)); t = (up - z) / H9
            K.append(TEETH if t < .27 + .10 * (x / w) ** 2 and i / R < .93 else TONG if ((x / (w * .62)) ** 2 + ((z + dn * .92) / (dn * .62 + .001)) ** 2) < 1 and dn > .05 else DARK)
    for i in range(R):
        for j in range(G): k = (j + 1) % G; F.append((i * G + j, (i + 1) * G + j, (i + 1) * G + k, i * G + k))
    me9 = bpy.data.meshes.new(name); me9.from_pydata(V, [], F); c9 = me9.color_attributes.new("m", "FLOAT_COLOR", "POINT")
    for q, k in zip(c9.data, K): q.color = (*k, 1)
    o = obj(name, me9, inside); rim = tube(name + "_lip", [on(x, cy + z + lift(x), .018) for x, z in (edge(j / 22 * math.tau) for j in range(22))], .0024, lipm); rim.data.splines[0].use_cyclic_u = True
    for q in (o, rim): hang(q, P); q.hide_render = True
    return [o, rim]
MOUTHS = {"A": mouth("A", .125, .035, .150), "E": mouth("E", .180, .030, .075), "O": mouth("O", .078, .045, .100), "S": mouth("S", .125, .016, .040)}
def say(k):
    for o in smile: o.hide_render = k is not None
    for n, O in MOUTHS.items():
        for o in O: o.hide_render = n != k
# ---- الجذع ثابت، والذراعان والكفان تُبنى لكل إطار
wool = mat("wool", (.035, .22, .23), .9, sheen=.6, bump=(420, .55)); cuffm = mat("cuff", (.025, .16, .17), .92, sheen=.5, bump=(900, .7, 0))
TORSO = [((0, .30 - .018 * i / 9, -.06 + .23 * i / 9), (.107 - .009 * i / 9, .095 - .019 * i / 9, .10 - .025 * i / 9)) for i in range(10)] + [((0, .280, .215), (.066, .060, .042)), ((0, .277, .238), (.054, .050, .022))]
for s in (-1, 1): TORSO += line((s * .070, .282, .205), (s * .118, .272, .178), .050, .045, 6)
blob("collar", [((math.cos(t) * .047, .272 + math.sin(t) * .044, .250 - .006 * math.sin(t)), .0175) for t in [i * math.tau / 26 for i in range(26)]], cuffm, .003, 5); blob("neck", line((0, .275, .24), (0, .262, .335), .046, .041, 8), skin, .004, 5)
U, D = .178, .138; ease = lambda u: u * u * (3 - 2 * u)
#        الرسغ (يُضرب x في الجهة)، اتجاه الأصابع، اتجاه باطن الكف
REST = ((.082, .040, .036), (-.35, -1, -.06), (0, -.05, -1)); OPEN = ((.116, .002, .122), (.34, -.80, .46), (-.20, -.42, 1)); WIDE = ((.132, .006, .146), (.42, -.64, .66), (-.15, -.66, .85))
NEAR = ((.062, .006, .112), (-.10, -.82, .55), (-1, -.10, .45)); UP = ((.104, .010, .176), (.06, -.42, 1), (-.45, -.95, .25)); UP2 = ((.114, .000, .192), (.18, -.52, 1), (-.35, -.95, .35))
TRACK = {-1: [(0, REST), (7, OPEN), (12, WIDE), (18, NEAR), (24, REST), (33, REST), (40, REST)], 1: [(0, REST), (6, OPEN), (12, WIDE), (18, NEAR), (24, UP), (28, UP2), (32, UP), (40, REST)]}
def pose(s, f):
    T = TRACK[s]; (a, A9), (b, B9) = next((T[i], T[i + 1]) for i in range(len(T) - 1) if T[i][0] <= f <= T[i + 1][0]); u = ease((f - a) / (b - a)); W, F9, Z9 = [Vector(p).lerp(Vector(q), u) for p, q in zip(A9, B9)]
    live = min(1, max(0, (W.z - .036) * 14)); W.z += .004 * math.sin(f * math.tau / 10) * live
    for v in (W, F9, Z9): v.x *= s
    S0 = Vector((s * .118, .272, .178)); d = W - S0; n = min(d.length, U + D - .002); a9 = (U * U - D * D + n * n) / (2 * n); h = math.sqrt(max(0, U * U - a9 * a9)); e = d.normalized(); pole = Vector((s, .05, -.75)); pole = (pole - e * pole.dot(e)).normalized(); E = S0 + e * a9 + pole * h; E.z = max(E.z, .043)
    y = F9.normalized(); z = (Z9 - y * Z9.dot(y)).normalized(); return S0, E, W, Matrix((y.cross(z), y, z)).transposed()
def hand(s, W, M):
    t = -s; q = lambda x, y, z: W + M @ Vector((x, y, z)); X = (-.021, -.007, .007, .021)
    B = line(q(0, -.006, 0), q(0, .020, 0), .0205, .0205, 5)
    for x in X: B += line(q(x * .8, .018, 0), q(x, .052, -.001), .0125, .0112, 6)
    for i, x in enumerate(X): k = (.90, 1.05, 1.0, .82)[i if t > 0 else 3 - i]; B += line(q(x, .052, -.001), q(x * 1.12, .052 + .019 * k, .003), .0095, .0087, 4) + line(q(x * 1.12, .052 + .019 * k, .003), q(x * 1.2, .052 + .035 * k, .011), .0087, .0074, 4)
    return B + line(q(t * .018, .012, .003), q(t * .036, .032, .008), .0115, .0098, 5) + line(q(t * .036, .032, .008), q(t * .041, .050, .012), .0098, .0080, 4)
live = []
def arms(f):
    for o in live: m9 = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(m9)
    live.clear(); B = list(TORSO)
    for s in (-1, 1):
        S0, E, W, M = pose(s, f); B += line(S0, E, .045, .040, 12) + line(E, W, .040, .029, 12); live.append(blob("cuff", line(E.lerp(W, .80), E.lerp(W, 1.02), .0322, .0312, 5), cuffm, .003, 5)); live.append(blob("hand", hand(s, W, M), skin, .0021, 5))
    live.append(blob("sweater", B, wool, .0045, 10))
arms(0)
exec(compile(cut("# ---- المكان", "# ---- الأداء").replace("(0, -.01, .165)", "(0, -.07, .075)").replace("table((2, 1.2), (0, .1, 0))", "table((2, 1.2), (0, -.43, 0))").replace("(-.31, .34,", "(-.30, .085,").replace("(x, .27, z)", "(x + .005, .075, z)"), "place", "exec"))
bring("vintage_pocket_watch", (0, -.045, .001), (-74, 0, 0), 1.0)
# ---- الأداء: ينظر إلينا، يهز رأسه مع الكلام، ويرمش مرتين. الإطار 41 هو الأول
key(P, "rotation_euler", [(1, rad(1, 0, 0)), (8, rad(4, -2, 4)), (13, rad(-1, 1, 3)), (19, rad(4, 1, -1)), (25, rad(0, -3, -5)), (30, rad(3, -2, -6)), (35, rad(0, 1, -2)), (41, rad(1, 0, 0))])
for e in eyes: key(e, "rotation_euler", [(1, rad(2, 0, 0)), (13, rad(2, 0, -3)), (27, rad(1, 0, 4)), (41, rad(2, 0, 0))])
for l, up in lids:
    th = lambda o: math.radians(-o if up > 0 else o * .95 + 4); O, X9 = 33, (-14 if up > 0 else 14); key(l, "rotation_euler", [(1, th(O)), (15, th(O)), (17, th(X9)), (19, th(O)), (34, th(O)), (36, th(X9)), (38, th(O)), (41, th(O))], 0)
for b in brows: z0 = b.location.z; key(b, "location", [(1, z0 + .001), (8, z0 + .005), (18, z0 + .001), (26, z0 + .006), (41, z0 + .001)], 2)
camera(80, (.045, -1.52, .52), (.045, -1.52, .52), (0, .18, .262), (0, .18, .262), (0, .15, .38), 4.5, L); setup(.15)
# ---- الإخراج: الجسم كاملاً بابتسامته، ثم مربع الفم لكل شكل
r = S.render; r.use_persistent_data = False; OUT = R / A[2]; OUT.mkdir(parents=True, exist_ok=True); BOX = OUT / "box.json"; box = json.loads(BOX.read_text()) if BOX.exists() else {}
RX, RY = r.resolution_x * r.resolution_percentage // 100, r.resolution_y * r.resolution_percentage // 100
for f in [int(q) for q in A[1].split(",")]:
    t = time.time(); arms(f - 1); S.frame_set(f); bpy.context.view_layer.update(); say(None); r.use_border = r.use_crop_to_border = False; r.filepath = str(OUT / f"b_{f:03}.jpg"); bpy.ops.render.render(write_still=True)
    c = world_to_camera_view(S, S.camera, P.matrix_world @ (on(0, -.53) - Vector((0, .265, .325))))
    hw, hh = round(RX * .115), round(RY * .062); x, y = round(c.x * RX), round((1 - c.y) * RY); x0, x1, y0, y1 = x - hw, x + hw, y - hh, y + hh; box[str(f)] = [x0, y0, x1, y1]
    r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / RX, x1 / RX, 1 - y1 / RY, 1 - y0 / RY
    for k in MOUTHS: say(k); r.filepath = str(OUT / f"m_{f:03}_{k}.jpg"); bpy.ops.render.render(write_still=True)
    BOX.write_text(json.dumps(box)); print("TIME", f, round(time.time() - t, 1), "s", flush=True)
