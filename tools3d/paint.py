"""يلبس كل مجسّم رسومه الأصلية (أمام وجانب وخلف) ثم يصوّره 24 زاوية: cast/<id>/spin.webp
لون كل بكسل يؤخذ من الرسم الذي يراه مباشرة، فتبقى التفاصيل حادة.   paint.py مجلد_المجسّمات [id …]"""
import json, pathlib, struct, sys, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
CAST = pathlib.Path(__file__).resolve().parent.parent / "cast"; N, H = 24, 520

# مكان العين في الرسم الجانبي (نسب من عرضه ومن ارتفاع الرأس): تُمحى بلون الخد لأن العين تأتي من الرسم الأمامي
EYE = dict(ahmed=(.49, .42, .85, .67), ali=(.62, .30, .95, .47), amina=(.58, .30, .92, .47), bilal=(.60, .28, .84, .46), fairy=(.72, .46, .88, .72), kareem=(.58, .29, .94, .50), laila=(.80, .31, 1, .50), noor=(.82, .27, 1, .43), princess=(.58, .44, .76, .71), salem=(.62, .32, .96, .47), sami=(.62, .45, .86, .72), sara=(.74, .45, .92, .72), wizard=(.65, .51, .86, .73), yousef=(.62, .31, .90, .47))

SHADE = {"dragon"}


def glb(f):
    b = f.read_bytes(); n = struct.unpack_from("<I", b, 12)[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]; p = j["meshes"][0]["primitives"][0]
    def get(i): a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); k = {"SCALAR": 1, "VEC3": 3}[a["type"]]; return np.frombuffer(B, {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]], a["count"] * k, o).reshape(-1, k)
    return get(p["attributes"]["POSITION"]).astype(np.float32).copy(), get(p["indices"]).reshape(-1, 3).astype(np.int64)


def whole(d, v="front"):
    """الرسم بوجهه الكامل: الحاجبان والفم اللذان يرسمهما المحرك عادة."""
    im = Image.open(d / f"{v}.webp").convert("RGBA"); F = json.loads((d / "meta.json").read_text())["v"][v].get("face")
    for k, (x, y, w, h) in enumerate((F or {}).get("brows") or []): b = Image.open(d / f"{v}_b{k}.webp").convert("RGBA").resize((max(1, round(2 * w)), max(1, round(2 * h)))); im.alpha_composite(b, (max(0, round(x - w)), max(0, round(y - h))))
    if F: x, y, w = F["mouth"]; ImageDraw.Draw(im).arc((x - w * .9, y - w * .75, x + w * .9, y + w * .35), 25, 155, fill=F["mc"], width=max(2, round(w * .14)))
    return im


def raster(X, Y, D, F, w, h):
    """أي وجه يظهر في كل بكسل، وإحداثياته داخله."""
    x, y = X[F], Y[F]; ar = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0]); ok = np.abs(ar) > 1e-6; x0, y0 = np.floor(x.min(1)).astype(int), np.floor(y.min(1)).astype(int); sx, sy = np.ceil(x.max(1)).astype(int) - x0 + 1, np.ceil(y.max(1)).astype(int) - y0 + 1
    P, Z, I, A = [], [], [], []
    for j in range(int(sy.max())):
        for i in range(int(sx.max())):
            k = np.nonzero(ok & (sx > i) & (sy > j))[0]
            if not len(k): continue
            px, py = x0[k] + i, y0[k] + j; X_, Y_, a = x[k], y[k], ar[k]
            b1 = ((px - X_[:, 0]) * (Y_[:, 2] - Y_[:, 0]) - (X_[:, 2] - X_[:, 0]) * (py - Y_[:, 0])) / a; b2 = ((X_[:, 1] - X_[:, 0]) * (py - Y_[:, 0]) - (px - X_[:, 0]) * (Y_[:, 1] - Y_[:, 0])) / a; g = (b1 >= -1e-4) & (b2 >= -1e-4) & (b1 + b2 <= 1.0001) & (px >= 0) & (py >= 0) & (px < w) & (py < h)
            k, b1, b2 = k[g], b1[g], b2[g]; d = D[F[k]]; P.append(py[g] * w + px[g]); Z.append(d[:, 0] * (1 - b1 - b2) + d[:, 1] * b1 + d[:, 2] * b2); I.append(k); A.append(np.stack([1 - b1 - b2, b1, b2], 1))
    P, Z, I, A = map(np.concatenate, (P, Z, I, A)); o = np.argsort(Z, kind="stable"); fid = np.full(w * h, -1); bar = np.zeros((w * h, 3), np.float32); z = np.full(w * h, -9., np.float32); fid[P[o]] = I[o]; bar[P[o]] = A[o]; z[P[o]] = Z[o]; return fid, bar, z.reshape(h, w)


def paint(f, d):
    V, F = glb(f); M = json.loads((d / "meta.json").read_text()); lo, hi = V.min(0), V.max(0); V = (V - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]) / (hi[1] - lo[1])
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); vn = np.zeros_like(V); [np.add.at(vn, F[:, i], n) for i in range(3)]; vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9
    if (vn * (V - V.mean(0))).sum() < 0: vn = -vn
    axes = lambda a: (np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)])); S = []
    side = whole(d, "side") if "side" in M["v"] else None; f0 = M["v"].get("side", {}).get("f", 1)
    src = [(0, whole(d), 1.6)] + ([(np.pi, whole(d, "back"), 1)] if "back" in M["v"] else []) + ([(-np.pi / 2 * f0, side, 1), (np.pi / 2 * f0, side.transpose(Image.FLIP_LEFT_RIGHT), 1)] if side else [])
    if side and d.name in EYE:
        A = np.asarray(side).astype(np.float32).copy(); hh = M["v"]["side"]["neck"] * 1.05; x0, y0, x1, y1 = (EYE[d.name][0] * A.shape[1], EYE[d.name][1] * hh, EYE[d.name][2] * A.shape[1], EYE[d.name][3] * hh); w = x1 - x0; ck = A[int(y1 + .01 * hh):int(y1 + .06 * hh), int(x0 + w * .1):int(x0 + w * .6)].reshape(-1, 4); ck = np.median(ck[ck[:, 3] > 200][:, :3], 0)
        yy, xx = np.mgrid[:A.shape[0], :A.shape[1]]; e = ((xx - (x0 + x1) / 2) / (w / 2)) ** 4 + ((yy - (y0 + y1) / 2) / ((y1 - y0) / 2)) ** 4; m = np.clip((1.25 - e) / .5, 0, 1)[..., None]; A[..., :3] = A[..., :3] * (1 - m) + ck * m; side = Image.fromarray(A.astype(np.uint8)); src = [(a, (side if a == -np.pi / 2 * f0 else side.transpose(Image.FLIP_LEFT_RIGHT)) if abs(abs(a) - np.pi / 2) < .1 else im, k) for a, im, k in src]
    for a, im, k in src:
        A = np.asarray(im).copy(); al = nd.binary_erosion(A[..., 3] > 200, iterations=4); ys, xs = np.nonzero(A[..., 3] > 60); ix = nd.distance_transform_edt(~al, return_distances=False, return_indices=True); C = A[ix[0], ix[1], :3].astype(np.float32)
        r, dv = axes(a); u = V @ r; h = 420; w = int(np.ptp(u) * h) + 8; _, _, z = raster((u - u.min()) * h + 3, (1 - V[:, 1]) * h + 3, V @ dv, F, w, h + 8); g = z > -8
        # محاذاة كل ارتفاع: حافة الجسم على حافة الرسم
        def edges(m, n=64): q = np.array([(np.nonzero(r)[0][[0, -1]] if r.any() else (np.nan, np.nan)) for r in m], float); q[:, 1] += 1; t = np.linspace(0, len(q) - 1, n); i = np.arange(len(q)); q = np.stack([np.interp(i, i[~np.isnan(c)], c[~np.isnan(c)]) for c in q.T], 1); q = nd.gaussian_filter1d(q, len(q) / 45, axis=0); return np.stack([np.interp(t, i, c) for c in q.T], 1)
        E1, E2 = edges(g[3:h + 3]), edges(A[ys.min():ys.max() + 1, :, 3] > 60); E1 = (E1 - 3) / h + u.min(); S.append((r, dv, C, ys.min(), np.ptp(ys), E1, E2, z, u.min(), h, k))
    # وجه البشر من الرسم الأمامي وحده: لو دخل الجانبي لظهرت عين ثالثة. والجانبي للشعر والأذن من منتصف الرأس وما وراءه
    q = M["v"]["front"]; chin = 1 - q["neck"] / q["h"]; hv = V[V[:, 1] > chin + .02, 2]; z0, z1 = np.quantile(hv, [.01, .99]); human = M["age"] not in ("animal", "robot"); ear = lambda P: np.clip((.60 - (P[:, 2] - z0) / (z1 - z0)) / .10, 0, 1); head = lambda P: np.clip((P[:, 1] - chin) / .02 + .5, 0, 1) if human else np.zeros(len(P))
    R = np.hypot(V[:, 0], V[:, 2]).max(); W = int(2 * R * H) + 12; W += W % 2; sheet = Image.new("RGBA", (W * 6, (H + 8) * 4)); q2 = 2
    for t in range(N):
        a = -2 * np.pi * t / N; r, dv = axes(a); w, h = W * q2, (H + 8) * q2; fid, bar, _ = raster((V @ r) * H * q2 + w / 2, (1 - V[:, 1]) * H * q2 + 4 * q2, V @ dv, F, w, h); p = np.nonzero(fid >= 0)[0]; T = F[fid[p]]; b = bar[p][..., None]; P = (V[T] * b).sum(1); nn = (vn[T] * b).sum(1); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
        num = np.zeros((len(p), 3), np.float32); den = np.zeros(len(p), np.float32); nu2, de2 = num.copy(), den.copy()
        for r_, d_, C, y0, yh, E1, E2, z, u0, sh, k in S:
            u, y = P @ r_, np.clip(1 - P[:, 1], 0, 1); e1 = np.stack([np.interp(y * 63, np.arange(64), c) for c in E1.T], 1); e2 = np.stack([np.interp(y * 63, np.arange(64), c) for c in E2.T], 1); fx = np.clip((u - e1[:, 0]) / np.maximum(e1[:, 1] - e1[:, 0], 1e-3), 0, 1); X = e2[:, 0] + fx * (e2[:, 1] - e2[:, 0]) - .5; Y = y0 + y * yh
            c = np.stack([nd.map_coordinates(C[..., i], [Y, X], order=1, mode="nearest") for i in range(3)], 1); zz = z[np.clip((y * sh + 3).round().astype(int), 0, z.shape[0] - 1), np.clip(((u - u0) * sh + 3).round().astype(int), 0, z.shape[1] - 1)]; vis = P @ d_ > zz - .03; f_ = np.clip(nn @ d_, 0, 1); hd = head(P); isf = abs(d_[2] - 1) < 1e-6; isd = abs(d_[2]) < 1e-6
            g = k * vis * (f_ ** 7 * (1 - hd) + hd * ((f_ + .03) ** 2.2 * (1 - ear(P)) + f_ ** 7 * ear(P) if isf else f_ ** 7 * (ear(P) if isd else 1))); num += c * g[:, None]; den += g; g = k * (f_ + .02) ** 3 * (1 - hd * (1 - ear(P)) * .98 * isd); nu2 += c * g[:, None]; de2 += g
        m = np.clip(den / .02, 0, 1)[:, None]; col = num / np.maximum(den, 1e-6)[:, None] * m + nu2 / de2[:, None] * (1 - m); O = np.zeros((w * h, 4), np.uint8); O[p, :3] = np.clip(col, 0, 255); O[p, 3] = 255
        if d.name in SHADE: c = O[p, :3].astype(int); O[p[(P[:, 1] < .045) & (np.ptp(c, axis=1) < 46) & (c.max(1) > 70)], 3] = 0  # ظل الأرض المرسوم نُحت معه، فنحذفه
        O = O.reshape(h, w, 4)
        # حافة بلا هالة سوداء
        ix = nd.distance_transform_edt(O[..., 3] == 0, return_distances=False, return_indices=True); al = Image.fromarray(O[..., 3]).resize((W, H + 8), Image.BOX); im = Image.fromarray(O[ix[0], ix[1], :3]).resize((W, H + 8), Image.LANCZOS); im.putalpha(al); sheet.paste(im, (t % 6 * W, t // 6 * (H + 8)))
    sheet.save(d / "spin.webp", quality=86, method=6); M["spin"] = {"n": N, "cols": 6, "w": W, "h": H + 8, "body": H, "foot": 4}; (d / "meta.json").write_text(json.dumps(M, ensure_ascii=False, separators=(",", ":"))); return W


if __name__ == "__main__":
    G = pathlib.Path(sys.argv[1])
    for f in sorted(G.glob("*.glb")):
        if (CAST / f.stem).is_dir() and (len(sys.argv) < 3 or f.stem in sys.argv[2:]): print(f.stem, paint(f, CAST / f.stem), flush=True)
