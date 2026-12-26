"""رسمتي تتحرك: ارفع رسمة واحدة لشخص واقف، فتقفز وترقص وتلوّح كما هي بخطوطها وألوانها.
الفكرة وبيانات الحركة من Animated Drawings لشركة Meta (رخصة MIT، انظر NOTICE.md). الشبكة والتحريك والرسم هنا من كتابتنا، بلا نماذج ثقيلة ولا كرت شاشة."""
from __future__ import annotations
import functools, io, json, math, re, secrets, shutil, subprocess
import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage as nd, sparse as sp
from scipy.sparse.csgraph import dijkstra
from scipy.sparse.linalg import splu
from scipy.spatial import Delaunay
from . import cast, config, net
from .net import ApiError

FPS = 24
HOME = lambda: config.DATA / "moving"
# يمين الشخصية هو يسار الصورة
PARENT = dict(hip=None, torso="hip", neck="torso", right_shoulder="torso", right_elbow="right_shoulder", right_hand="right_elbow", left_shoulder="torso", left_elbow="left_shoulder", left_hand="left_elbow", right_hip="hip", right_knee="right_hip", right_foot="right_knee", left_hip="hip", left_knee="left_hip", left_foot="left_knee")
AR = dict(hip="الحوض", torso="الصدر", neck="الرأس", right_shoulder="كتف يسار الصورة", right_elbow="كوع يسار الصورة", right_hand="كف يسار الصورة", left_shoulder="كتف يمين الصورة", left_elbow="كوع يمين الصورة", left_hand="كف يمين الصورة", right_hip="ورك يسار الصورة", right_knee="ركبة يسار الصورة", right_foot="قدم يسار الصورة", left_hip="ورك يمين الصورة", left_knee="ركبة يمين الصورة", left_foot="قدم يمين الصورة")
BONES = [(p, k) for k, p in PARENT.items() if p]
PART = {k: {"left_elbow": "la", "left_hand": "la", "right_elbow": "ra", "right_hand": "ra", "left_knee": "ll", "left_foot": "ll", "right_knee": "rl", "right_foot": "rl"}.get(k, "body") for k in PARENT}
BACKS = {"sky": ("سماء", "#bfe3f2", "#eef8f1"), "night": ("ليل", "#1c2350", "#4b4f8a"), "paper": ("ورق", "#f6efdf", "#efe4cb"), "white": ("أبيض", "#ffffff", "#ffffff"), "green": ("أخضر للمونتاج", "#00b140", "#00b140")}
SIZES = {"9:16": (1080, 1920), "1:1": (1080, 1080), "16:9": (1920, 1080)}


@functools.lru_cache(1)
def library(): return json.loads((config.ROOT / "studio" / "motions.json").read_text("utf-8"))
def motions(): return {"idle": "يتنفس ويتمايل", "walk": "يمشي في مكانه", **{k: v["name"] for k, v in library().items()}}


# ---- الشبكة والعظام
def _far(p, a, b):
    v = b - a; t = np.clip(((p - a) @ v) / max(1e-6, v @ v), 0, 1); return np.linalg.norm(p - (a + t[:, None] * v), axis=1)
def _near(a, b):
    """عظمتان متجاورتان في الجسم؟ الكف ليس جار الرأس ولو رُسم ملاصقاً له."""
    A, B = BONES[a], BONES[b]
    return a == b or bool(set(A) & set(B)) or {PART[A[1]], PART[B[1]]} == {"body"} or any(PART[x[1]] == "body" and y[1] in ("left_elbow", "right_elbow", "left_knee", "right_knee") for x, y in ((A, B), (B, A)))
NEAR = np.array([[_near(a, b) for b in range(len(BONES))] for a in range(len(BONES))])
_R = lambda r: np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]])


class Rig:
    """شبكة مثلثات فوق الرسمة، تنثني حول العظام وتحافظ على شكل كل جزء (As-Rigid-As-Possible)."""
    def __init__(s, al, joints, n=42):
        s.J = {k: np.array(joints[k], float) for k in PARENT}; h, w = al.shape; s.h, s.w = h, w; m = al > 24; st = max(4., max(h, w * .8) / n)
        d = nd.distance_transform_edt(~m); P = np.array([(x + (st / 2 if r % 2 else 0), y) for r, y in enumerate(np.arange(0, h + st, st * .866)) for x in np.arange(0, w + st, st)])
        q = P.round().astype(int); P = P[d[q[:, 1].clip(0, h - 1), q[:, 0].clip(0, w - 1)] < st * 1.2]; T = Delaunay(P).simplices
        T = T[np.linalg.norm(P[T] - P[np.roll(T, 1, 1)], axis=2).max(1) < st * 1.3]; u = [(i / 4, j / 4, 1 - (i + j) / 4) for i in range(5) for j in range(5 - i)]
        c = np.einsum("ui,tij->tuj", np.array(u), P[T]).round().astype(int); on = m[c[..., 1].clip(0, h - 1), c[..., 0].clip(0, w - 1)] & (c >= 0).all(2) & (c[..., 1] < h) & (c[..., 0] < w); T, on = T[(z := on.any(1))], on[z]
        D = np.stack([_far(P, s.J[a], s.J[b]) for a, b in BONES], 1); e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); h1, h2 = P[e[:, 0]], P[e[:, 1]]
        ins = np.mean([d[z[:, 1].clip(0, h - 1), z[:, 0].clip(0, w - 1)] < 2 for z in ((h1 * (1 - t) + h2 * t).round().astype(int) for t in (.1, .3, .5, .7, .9))], 0); c = np.linalg.norm(h1 - h2, axis=1) * (1 + 12 * (1 - ins) ** 2)  # المسافة تُقاس داخل الجسم، فالكف المرفوع قرب الرأس لا يأخذ جزءاً منه
        v, z = np.nonzero(D < st * 1.3); N = len(P); g = sp.csr_matrix((np.r_[c, D[v, z] + 1e-3], (np.r_[e[:, 0], N + z], np.r_[e[:, 1], v])), (N + len(BONES),) * 2); D = np.nan_to_num(dijkstra(g + g.T, indices=N + np.arange(len(BONES)))[:, :N].T, posinf=1e6) + D * 1e-3; near = D.argmin(1); a, b, e = near[T].T
        T = T[(NEAR[a, b] & NEAR[b, e] & NEAR[e, a]) | (on.mean(1) > .55)]  # فراغ بين كف ورأس: لا نربطهما
        if len(T) < 20: raise ApiError("لم أستطع بناء جسم متحرك من هذه الرسمة. جرّب رسمة واضحة لشخص كامل", fatal=True)
        k, i = np.unique(T, return_inverse=True); s.V, s.T, s.near = P[k], i.reshape(-1, 3), near[k]; N = len(k)
        s.part = np.array([PART[BONES[z][1]] for z in D[T].sum(1).argmin(1)])
        s.E = np.unique(np.sort(np.concatenate([s.T[:, [0, 1]], s.T[:, [1, 2]], s.T[:, [2, 0]]]), 1), axis=0); L = len(s.E)
        s.pins = [(z, t) for z in range(len(BONES)) for t in (0, .33, .66, 1)]; P0 = np.array([s.J[BONES[z][0]] * (1 - t) + s.J[BONES[z][1]] * t for z, t in s.pins]); r, c, W = [], [], []
        for y, p in enumerate(P0):
            f = np.linalg.norm(s.V - p, axis=1) + 1e3 * ~NEAR[s.pins[y][0]][s.near]; q = np.argsort(f)[:3]; z = 1 / (f[q] + 1); r += [y] * 3; c += list(q); W += list(z / z.sum())
        s.B = sp.csr_matrix((W, (r, c)), (len(P0), N)); s.off = P0 - s.B @ s.V; s.z0 = np.array([z for z, _ in s.pins]); s.t0 = np.array([t for _, t in s.pins])[:, None]
        s.G = sp.csr_matrix((np.r_[-np.ones(L), np.ones(L)], (np.r_[np.arange(L), np.arange(L)], np.r_[s.E[:, 0], s.E[:, 1]])), (L, N)); e = s.G @ s.V; s.e = e[:, 0] + 1j * e[:, 1]
        s.k = 30.; s.lu = splu((s.G.T @ s.G + s.k * s.B.T @ s.B + 1e-4 * sp.eye(N)).tocsc())
        s.leg = max(1., sum(np.linalg.norm(s.J[a] - s.J[b]) for a, b in (("left_hip", "left_knee"), ("left_knee", "left_foot"))))
        s.rest = {k: math.degrees(math.atan2(-(s.J[k] - s.J[p])[0], -(s.J[k] - s.J[p])[1])) for p, k in BONES}

    def pose(s, ang):
        """زاوية كل عظمة بالدرجات من الأعلى عكس عقارب الساعة ← مواضع كل نقاط الشبكة."""
        Q, R = {"hip": s.J["hip"]}, {"hip": 0.}
        for p, k in BONES:
            v = s.J[k] - s.J[p]
            if k in ang: a = math.radians(ang[k]); t = np.array([-math.sin(a), -math.cos(a)]) * np.linalg.norm(v); R[k] = math.atan2(t[1], t[0]) - math.atan2(v[1], v[0]); Q[k] = Q[p] + t
            else: R[k] = R[p]; Q[k] = Q[p] + _R(R[p]) @ v
        A = np.array([_R(R[k]) for _, k in BONES]); a0, a1, b1 = (np.array([D[b[i]] for b in BONES]) for D, i in ((s.J, 0), (Q, 0), (Q, 1)))
        X = np.einsum("nij,nj->ni", A[s.near], s.V - a0[s.near]) + a1[s.near]; P = a1[s.z0] * (1 - s.t0) + b1[s.z0] * s.t0 - np.einsum("nij,nj->ni", A[s.z0], s.off); N = len(X)
        for _ in range(6):
            d = s.G @ X; z = (d[:, 0] + 1j * d[:, 1]) * np.conj(s.e); r = np.bincount(s.E[:, 0], z.real, N) + 1j * np.bincount(s.E[:, 0], z.imag, N) + np.bincount(s.E[:, 1], z.real, N) + 1j * np.bincount(s.E[:, 1], z.imag, N); r /= np.abs(r) + 1e-9
            q = .5 * (r[s.E[:, 0]] + r[s.E[:, 1]]) * s.e; X = s.lu.solve(np.asarray(s.G.T @ np.c_[q.real, q.imag] + s.k * s.B.T @ P + 1e-4 * X))
        return X


def paint(tex, rig, X, out, order):
    """يرسم أجزاء الجسم فوق out بالترتيب: البعيد أولاً. tex: ألوان مضروبة بالشفافية."""
    H, W = out.shape[:2]; I = np.arange(len(rig.T))
    for part in order:
        mp = np.zeros((H, W, 2), np.float32); on = np.zeros((H, W), bool)
        for t in I[rig.part == part]:
            a = X[rig.T[t]]; x0, y0 = np.maximum(np.floor(a.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(a.max(0)).astype(int) + 1, (W, H))
            if x1 <= x0 or y1 <= y0: continue
            u, v = a[1] - a[0], a[2] - a[0]; det = u[0] * v[1] - u[1] * v[0]
            if abs(det) < 1e-3: continue
            gx, gy = np.arange(x0, x1) - a[0, 0], (np.arange(y0, y1) - a[0, 1])[:, None]; p = (gx * v[1] - gy * v[0]) / det; q = (gy * u[0] - gx * u[1]) / det; k = (p > -.02) & (q > -.02) & (p + q < 1.02)
            o, e, f = rig.V[rig.T[t]]; e, f = e - o, f - o; z = mp[y0:y1, x0:x1]; z[k, 0] = (o[0] + p * e[0] + q * f[0])[k]; z[k, 1] = (o[1] + p * e[1] + q * f[1])[k]; on[y0:y1, x0:x1] |= k
        if not on.any(): continue
        c = mp[on][:, ::-1].T; S = np.stack([nd.map_coordinates(tex[..., i], c, order=1, mode="constant") for i in range(4)], 1); out[on] = (S[:, :3] + out[on] * (1 - S[:, 3:] / 255)).clip(0, 255)
    return out


# ---- الحركة
def frame(rig, name, f, sec):
    """زوايا الجسم وارتفاعه وترتيب الأجزاء عند الإطار f."""
    R = rig.rest; base = {"la": 1, "ra": 1, "ll": -1, "rl": -1, "body": 0}; sort = lambda d: sorted(d, key=d.get)
    if name == "idle":
        a = 2 * math.pi * f / FPS / 3; s = math.sin(a); A = {k: R[k] + v for k, v in dict(torso=1.6 * s, neck=3 * math.sin(a - .5), right_elbow=9 * math.sin(a - .3), right_hand=15 * math.sin(a - .8), left_elbow=-9 * math.sin(a - .3), left_hand=-15 * math.sin(a - .8)).items()}; return {**{k: R[k] for _, k in BONES if k.endswith(("knee", "foot"))}, **A}, 0, sort(base)
    if name == "walk":
        a = 2 * math.pi * f / FPS / 1.1; s = math.sin(a); up = lambda z: max(0, math.sin(a + z)); A = dict(torso=2 * s, neck=2.5 * math.sin(a - .4), right_elbow=16 * s, right_hand=24 * math.sin(a - .3), left_elbow=16 * s, left_hand=24 * math.sin(a - .3), right_knee=-20 * s, right_foot=-20 * s + 30 * up(0), left_knee=20 * s, left_foot=20 * s - 30 * up(math.pi)); return {k: R[k] + v for k, v in A.items()}, .05 * abs(math.cos(a)), sort(base)
    m = library()[name]; n, b = m["n"], 10; f %= n; u = max(0, f - (n - b)) / b; u = u * u * (3 - 2 * u); A = {}
    for k, v in m["ang"].items(): d = (v[0] - v[f] + 180) % 360 - 180; A[k] = v[f] + d * u  # آخر الحركة يعود إلى أولها بلا قفزة
    if A.get("neck") is not None and rig.J["neck"][1] > max(rig.J["left_shoulder"][1], rig.J["right_shoulder"][1]): A.pop("neck")  # الوجه أسفل الكتفين، كرسمة بلا رأس
    return A, m["y"][f] * (1 - u) + m["y"][0] * u, sort({**{k: v[f] for k, v in m["depth"].items()}, "body": 0})


def back(kind, W, H, ground):
    n, a, b = BACKS.get(kind, BACKS["sky"]); a, b = (np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float) for c in (a, b)); t = np.linspace(0, 1, H)[:, None, None]; g = np.broadcast_to(a * (1 - t) + b * t, (H, W, 3)).astype(np.float32).copy()
    if kind not in ("white", "green"): g[int(ground):] *= .93
    return g


def film(tex, joints, name, out, aspect="9:16", bg="sky", sec=6, log=lambda m: None, scale=1.):
    """ملف فيديو للرسمة وهي تتحرك."""
    W, H = (int(z * scale) // 2 * 2 for z in SIZES.get(aspect, SIZES["9:16"])); a = np.asarray(tex.convert("RGBA")).astype(np.float32); a[..., :3] *= a[..., 3:] / 255; rig = Rig(a[..., 3], joints); n = int(sec * FPS); F = []
    for f in range(n):
        if f % 12 == 0: net.cancelled(); log(f"أحسب الحركة {f * 100 // n}%") if f % 48 == 0 else None
        A, y, order = frame(rig, name, f, sec); X = rig.pose(A); F.append((X - [0, y * rig.leg], y, order))
    P = np.concatenate([x for x, _, _ in F]); lo, hi = P.min(0), P.max(0); ground = H * (.84 if H > W else .9); k = min(W * .9 / max(1, hi[0] - lo[0]), ground * .92 / max(1, hi[1] - lo[1]), H * .62 / rig.h); mid = (lo[0] + hi[0]) / 2
    foot = np.array([x[:, 1].max() for x, _, _ in F]); low = np.percentile(foot, 60)
    G = back(bg, W, H, ground).astype(np.uint8); p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    try:
        for f, (X, y, order) in enumerate(F):
            if f % 12 == 0: net.cancelled()
            if f % 36 == 0: log(f"أرسم {f * 100 // n}%")
            Y = np.array([W / 2, ground]) + (X - [mid, low]) * k; r = rig.w * k * .3 * max(.45, 1 - max(0, y) * .6); cx = Y[:, 0].mean(); hh = r * .13
            x0, y0 = np.maximum(np.minimum(Y.min(0), [cx - r * 1.3, ground - hh * 2]).astype(int) - 2, 0); x1, y1 = np.minimum(np.maximum(Y.max(0), [cx + r * 1.3, ground + hh * 2]).astype(int) + 3, (W, H)); g = G[y0:y1, x0:x1].astype(np.float32)  # نرسم المستطيل الذي تحركت فيه الرسمة فقط
            if bg != "green": e = np.hypot((np.arange(x0, x1) - cx) / r, (np.arange(y0, y1)[:, None] - ground) / hh); g *= (1 - .27 * np.clip((1.25 - e) / .5, 0, 1))[..., None]
            out_ = G.copy(); out_[y0:y1, x0:x1] = paint(a, rig, Y - [x0, y0], g, order); p.stdin.write(out_.tobytes())
        p.stdin.close()
        if p.wait(): raise ApiError("تعذّر حفظ الفيديو", fatal=True)
    except BaseException: p.kill(); raise
    return out


# ---- الرسمة ومفاصلها
def ink(im):
    """يفصل الرسمة عن الورقة، ولو كانت صورة بالهاتف وعليها ظل خفيف: الورق فاتح ومتصل بالحافة."""
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA", "P") and (al := np.asarray(im.convert("RGBA"))[..., 3]).min() < 40 and .03 < (al > 128).mean() < .95: return im.convert("RGBA")
    try: return cast._clean(cast._cut(im))
    except ApiError: pass
    a = np.asarray(im.convert("RGB")).astype(np.float32); s = max(8, min(im.size) // 12); g = a.min(2); bgd = nd.zoom(nd.gaussian_filter(nd.maximum_filter(g[::4, ::4], s // 2), s / 4), 4, order=1)[:g.shape[0], :g.shape[1]]; bgd = np.pad(bgd, [(0, g.shape[0] - bgd.shape[0]), (0, g.shape[1] - bgd.shape[1])], "edge")
    line = nd.binary_closing(np.pad(g < bgd * .8, 9), iterations=5)[9:-9, 9:-9]; m = nd.binary_fill_holes(line); L, n = nd.label(m)
    if n: z = np.bincount(L.ravel()); z[0] = 0; m = nd.binary_dilation(L == z.argmax(), iterations=2)
    if not .02 < m.mean() < .9: raise ApiError("لم أستطع فصل الرسمة عن الخلفية. صوّرها على ورقة بيضاء بإضاءة جيدة، أو أرسلها على خلفية بلون واحد", fatal=True)
    return Image.fromarray(np.dstack([a.astype(np.uint8), (nd.gaussian_filter(m.astype(np.float32), 1) * 255).astype(np.uint8)]))


def guess(al):
    """مفاصل تقريبية من ظل الرسمة وحده، حين لا يوجد عقل يرى الصور. يصححها صاحبها بإصبعه."""
    h, w = al.shape; m = al > 60; ys, xs = np.nonzero(m); low = ys > h * .93; b = xs.max() - xs.min(); cx = float(np.median(xs))
    def run(y):
        r = m[int(min(h - 1, y))]; i = np.nonzero(r)[0]
        if not len(i): return 0, 0
        c = int(i[np.argmin(np.abs(i - cx))]); l = np.nonzero(~r[:c])[0]; g = np.nonzero(~r[c:])[0]; return (l[-1] if len(l) else 0), (c + g[0] if len(g) else w)
    Y = np.arange(int(h * .12), int(h * .52)); W = np.array([np.subtract(*run(y)[::-1]) for y in Y]); top = np.maximum.accumulate(np.maximum(W, 1)); q = W / top
    n = int(np.argmin(q)); pinch = q[n] < .72; ny = float(Y[n]) if pinch else h * .28; head = top[n] / 2 if pinch else b * .2; sy = ny + h * .05; hip = ny + (h * .97 - ny) * .46
    side = np.abs(xs - cx); hold = (ys < hip + h * .12) & ((ys > ny) | (side > head * 1.2)); half = min(head * .8, b * .22); J = dict(neck=(cx, ny * .55 if pinch else h * .16), torso=(cx, sy), hip=(cx, hip))
    for sd, sg in (("right", -1), ("left", 1)):
        i = np.argmax(np.where(hold, sg * xs + (0 if b > h * .6 else 1) * .25 * ys, -1e9)); hand = (float(xs[i]) - sg * b * .03, float(ys[i])); sh = (cx + sg * half, sy); J[sd + "_shoulder"] = sh; J[sd + "_hand"] = hand; J[sd + "_elbow"] = ((sh[0] + hand[0]) / 2, (sh[1] + hand[1]) / 2)
        q = xs[low & (sg * (xs - cx) > 0)]; fx = float(np.median(q)) if len(q) else cx + sg * half * .7; hp = (cx + sg * half * .5, hip + h * .02); J[sd + "_hip"] = hp; J[sd + "_foot"] = (fx, h * .96); J[sd + "_knee"] = ((hp[0] + fx) / 2, (hp[1] + h * .96) / 2)
    return {k: [round(float(a), 1), round(float(b), 1)] for k, (a, b) in J.items()}


def check(j, w, h):
    J = {k: [float(z) for z in j[k][:2]] for k in PARENT}
    if any(not (-.05 * w <= x <= 1.05 * w and -.05 * h <= y <= 1.05 * h) for x, y in J.values()): raise ValueError("مفصل خارج الرسمة")
    if any(np.linalg.norm(np.subtract(J[p], J[k])) < 2 for p, k in BONES if k not in ("right_hip", "left_hip")): raise ValueError("مفصلان في المكان نفسه")
    return J


def add(path, log=print):
    """صورة ← رسمة مفصولة ومفاصل مقترحة."""
    from . import llm
    im = Image.open(path); im.thumbnail((1400, 1400)); log("أفصل الرسمة عن الورقة"); c = ink(im); bb = c.getchannel("A").point(lambda z: 255 if z > 40 else 0).getbbox(); c = c.crop(bb); k = min(2., 900 / max(c.size)); c = c.resize((max(8, round(c.width * k)), max(8, round(c.height * k))), Image.LANCZOS); g = 24; c = ImageOps.expand(c, g, (0, 0, 0, 0)); w, h = c.size
    if h < w * .6: raise ApiError("أحتاج شخصاً كاملاً واقفاً من رأسه إلى قدميه، وحده في الصورة", fatal=True)
    J, by = guess(np.asarray(c)[..., 3]), "shape"
    if llm.available():
        see = io.BytesIO(); Image.alpha_composite(Image.new("RGBA", c.size, "white"), c).convert("RGB").save(see, "JPEG", quality=90)
        def ok(j): j = j.get("joints", j); return check({k: (j[k][0] * w / 1000, j[k][1] * h / 1000) for k in PARENT}, w, h)
        try: log("أحدد المفاصل"); J = llm.ask("You locate body joints on a drawing. JSON only.", "Joints of the figure, coordinates 0-1000 of image width (x) and height (y). 'right_' means the side on the LEFT of the image, 'left_' the side on the RIGHT of the image. neck = middle of the face, torso = middle between the shoulders, hip = middle of the pelvis, hands and feet = their centers. Put each joint inside the drawn limb. Return {\"joints\":{" + ",".join(f'"{k}":[x,y]' for k in PARENT) + "}}", js=True, images=[("image/jpeg", see.getvalue())], temp=0, check=ok, log=log, total=80); by = "brain"
        except ApiError as e: log(f"مفاصل تقريبية من شكل الرسمة: {str(e)[:80]}")
    i = secrets.token_hex(5); d = HOME() / i; d.mkdir(parents=True); c.save(d / "tex.png"); r = {"id": i, "w": w, "h": h, "joints": {k: [round(v[0], 1), round(v[1], 1)] for k, v in J.items()}, "by": by}; config.write_json(d / "rig.json", r); return r


def where(i):
    d = HOME() / str(i)
    if not re.fullmatch(r"[0-9a-f]{10}", str(i)) or not (d / "rig.json").is_file(): raise ApiError("الرسمة غير موجودة", 404, fatal=True)
    return d
def file(i, n): return f if n in ("tex.png", "out.mp4") and (f := where(i) / n).is_file() else None
def listing(): return sorted(({**config.read_json(f, {}), "video": (f.parent / "out.mp4").is_file(), "at": f.stat().st_mtime} for f in HOME().glob("*/rig.json")), key=lambda x: -x["at"])[:40] if HOME().exists() else []
def remove(i): shutil.rmtree(where(i))


def make(i, b, log=print):
    """يحرّك رسمة محفوظة بعد أن وافق صاحبها على المفاصل."""
    d = where(i); r = config.read_json(d / "rig.json")
    try: J = check(b["joints"], r["w"], r["h"]) if b.get("joints") else r["joints"]
    except (ValueError, KeyError, TypeError, IndexError): raise ApiError("ضع كل نقطة على مكانها فوق الرسمة، ولا تترك نقطتين فوق بعضهما", fatal=True)
    m = b.get("motion") if b.get("motion") in motions() else "idle"; sec = b.get("sec") if b.get("sec") in (4, 6, 10) else 6; t = d / "new.mp4"
    film(Image.open(d / "tex.png"), J, m, t, b.get("aspect"), b.get("bg"), sec, log); t.replace(d / "out.mp4"); config.write_json(d / "rig.json", {**r, "joints": J, "by": "me", "motion": m}); log("جاهز"); return {"id": i, "motion": m}
