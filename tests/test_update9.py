"""3.1.0: الخريطة، والتعلّم من فيديو، ورفع المهارات دفعة واحدة، وأدلة الأفكار الجديدة."""
import io, json, pathlib, zipfile
import pytest
from studio import atlas, board, config, director, inputs, learn, letters, llm, net, render, skills, voice
ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def fresh(tmp_path, monkeypatch):
    for k in ("DATA", "SKILLS", "UPLOADS"): monkeypatch.setattr(config, k, tmp_path / k.lower() if k != "DATA" else tmp_path)
    config.SKILLS.mkdir(); config.UPLOADS.mkdir(); net.COOL.clear(); skills._CACHE.clear(); yield; net.COOL.clear()


def test_atlas_knows_places():
    f = atlas.find
    for a, i in (("العراق", "IQ"), ("عراق", "IQ"), ("الإمارات", "AE"), ("سلطنة عُمان", "OM"), ("أمريكا", "US"), ("فلسطين", "PS"), ("الكويت", "KW"), ("France", "FR"), ("SA", "SA"), ("المملكة العربية السعودية", "SA")): assert f(a)["iso"] == i, a
    for a, (x, y) in (("بغداد", (44.4, 33.3)), ("مكة", (39.8, 21.4)), ("إسطنبول", (29, 41)), ("طنجة", (-5.8, 35.8)), ("بابل", (44.4, 32.5))): g = f(a)["at"]; assert abs(g[0] - x) < .6 and abs(g[1] - y) < .6, a
    assert f("أطلنطس") is None and f("مكان قديم", 40, 30)["at"] == [40, 30] and f("خطأ", 400, 30) is None and f("خطأ", "a", None) is None and atlas.view("الوطن العربي") and atlas.view("كلام") is None


MAP = {"title": "x", "style": "cartoon", "scenes": [
    {"type": "map", "text": "رحلة ابن بطوطة", "route": True, "vehicle": "boat", "narration": "خرج من طنجة وحيداً. مرّ بمدينة القاهرة. ثم مكة.", "items": [{"place": "طنجة"}, {"place": "القاهرة"}, {"place": "مكة"}, {"place": "أطلنطس"}]},
    {"type": "map", "text": "الأكثر سكاناً", "view": "الوطن العربي", "count": True, "narration": "مصر أولاً. ثم السودان. ثم قطر.", "items": [{"place": "مصر", "value": "كثير"}, "السودان", "قطر"]}, {"type": "map", "narration": "لا شيء هنا", "items": ["كوكب بعيد"]}]}


def test_map_scene(tmp_path):
    b, fx = board.clean(MAP); assert any("أطلنطس" in x for x in fx) and len(b["scenes"][0]["items"]) == 3 and b["scenes"][2]["type"] == "title"
    again, _ = board.clean(json.loads(json.dumps(b))); assert again["scenes"][:2] == b["scenes"][:2]  # يبقى كما هو بعد كل حفظ
    V = [dict(zip(("words", "dur"), voice.silent(s["narration"])), file=None) for s in b["scenes"]]
    for asp in ("9:16", "16:9", "1:1"):
        f, _ = board.compile(b, V, aspect=asp, quality=540, brand={"name": "ألف قصة وفكرة"}); assert f["world"] and len(f["scenes"][0]["cues"]) == 3
        with render.Stage(f, tmp_path) as st:
            a, z = st.shot(.3), st.shot(f["scenes"][0]["dur"] - .3); assert a != z and not st.errors and letters.audit(st, f) == []
    assert "world" not in board.compile(board.clean({"scenes": [{"type": "title", "text": "x", "narration": "س"}]})[0], V[:1])[0]


GOOD = {"useful": True, "title": "افتتاح بالسؤال", "description": "للفيديو القصير", "when": ["نصائح", "طبخ"], "rules": ["ابدأ بالسؤال قبل الاسم", "غيّر اللقطة كل ثانيتين", "اختم بصورة البداية"], "avoid": ["لا تبدأ بالتحية"]}
def test_learn_from_youtube(monkeypatch):
    U = "https://www.youtube.com/watch?v=CEvIs9y1uog&t=3"; config.save_keys({"gemini": ""}); monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    for u in ("https://www.instagram.com/reel/x", "https://evil.com/?v=CEvIs9y1uog", "file:///etc/passwd", "https://youtube.com.evil.com/watch?v=CEvIs9y1uog"): pytest.raises(net.ApiError, learn.check, u, "")
    pytest.raises(net.ApiError, learn.check, "", ""); pytest.raises(net.ApiError, learn.check, U, "")  # بلا مفتاح
    config.save_keys({"gemini": "AIzaTESTTESTTESTTESTTESTTESTTEST"}); learn.check(U, ""); sent = []
    class R:
        def json(s): return {"candidates": [{"content": {"parts": [{"text": "ملاحظات " * 80}]}}]}
    monkeypatch.setattr(net, "call", lambda m, u, w, **k: sent.append(k["json"]) or R()); monkeypatch.setattr(llm, "ask", lambda s, u, check=None, **k: (check(GOOD), GOOD)[1])
    r = learn.run(U, "", log=lambda m: None); assert sent[0]["contents"][0]["parts"][0]["fileData"]["fileUri"].endswith("v=CEvIs9y1uog")
    m = next(x for x in skills.installed() if x["id"] == r["id"]); assert m["title"] == "افتتاح بالسؤال" and "غيّر اللقطة" in skills.read(m["id"])
    assert "غيّر اللقطة" in skills.context("board", "نصائح للمبتدئين")[0] and "غيّر اللقطة" not in skills.context("board", "قصة قطة")[0]
    monkeypatch.setattr(llm, "ask", lambda *a, **k: {"useful": False, "description": "إعلان"}); pytest.raises(net.ApiError, learn.run, U, "", "", lambda m: None)
    with pytest.raises(ValueError): learn.build({"title": "x", "rules": ["قصير"]}, "s")


def _zip(name, body):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z: z.writestr("k/SKILL.md", f"---\nname: {name}\ndescription: d\n---\n{body}")
    return b.getvalue()


def test_uploads_use_real_name_and_wait_for_topic():
    """نسختان من المهارة نفسها لا تتكرران، وكل مهارة تُقرأ لموضوعها فقط، وأوامر التثبيت لا تصل إلى المخرج."""
    skills.install_file("khaam-maps (1).zip", _zip("khaam-maps", "# map story\nplace shot camera board: the border lights on its word\n\n# install\nnpx x && npm i && brew install y --yes board shot camera")); skills.install_file("khaam-maps-2.0.4.zip", _zip("khaam-maps", "# map story\nplace shot camera board: the border lights on its word again\n\n# install\nnpx x && npm i && brew install y --yes board shot camera"))
    assert [m["id"] for m in skills.installed()] == ["khaam-maps"]
    t = skills.context("board", "خريطة دول العالم")[0]; assert "word again" in t and "brew install" not in t and "word again" not in skills.context("board", "قطة تسرق السمك")[0]


def test_new_idea_guides():
    q = lambda t: director.modes({"topic": t})
    assert "whatif" in q("ماذا لو توقفت الأرض عن الدوران") and "explainer" not in q("كيف لو اختفى النوم") and "rule" in q("مدينة فيها قانون غريب: الهاتف لا يعمل إلا بكلمة حلوة") and "evolve" in q("كيف تحول الفانوس إلى إشارة مرور")
    assert "map" in q("رحلة ابن بطوطة") and "city" in q("تاريخ بغداد") and q("قطة تسرق السمك") == [] and all(len(q(t)) <= 3 for t in ("لغز رحلة ابن بطوطة كيف تحول تاريخ بغداد ماذا لو",))
    assert all(len(director.guide(m)) > 300 for m in director.MODES)
