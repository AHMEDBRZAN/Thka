import io, json, pathlib
import pytest
from studio import board, council, director, letters, llm, match, playbook, review, voice, config, net

L = lambda say, **k: {"type": "story", "narration": say, "set": {"name": "palace", "time": "day"}, **k}
C = [{"id": "A", "name": "أنتي", "voice": "f"}, {"id": "P", "name": "الأمير", "voice": "m"}]


@pytest.fixture(autouse=True)
def fresh(tmp_path, monkeypatch): monkeypatch.setattr(playbook, "FILE", lambda: tmp_path / "pb.json")


def fit(*S, C=C): return match.fit(board.clean({"title": "ت", "characters": json.loads(json.dumps(C)), "scenes": list(S)})[0])


def test_every_rule_teaches_detection_and_repair():
    R = playbook.born()["rules"]; assert len(R) >= 20 and len({r["id"] for r in R}) == len(R)
    for r in R: assert r["sign"] and r["proof"] and r["fix"] and r["not"] and set(r["who"]) <= set(review.WHO) and all(u.startswith("https://") for u in r["src"]), r["id"]
    assert all(playbook.rules(w) for w in review.WHO)


def test_a_false_alarm_becomes_a_lesson():
    for i in range(5): playbook.mark("textover", False, f"أسطر متباعدة {i}")
    t = playbook.rules("picture"); assert "إنذار خاطئ سابق: أسطر متباعدة 4" in t and "أخطأتَ في هذا البند كثيراً" in t and playbook.trust("textover") < .4
    assert playbook.trust("ghost") > .6; playbook.mark("nothing", True); assert set(playbook.book()) == {"textover"}


def test_measured_denial_drops_the_claim_and_teaches(monkeypatch):
    b = board.number(board.clean({"title": "ت", "scenes": [L("كلام")]})[0]); f = {"scenes": [{"sid": "s1", "start": 0, "dur": 4}], "motion": {"left": []}}; monkeypatch.setattr(council, "confirm", lambda *a, **k: [])
    x = {**review.item("picture", b, {"scenes": f["scenes"], "dur": 4}, 1, "النص متداخل", "أصلحه"), "rule": "textover", "seen": "ابدأ", "where": "أسفل"}; q = lambda f, r="textover": review.agreed("picture", [{**x, "rule": r}], b, f, [1], "", print)
    assert q(f) == [] and playbook.book()["textover"]["no"] == 1
    got = q({**f, "motion": {"left": [{"code": "textover", "scene": 1}]}}); assert got and got[0]["solo"]  # القياس يؤيده: يبقى لصاحب القناة
    assert q(f, "missingthing")[0]["solo"]  # ما لا يُقاس لا يسقط بصمت
    monkeypatch.setattr(council, "confirm", lambda *a, **k: [0]); assert q(f) and playbook.book()["textover"]["yes"] == 1


def test_people_named_by_the_story_get_a_body():
    b, F = fit(L("بكت أنتي من الخوف، فظهرت عجوز بقدم كبيرة."), L("أقامت الملكة حفلاً كبيراً."), L("طلب الخادم من الأميرة أن تدخل.")); N = {c["name"]: c for c in b["characters"]}
    assert N["العجوز"]["look"]["foot"] > 2 and "queen" in [a["id"] for a in b["scenes"][1]["actors"]] and "servant" in [a["id"] for a in b["scenes"][2]["actors"]]
    b2, _ = fit(L("مرّ ابن الملك بالبيت."), L("كان تاجراً كبيراً.")); assert [c["id"] for c in b2["characters"]] == ["A", "P"]
    assert board.clean(b)[0]["characters"][2]["look"]["foot"] > 2


def test_three_old_women_are_three_people():
    b, _ = fit(L("فظهرت عجوز عند الباب."), L("أنجزت العجوز الثانية العمل."), L("دخلت العمات الثلاث إلى القاعة.")); A = [[a["id"] for a in s["actors"]] for s in b["scenes"]]
    assert "old1" in A[0] and "old2" not in A[0] and "old2" in A[1] and "old1" not in A[1] and {"old1", "old2", "old3"} <= set(A[2])


def test_the_tool_is_the_tool_itself_and_a_book_does_not_stay_forever():
    b, _ = fit(L("جلست أنتي قرب المغزل.", actors=[{"id": "A", "x": 30}]), L("ثم وقفت عند النول.", actors=[{"id": "A", "x": 30}])); P = [{p["name"] for p in s["props"]} for s in b["scenes"]]; assert "wheel" in P[0] and "loom" in P[1]
    S = [L("قرأت أنتي في كتاب قديم.", actors=[{"id": "A", "x": 30, "carry": "book"}])] + [L(f"مشت أنتي في الممر {w}.", actors=[{"id": "A", "x": 30}]) for w in "الأول البعيد الضيق الطويل المظلم".split()]
    c = [s["actors"][0].get("carry") for s in board.clean({"title": "ت", "characters": C, "scenes": S})[0]["scenes"]]; assert c[0] == c[1] == "book" and c[-1] is None


def test_character_words_do_not_come_from_the_narrator():
    S = [{"speaker": "narrator", "say": x} for x in ("دخل الأمير القاعة", "لماذا قدمك كبيرة؟", "قضيت حياتي عند المغزل", "ثم سكت الجميع", "وعاد كل واحد إلى بيته")]
    assert match.mouths(S) == [2, 3] and not match.mouths([{"speaker": "A", "say": "أنا هنا"}, {"speaker": "A", "say": "سأذهب الآن"}]) and not match.mouths([{"say": "أنا سعيد"}, {"say": "قضيت عمري هنا"}])


def test_language_fix_needs_agreement(monkeypatch):
    scr = lambda: {"lines": [{"say": "ابنتي منسوجة ماهرة."}, {"say": "لا تغزي الصوف."}]}
    def ask(s, u, check=None, log=None, **k): log("العقل: gemini / x"); return check({"fixes": [{"line": 1, "wrong": "منسوجة ماهرة", "right": "نسّاجة ماهرة"}, {"line": 2, "wrong": "تغزي", "right": "تغزلي"}, {"line": 2, "wrong": "ليس هنا", "right": "x"}]})
    monkeypatch.setattr(llm, "ask", ask); monkeypatch.setattr(council, "confirm", lambda w, c, log, **k: [0]); r = director.proof(scr(), lambda m: None)["lines"]
    assert r[0]["say"] == "ابنتي نسّاجة ماهرة." and r[1]["say"] == "لا تغزي الصوف."
    monkeypatch.setattr(council, "confirm", lambda *a, **k: None); assert director.proof(scr(), lambda m: None) == scr()


def test_what_is_heard_is_compared_with_what_is_written(monkeypatch):
    b = board.number(board.clean({"title": "ت", "scenes": [L("كان سالم يؤجل كل شيء"), L("ثم جرب شيئاً بسيطاً جداً"), L("وعاد إلى بيته سعيداً هادئاً")]})[0]); f = {"dur": 12, "scenes": [{"sid": s["sid"], "start": i * 4, "dur": 4, "talk": 3} for i, s in enumerate(b["scenes"])]}
    W = [{"w": w, "a": i * 4 + .3 + n * .5, "b": i * 4 + .6 + n * .5} for i, t in enumerate(("كان سالم يؤجل كل شيء", "قطار سريع خرج", "وعاد الى بيته سعيدا هادئا")) for n, w in enumerate(t.split())]
    monkeypatch.setattr(config, "key", lambda k: "x"); monkeypatch.setattr(net.COOL, "ready", lambda k: True); monkeypatch.setattr(voice, "transcribe", lambda p: ("", W)); got = review.listen("x", b, f)
    assert [x["scene"] for x in got] == [2] and got[0]["ops"][0]["do"] == "voice"


R = lambda s, x0, y0, x1, y1, **k: {"s": s, "g": "card", "a": 1, "z": 99, "x0": x0, "x1": x1, "y0": y0, "y1": y1, **k}
def test_hamza_touching_a_plate_is_measured():  # من «الغرفة التي تغيّرت في يوم»: المدقق رآه والقياس لم يره
    old = [R("ابدأ", 366, 826, 714, 1068, plate=1), R("ابدأ", 420, 820, 660, 1030), R("وستأتي", 305, 1050, 775, 1245)]; assert {x[0] for x in letters.judge(old, 1080, 1920)} == {"textcut", "textover"}
    new = [R("ابدأ", 374, 805, 706, 1061, plate=1), R("ابدأ", 415, 833, 665, 1034), R("وستأتي", 312, 1086, 768, 1268)]; assert letters.judge(new, 1080, 1920) == []


def test_captions_one_size_and_no_ghost(tmp_path):
    from PIL import Image, ImageChops
    from studio import render, tales
    S = [L("كلمة قصيرة", set={"name": "hall", "time": "day"}, actors=[{"id": "A", "x": 30}]), L("استقبلتهم المستشفيات المتخصصة والمستوصفات البعيدة", set={"name": "hall", "time": "day"}, actors=[{"id": "A", "x": 30}]), L("ثم وصلت إلى البيت", set={"name": "cottage", "time": "day"}, actors=[{"id": "A", "x": 70}])]
    b = board.number(board.clean({"title": "ت", "exact": True, "characters": C, "scenes": S})[0]); V = [dict(zip(("words", "dur"), voice.silent(s["narration"]))) for s in b["scenes"]]; film, _ = board.compile(b, V, aspect="9:16", fps=30, quality=540, palette=config.settings()["channel"]["palette"])
    with render.Stage(film, tmp_path) as st:
        z = [round(r["z"], 1) for q in film["captions"] for r in st.pg.evaluate("t=>texts(t)", (q["a"] + q["b"]) / 2) if r["g"] == "cap" and not r.get("plate")]; assert len(set(z)) == 1
        assert st.pg.evaluate("()=>soft()")[:3] == [False, False, True] and not letters.audit(st, film) and not st.errors
        film["captions"] = []; t0 = film["scenes"][2]["start"]; g = lambda t: Image.open(io.BytesIO(st.shot(t))).convert("RGB")
        old, mid, new = g(t0 - .034), g(t0 + .2), g(t0 + .5); px = lambda a, b: [max(p) for p in ImageChops.difference(a, b).resize((54, 96)).getdata()]; both = [min(x, y) for x, y in zip(px(old, mid), px(new, mid))]
        assert sum(v > 40 for v in both) < .16 * len(both)  # خارج الحافة الناعمة: كل نقطة من مشهد واحد


def test_lazy_beauty_shows_everyone_it_names():
    from studio import tales
    b, bad = tales.build(tales.parse((pathlib.Path(__file__).parents[1] / "examples/lazy-beauty.txt").read_text("utf8")), 0); assert not bad and all(s["actors"] for s in b["scenes"]) and {p["name"] for s in b["scenes"] for p in s["props"]} == {"wheel", "loom", "sewing"}


def test_same_place_jump_is_a_dip_not_a_wipe(tmp_path):  # من «الجمال الكسول»: العجوز ظهرت مرتين أثناء المسحة
    import io
    from PIL import Image, ImageStat
    from studio import render
    S = [L(t, set={"name": "hall", "time": "day"}, actors=[{"id": "A", "x": x}]) for t, x in (("وقف هنا", 15), ("ثم صار هناك", 85), ("وبقي هناك", 85))]
    b = board.number(board.clean({"title": "ت", "exact": True, "characters": C, "scenes": S})[0]); V = [dict(zip(("words", "dur"), voice.silent(s["narration"]))) for s in b["scenes"]]; film, _ = board.compile(b, V, aspect="9:16", fps=30, quality=540, palette=config.settings()["channel"]["palette"])
    with render.Stage(film, tmp_path) as st:
        assert st.pg.evaluate("()=>soft()")[:3] == [False] * 3 and st.pg.evaluate("()=>dips()")[:3] == [False, True, False]
        t0 = film["scenes"][1]["start"]; lum = lambda t: ImageStat.Stat(Image.open(io.BytesIO(st.shot(t))).convert("L")).mean[0]
        assert lum(t0 + .005) < .35 * lum(t0 + .4) and lum(t0 + .2) > .9 * lum(t0 + .4) and not st.errors
