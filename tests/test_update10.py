"""3.2.0: البحث عن مهارات، وتقصير وقفات التسجيل، والوجه الآخر وخرافة أم حقيقة وتاريخ طريف، والصبر على ازدحام Gemini."""
import numpy as np, pytest
from studio import config, director, learn, net, skills, voice
SR = voice.SR


@pytest.fixture(autouse=True)
def fresh(tmp_path, monkeypatch):
    for k in ("DATA", "SKILLS", "UPLOADS"): monkeypatch.setattr(config, k, tmp_path / k.lower() if k != "DATA" else tmp_path)
    config.SKILLS.mkdir(); config.UPLOADS.mkdir(); net.COOL.clear(); skills._CACHE.clear(); yield; net.COOL.clear()


def test_tighten_long_pauses():
    rng = np.random.default_rng(1); say = lambda d: (np.sin(np.arange(int(d * SR)) * .05) * .4).astype("f4"); hush = lambda d: (rng.normal(0, .001, int(d * SR))).astype("f4")
    y = np.concatenate([say(1), hush(3), say(1), hush(.4), say(1)]); z, w, g = voice.tighten(y, [[0, 1], [4, 5], [5.4, 6.4]])
    assert abs(g - 2.5) < .1 and abs(len(z) / SR - 3.9) < .1 and abs(w[1][0] - 1.5) < .1 and abs(w[2][1] - 3.9) < .1 and np.abs(np.diff(z)).max() <= np.abs(np.diff(y)).max() + 1e-6
    a = int(.9 * SR); assert np.array_equal(z[:a], y[:a]) and np.allclose(z[-a:], y[-a:])  # الصوت نفسه
    s = np.concatenate([say(1), hush(.6), say(1)]); assert voice.tighten(s, [[0, 1]])[2] == 0


def test_new_guides():
    q = lambda t: director.modes({"topic": t})
    assert "twist" in q("السلحفاة والأرنب من وجهة نظر الأرنب") and "myth" in q("هل صحيح أن القراءة في الظلام تضر العين") and "myth" in q("خرافة أم حقيقة: البرق لا يضرب مرتين") and "funny" in q("أغرب حرب في التاريخ") and q("قطة تسرق السمك") == []
    assert all(len(director.guide(m)) > 300 for m in director.MODES) and all(len(q(t)) <= 3 for t in ("خرافة أم حقيقة أغرب حرب لغز رحلة كيف",))


def test_seek(monkeypatch):
    class R:
        def json(s): return {"items": [{"full_name": "a/b", "description": "x", "stargazers_count": 5, "license": None, "pushed_at": "2026-12-01T0"}, {"full_name": "c/d", "stargazers_count": 90, "license": {"spdx_id": "MIT"}}, {"full_name": "e/f", "archived": True}]}
    seen = []; monkeypatch.setattr(net, "call", lambda m, u, w, **k: seen.append(k["params"]["q"]) or R()); L = skills.seek("story topic:evil")
    assert [x["repo"] for x in L] == ["c/d", "a/b"] and L[1]["license"] == "بلا رخصة" and "topic:evil" not in seen[0]; pytest.raises(net.ApiError, skills.seek, " ")


def test_learn_waits_when_busy(monkeypatch):
    config.save_keys({"gemini": "AIzaTESTTESTTESTTESTTESTTESTTEST"}); n, log = [], []; monkeypatch.setattr(net, "nap", lambda s: n.append(s))
    class R:
        def json(s): return {"candidates": [{"content": {"parts": [{"text": "ملاحظات " * 80}]}}]}
    def call(*a, **k):
        if not n: raise net.ApiError(net.explain(503, "Gemini", '{"error": 1}'), 503)
        return R()
    monkeypatch.setattr(net, "call", call); assert learn.watch("https://youtu.be/CEvIs9y1uog", log.append) and n == [30] and not any("{" in x for x in log)


def test_report_sends_the_whole_file(monkeypatch, tmp_path):
    import base64, subprocess
    from studio import inputs
    f = tmp_path / "a.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=1080x1920:d=3", "-f", "lavfi", "-i", "sine=d=3", "-pix_fmt", "yuv420p", str(f)], check=True)
    m = inputs.add("a.mov", open(f, "rb"), 0); config.save_keys({"gemini": "AIzaTESTTESTTESTTESTTESTTESTTEST"}); sent = []
    class R:
        def json(s): return {"candidates": [{"content": {"parts": [{"text": "تقرير " * 90}]}}]}
    monkeypatch.setattr(net, "call", lambda *a, **k: sent.append(k["json"]) or R()); r = learn.report("", m["id"], lambda x: None); d = sent[0]["contents"][0]["parts"]
    assert base64.b64decode(d[0]["inlineData"]["data"])[4:8] == b"ftyp" and "بالتوقيت" in d[1]["text"] and "mediaResolution" not in sent[0]["generationConfig"] and "قياسات" in r["text"]
    assert learn.packed({"dur": 2000, "path": str(f)}) is None; r = learn.report("https://youtu.be/CEvIs9y1uog", "", lambda x: None); assert sent[-1]["generationConfig"]["mediaResolution"].endswith("LOW") and r["source"].startswith("https")
