"""الحيوانات المأخوذة من مجسمات، وحركة أسلوب الأنمي."""
import io, json
import pytest
from PIL import Image
from studio import board, config, match, publish, render
from test_reports import pack, st


def film(k, do="walk", style="cartoon", kinds=None, **s):
    a = {"id": "a", "x": 30, "actions": [{"do": do, "at": .2, **({"to": 75} if do in ("walk", "run") else {})}]}
    b = board.number(board.clean({"title": "ت", "exact": True, "style": style, "characters": [{"id": "a", "name": "بطل", "look": {"kind": k}}], "scenes": [{**st("مشى البطل بهدوء في المكان كله.", "glade"), "actors": [a], **s}]})[0]); return b, board.compile(b, pack(b["scenes"]), aspect="1:1", quality=360)[0]


def test_every_beast_has_its_sheet_and_licence():
    D = config.ROOT / "engine/beasts"
    for k, m in board.BEASTS.items():
        with Image.open(D / f"{k}.webp") as im: n = sum(c["n"] for c in m["clips"].values()); assert im.width == m["w"] * m["cols"] and im.height >= m["h"] * (n // m["cols"])
        assert k in board.KINDS and all(len(c["p"]) == c["n"] and all(len(p) == 2 * len(m["pts"]) for p in c["p"]) for c in m["clips"].values())
    N = (config.ROOT / "NOTICE.md").read_text("utf8"); assert "Quaternius" in N and "CC BY 4.0" in N and (D / "LICENSE").exists()


def test_words_bring_the_right_beast():
    for t, k in (("مشت السلحفاة ببطء.", "turtle"), ("نقّ الضفدع قرب الماء.", "frog"), ("زحفت الأفعى بين الصخور.", "snake"), ("حمل الحمار الأكياس.", "donkey"), ("طار الغراب بعيداً.", "crow"), ("ابتلع الحوت القارب.", "whale")): assert match.kinds(t) == [k], t


@pytest.mark.parametrize("k,style", [("turtle", "cartoon"), ("horse", "anime"), ("horse", "silhouette"), ("frog", "silhouette"), ("horse", "chalk")])
def test_beasts_draw_and_move(k, style, tmp_path):
    F = film(k, style=style)[1]; assert list(F["beasts"]) == [k]
    with render.Stage(F, tmp_path) as s: X = [Image.open(io.BytesIO(s.shot(t))).convert("L").resize((90, 90)).tobytes() for t in (.5, 1.4)]; assert not s.errors
    assert sum(abs(p - q) > 18 for p, q in zip(*X)) > 120


def test_animals_can_be_switched_back(monkeypatch):
    s = config.settings(); monkeypatch.setattr(config, "settings", lambda: {**s, "animals": {"real": False}}); assert film("horse")[1]["beasts"] == {}


def test_anime_has_one_climax_and_only_there():
    n = lambda F: sum(q["name"] == "sakuga" for s in F["scenes"] for q in s.get("fx", []))
    assert n(film("human", "jump", "anime")[1]) == 1 and n(film("human", "jump", "cartoon")[1]) == 0 and n(film("human", "look", "anime")[1]) == 0


def test_fox_makers_are_credited(tmp_path):
    b, F = film("fox"); publish.write(b, F, tmp_path, {"titles": ["ت"], "description": "و", "hashtags": [], "tags": [], "thumbs": ["ت"], "thumbnails": ["ت"], "comment": ""}, [], (0, ""), {}, "user"); assert "tomkranis" in (tmp_path / "publish.txt").read_text("utf8")
