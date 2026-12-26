"""يجمع رسم act.py في مجلد العرض: act.eyes("/tmp/tell", "/tmp/tell4") ثم python pack.py /tmp/tell4 ../show/narrator
السكون والثبات مرسومان إطاراً لكل نبضتين، فيُحسب الوضع الأوسط من حركة كل بكسل بين الجارين. يحتاج opencv على جهاز الصنع وحده، لا في الاستوديو."""
import json, pathlib, shutil, subprocess, sys
import cv2, numpy as np
import act
src, out = map(pathlib.Path, sys.argv[1:3]); out.mkdir(parents=True, exist_ok=True); box = json.loads((src / "box.json").read_text()); D = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)

def rd(p):
    """يقرأ الرسم ويزيل حبيبات الظل من البشرة وحدها؛ الصوف والشعر والعيون كما هي."""
    a = cv2.imread(str(p)); h = cv2.cvtColor(a, cv2.COLOR_BGR2YCrCb).astype(np.int16); c = h[..., 1] - h[..., 2]; s = ((c > 18) & (c < 75) & (h[..., 0] > 70)).astype(np.uint8); s = cv2.morphologyEx(cv2.morphologyEx(s, cv2.MORPH_CLOSE, np.ones((7, 7))), cv2.MORPH_OPEN, np.ones((21, 21)))
    m = cv2.GaussianBlur(cv2.erode(s, np.ones((5, 5))).astype(np.float32), (0, 0), 2)[..., None]; return (a * (1 - m) + cv2.bilateralFilter(cv2.medianBlur(a, 5), 7, 22, 2.2) * m).round().astype(np.uint8)
wr = lambda p, a, q=90: cv2.imwrite(str(p), a, [cv2.IMWRITE_JPEG_QUALITY, q])
def whole(n, k):
    """الجسم وفوقه الفم، بحواف منعّمة."""
    b = rd(src / f"b_{n:03}.jpg"); m = rd(src / f"m_{n:03}_{k}.jpg"); x, y = box[str(n)][:2]; h, w = m.shape[:2]; a = np.zeros((h, w), np.float32); a[6:-6, 6:-6] = 1; a = cv2.GaussianBlur(a, (13, 13), 0)[..., None]; b[y:y + h, x:x + w] = (m * a + b[y:y + h, x:x + w] * (1 - a)).round(); return b
def mid(a, b, F=None):
    g = [cv2.cvtColor(i, cv2.COLOR_BGR2GRAY) for i in (a, b)]; F = F or (D.calc(g[0], g[1], None), D.calc(g[1], g[0], None)); h, w = g[0].shape; Y, X = np.mgrid[:h, :w].astype(np.float32)
    go = lambda i, f: cv2.remap(i, X - f[..., 0] / 2, Y - f[..., 1] / 2, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(go(a, F[0]), .5, go(b, F[1]), .5, 0)
segs, boxes, N = {}, [], 0; H, W = rd(src / "b_001.jpg").shape[:2]
ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "13", "-preset", "slow", "-pix_fmt", "yuv420p", "-colorspace", "smpte170m", str(out / "body.mp4")], stdin=subprocess.PIPE)
for p in out.glob("*_*.jpg"): p.unlink()
for k, first in act.starts().items():
    T = act.ticks(k); i, h, o = act.SEGS[k]; end = i + 2 * h + o; at = {t: first + j for j, t in enumerate(T)}; at.update({t: n for n, (q, t) in act.EXTRA.items() if q == k}); segs[k] = [N, end]
    for t in range(end):
        if t in at:
            n = at[t]; ff.stdin.write(rd(src / f"b_{n:03}.jpg").tobytes()); boxes.append(box[str(n)])
            for s in act.SAY: wr(out / f"m_{N:03}_{s}.jpg", rd(src / f"m_{n:03}_{s}.jpg"))
        else:
            a, b = at[t - 1], at.get(t + 1, 1); ff.stdin.write(mid(rd(src / f"b_{a:03}.jpg"), rd(src / f"b_{b:03}.jpg")).tobytes()); q = [(u + v) // 2 for u, v in zip(box[str(a)][:2], box[str(b)][:2])]; x, y = q; w0, h0 = box[str(a)][2] - box[str(a)][0], box[str(a)][3] - box[str(a)][1]; boxes.append([x, y, x + w0, y + h0]); X0, Y0, X1, Y1 = x - 60, y - 60, x + w0 + 60, y + h0 + 60
            for s in act.SAY: wr(out / f"m_{N:03}_{s}.jpg", mid(whole(a, s)[Y0:Y1, X0:X1].copy(), whole(b, s)[Y0:Y1, X0:X1].copy())[60:-60, 60:-60])
        N += 1
awake = {}
for n in act.AWAKE:  # السكون بعين مفتوحة: الفم نفسه، والجسم من a_
    t = act.EXTRA[n][1] if n in act.EXTRA else act.ticks("idle1")[n - 1]; awake[t] = N; boxes.append(boxes[t]); ff.stdin.write(rd(src / f"a_{n:03}.jpg").tobytes()); N += 1
ff.stdin.close(); assert ff.wait() == 0
(out / "box.json").write_text(json.dumps({"segs": segs, "box": boxes, "awake": awake}))
wr(out / "tall.jpg", rd(src / "b_001.jpg")); shutil.copy(src / "wide.jpg", out / "wide.jpg"); print(N, segs)
