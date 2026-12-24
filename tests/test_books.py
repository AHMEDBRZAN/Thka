"""3.4.0: «من الكتب»: تقسيم الكتاب إلى حكايات، وتلخيص الأحداث، والمصدر في الفيديو والوصف، ومنع التكرار."""
import json, pytest
from studio import board, books, config, director, llm, net, pipeline as pl, publish, voice


@pytest.fixture(autouse=True)
def fresh(tmp_path, monkeypatch):
    for k in ("DATA", "SKILLS", "UPLOADS", "PROJECTS"): monkeypatch.setattr(config, k, tmp_path / k.lower() if k != "DATA" else tmp_path)
    for k in ("SKILLS", "UPLOADS", "PROJECTS"): getattr(config, k).mkdir()
    net.COOL.clear(); monkeypatch.setattr(pl.Q, "put", lambda x: None); yield


P = "<p>" + "Once upon a time there was a crow. " * 60 + "</p>"
HTML = "<html><head><title>T</title><style>h2{}</style></head><body><section id='pg-header'><h2>The Project Gutenberg eBook</h2></section><h1>TALES</h1><h2>PREFACE</h2>" + P + "<h2>CONTENTS</h2><table><tr><td>The Crow</td></tr></table>" + "".join(f"<h2>{n}</h2><h2>THE CROW OF {w}</h2><p><span class='pagenum'>[Pg 9]</span>Start</p>{P}<h3>Second Part</h3>{P}" for n, w in (("I", "OSAKA"), ("II", "NARA"), ("III", "KYOTO"), ("IV", "EDO"))) + "<h2>NOTES</h2>" + P + "<section id='pg-footer'><h2>End</h2>x</section></body></html>"
DIG = {"title": "غراب أوساكا", "about": "غراب يعد الناس.", "place": "أوساكا", "time": "قديماً", "people": [{"name": "كورو", "who": "غراب عجوز"}], "events": [f"الحدث رقم {i}: طار الغراب فوق القرية" for i in range(6)], "twist": "الغراب كان إنساناً", "ending": "عاد إلى الشجرة وحده", "meaning": "الصبر", "family": True, "warn": ""}


def test_split_book():
    S = books.split(HTML); assert [h for h, _ in S] == ["The Crow Of Osaka", "The Crow Of Nara", "The Crow Of Kyoto", "The Crow Of Edo"] and "[Pg" not in S[0][1] and "Second Part" in S[0][1] and "Gutenberg" not in S[-1][1]


def test_library_is_sound():
    L = books.library(); B = L["books"]; assert len(B) >= 40 and len({b["id"] for b in B}) == len(B) and len({b["place"] for b in B}) >= 25 and len(L["sites"]) >= 8
    for b in B: assert b["ar"] and b["place"] and b["by"] and b["about"] and b["cat"] and (b["src"] == "gut" and int(b["gid"]) or b["page"]), b
    for s in L["sites"]: assert s["url"].startswith("https://") and s["license"] and s["about"]


def test_from_book_to_project(monkeypatch):
    b = next(x for x in books.library()["books"] if x["src"] == "gut"); monkeypatch.setattr(books, "gutenberg", lambda i: HTML); asked = []
    monkeypatch.setattr(llm, "available", lambda *a: []); monkeypatch.setattr(llm, "ask", lambda s, u, check=None, **k: asked.append(u) or (check(DIG), DIG)[1]); r = books.stories(b["id"], lambda m: None); k = r["stories"][1]["key"]; assert len(r["stories"]) == 4 and not r["stories"][1]["done"]
    d = books.digest(k=k, log=lambda m: None); books.digest(k=k, log=lambda m: None); assert len(asked) == 1 and "Once upon" in asked[0] and d["place"] == b["place"] and d["url"].endswith(str(b["gid"]))
    p = pl.create({"book": k, "seconds": 90}); br = p["brief"]; assert p["title"] == "غراب أوساكا" and br["book"]["events"] and books.stories(b["id"])["stories"][1]["done"] == p["id"]
    h = director._head(br); assert "الحدث رقم 3" in h and "عاد إلى الشجرة" in h and director.research(br, lambda m: None)[0]["url"] == d["url"] and "حكاية من كتاب" in director.mode_guides(br) and "حكاية من كتاب" not in director.mode_guides({"topic": "x"})
    assert "book" not in pl.create({"topic": "x", "book": {"key": "hack"}})["brief"] and "book" not in pl.create({"topic": "x", "book": "none:1"})["brief"]
    B, _ = board.clean({"title": "x", "scenes": [{"type": "title", "text": "x", "narration": "س"}]}); V = [dict(zip(("words", "dur"), voice.silent("س")), file=None)]; F, _ = board.compile(B, V, brand={"name": "ق", "source": books.credit(d)}); assert b["place"] in F["brand"]["source"]
    w = publish.write(B, F, config.DATA, {"description": "وصف", "hashtags": [], "titles": ["ع"], "tags": [], "comment": "؟"}, [], (0, ""), br, "gemini"); assert b["ar"] in w["description"] and d["url"] in w["description"]


def test_link_and_bad_text(monkeypatch):
    seen = []; monkeypatch.setattr(net, "download", lambda u, *a, **k: seen.append(u) or f"<html><title>كتاب</title><nav>قائمة طويلة جداً جداً لا تنفع أحداً في شيء أبداً</nav><p>{'حكاية قديمة عن رجل وجد كنزاً في بئر بعيدة خلف القرية. ' * 12}</p></html>".encode()); monkeypatch.setattr(books.time, "sleep", lambda s: None)
    t, x, s = books.from_link("https://shamela.ws/book/10275/153", 3, lambda m: None); assert seen == [f"https://shamela.ws/book/10275/{n}" for n in (153, 154, 155)] and "قائمة" not in x and s["ok"]
    assert not books.from_link("https://example.com/a", 5, lambda m: None)[2]["ok"] and len(seen) == 4
    monkeypatch.setattr(llm, "ask", lambda *a, **k: {"none": "فهرس"}); pytest.raises(net.ApiError, books.digest, url="https://example.com/a", log=lambda m: None)
    monkeypatch.setattr(net, "download", lambda *a, **k: b"<html><p>x</p></html>"); pytest.raises(net.ApiError, books.from_link, "https://example.com/b", 1, lambda m: None)


def test_arabic_titles(monkeypatch):
    b = next(x for x in books.library()["books"] if x["src"] == "gut"); monkeypatch.setattr(books, "gutenberg", lambda i: HTML); monkeypatch.setattr(llm, "available", lambda *a: ["gemini"]); n = []
    monkeypatch.setattr(llm, "ask", lambda s, u, check=None, **k: n.append(1) or (check({"t": ["أ", "ب", "ج", "د"]}), {"t": ["أ", "ب", "ج", "د"]})[1])
    assert [s["ar"] for s in books.stories(b["id"], lambda m: None)["stories"]] == ["أ", "ب", "ج", "د"] and books.stories(b["id"], lambda m: None) and len(n) == 1


def test_book_name_from_page_title():
    assert books.clean("ج1 - ص125 - كتاب نشوار المحاضرة وأخبار المذاكرة - أصل نعمة سليمان الثلاج في بغداد - المكتب") == "نشوار المحاضرة وأخبار المذاكرة"
    assert books.clean("The Lazy Cat | Some Site") == "The Lazy Cat" and books.clean("") == ""


def test_script_must_tell_the_book_ending(monkeypatch):
    from studio import director
    from studio.net import ApiError
    bk = {**{k: "" for k in ("book", "by", "place", "original", "where", "time", "twist", "meaning", "warn")}, "people": [], "events": ["طار الغراب"], "ending": "عاد الغراب إلى عشه"}
    j = {"title": "غ", "lines": [{"say": "أ"}, {"say": "ب"}, {"say": "ج"}]}; new = {"title": "غ", "lines": [*j["lines"], {"say": "عاد الغراب إلى عشه"}], "ending_line": 4}; bad = {**j, "ending_line": 0}; seen = []
    def ask(s, u, check=None, **k):
        try: check(dict(bad))
        except ValueError as e: seen.append(str(e))
        check(new); return new
    monkeypatch.setattr(llm, "ask", ask); assert len(director.faithful({"book": bk}, j, lambda x: x, lambda m: None)["lines"]) == 4 and "نهاية" in seen[0]
    def down(*a, **k): raise ApiError("مشغول")
    monkeypatch.setattr(llm, "ask", down); assert director.faithful({"book": bk}, j, lambda x: x, lambda m: None) == j
