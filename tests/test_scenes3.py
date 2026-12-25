import pytest
from studio import board, director, match, voice


def _go(*S, **k):
    b, _ = board.clean({"title": "ت", "characters": [{"id": "a", "name": "سالم"}], "scenes": list(S), **k}); b = match.fit(b)[0]
    return b, board.compile(b, [dict(zip(("words", "dur"), voice.silent(s["narration"]))) for s in b["scenes"]])[0]["scenes"]


def test_before_after():
    side = lambda t, e: {"set": {"name": "room", "time": t}, "actors": [{"id": "a", "x": 50, "emotion": e}, {"id": "zz"}], "props": [{"name": "box", "x": 20}]}
    b, f = _go({"type": "beforeafter", "before": side("night", "sad"), "after": side("day", "happy"), "on": "صارت", "narration": "الغرفة نفسها لكنها صارت مكاناً آخر في يوم واحد"}); q = f[0]
    assert q["type"] == "beforeafter" and q["before"]["title"] == "قبل" and q["after"]["set"]["time"] == "day" and len(q["after"]["actors"]) == 1 and .9 <= q["a"] <= q["dur"] - 2.9
    b, f = _go({"type": "beforeafter", "narration": "كل شيء تغير"}); assert f[0]["before"]["actors"] == [] and f[0]["after"]["set"]["name"]


def test_countdown_ticks_once_per_number():
    b, f = _go({"type": "countdown", "from": 5, "end": "انطلق", "narration": "بدأ العد ولم يبق سوى لحظات قليلة على الإطلاق"}); q = f[0]
    assert q["from"] == 5 and sum(x["name"] == "tick" for x in q["sfx"]) == 5 and q["a"] + 5 * q["beat"] <= q["dur"] - 1
    assert _go({"type": "countdown", "from": 99, "narration": ""})[1][0]["from"] == 10


def test_kinetic_words_follow_the_voice():
    t = "لا تنتظر الرغبة، ابدأ وستأتي الرغبة بعدك"; b, f = _go({"type": "kinetic", "text": t, "key": ["ابدأ"], "narration": t}); q = f[0]
    assert len(q["cues"]) == len(t.split()) and q["cues"] == sorted(q["cues"]) and q["hot"] == [3] and q["noCaptions"]
    assert not _go({"type": "kinetic", "text": "جملة أخرى تماماً هنا", "narration": "كلام مختلف عنها كلياً"})[1][0].get("noCaptions")
    assert board.clean({"title": "ت", "scenes": [{"type": "kinetic", "narration": "ابدأ الآن"}]})[0]["scenes"][0]["text"] == "ابدأ الآن"


@pytest.mark.parametrize("k", list(director.KITS))
def test_kits_reach_the_writer(k):
    br = {"kit": k, "topic": "فكرة", "style": ""}; M = director.modes(br); g = director.mode_guides(br); assert all(m in M for m in director.KITS[k][2]) and (director.KITS[k][0] in g) and all(director.guide(m) for m in director.KITS[k][2])
    assert director.stick(br) == (k == "stick") and director.kit({}) is None and director.kit({"kit": "x"}) is None
