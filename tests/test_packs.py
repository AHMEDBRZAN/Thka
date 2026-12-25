import io, wave, zipfile
import numpy as np
import pytest
from studio import audio, board, config, match, packs, sounds, voice
from studio.net import ApiError


def _wav(f=440, d=.6, g=.3):
    b = io.BytesIO(); w = wave.open(b, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); t = np.arange(int(48000 * d)) / 48000
    w.writeframes((np.repeat(np.sin(6.283 * f * t) * g, 2) * 32767).astype("<i2").tobytes()); w.close(); return b.getvalue()


def _zip(**f):
    b = io.BytesIO(); z = zipfile.ZipFile(b, "w"); [z.writestr(k.replace("__", "/"), v) for k, v in f.items()]; z.close(); return b.getvalue()


@pytest.fixture
def pack(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path); b = io.BytesIO(); z = zipfile.ZipFile(b, "w")
    z.writestr("My Pack/2-Impacts/17-glass-smash.wav", _wav(g=.02)); z.writestr("My Pack\\6-Textures\\41-gear.wav", _wav(300)); z.writestr("a/../../evil-stone.wav", _wav(90)); z.writestr("__MACOSX/a.wav", b"x"); z.writestr("broken.wav", b"no"); z.writestr("run.py", "x"); z.close()
    return packs.install("My_Pack.zip", b.getvalue())


def test_install_is_off_and_safe(pack, tmp_path):
    assert pack["id"] == "my-pack" and not pack["on"] and [x["name"] for x in pack["items"]] == ["glass smash", "gear"] and pack["missed"] == 1
    assert {p.suffix for p in tmp_path.rglob("*") if p.is_file()} == {".wav", ".json"} and not (tmp_path.parent / "evil-stone.wav").exists()
    x = packs.decode(packs.path("my-pack", pack["items"][0]["f"])); assert .2 < np.abs(x).max() <= .82  # الخافت صار مسموعاً
    with pytest.raises(ApiError): packs.install("a.zip", b"not zip")
    with pytest.raises(ApiError): packs.path("../x", 1)


def test_only_used_after_owner_confirms(pack):
    k = sounds.Kit(lambda m: None); k.off = True; assert k.hit("glass") is None and not k.credits
    with pytest.raises(ApiError): packs.toggle("my-pack", True)
    packs.toggle("my-pack", True, rights=True); k = sounds.Kit(lambda m: None); k.off = True
    assert k.hit("glass") is not None and k.hit("gear") is not None and k.hit("", "gear turning") is None and k.hit("", "glass smash") is not None and len(k.credits) == 3
    assert k.hit("knock") is None; packs.toggle("my-pack", False); assert packs.find("glass") is None


def test_new_sounds_have_a_fallback():
    for n in "glass gear stone paper shutter marker glitch shimmer".split():
        x = audio._sfx(n, np.random.default_rng(1)); assert n in audio.SFX and .02 < np.abs(x).max() <= 1.2 and abs(x[-1]) < .05, n


def _b(*S): return board.clean({"title": "ت", "characters": [{"id": "a", "name": "سالم"}], "scenes": list(S)})[0]


def test_overlays_follow_the_text():
    st = lambda t, **k: {"type": "story", "narration": t, "set": {"name": "room"}, "actors": [{"id": "a"}], "props": [{"name": "clock"}], **k}
    b = _b(st("نظر سالم إلى الساعة طويلاً", circle={"on": "الساعة", "target": "clock"}, ticker={"text": "شيء"}), st("توقف كل شيء فجأة", freeze={"on": "فجأة", "text": "هنا"}), st("ثم مشى سالم", freeze={"text": "هنا"}), st("وصل الخبر إلى الناس", ticker={"text": "عاد سالم"}), {"type": "phone", "items": [{"sub": "أمي", "text": "أين أنت؟"}], "narration": "وصلته رسالة من أمه"})
    b, _ = match.fit(b)[:2]; S = b["scenes"]
    assert S[0]["circle"]["prop"] == "clock" and "ticker" not in S[0] and "freeze" in S[1] and "freeze" not in S[2] and S[3]["ticker"]["tag"] == "خبر" and S[4]["type"] == "phone"
    f, _ = board.compile(b, [dict(zip(("words", "dur"), voice.silent(s["narration"]))) for s in S]); q = f["scenes"]
    assert q[0]["camera"][-1]["prop"] == "clock" and q[0]["camera"][-1]["a"] < q[0]["circle"]["a"] <= q[0]["dur"] - 1.49 and any(x["name"] == "shutter" for x in q[1]["sfx"]) and len(q[4]["cues"]) == 1
    old = match.fit(_b({"type": "phone", "items": [{"text": "تعال"}], "narration": "أرسل السلطان رسالة إلى الوزير"}))[0]; assert old["scenes"][0]["type"] == "list"


def test_woman_is_not_a_mirror():
    t = lambda x: [o[0] for o in match.things({"narration": x})]; assert t("دخلت المرأة البيت") == [] and t("وقف أمام المرآة") == ["mirror"]


def test_enter_does_not_cross_others():
    b = board.clean({"title": "ت", "characters": [{"id": "a"}, {"id": "b"}], "scenes": [{"type": "story", "narration": "دخلت ليلى مسرعة", "set": {"name": "room"}, "actors": [{"id": "a", "x": 25}, {"id": "b", "x": 72, "actions": [{"do": "enter", "from": "left"}]}]}]})[0]
    assert next(z for z in match.fit(b)[0]["scenes"][0]["actors"][1]["actions"] if z["do"] == "enter")["from"] == "right"
