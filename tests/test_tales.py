"""القصص الكاملة، الأجزاء، وصوت لكل شخصية."""
import json, pathlib
import numpy as np, pytest
from studio import audio, board, config, director, llm, net, pipeline as pl, tales, voice, voices


@pytest.fixture(autouse=True)
def fresh(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path); monkeypatch.setattr(config, "PROJECTS", tmp_path / "projects"); config.PROJECTS.mkdir(); net.COOL.clear(); yield; net.COOL.clear()


def test_every_tale_is_whole():
    T = tales.every(); assert len(T) == 13 and sum(len(t["parts"]) for t in T.values()) == 19
    for t in T.values():
        assert t["style"] in board.STYLES and t["music"] in audio.MOODS and t["lesson"] and t["from"] and t["about"]; N = len(t["parts"])
        for k, p in enumerate(t["parts"]):
            b, bad = tales.build(t, k); assert not bad, (t["id"], k, bad); L = [l for l in p["lines"] if "say" in l]
            assert [s["narration"] for s in b["scenes"]] == [l["say"] for l in L] and b["matched"] == 5 and not [x for x in board.review(b) if "حركة" not in x], board.review(b)
            assert sum(s["speaker"] != "narrator" for s in b["scenes"]) >= 3, (t["id"], k)
            tail = " ".join(l["say"] for l in L[-2:]); assert ("الجزء" in tail) == (k + 1 < N), (t["id"], k)
            place = None; want = []
            for l in p["lines"]:
                if "set" in l: place = l["set"]
                else: want.append(place)
            assert [s["set"]["name"] for s in b["scenes"] if s["type"] == "story"] == [w for w, s in zip(want, b["scenes"]) if s["type"] == "story"]


def test_each_character_has_own_voice():
    assert len(voices.EDGE) == 32 and voices.narrator("edge") == "ar-IQ-BasselNeural"
    for t in tales.every().values():
        C = tales.build(t, 0)[0]["characters"]
        for e in ("edge", "gemini", "orpheus"):
            n = voices.narrator(e); w = voices.cast(e, C, n); q = voices.tints(w, n, C); own = [(w[c["id"]], q[c["id"]]) for c in C if not c.get("voiceAs")]; assert len(set(own + [(n, 0)])) == len(own) + 1, (t["id"], e, own)
            for c in C:
                assert voices.table(e)[w[c["id"]]][0] == c["voice"]
                if c.get("voiceAs"): assert w[c["id"]] == w[c["voiceAs"]]
    c = tales.build(tales.every()["dream"], 0)[0]["characters"]; assert voices.cast("edge", c, "ar-IQ-BasselNeural")["noor"] == "ar-IQ-RanaNeural"
    assert voices.pace("+0%", "sad") == "-8%" and voices.pace("+10%", "scared") == "+18%"


def test_edge_takes_over_with_all_voices(monkeypatch, tmp_path):
    """انتهى حد Gemini: الفيديو كله بأصوات Edge، ولكل شخصية صوتها."""
    config.save_keys({"gemini": "g" * 20}); net.COOL.fail("tts:gemini", net.ApiError("x", 429)); used = []
    def fake(text, name, rate="+0%", pitch="+0Hz"): used.append((name, rate)); t = np.arange(voice.SR) / voice.SR; return (.4 * np.sin(1200 * t)).astype(np.float32), []
    monkeypatch.setattr(voice, "edge", fake); b = tales.build(tales.every()["dream"], 0)[0]; log = []
    V = voice.film([{"text": s["narration"], "speaker": s["speaker"], "emotion": "sad"} for s in b["scenes"]], tmp_path, chars=b["characters"], log=log.append)
    assert {v["engine"] for v in V} == {"edge"} and len({v["voice"] for v in V}) == len({s["speaker"] for s in b["scenes"]}) == 5 and any("نور" in x and "رنا" in x for x in log) and ("ar-IQ-RanaNeural", "-8%") in used


def test_tune_keeps_length():
    t = np.arange(voice.SR) / voice.SR; x = (.4 * np.sin(2 * np.pi * 220 * t)).astype(np.float32); y = voice.tune(x, 3); f = np.abs(np.fft.rfft(y)); assert abs(len(y) / len(x) - 1) < .05 and abs(f.argmax() * voice.SR / len(y) - 220 * 2 ** .25) < 6


def test_dialogue_and_split():
    L, C = director.dialogue("عاد الأب متعباً.\nنور: أين كنت يا أبي؟\nسعد: في السوق. لا تخافي.\nالراوي: ثم نام."); assert [l["speaker"] for l in L] == ["narrator", "c1", "c2", "c2", "narrator"] and [c["voice"] for c in C] == ["f", "m"]
    b = board.clean({"characters": [{"id": "c1", "name": "نور", "voice": "f"}, {"id": "c2", "name": "سعد"}], "scenes": [{"type": "story", "narration": "عاد الأب متعباً. أين كنت يا أبي؟", "speaker": "narrator", "set": {"name": "room"}, "actors": [{"id": "c2", "x": 20, "actions": [{"do": "walk", "to": 60, "on": "عاد"}]}]}, {"type": "story", "narration": "في السوق. لا تخافي. ثم نام.", "set": {"name": "room"}, "actors": [{"id": "c2", "x": 60}]}]})[0]
    s = director.voices_of(b, L)["scenes"]; assert [(x["speaker"], x["narration"]) for x in s] == [("narrator", "عاد الأب متعباً."), ("c1", "أين كنت يا أبي؟"), ("c2", "في السوق. لا تخافي."), ("narrator", "ثم نام.")]
    assert "c1" in {a["id"] for a in s[1]["actors"]} and s[1]["actors"][0]["x"] == 60 and len({x["sid"] for x in s}) == 4
    o = director.offline({"script": "عاد الأب متعباً إلى البيت.\nنور: أين كنت يا أبي طوال هذا اليوم؟\nسعد: كنت في السوق أبحث عن عمل.", "style": "cartoon"}); assert {x["speaker"] for x in o["scenes"]} == {"narrator", "c1", "c2"}


def test_tale_and_next_part():
    p = pl.tale({"tale": {"id": "dream", "n": 1}, "aspect": "9:16"}); assert p["status"] == "review" and p["brief"]["tale"]["next"] and p["board"]["previewed"]
    q = pl.next_part(p["id"]); r = pl.next_part(q["id"]); assert r["brief"]["tale"]["n"] == 3 and not r["brief"]["tale"]["next"] and [c["id"] for c in r["board"]["characters"]] == [c["id"] for c in p["board"]["characters"]]
    with pytest.raises(net.ApiError): pl.next_part(r["id"])
    with pytest.raises(net.ApiError): pl.tale({"tale": {"id": "../x"}})
    pl.patch(p["id"], board={**p["board"], "scenes": p["board"]["scenes"][:2]}); assert len(pl.go(p["id"], "plan")["board"]["scenes"]) == 19
    with pytest.raises(net.ApiError): pl.SAGA("../../x")


def test_own_idea_in_parts(monkeypatch):
    """فكرة من عندك في جزأين: الخطة أولاً، ثم كل جزء بالشخصيات نفسها وبعلم ما سبق."""
    asked = []; plot = {k: "وصف واضح كامل" for k in director.PLOT}
    def ask(sy, us, **k):
        asked.append(us)
        if "needs_facts" in us: j = {"needs_facts": False}
        elif "ثلاث أفكار" in us: j = {"concepts": [{"title": "الباب", "hook": "باب", **plot}, {"title": "النهر", "hook": "نهر", **plot}], "best": 0}
        elif "قسّم هذه القصة" in us: j = {"characters": [{"id": "a", "name": "نور"}], "parts": [{"title": "البداية", "beats": ["أ", "ب", "ج"], "end": "ن", "cliff": "من طرق الباب؟"}, {"title": "النهاية", "beats": ["أ", "ب", "ج"], "end": "ن"}]}
        else: j = {"title": "الباب", "characters": [{"id": "a", "name": "نور", "voice": "f"}], "lines": [{"speaker": "narrator" if i % 2 else "a", "say": f"هذه جملة طويلة من القصة رقم {i} فيها حدث واضح"} for i in range(16)]}
        return (k["check"](j) if k.get("check") else None) or j
    monkeypatch.setattr(llm, "ask", ask); monkeypatch.setattr(llm, "available", lambda *a: ["x"]); monkeypatch.setattr(director, "storyboard", lambda br, con, scr, m, log, t=None: {**board.clean({"title": "x", "characters": [{"id": "a", "name": "نور", "voice": "f"}], "scenes": [{"narration": x["say"], "speaker": x["speaker"], "actors": [{"id": "a"}]} for x in scr["lines"]]})[0], "matched": 4}); monkeypatch.setattr(director, "pack", lambda *a: {"titles": ["ا"]})
    import queue; monkeypatch.setattr(pl, "Q", queue.Queue())  # عامل من اختبار آخر لا يخطف المشروع
    p = pl.create({"topic": "باب يطرق كل ليلة", "parts": 2, "seconds": 40}); pl.Job(p["id"]).plan(); p = pl.load(p["id"]); assert p["status"] == "review" and "الجزء 1: البداية" in p["title"] and p["brief"]["saga"]["next"] == "النهاية" and "_saga" not in p["brief"]
    q = pl.next_part(p["id"]); assert q["brief"]["saga"]["n"] == 2; asked.clear(); pl.Job(q["id"]).plan(); q = pl.load(q["id"]); assert "الجزء 2: النهاية" in q["title"] and "نص الجزء السابق" in asked[0] and q["board"]["characters"][0] == p["board"]["characters"][0] and not any("ثلاث أفكار" in x for x in asked)


def test_story_routes():
    from studio import server
    c = server.app.test_client(); H = {"Origin": "http://localhost", "Host": "localhost"}; L = c.get("/api/stories", headers=H).get_json(); assert len(L) == 13 and L[0]["parts"][0]["text"][3][0] == "نور"


def test_crash_resumes_alone(monkeypatch):
    """انهيار المتصفح لا يوقف الفيديو: يعود إلى الطابور، وبعد ثلاث مرات يظهر الخطأ."""
    p = pl.tale({"tale": {"id": "juha"}}); n = []; monkeypatch.setattr(pl.time, "sleep", lambda s: None)
    class Stop(BaseException): pass
    def make(self): n.append(1); raise RuntimeError("Page.evaluate: Target crashed")
    monkeypatch.setattr(pl.Job, "make", make)
    while not pl.Q.empty(): pl.Q.get()
    pl.go(p["id"]); real = pl.Q.get
    def get():
        if pl.Q.empty(): raise Stop()
        return real()
    monkeypatch.setattr(pl.Q, "get", get)
    with pytest.raises(Stop): pl.worker()
    q = pl.load(p["id"]); assert len(n) == 4 and q["status"] == "error" and "crashed" in q["error"]


def test_name_part_is_not_the_person():
    from studio import match
    C = [{"id": "dream", "name": "شيخ الحلم"}, {"id": "salem", "name": "العم سالم"}]
    assert match.cast_in({"narration": "فهل كان الحلم كذبة؟"}, C) == []
    assert match.cast_in({"narration": "وقف سالم أمام الشيخ"}, C) == ["dream", "salem"]


def test_parts_of_one_story_are_not_repetition(monkeypatch):
    from studio import channel, match, tales
    T = tales.every()["dream"]; a, _ = tales.build(T, 0); b, _ = tales.build(T, 1)
    a["title"] = "كنز الحلم — الجزء 1: أ"; b["title"] = "كنز الحلم — الجزء 2: ب"
    monkeypatch.setattr(channel, "memory", lambda: {"episodes": [{"id": "x", "title": a["title"], "sig": list(channel.sig(a))}]})
    assert channel.similarity(b, "y")[0] == 0 and match.gaps(b) == []


def test_parts_share_their_places(tmp_path, monkeypatch):
    """البيت في الجزء الثالث هو بيت الجزء الأول، حتى لو انتهت حصة الصور."""
    from studio import config, images, pipeline as pl
    monkeypatch.setattr(config, "PROJECTS", tmp_path); monkeypatch.setattr(config, "key", lambda n: "x"); N = []
    def fake(pr, f, **k): N.append(pr); f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(b"jpg"); return {"source": "s", "license": "l"}
    monkeypatch.setattr(images, "get", fake); monkeypatch.setattr(images, "look", lambda *a: True)
    def art(n):
        p = pl.tale({"tale": {"id": "dream", "n": n}}); w = tmp_path / p["id"] / "work"; w.mkdir(exist_ok=True)
        return p, pl.Job(p["id"]).art(p["board"], p["brief"], [{"dur": 3, "words": []}] * 40, w, config.settings(), 1080, 1920, {})
    p1, (im, _) = art(1); assert len(im) == len(p1["board"]["scenes"]); a = len(N); assert a == 4
    monkeypatch.setattr(images, "get", lambda *a, **k: N.append(1))
    p3, (im, _) = art(3); S = p3["board"]["scenes"]
    assert {(s["set"]["name"], s["set"]["time"]) for i, s in enumerate(S) if i in im} >= {("village", "dusk"), ("village", "night"), ("desert", "day")}
