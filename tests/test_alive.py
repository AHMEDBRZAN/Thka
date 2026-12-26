"""الصور الحيّة، ومقاطع بدل الصور، والذكاء يقدّر طول القصة وأجزاءها."""
import io, json, pathlib, zipfile
import numpy as np, pytest
from PIL import Image, ImageDraw
from studio import alive, board, config, director, inputs, llm, pipeline as pl, server, stills
H = {"X-Alf": "1"}


def portrait(f, w=540, h=960):
    im = Image.new("RGB", (w, h), (60, 80, 120)); d = ImageDraw.Draw(im); d.ellipse((150, 220, 390, 540), fill=(224, 170, 130))
    for x in (220, 320): d.ellipse((x - 22, 345, x + 22, 375), fill="white"); d.ellipse((x - 9, 351, x + 9, 369), fill=(40, 20, 10))
    d.line((235, 470, 305, 470), fill=(150, 60, 50), width=5); d.rectangle((120, 560, 420, 960), fill=(90, 50, 40)); im.save(f, quality=95); return f
FACE = {"faces": [{"eyes": [[407, 375], [592, 375]], "mouth": [500, 489], "mouth_width": 130, "eye_width": 80, "eye_height": 31, "speaks": True}]}
def shots(f, T):
    import subprocess
    return [np.asarray(Image.open(io.BytesIO(subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(f), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout)).convert("RGB"), float) for t in T]


def test_face_is_asked_once_and_bad_faces_are_refused(tmp_path, monkeypatch):
    f = portrait(tmp_path / "a.jpg"); n = []; monkeypatch.setattr(llm, "available", lambda *a: ["gemini"]); monkeypatch.setattr(llm, "ask", lambda *a, **k: n.append(1) or k["check"](FACE)); F = alive.find(f, "نور"); assert len(F) == 1 and F[0]["speaks"] and 40 < F[0]["w"] * 2 < 120; alive.find(f, "نور"); assert len(n) == 1
    bad = {"faces": [{**FACE["faces"][0], "mouth": [500, 950]}, {**FACE["faces"][0], "eyes": [[1, 2]]}, {"eyes": "x"}]}; monkeypatch.setattr(llm, "ask", lambda *a, **k: k["check"](bad)); assert alive.find(portrait(tmp_path / "b.jpg"), "نور") == []  # وجه بنسب غير معقولة لا يُلوى


def test_mouth_opens_only_with_his_words(tmp_path):
    f = portrait(tmp_path / "a.jpg"); F = [{"eyes": [[220, 360], [320, 360]], "mouth": [270, 470], "w": 35, "ew": 22, "eh": 15, "speaks": True}]; W = [[.6, 1.3]]
    a = alive.film(f, F, "بابا", W, 2.6, tmp_path / "talk.mp4", (270, 480), True, 2, 1); b = alive.film(f, F, "بابا", W, 2.6, tmp_path / "mute.mp4", (270, 480), False, 2, 1); m = inputs.probe(a); assert abs(m["dur"] - 2.6) < .1 and (m["w"], m["h"]) == (270, 480)
    x, y = shots(a, (.2, 1.2)), shots(b, (.2, 1.2)); d = [np.abs(p - q).mean(2) for p, q in zip(x, y)]; assert d[0].max() < 25 and d[1].max() > 60; r, c = np.unravel_index(d[1].argmax(), d[1].shape); assert 200 < r < 300 and 90 < c < 180  # الفرق كله عند الفم


def test_photo_video_comes_alive(tmp_path, monkeypatch):
    f = portrait(tmp_path / "a.jpg"); fid = inputs.add("a.jpg", io.BytesIO(f.read_bytes()), f.stat().st_size)["id"]; B = {"title": "x", "style": "cinematic", "clean": True, "characters": [{"id": "n", "name": "نور"}], "scenes": [{"type": "image", "speaker": "n", "narration": "أنا هنا الآن", "media": fid}, {"type": "image", "narration": "وانتهى اليوم بهدوء", "image": {"prompt": "x" * 30, "move": "slow push in"}, "media": fid}]}
    monkeypatch.setattr(alive, "find", lambda p, who="", log=None: [{"eyes": [[220, 360], [320, 360]], "mouth": [270, 470], "w": 35, "speaks": bool(who)}]); p = pl.create({"board": B, "voice": "none", "draft": True, "kit": "photos", "pics": "ai", "aspect": "9:16"}); pl.patch(p["id"], status="working"); pl.Job(p["id"]).make(); q = pl.load(p["id"]); w = pl.folder(p["id"]) / "work"
    assert q["status"] == "done" and len(list(w.glob("live_*.mp4"))) == 2 and not [r for r in q["out"]["qa"] if r["s"] == "bad"] and [s["type"] for s in q["board"]["scenes"]] == ["image", "image"]
    z = zipfile.ZipFile(io.BytesIO(server.app.test_client().get(f"/api/projects/{p['id']}/pics.zip", headers=H).data)); assert len(z.namelist()) == 3 and "slow push in" in z.read("motion.txt").decode()
    b, _ = stills.place(q, [fid], 1); assert b["scenes"][1]["media"] == fid


def test_a_clip_can_replace_a_picture(tmp_path):
    f = portrait(tmp_path / "a.jpg"); v = alive.film(f, [], "", [], 3, tmp_path / "v.mp4", (270, 480)); vid = inputs.add("v.mp4", io.BytesIO(v.read_bytes()), v.stat().st_size)["id"]
    b = {"title": "x", "style": "cinematic", "characters": [], "scenes": [{"type": "image", "tell": "open", "narration": "أ"}, {"type": "image", "narration": "ب", "image": {"prompt": "y" * 30}}, {"type": "image", "narration": "ج", "image": {"prompt": "y" * 30}}]}; p = {"board": b, "brief": {"aspect": "9:16"}}
    stills.place(p, [vid], 2); assert b["scenes"][2]["media"] == vid and "media" not in b["scenes"][1]; stills.place(p, [vid], 0); assert "media" not in b["scenes"][0] and b["scenes"][1]["media"] == vid  # لا يحل مكان الراوي


def test_the_brain_sizes_the_story(monkeypatch):
    p = pl.create({"topic": "قصة", "seconds": "0", "parts": "0", "aspect": "9:16", "kit": "photos", "pics": "ai"}); pl.Q.get(); br = p["brief"]; assert br["auto"] == ["seconds", "parts"]
    monkeypatch.setattr(llm, "ask", lambda *a, **k: k["check"]({"parts": 3, "seconds": 900, "why": "ثلاث مشكلات"})); assert director.size(br, {"title": "x"}, print) == {"seconds": 175, "parts": 3}; assert director.size({**br, "auto": ["parts"]}, {"title": "x"}, print) == {"parts": 3}
    from studio.net import ApiError
    def no(*a, **k): raise ApiError("مشغول")
    monkeypatch.setattr(llm, "ask", no); assert director.size(br, {"title": "x"}, print) == {"seconds": 90, "parts": 1}
    p = pl.create({"topic": "قصة", "seconds": "0", "parts": "0", "kit": "photos", "pics": "mine"}); pl.Q.get(); assert p["brief"]["auto"] == ["seconds"] and p["brief"]["parts"] == 1; p = pl.create({"topic": "قصة", "seconds": 60, "parts": 2}); pl.Q.get(); assert p["brief"]["auto"] == [] and p["brief"]["parts"] == 2


def test_picture_stories_are_complete():
    L = json.loads((config.ROOT / "studio/picstories.json").read_text("utf8")); assert len(L) >= 18 and len({x["title"] for x in L}) == len(L) and len({x["cat"] for x in L}) >= 5 and all(x["style"] in board.STYLES and len(x["about"]) > 60 for x in L)
