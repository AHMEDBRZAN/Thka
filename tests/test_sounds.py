"""الأصوات الحقيقية، والتشكيل المتفق عليه، وإضافات ‎.plugin."""
import io, zipfile
import numpy as np
import pytest
from studio import audio, board, config, council, director, memory, net, skills, sounds
from studio.voice import SR


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    import shutil; shutil.rmtree(config.DATA / "sounds", ignore_errors=True); [net.COOL.ok("sound:" + k) for k in ("openverse", "commons")]; monkeypatch.setattr(sounds, "commons", lambda q: []); sounds.commons.__name__ = "commons"; monkeypatch.setattr(sounds, "hear", lambda *a: None); yield


ROW = lambda **k: {"title": "Door knock", "license": "cc0", "duration": 2000, "url": "https://x.org/a.mp3", "creator": "me", "foreign_landing_url": "https://freesound.org/1", **k}
def web(monkeypatch, rows, wave=None):
    calls = []
    class R:
        def json(self): return {"results": rows}
    monkeypatch.setattr(sounds.net, "call", lambda *a, **k: calls.append(k["params"]) or R()); monkeypatch.setattr(sounds.net, "download", lambda *a, **k: b"mp3")
    y = wave if wave is not None else np.concatenate([np.zeros(SR), np.sin(np.arange(SR) * .05) * .3]).astype("f4"); real = sounds.decode
    monkeypatch.setattr(sounds, "decode", lambda p: y if str(p).endswith(".in") else real(p)); return calls


def test_only_free_and_named(monkeypatch):
    web(monkeypatch, [ROW(license="by"), ROW(title="Knock music loop"), ROW(title="Rain"), ROW(duration=90000), ROW(mature=True), ROW(title="Knock 3")])
    assert [x["title"] for x in sounds.search("door knock", "knock", False)] == ["Knock 3"]


def test_downloaded_once_and_silence_cut(monkeypatch):
    calls = web(monkeypatch, [ROW()]); x, m = sounds.get("door knock"); assert calls[0]["license"] == "cc0,pdm" and np.argmax(np.abs(x) > .3) < SR * .1 and m["license"] == "CC0"
    sounds.get("door knock"); assert len(calls) == 1


def test_not_found_is_not_asked_again(monkeypatch):
    calls = web(monkeypatch, []); assert sounds.get("dragon sneeze") is None and sounds.get("dragon sneeze") is None and len(calls) == 1


def test_wrong_sound_refused(monkeypatch):
    web(monkeypatch, [ROW(), ROW(title="Knock two", foreign_landing_url="https://freesound.org/2")]); L = iter([False, True]); monkeypatch.setattr(sounds, "hear", lambda *a: next(L)); assert "freesound.org/2" in sounds.get("door knock")[1]["source"]


def test_site_down_keeps_made_sounds(monkeypatch):
    n = []
    def down(*a, **k): n.append(1); raise net.ApiError("x")
    monkeypatch.setattr(sounds.net, "call", down); k = sounds.Kit(lambda m: None); assert k.hit("knock") is None and k.hit("door") is None and k.bed("rain", 2) is None and len(n) == 1


def test_switch_off(monkeypatch):
    calls = web(monkeypatch, [ROW()]); config.save_settings({"sound": {"real": False}})
    try: assert sounds.Kit().hit("knock") is None and not calls
    finally: config.save_settings({"sound": {"real": True}})


def test_bed_loops_without_a_click(monkeypatch):
    rng = np.random.default_rng(1); web(monkeypatch, [ROW(title="Rain", duration=30000)], (rng.normal(size=SR * 30) * .1).astype("f4")); x = sounds.Kit().bed("rain", 60); assert len(x) == SR * 60 and .02 < np.sqrt((x ** 2).mean()) < .06


def test_mix_uses_it_and_credits(monkeypatch, tmp_path):
    web(monkeypatch, [ROW()]); s = {"type": "title", "start": 0, "dur": 3, "sfx": [{"name": "knock", "a": .5}, {"name": "", "find": "horse gallop", "a": 1}]}; r = audio.mix({"dur": 3, "scenes": [s]}, [], tmp_path / "a.m4a", mood="none"); assert (tmp_path / "a.m4a").exists() and len(r["sounds"]) == 1


def test_board_keeps_find():
    b, _ = board.clean({"title": "t", "scenes": [{"type": "story", "narration": "ركض الحصان بعيدا", "sfx": [{"find": "Horse Gallop!", "on": "الحصان"}, {"name": "؟"}]}]}); assert b["scenes"][0]["sfx"][0]["find"] == "horse gallop" and len(b["scenes"][0]["sfx"]) == 1


def test_marks_need_two_brains(monkeypatch):
    b = {"scenes": [{"narration": "كان ملك المدينة يحب علم النجوم"}]}
    A = {"words": [{"s": 1, "w": "ملِك"}, {"s": 1, "w": "عِلم"}]}; B = {"words": [{"s": 1, "w": "مَلِك"}, {"s": 1, "w": "عَلَم"}, {"s": 1, "w": "المَدِينَة"}, {"s": 1, "w": "قَمر"}]}
    monkeypatch.setattr(council, "_poll", lambda q, ok, *a, **k: [ok(A), ok(B)]); assert director.mark(b, {}, lambda m: None)
    s = b["scenes"][0]; w = director.marked(s); assert list(w.values()) == ["مَلِك"] and memory.voiced(s["narration"], w) == "كان مَلِك المدينة يحب علم النجوم" and s["narration"] == "كان ملك المدينة يحب علم النجوم"
    assert not director.mark(b, {}, print); s["narration"] = "نص جديد"; assert director.marked(s) is None


def test_one_brain_is_not_enough(monkeypatch):
    b = {"scenes": [{"narration": "كان ملك"}]}; monkeypatch.setattr(council, "_poll", lambda q, ok, *a, **k: [ok({"words": [{"s": 1, "w": "مَلِك"}]})]); assert not director.mark(b, {}, print) and director.marked(b["scenes"][0]) is None


def test_plugin_file():
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as f: f.writestr("skills/docu/SKILL.md", "---\nname: my-docu\ndescription: وثائقي\n---\nنص"); f.writestr("README.md", "x")
    m = skills.install_file("My-Docu-1.plugin", z.getvalue()); assert m["id"] == "my-docu"; skills.remove("my-docu")


def test_second_source_when_first_is_full(monkeypatch):
    web(monkeypatch, [ROW()]); n = []
    def full(*a, **k): n.append(1); raise net.ApiError("حد", 429)
    monkeypatch.setattr(sounds.net, "call", full); c = lambda q: [ROW(title="Knock wiki")]; c.__name__ = "commons"; monkeypatch.setattr(sounds, "commons", c)
    assert "wiki" in sounds.get("door knock")[1]["source"]; sounds.get("knock knock"); assert len(n) == 1  # لا يُسأل المشغول مرة ثانية


def test_wikimedia_licences(monkeypatch):
    import importlib; f = importlib.reload(sounds).commons
    P = {str(i): {"index": i, "title": f"File:Rain_{i}.ogg", "imageinfo": [{"url": "https://upload.wikimedia.org/a.ogg", "duration": 30, "extmetadata": {"LicenseShortName": {"value": l}}}]} for i, l in enumerate(["CC BY-SA 4.0", "Public domain", "CC0"])}
    class R:
        def json(self): return {"query": {"pages": P}}
    monkeypatch.setattr(sounds.net, "call", lambda *a, **k: R()); assert [x["title"] for x in sounds.good(f("rain"), "rain", True)] == ["Rain 1", "Rain 2"]


def test_joined_reading(): assert director._join("ملِك", "مَلك") == "مَلِك" and director._join("عِلم", "عَلم") is None and director._join("كَتب", "كِتاب") is None


def test_soft_sounds_are_clean_and_climb():
    import numpy as np
    from studio import audio
    for n in audio.TONAL:
        x = audio.soft(n, 0, "epic", 7); assert np.isfinite(x).all() and .1 < np.abs(x).max() <= 1.2 and np.abs(x[-200:]).max() < .05, n
    pk = lambda x: np.argmax(np.abs(np.fft.rfft(x, 96000)))
    assert pk(audio.soft("pop", 3, "happy", 7)) > pk(audio.soft("pop", 0, "happy", 7))
