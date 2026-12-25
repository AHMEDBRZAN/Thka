import subprocess
import pytest
from studio import board, models3d
from studio.adapters import engines


def test_library_is_valid():
    for k, v in models3d.LIBRARY.items():
        c = models3d.clean({"parts": v}); assert len(c["parts"]) == len(v), k
        assert k in models3d.NAMES and models3d.spec(models3d.clean({"use": k}))["parts"] is v
    compile(models3d.BLENDER, "b", "exec")


def test_clean_rejects_bad_parts():
    assert models3d.clean(None) is None and models3d.clean({"parts": [{"shape": "box"}]}) is None
    c = models3d.clean({"shot": "import os", "parts": [{"shape": "box", "size": "x", "color": "red", "at": [1e9, float("nan"), None]}, {"shape": "gear", "grid": [99, 99, 1, 1]}, {"shape": "cone", "ring": [5, 2]}, {"shape": "x"}]})
    assert c["shot"] == "explode" and [p["shape"] for p in c["parts"]] == ["box", "gear", "cone"]
    assert c["parts"][0] == {"shape": "box", "size": [1, 1, 1], "at": [8, 0, 0], "rot": [0, 0, 0], "color": "#c9ced6", "mat": "matte", "lift": 0, "spin": 0}
    assert c["parts"][1]["grid"][:2] == [20, 12] and models3d.clean({"parts": [{"shape": "box", "ring": [60, 1]}] * 9})["parts"].__len__() == 4


def test_board_keeps_model():
    b = board.clean({"title": "ساعة", "scenes": [{"type": "blender", "template": "model", "model": {"use": "watch", "shot": "orbit"}, "narration": "ماذا في داخل الساعة؟"}, {"type": "blender", "template": "model", "model": {"use": "bad"}, "text": "ساعة", "narration": "تدور التروس."}]})[0]
    assert b["scenes"][0]["model"] == {"use": "watch", "shot": "orbit"} and "model" not in b["scenes"][1]


def test_scene_uses_model(tmp_path, monkeypatch):
    seen = {}; monkeypatch.setattr(engines.webgl, "film", lambda *a: 1 / 0)  # حين يفشل الرسم السريع يعمل Blender
    monkeypatch.setattr(engines.shutil, "which", lambda n: "/x/blender")
    def run(cmd, **k):
        import json; seen.clear(); seen.update(json.load(open(cmd[-1]))); (tmp_path / "f_0001.png").write_bytes(b"x"); return subprocess.CompletedProcess(cmd, 0, "", "")
    monkeypatch.setattr(engines.subprocess, "run", run)
    engines.scene("blender", {"template": "model", "model": {"use": "phone"}}, tmp_path, 5, {"bg": "#101020"}, (1080, 1920), still=True)
    assert seen["model"]["shot"] == "explode" and len(seen["model"]["parts"]) == 14 and seen["w"] == 540
    with pytest.raises(engines.ApiError): engines.scene("blender", {"template": "model", "model": {"use": "phone"}}, tmp_path, 5, {"bg": "#101020"}, (1080, 1920))


def test_model_video_is_kept(tmp_path, monkeypatch):
    calls = []; monkeypatch.setattr(engines.webgl, "film", lambda *a: 1 / 0); monkeypatch.setattr(engines.shutil, "which", lambda n: "/x/blender")
    def run(cmd, **k):
        calls.append(cmd[0]); [(tmp_path / f"f_{i:04d}.png").write_bytes(b"x") for i in range(1, 51)] if cmd[0] == "blender" else (tmp_path / "out.mp4").write_bytes(b"v"); return subprocess.CompletedProcess(cmd, 0, "", "")
    monkeypatch.setattr(engines.subprocess, "run", run); m = models3d.clean("watch")
    for _ in range(2): engines.model(m, tmp_path, 9, {"bg": "#101020"}, (1080, 1920))
    assert calls == ["blender", "ffmpeg"]; engines.model({**m, "shot": "orbit"}, tmp_path, 9, {"bg": "#101020"}, (1080, 1920)); assert len(calls) == 4


def test_fast_model_needs_no_blender(tmp_path, monkeypatch):
    """Three.js يرسم المجسم وحده: صورة واضحة، والتفكيك يغيّر الشكل فعلاً."""
    import io
    from PIL import Image, ImageChops
    monkeypatch.setattr(engines.shutil, "which", lambda n: None); got = []
    engines.scene("blender", {"template": "model", "model": {"use": "watch"}}, tmp_path, 5, {"bg": "#2a1a55"}, (540, 960), still=True)
    p = {"model": models3d.spec(models3d.clean({"use": "watch"})), "dur": 5, "w": 270, "h": 480, "floor": "#2a1a55"}
    engines.webgl.film(p, [.1, 4.9, .1], got.append); a, b, c = (Image.open(io.BytesIO(x)).convert("L") for x in got)
    assert got[0] == got[2] and ImageChops.difference(a, b).getbbox() and a.getextrema()[1] - a.getextrema()[0] > 120
    assert Image.open(tmp_path / "f_0001.jpg").size == (404, 720)
