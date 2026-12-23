"""3.0.0: كرتون التاريخ، لوحة الأدلة، بطاقة الفكرة، مدقق الكتابة، وأدلة المواضيع."""
import io, pathlib, sys
import pytest
from PIL import Image
from studio import board, config, director, letters, memory, publish, render, voice
sys.path.insert(0, str(pathlib.Path(__file__).parent / "history"))
from jahiz import BOARD
ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def fresh(tmp_path, monkeypatch): monkeypatch.setattr(config, "DATA", tmp_path); yield
def film(b, asp="9:16", **k):
    b, _ = board.clean(b); return b, board.compile(b, [dict(zip(("words", "dur"), voice.silent(s["narration"])), file=None) for s in b["scenes"]], aspect=asp, brand={"name": "ألف قصة وفكرة"}, **k)[0]


def test_history_film(tmp_path):
    """القصة كلها تُرسم: كل لقطة قصيرة، والمتكلم يظهر، ولا وجه ولا كلمة مقصوصة، والخطوات مسموعة."""
    for asp in ("9:16", "16:9"):
        b, f = film(BOARD, asp); assert f["engine"] == "history" and not [x for x in board.review(b) if "حوار" in x]
        with render.Stage(f, tmp_path) as st:
            P = st.pg.evaluate("histProbe()"); assert {p["set"] for p in P} >= {"souq", "hall", "sea"} and max(p["b"] - p["a"] for p in P) < 6
            assert sum(p["slip"] is not None for p in P) >= 5 and not [p for p in P if p["cut"] and p["cam"] != "follow"] and st.steps()
            for s in b["scenes"]:
                if s["speaker"] != "narrator": assert all(0 < h[0] < 1 and 0 < h[1] < .75 for p in P if p["slip"] for k, h in p["heads"].items() if k in (p["on"] or []))
            assert letters.audit(st, f) == [] and st.probe() == [None] * len(f["scenes"])
            im = Image.open(io.BytesIO(st.shot(5))); assert im.size == (f["w"], f["h"]) and not st.errors


def test_history_pictures_differ_by_time(tmp_path):
    got = []
    for tm in ("day", "night"):
        _, f = film({**BOARD, "scenes": [{**BOARD["scenes"][2], "set": {"name": "city", "time": tm}}]}, end=False)
        with render.Stage(f, tmp_path) as st: got.append(Image.open(io.BytesIO(st.shot(1))).convert("L").resize((1, 1)).getpixel((0, 0)))
    assert got[0] > got[1] + 40


def test_history_is_human_and_has_thumbs(tmp_path):
    b, fx = board.clean({"title": "x", "style": "history", "characters": [{"id": "a", "name": "قطة", "look": {"kind": "cat"}}], "scenes": [{"type": "story", "narration": "مشت", "actors": [{"id": "a"}]}]})
    assert b["characters"][0]["look"]["kind"] == "human" and any("البشر" in x for x in fx)
    b, f = film(BOARD); assert len(publish.thumbs(f, b, tmp_path, ["حبس نفسه مع الكتب"], 6)) == 2


def test_places_do_not_repeat(tmp_path):
    """القصر ليس المكتبة، وبلدة النهر ليست بغداد. ومدقق الصورة لا يقترح إعادة توليد صورة مرسومة بالكود."""
    from studio import review
    got = {}
    for p in ("city", "village", "palace", "library", "room"):
        _, f = film({**BOARD, "scenes": [{"type": "story", "narration": "هنا", "set": {"name": p, "time": "day"}, "actors": []}]}, end=False)
        with render.Stage(f, tmp_path) as st: got[p] = list(Image.open(io.BytesIO(st.shot(1))).convert("L").resize((24, 40)).tobytes()); assert not st.errors
    d = lambda a, b: sum(abs(x - y) for x, y in zip(got[a], got[b])) / 960; assert d("city", "village") > 12 and d("palace", "library") > 12 and d("room", "library") > 8
    src = (ROOT / "studio/review.py").read_text("utf8"); assert "لا تقترح redraw" in src and "history" in board.PLAIN


def test_evidence_and_hero(tmp_path):
    b, f = film({"title": "x", "style": "documentary", "scenes": [
        {"type": "evidence", "text": "أين الخاتم؟", "narration": "غرفة مقفلة من الداخل. مفتاح تحت السجادة. رسالة بلا توقيع.", "items": [{"kind": "photo", "text": "غرفة مقفلة", "prop": "lock"}, {"kind": "zzz", "text": "مفتاح تحت السجادة", "prop": "key"}, {"kind": "paper", "text": "رسالة بلا توقيع", "mark": True}]},
        {"type": "hero", "narration": "السهر عدوك. والنوم صديقك.", "items": [{"text": "السهر", "mood": "bad", "prop": "phone"}, {"text": "النوم", "mood": "good", "prop": "bed"}]}, {"type": "hero", "narration": "انتهى", "items": []}]})
    c = f["scenes"][0]["cues"]; assert len(c) == 3 and c[1] - c[0] > 1 and b["scenes"][0]["items"][1]["kind"] == "photo" and b["scenes"][2]["type"] == "title"
    with render.Stage(f, tmp_path) as st:
        for t in (1, 3, f["scenes"][0]["dur"] - .4, f["scenes"][1]["start"] + 1): assert len(st.shot(t)) > 5000
        assert not st.errors and letters.audit(st, f) == []


def test_drawing_helpers_survive_new_files():
    """ملف رسم جديد لا يمحو أداة في ملف آخر: evidence.js كله داخل دالة مغلقة."""
    s = (ROOT / "engine/evidence.js").read_text("utf8"); assert s.split("*/", 1)[1].strip().startswith("(()=>{") and s.strip().endswith("})();")


def test_text_auditor_finds_and_mends(tmp_path):
    L = "الكلمات الطويلة جداً مثل والاستراتيجيات فاستخدمناها تملأ السطر كله وتفيض عنه أحياناً"
    b = {"title": "x", "scenes": [{"type": "list", "text": L, "items": [L] * 6, "narration": "هذا نص يقوله الراوي بهدوء"}, {"type": "compare", "text": L, "right": {"title": L, "text": L}, "left": {"title": L, "text": L}, "narration": "ثم يكمل"}]}
    n = []
    for _ in range(4):
        c, f = film(b, "9:16", quality=540)
        with render.Stage(f, tmp_path) as st: A = letters.audit(st, f)
        n.append(len(A)); b, ok = letters.mend(c, A)
        if not ok: break
    assert n[0] and n[-1] == 0 and [s["narration"] for s in b["scenes"]] == ["هذا نص يقوله الراوي بهدوء", "ثم يكمل"]
    assert letters.short("ذهب الرجل إلى السوق", 3) == "ذهب الرجل" and all(k in memory.CODES for k in ("textout", "textover", "textcut", "texttiny"))


def test_topic_guides():
    q = lambda t, **k: director.modes({"topic": t, **k})
    assert q("لغز اختفاء الطائرة") == ["evidence"] and q("كيف تنام أسرع") == ["explainer"] and q("تذكير عن الصبر") == ["reminder"] and q("قصة قطة تسرق السمك") == []
    assert "history" in q("كرتون التاريخ عن ابن بطوطة") and "history" in q("ابن بطوطة", style="history") and "history" not in q("كرتون التاريخ", style="anime")
    assert all(len(director.guide(m)) > 300 for m in director.MODES) and "ممنوع" in director.mode_guides({"topic": "x", "style": "history"})
    b, _ = board.clean({"title": "x", "scenes": [{"type": "hero", "narration": "كلام آخر", "items": [{"text": "النوم"}]}] * 2}); r = " ".join(board.review(b)); assert "متتالية" in r and "لا يذكرها الراوي" in r


def test_history_engine_is_built_and_licensed():
    """الملف المبني مرفوع مع رخصة مصدره، فلا يحتاج الخادم أداة بناء."""
    e = ROOT / "engine"; assert (e / "history.js").stat().st_size > 200_000 and (e / "Lalezar.ttf").exists() and "MIT" in (e / "history/LICENSE").read_text() and (e / "history/OFL.txt").exists() and "history/LICENSE" in (ROOT / "NOTICE.md").read_text("utf8")
