"""الشخصيات الجديدة: كل أسلوب وكل حركة تُرسم بلا خطأ، والالتفاف كامل، والخلفية المرفوعة تصبغ الشخصية."""
import io, pathlib
import pytest
from PIL import Image, ImageChops, ImageStat
from studio import board, director, images, match, render, skills, voice

LOOKS = [dict(hairStyle=h, outfit=board.OUTFITS[i % len(board.OUTFITS)], hat=board.HATS[i % len(board.HATS)] if i > 5 else "none", beard=board.BEARDS[i % 4], glasses=i % 3 == 0) for i, h in enumerate(board.HAIRS)]


def film(style, scenes, chars, assets=None): return dict(w=320, h=426, fps=30, dur=4 * len(scenes), style=style, characters=chars, scenes=[dict(type="story", start=4 * i, dur=4, transition="cut", **s) for i, s in enumerate(scenes)], env=[.4] * 900, envRate=30, palette={}, assets=assets or {}, captions=[])


@pytest.mark.parametrize("style", list(board.STYLES))
def test_every_style_every_action(style):
    ch = {f"c{i}": {"id": f"c{i}", "voice": "f" if i % 2 else "m", "look": l} for i, l in enumerate(LOOKS)}; sc = []
    for i, a in enumerate(board.ACTIONS): sc.append(dict(set={"name": "room", "time": "day"}, actors=[dict(id=f"c{i % len(LOOKS)}", x=40, dir="right", emotion=board.EMOTIONS[i % len(board.EMOTIONS)], actions=[{"do": a, "a": .2, "b": 3.6, "to": 80, "dir": "back" if a == "turn" else "up"}])], camera=[{"a": 0, "shot": ["close", "medium", "wide", "extreme"][i % 4], "target": f"c{i % len(LOOKS)}"}], fx=[{"name": board.FX[i % len(board.FX)], "a": .5}]))
    with render.Stage(film(style, sc, ch), pathlib.Path(".")) as g:
        for i in range(len(sc)): g.shot(4 * i + 1.1, .4)
        assert not g.errors, g.errors[0]


def test_full_turn_changes_view():
    ch = {"a": {"look": dict(hairStyle="long", outfit="hoodie", top="#e0a23c")}}
    s = dict(set={"name": "void", "time": "day"}, actors=[dict(id="a", x=50, dir="right", actions=[dict(do="turn", dir="back", a=.5, b=3.5)])], camera=[dict(a=0, shot="close", target="a")])
    with render.Stage(film("anime", [s], ch), pathlib.Path(".")) as g: a, b = (Image.open(io.BytesIO(g.shot(t))).convert("RGB") for t in (.35, 2))
    assert ImageStat.Stat(ImageChops.difference(a, b)).rms[0] > 12


def test_backdrop_tints_actor(tmp_path):
    ch = {"a": {"look": dict(top="#5fa3c4")}}; out = []
    for n, col in (("w", (250, 140, 60)), ("c", (40, 90, 220))):
        Image.new("RGB", (320, 426), col).save(tmp_path / f"{n}.jpg"); s = dict(set={"name": "room", "time": "day"}, bg="img0", actors=[dict(id="a", x=50, dir="right", actions=[])], camera=[dict(a=0, shot="close", target="a")])
        with render.Stage(film("cinematic", [s], ch, {"img0": f"/p/{n}.jpg"}), tmp_path) as g: im = Image.open(io.BytesIO(g.shot(1))).convert("RGB"); assert not g.errors and not g.warnings; out.append(ImageStat.Stat(im.crop((130, 250, 170, 300))).mean)
    assert out[0][0] - out[0][2] > out[1][0] - out[1][2] + 5


def test_new_words_survive_cleaning():
    b, _ = board.clean({"title": "قتال", "style": "chibi", "characters": [{"id": "a", "voice": "f", "look": {"hairStyle": "ponytail", "outfit": "hoodie", "eyes": "#4f9ac0"}}, {"id": "b"}], "scenes": [{"type": "story", "narration": "ضحكت سارة ثم لكم الوحش الجدار", "set": {"name": "city"}, "actors": [{"id": "a", "x": 30, "emotion": "smug", "actions": [{"do": "punch", "on": "لكم"}, {"do": "turn", "dir": "back"}]}, {"id": "b", "x": 60}], "fx": ["impact"]}]})
    a = b["scenes"][0]["actors"][0]; assert a["emotion"] == "smug" and [z["do"] for z in a["actions"]] == ["punch", "turn"] and b["characters"][0]["look"]["eyes"] == "#4f9ac0"
    V = [dict(zip(("words", "dur"), voice.silent(s["narration"])), file=None) for s in b["scenes"]]; f, _ = board.compile(b, V, aspect="9:16")
    assert any(x["name"] == "hit" for x in f["scenes"][0]["sfx"]) and "a" in f["scenes"][0]["fx"][0]


def test_actions_from_text():
    b, _ = board.clean({"title": "x", "style": "cartoon", "characters": [{"id": "a"}], "scenes": [{"type": "story", "narration": "تنهد الرجل ثم ضحك وحده في الغرفة", "set": {"name": "room"}, "actors": [{"id": "a", "x": 40}]}]})
    assert {"sigh", "laugh"} <= {z["do"] for z in match.fit(b)[0]["scenes"][0]["actors"][0]["actions"]}


@pytest.mark.parametrize("style", list(board.STYLES))
def test_polish_and_guides(style):
    im = Image.linear_gradient("L").resize((700, 500)).convert("RGB"); o = images.polish(im, style, "9:16")
    assert o.height >= 1190 and o.mode == "RGB" and style in images.STYLE_PROMPT and f"## {style}" in director.style_note(style) and (pathlib.Path(__file__).parents[1] / "web/styles" / f"{style}.jpg").exists()


def test_board_skills_loaded(): t, _ = skills.context("board", "x"); assert "# الحركة والالتفاف" in t and "# تصميم الشخصيات" in t
