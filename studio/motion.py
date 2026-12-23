"""المدقق الرابع: الحركة. يقيس كل شخصية وكل حركة كاميرا بالأرقام قبل الرسم، ويصلح، ثم يفحص الفيديو المرسوم نفسه."""
from __future__ import annotations
import copy, subprocess
import numpy as np
from . import memory

HOT = {"punch", "kick", "power", "dodge", "fall", "stumble"}
GO = {"walk", "run", "flee", "dash", "sneak", "enter", "exit"}
_hot = lambda s: bool({"impact", "shockwave", "debris", "lightning"} & set(s.get("fx") or [])) or any(z["do"] in HOT for a in s.get("actors", []) for z in a["actions"])


def audit(pr, b):
    """قياسات المحرك ← قائمة عيوب [{code, scene, id, text}]. لا رأي فيها، أرقام فقط."""
    out = []; kid = {c["id"] for c in b["characters"] if c["look"].get("scale", 1) < .85}; last = None
    for i, (s, p) in enumerate(zip(b["scenes"], pr)):
        if s["type"] != "story" or not p: last = None; continue
        def add(code, id=None, **k):
            if not any(x["code"] == code and x["scene"] == i + 1 and x["id"] == id for x in out): out.append({"code": code, "scene": i + 1, "id": id, "text": memory.CODES[code][0], **k})
        A, Q, hot, dt = p["at"], p["shots"], _hot(s), p["dur"] / max(1, len(p["at"])); dt = A[1]["t"] - A[0]["t"] if len(A) > 1 else dt; end = [q["a"] for q in Q[1:]] + [p["dur"]]; tall = max(1, len(A))
        # 1) الكاميرا
        for n, (q, z) in enumerate(zip(Q, end)):
            if not hot and len(Q) > 1 and z - q["a"] < 1.2: add("short")
            if n and not hot and (q["shot"], q["target"], q["prop"]) == (Q[n - 1]["shot"], Q[n - 1]["target"], Q[n - 1]["prop"]) and q["cut"]: add("jump")
            G = [a for a in A if q["a"] + .02 <= a["t"] < z - .02]
            if hot or len(G) < 4 or q["move"] == "crash": continue
            c = np.array([a["cam"] for a in G]); vx = np.diff(c[:, 0]) * c[1:, 2] / 1080 / dt; vz = np.diff(np.log(c[:, 2])) / dt
            follow = any(abs(x["v"]) > 60 for a in G for x in a["act"])
            if not follow and np.abs(vx).max() > .5: add("fast")
            for v, th in ((vx, .035), (vz, .035)):
                g = np.sign(v[np.abs(v) > th]); (len(g) > 3 and int((np.diff(g) != 0).sum()) > 1) and add("shaky")
        # 2) الشخصيات
        ids = {x["id"] for a in A for x in a["act"]}; T = {k: [next((x for x in a["act"] if x["id"] == k), None) for a in A] for k in ids}; P = {a["id"]: a for a in s["actors"]}
        for k, X in T.items():
            X = [x for x in X if x]
            if A[0]["hz"] is not None and X[0]["kind"] == "human" and k not in kid and not P[k].get("y"):
                up = [x for x, a in zip(X, A) if not x["low"] and x["foot"] - x["face"] > .02 and (a["hz"] - x["face"]) / (x["foot"] - x["face"]) > .22]
                if len(up) > len(X) * .4: add("giant", k)
            back = sum(1 for x in X if abs(x["v"]) > 90 and abs(x["turn"]) > .35 and (x["v"] > 0) != (x["turn"] > 0)) * dt
            if back > .45 and not hot: add("backward", k)
            if not hot and max(abs(x["v"]) for x in X) > 1500: add("slip", k)
            g = np.sign([x["turn"] for x in X if abs(x["turn"]) > .4]); (len(g) and int((np.diff(g) != 0).sum()) > 2 and not hot) and add("dizzy", k)
        def shot_at(t): return next((q for q, z in zip(Q, end) if q["a"] <= t < z), Q[-1])
        sp = s.get("speaker")
        if sp in T and s["narration"]:
            ok = [x["fw"] > .07 and .07 < x["sx"] < .93 and .02 < x["face"] < .74 for x in T[sp]]; sum(ok) < .6 * len(ok) and add("unseen", sp)
        bad = 0
        for a in A:
            q = shot_at(a["t"]); x = next((x for x in a["act"] if x["id"] == q["target"]), None); bad += bool(x and q["shot"] in ("wide", "medium") and x["top"] < -.01)
        if bad > .25 * tall and not hot: add("crop")
        L = sorted(ids)
        for m, k in enumerate(L):
            for o in L[m + 1:]:
                if P[k].get("ghost") or P[o].get("ghost") or P[k].get("y") or P[o].get("y") or any(z["do"] in ("hug", "carry") for w in (k, o) for z in P[w]["actions"]): continue
                n = sum(1 for x, y in zip(T[k], T[o]) if x and y and abs(x["pc"] - y["pc"]) < (13 if k in kid or o in kid else 16)); n > .4 * tall and add("overlap", k, other=o)
        fixed = {}
        # 3) الانتقال بين مشهدين في المكان نفسه
        if last and last["set"] == (s["set"]["name"], s["set"]["time"]) and s.get("transition") == "cut":
            for k in ids & set(last["x"]):
                d = T[k][0]["pc"] - last["x"][k]
                if abs(d) > 17 and -2 < last["x"][k] < 102 and 0 <= T[k][0]["pc"] <= 100: add("teleport", k, x=last["x"][k]); stay = not any("to" in z for z in P[k]["actions"]); fixed[k] = last["x"][k] if stay else None
        last = {"set": (s["set"]["name"], s["set"]["time"]), "x": {k: fixed.get(k) if fixed.get(k) is not None else X[-1]["pc"] for k, X in T.items() if X[-1]}}
    return out


def _calm(s):
    """لقطة واحدة سليمة: المتكلم أو المكان كله."""
    on = {a["id"] for a in s["actors"]}; sp = s.get("speaker"); s["calm"] = True
    s["camera"] = [{"shot": "medium", "target": sp, "move": "push", "on": "", "at": None, "cut": False} if sp in on else {"shot": "wide", "target": None, "move": "push", "on": "", "at": None, "cut": False}]


def mend(b, iss):
    """يصلح ما وجده القياس. يعيد لوحة جديدة، وما أُصلح."""
    b = copy.deepcopy(b); done = []
    for x in iss:
        s = b["scenes"][x["scene"] - 1]; P = {a["id"]: a for a in s.get("actors", [])}; a = P.get(x["id"]); c = x["code"]; old = copy.deepcopy(s); C = next((c9 for c9 in b["characters"] if c9["id"] == x["id"]), None); size = C and C["look"].get("scale")
        if c in ("shaky", "fast", "jump", "short", "crop", "unseen", "wobble"): _calm(s)
        elif c == "giant" and C: C["look"]["scale"] = round(min(1.05, C["look"].get("scale", 1) * .94), 3)
        elif c == "dizzy" and a: a["actions"] = [z for z in a["actions"] if z["do"] not in ("turn", "look", "spin", "shake")]
        elif c == "backward" and a:
            a["actions"] = [z for z in a["actions"] if z["do"] not in ("turn", "look")]; to = next((z["to"] for z in a["actions"] if "to" in z), None)
            if to is not None: a["dir"] = "right" if to > a["x"] else "left"
        elif c == "slip" and a:
            for z in a["actions"]:
                if z["do"] in GO and "to" in z: z["for"] = round(max(z.get("for") or 0, abs(z["to"] - a["x"]) / (34 if z["do"] in ("run", "flee", "dash") else 16)) * 1.25, 2)
        elif c == "overlap" and a and (o := P.get(x["other"])):
            m = a if not any("to" in z for z in a["actions"]) else o; f = o if m is a else a; at = next((z["to"] for z in f["actions"] if "to" in z and 0 <= z["to"] <= 100), f["x"]); d = 1 if m["x"] >= at else -1; X = at + 26 * d; m["x"] = X if 6 <= X <= 94 else at - 26 * d
        elif c == "teleport" and a:
            rest = [o["x"] for k, o in P.items() if k != x["id"]]; X = max(4., min(96., round(x["x"], 1)))
            if all(abs(X - r) >= 20 for r in rest) and not any("to" in z and abs(z["to"] - X) < 12 for z in a["actions"]): a["x"] = X
            else: s["transition"] = "fade"  # لا مكان له حيث كان: انتقال زمني واضح بدل القفز
        if s != old or (C and size != C["look"].get("scale")): done.append(x)
    return b, done


def optical(path, film, fps=10):
    """يفحص الفيديو المرسوم نفسه: هل ترتجف الصورة؟ يعيد ثواني الارتجاف."""
    w, h = (90, 160) if film.get("tall", True) else (160, 90); r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-an", "-vf", f"fps={fps},scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout; n = len(r) // (w * h)
    if n < 6: return []
    X = np.frombuffer(r[:n * w * h], np.uint8).reshape(n, h, w)[:, :int(h * .62)].astype(np.float32); win = np.outer(np.hanning(X.shape[1]), np.hanning(w)); F = np.fft.rfft2((X - X.mean((1, 2), keepdims=True)) * win); R = F[1:] * F[:-1].conj(); R /= np.abs(R) + 1e-3; c = np.fft.irfft2(R, s=X.shape[1:]); k = c.reshape(n - 1, -1).argmax(1); pk = c.reshape(n - 1, -1).max(1); dy, dx = np.unravel_index(k, X.shape[1:]); dx = np.where(dx > w // 2, dx - w, dx); dy = np.where(dy > X.shape[1] // 2, dy - X.shape[1], dy)
    out = []
    for v in (dx, dy):
        s = np.where((np.abs(v) >= 1) & (np.abs(v) < 9) & (pk > .06), np.sign(v), 0)
        for t in range(0, n - fps, fps // 2):
            g = s[t:t + fps]; g = g[g != 0]
            if len(g) >= 5 and int((np.diff(g) != 0).sum()) >= 4 and (not out or t / fps - out[-1] > 2): out.append(t / fps)
    return sorted(out)


def strips(path, film, most=8):
    """أربع لقطات متتابعة من المشهد في صورة واحدة، ليرى المدقق الحركة لا الإطار."""
    S = [(i, q) for i, q in enumerate(film["scenes"]) if q["dur"] > 1.6]; S = S if len(S) <= most else [S[round(k * (len(S) - 1) / (most - 1))] for k in range(most)]; im, cap = [], []
    for i, q in S:
        st = min(.7, (q["dur"] - .5) / 4); r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{q['start'] + .3:.2f}", "-i", str(path), "-frames:v", "1", "-vf", f"fps={1 / st:.3f},scale=-2:420,tile=4x1", "-f", "image2pipe", "-c:v", "mjpeg", "-"], capture_output=True)
        if r.stdout: im.append(("image/jpeg", r.stdout)); cap.append(f"الصورة {len(im)}: المشهد {i + 1}، أربع لحظات بينها {st:.1f} ثانية من اليسار إلى اليمين")
    return im, "؛ ".join(cap)
