"""صاحب القناة يختار عقل المخرج وعقول المدققين، ويكتب قواعده للمخرج."""
import pytest
from studio import claudecode, codex, config, director, guides, llm, net, review, server
H = {"X-Alf": "1"}; ALL = ["codex", "claudecode", "gemini", "groq"]


@pytest.fixture
def c(monkeypatch):
    for m in (codex, claudecode): monkeypatch.setattr(m, "linked", lambda fresh=False: True)
    config.save_keys({"gemini": "gem-key-12345678", "groq": "groq-key-12345678"}); net.COOL.clear(); yield server.app.test_client()
    config.save_keys({"gemini": "", "groq": ""}); config.save_settings({"llm": {"director": "auto", "reviewers": [], "codex": "first", "cc": "after"}}); guides.save(""); net.COOL.clear()


def put(c, **k): return c.post("/api/settings", json={"roles": k}, headers=H)
def first(role, **k): return [p for p, _ in llm.line(llm.available(role), config.settings()["llm"], k.get("light", False), k.get("images", ()), role)]


def test_director_and_reviewers_are_the_owners_choice(c):
    before = first(""); assert first("director") == before and first("review:story") == before  # تلقائي: كما كان
    for d in ("claudecode", "gemini", "codex"): put(c, director=d); assert first("director")[0] == d and first("") == before and len(first("director")) == len(before)
    assert first("director", light=True)[0] not in llm.SUBS  # الأسئلة الصغيرة لا تأكل حصة الاشتراك
    put(c, reviewers=["claudecode", "gemini"]); im = [("image/jpeg", b"x")]
    assert [first("review:" + w, images=im)[0] for w in ("story", "picture", "sound", "motion")] == ["claudecode", "gemini", "claudecode", "gemini"] and first("director")[0] == "codex"
    put(c, reviewers=["free"]); assert first("review:story")[0] == "groq"; put(c, director="evil", reviewers=["x"]); s = config.settings()["llm"]; assert s["director"] == "codex" and s["reviewers"] == []


def test_chosen_brain_works_even_if_it_was_off_or_reviewer_only(c):
    config.save_settings({"llm": {"codex": "off", "cc": "review"}}); assert "codex" not in llm.available("director") and "claudecode" not in llm.available("director")
    put(c, director="claudecode", reviewers=["codex"]); assert first("director")[0] == "claudecode" and first("review:picture")[0] == "codex"
    j = c.get("/api/roles", headers=H).get_json(); assert j["now"]["director"] == "Claude" and j["now"]["motion"] == "ChatGPT" and "gem-key" not in str(j)
    net.COOL.fail("llm:claudecode", net.ApiError("نفدت", 429)); assert c.get("/api/roles", headers=H).get_json()["now"]["director"] not in ("Claude", "")  # يكمل غيره


def test_subscription_can_look_at_frames_and_every_call_has_a_role(c, monkeypatch):
    seen = []; monkeypatch.setattr(llm, "ask", lambda *a, **k: seen.append(k) or {"items": []}); put(c, reviewers=["codex"]); b = {"title": "x", "style": "cartoon", "characters": [], "scenes": []}
    monkeypatch.setattr(review, "_sheet", lambda *a: ""); im = [("image/jpeg", b"x")]
    for w in ("picture", "motion", "sound"): review._ask(w, "", b, {"dur": 1, "scenes": []}, {}, print, [], im, ("gemini",))
    assert [("codex" in k["only"], k["role"]) for k in seen] == [(True, "review:picture"), (True, "review:motion"), (False, "review:sound")]
    src = (config.ROOT / "studio/director.py").read_text("utf8"); assert src.count('role="director"') == 7


def test_owner_rules_reach_the_director(c):
    assert "قواعد صاحب القناة" not in director.lessons(); r = c.post("/api/guides/mine", json={"text": "  لا تتحرك الكاميرا والشخصية تتكلم\r\n"}, headers=H).get_json(); assert r["mine"] == "لا تتحرك الكاميرا والشخصية تتكلم"
    assert r["mine"] in director.lessons(); assert c.post("/api/guides/mine", json={"text": "ا" * 9000}, headers=H).status_code >= 400 and guides.mine() == r["mine"]
    seen = {}; monkey = llm.ask
    def ask(s, u, **k): seen["s"] = s; raise net.ApiError("كفى")
    llm.ask = ask
    try:
        with pytest.raises(net.ApiError): director.script({"topic": "ساعة", "seconds": 60, "dialect": "msa", "aspect": "9:16"}, {"title": "x"}, [], "", print)
    finally: llm.ask = monkey
    assert r["mine"] in seen["s"]


def test_guides_download(c):
    d, a = (c.get(f"/api/guides/{w}.md", headers=H) for w in ("director", "all")); t, u = d.get_data(as_text=True), a.get_data(as_text=True)
    assert "attachment" in d.headers["Content-Disposition"] and "الكاميرا: بداية وطريق ونهاية" in t and "ستيك مان" not in t and "ستيك مان" in u and len(u) > len(t) and c.get("/api/guides/keys.md", headers=H).status_code == 404
    assert len(c.get("/api/guides", headers=H).get_json()["list"]) == len(list((config.ROOT / "skills/builtin").glob("*.md")))
