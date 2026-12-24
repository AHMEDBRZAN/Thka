"""منطق المشهد: الباب على جداره، وفاعل الحركة صاحبها، والحيوان في مكانه."""
from studio import board, match, voice
S = lambda t, n="room", **k: {"type": "story", "narration": t, "speaker": "narrator", "set": {"name": n, "time": "night"}, "actors": [{"id": "a", "x": 40}], **k}
def film(*L, images=None, cast=()):
    b, _ = board.clean({"title": "ت", "characters": [{"id": "a", "name": "سالم"}, *cast], "scenes": list(L)}); b, log = match.fit(b); board.number(b)
    return b, log, board.compile(b, [voice.caption(s["narration"]) for s in b["scenes"]], images=images)[0]["scenes"]
do = lambda s: {z["do"] for a in s["actors"] for z in a["actions"]}


def test_door_has_one_place_on_the_wall():
    _, _, F = film(S("وقف أمام الباب"), S("فتح الباب ونظر", props=[{"name": "door", "x": 50}, {"name": "door", "x": 20}]))
    assert [[p["x"] for p in s["props"] if p["name"] == "door"] for s in F[:2]] == [[board.DOORX["room"]]] * 2


def test_no_loose_door_on_a_picture(): assert not [p for p in film(S("وقف أمام الباب"), images={0: "/x.jpg"})[2][0]["props"] if p["name"] == "door"]
def test_door_outside_is_a_house(): assert [p["name"] for p in film(S("طرق الباب", "village"))[2][0]["props"]] == ["house"]


def test_the_horse_runs_not_the_man():
    b, log, F = film(S("سمع طرقا على الباب ثم ركض حصان في الخارج"))
    assert "run" not in do(F[0]) and F[0]["outside"]["kind"] == "horse" and F[0]["camera"] == [{"a": 0, "shot": "wide", "move": "push"}] and F[0]["actors"][0]["x"] >= 48
    assert board.clean(b)[0]["scenes"][0]["outside"]["kind"] == "horse"


def test_no_animal_without_reason():
    for t in ("ركض سالم في الخارج", "ركض مسرعا نحو الباب", "نظر من النافذة"): assert "outside" not in film(S(t))[2][0]
    assert "run" in do(film(S("ركض سالم في الخارج"))[2][0]) and "run" not in do(film(S("هرب الناس", "village"))[2][0])


def test_animal_in_the_cast_still_runs(): assert "run" in do(film(S("ركض الحصان بعيدا", "desert", actors=[{"id": "h", "x": 20}]), cast=[{"id": "h", "name": "الحصان", "look": {"kind": "horse"}}])[2][0])


def test_reviewers_do_not_invent():
    from studio import review
    b, _ = board.clean({"title": "ت", "characters": [{"id": "a", "name": "سالم"}, {"id": "z", "name": "هند"}], "scenes": [S("كان يحب علم النجوم", "village"), S("وقف عند البئر", "village")]}); board.number(b); q = b["scenes"]
    z = review.told(review.apply(b, [{"do": "edit", "sid": q[0]["sid"], "set": {"props": [{"name": "telescope", "x": 70}], "actors": [{"id": "a", "x": 30, "carry": "book"}, {"id": "z", "x": 70}]}}, {"do": "edit", "sid": q[1]["sid"], "set": {"props": [{"name": "well", "x": 80}]}}]), b)
    assert not z["scenes"][0]["props"] and [(a["id"], a["x"], a.get("carry")) for a in z["scenes"][0]["actors"]] == [("a", 30, None)] and [p["name"] for p in z["scenes"][1]["props"]] == ["well"]
