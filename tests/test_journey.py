"""الرحلة: الأسطرلاب، ونجمة الشمال، والجمل، والصحراء، والمدينة القديمة، والخريطة القريبة."""
import io, json, pathlib
from PIL import Image, ImageChops
from studio import board, config, letters, motion, render, voice
ROOT = pathlib.Path(__file__).parents[1]


def film(b, **k):
    V = [dict(zip(("words", "dur"), voice.silent(s["narration"]))) for s in b["scenes"]]
    return board.compile(b, V, aspect="9:16", fps=30, quality=540, palette=config.settings()["channel"]["palette"])[0]


def test_showcase_is_clean_before_drawing(tmp_path):
    b, fx = board.clean(json.loads((ROOT / "examples/star-and-caravan.json").read_text("utf8"))); assert not fx; board.number(b); F = film(b)
    with render.Stage(F, tmp_path) as st:
        assert motion.audit(st.probe(), b) + letters.audit(st, F) == [] and not st.errors


def test_sight_line_is_the_real_angle(tmp_path):
    b = board.number(board.clean({"title": "قياس", "exact": True, "scenes": [{"type": "closeup", "object": "astrolabe", "sight": a, "lock": True, "narration": "هذا ارتفاع النجم الآن"} for a in (33, 60)] + [{"type": "closeup", "object": "key", "sight": 33, "narration": "مفتاح"}]})[0])
    assert [s.get("sight") for s in b["scenes"]] == [33, 60, None]; F = film(b)
    with render.Stage(F, tmp_path) as st:
        T = [{r["s"] for r in st.pg.evaluate("t=>texts(t)", s["start"] + s["dur"] * .8)} for s in F["scenes"][:2]]; assert "33°" in T[0] and "60°" in T[1] and not st.errors


def test_camel_walks_in_every_style(tmp_path):
    for sty in ("cartoon", "cinematic", "silhouette", "chalk", "paper"):
        b = board.number(board.clean({"title": "ج", "style": sty, "exact": True, "characters": [{"id": "c", "name": "الجمل", "look": {"kind": "camel"}}], "scenes": [{"type": "story", "narration": "سار الجمل في الصحراء طويلاً", "set": {"name": n, "time": "night"}, "fx": ["northstar", "sandstorm"], "actors": [{"id": "c", "x": 20, "actions": [{"do": "walk", "to": 80, "for": 2}]}]} for n in ("desert", "village")]})[0]); F = film(b)
        with render.Stage(F, tmp_path) as st:
            a, z = (Image.open(io.BytesIO(st.shot(t))).convert("L") for t in (.4, 1.6)); assert ImageChops.difference(a, z).getbbox() and not st.errors, sty


def test_start_pulls_latest(tmp_path):
    """تشغيل الاستوديو في Codespace يسحب آخر نسخة ثم يكمل بها، ولا يتوقف إن غابت الشبكة."""
    import subprocess
    g = lambda *a, d: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=d, check=True, capture_output=True, text=True)
    src, cp = tmp_path / "src", tmp_path / "cp"; src.mkdir(); cut = (ROOT / "run.sh").read_text("utf8").split("PY=$(command")[0] + 'echo "VER $(cat v)"\n'
    (src / "run.sh").write_text(cut, "utf8"); (src / "v").write_text("1"); g("init", "-q", d=src); g("add", "-A", d=src); g("commit", "-qm", "1", d=src); g("clone", "-q", str(src), str(cp), d=tmp_path)
    (src / "v").write_text("2"); g("commit", "-qam", "2", d=src); go = lambda: subprocess.run(["bash", "run.sh"], cwd=cp, env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "CODESPACE_NAME": "x"}, capture_output=True, text=True).stdout
    assert "VER 2" in go(); src.rename(tmp_path / "gone"); assert "VER 2" in go()
