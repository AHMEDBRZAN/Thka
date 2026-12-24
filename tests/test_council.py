import json, time
import pytest
from studio import config, council, director, llm, net, review
from studio.net import ApiError


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    net.COOL.clear(); config.save_keys({"gemini": "gem-key-12345678", "groq": "gsk-key-12345678", "openrouter": "or-key-12345678", "cloudflare": "cf-key-12345678", "cloudflare_account": "a" * 32}); monkeypatch.setattr(net, "nap", lambda s: None); yield
    net.COOL.clear(); (config.DATA / "keys.json").unlink(missing_ok=True)


def talk(monkeypatch, F):
    L = []
    def one(p, m, s, u, **k):
        L.append(council.family(m)); r = F(council.family(m), u)
        if isinstance(r, Exception): raise r
        return json.dumps(r, ensure_ascii=False)
    monkeypatch.setattr(llm, "one", one); return L


def test_majority_wins_and_families_differ(monkeypatch):
    P = {"Qwen": 2, "GPT-OSS": 2, "Gemini": 1, "GLM": 2, "Nemotron": 3}; L = talk(monkeypatch, lambda f, u: {"pick": P[f], "why": "س"}); log = []
    w, V = council.choose("اختر", ["أ", "ب", "ج"], log.append); assert w == 1 and len(V) == 5 and len(set(L)) == 5 and "3 من 5" in log[-1]


def test_failed_member_is_replaced_and_tie_is_broken(monkeypatch):
    def F(f, u): return ApiError("انتهت (429)", 429) if f == "Qwen" else {"pick": 1 if f in ("GPT-OSS", "Gemma") else 2, "why": ""}
    L = talk(monkeypatch, F); w, V = council.choose("اختر", ["أ", "ب"], lambda m: None, want=2); assert "Qwen" in L and "Qwen" not in {v["by"] for v in V} and len(V) == 3 and w == 1
    assert not llm.free_now("groq", "qwen/qwen3.8-27b")


def test_one_voice_is_not_a_council(monkeypatch):
    talk(monkeypatch, lambda f, u: {"pick": 2, "why": ""} if f == "GLM" else ApiError("x (503)", 503)); assert council.choose("اختر", ["أ", "ب"], lambda m: None, best=0)[0] == 0
    talk(monkeypatch, lambda f, u: ApiError("x (503)", 503)); assert council.approve("؟", "نص", lambda m: None) == (None, [])


def test_claude_never_votes(monkeypatch):
    config.save_keys({"anthropic": "sk-ant-1234567890"}); assert all(p != "claude" for p, _ in council.seats())


def test_script_is_rewritten_until_agreed(monkeypatch):
    J = {"title": "ت", "characters": [], "lines": [{"speaker": "narrator", "say": "كلمة " * 12, "see": ""} for _ in range(6)]}; N = {**J, "title": "بعد التعديل", "notes": ["نهاية"]}; asked = []
    def ask(s, u, check=None, **k): asked.append(u); r = json.loads(json.dumps(N if "اعتراضات المجلس" in u else J)); return check(r) or r
    monkeypatch.setattr(llm, "ask", ask); talk(monkeypatch, lambda f, u: {"ok": "بعد التعديل" in u, "why": "بلا نهاية", "fix": "أضف سطراً"}); br = {"topic": "س", "seconds": 30, "aspect": "9:16", "dialect": "msa", "style": "cartoon", "notes": "", "files": []}
    j = director.script(br, {"title": "ت"}, [], "", lambda m: None); assert j["title"] == "بعد التعديل" and len(asked) == 2 and "بلا نهاية" in asked[1]


def test_review_notes_need_a_second_opinion(monkeypatch):
    L = [{"scene": 0, "problem": "صحيحة", "fix": ""}, {"scene": 0, "problem": "وهم", "fix": ""}]; b = {"title": "ت", "scenes": []}; talk(monkeypatch, lambda f, u: {"true": [1]})
    assert [x["problem"] for x in review.agreed("story", L, b, {"scenes": []}, (), "gemini / gemini-3.8-flash", lambda m: None)] == ["صحيحة"]
    talk(monkeypatch, lambda f, u: ApiError("x (503)", 503)); assert len(review.agreed("story", L, b, {"scenes": []}, (), "", lambda m: None)) == 2


def test_daily_limit_sleeps_until_reset():
    n = 1798070000; assert 0 < net.daily('{"quotaId":"GenerateRequestsPerDayPerProjectPerModel-FreeTier"}', {}, n) <= 86460 and net.daily("requests per minute", {}, n) == 0
    assert net.daily("tokens per day (TPD) Please try again in 1h2m3.5s", {}, n) == 3723.5 and net.daily("free-models-per-day", {"x-ratelimit-reset": str((n + 500) * 1000)}, n) == 500
    e = ApiError("انتهت (429)", 429, 5000); e.daily = True; llm.failed("openrouter", "a", e); assert not llm.free_now("openrouter", "b") and llm.free_now("groq", "b")


def test_ready_brains_before_the_crowded_one():
    c = config.settings()["llm"]; L = llm.line(llm.available(), c, False, ()); P = [p for p, _ in L]; k = P.index("openrouter"); assert set(P[k:]) == {"openrouter"} and {"gemini", "groq", "cloudflare"} == set(P[:k]) and not llm.WEAK.search(L[0][1])
    assert llm.line(llm.available(), c, True, ())[0][1].endswith("lite")


def test_reviewer_reaches_ready_brain_when_others_hang(monkeypatch):
    net.COOL.slow.clear(); caps = []; f = lambda: ApiError("Gemini: انتهت حصة اليوم (429)", 429, 9000)
    for m in ("gemini-3.8-flash", "gemini-3-flash-preview", "gemini-3.6-flash"): llm.failed("gemini", m, f())
    def one(p, m, *a, **k):
        caps.append((p, llm._DL.cap))
        if p != "cloudflare": raise ApiError(f"{p}: لم يردّ خلال 45 ثانية")
        return "تم"
    monkeypatch.setattr(llm, "one", one); assert llm.ask("s", "u", total=120) == "تم" and caps[-1][0] == "cloudflare" and max(c for _, c in caps) <= 60 and "openrouter" not in dict(caps)
    n = len(caps); llm.ask("s", "u"); assert len(caps) == n + 1; net.COOL.slow.clear()  # من تأخر لا يُسأل ثانية الآن


def test_zai_reads_and_sees(monkeypatch):
    config.save_keys({"zai": "zai-key-12345678"}); sent = []
    class R:
        def json(self): return {"choices": [{"message": {"content": "نعم"}}]}
    monkeypatch.setattr(net, "call", lambda m, u, w, **k: sent.append((u, k["json"])) or R()); llm.ask("s", "u", only=("zai",)); llm.ask("s", "u", only=("zai",), images=[("image/jpeg", b"x")])
    assert sent[0][0].startswith("https://api.z.ai/") and sent[0][1]["model"] == "glm-4.7-flash" and sent[1][1]["model"] == "glm-4.6v-flash" and ("zai", "glm-4.7-flash") in council.seats()

def test_status_says_when_a_brain_returns():
    e = ApiError("Gemini: انتهت حصة اليوم (429)", 429, 7200); llm.failed("gemini", "gemini-3.8-flash", e); S = {x["model"]: x for x in council.status()}; x = S["gemini-3.8-flash"]; assert not x["ok"] and 118 <= x["wait"] <= 120 and S["qwen/qwen3.8-27b"]["ok"] and S["qwen/qwen3.8-27b"]["votes"]


def test_wrong_json_shape_is_asked_again(monkeypatch):
    A = iter(['[{"lines":1},{"lines":2}]', '[{"lines": 3}]']); monkeypatch.setattr(llm, "one", lambda *a, **k: next(A)); assert llm.ask("s", "u", js=True, check=lambda j: j.get("lines") and j)["lines"] == 3


def test_council_waits_once_for_minute_limits(monkeypatch):
    n = {}; naps = []
    def F(f, u):
        n[f] = n.get(f, 0) + 1
        return {"pick": 1, "why": ""} if f == "Gemini" or f == "Qwen" and n[f] > 1 else ApiError("x (429)", 429)
    def nap(s): naps.append(s); net.COOL.clear()
    talk(monkeypatch, F); monkeypatch.setattr(net, "nap", nap); w, V = council.choose("اختر", ["أ", "ب"], lambda m: None); assert {v["by"] for v in V} == {"Gemini", "Qwen"} and len(naps) == 1


def test_picture_notes_stay_visible_but_are_not_fixed_alone(monkeypatch):
    L = [{"scene": 0, "problem": "أ", "fix": "", "st": "open", "ops": [{"do": "redraw"}]}]; talk(monkeypatch, lambda f, u: {"true": []}); r = review.agreed("picture", L, {"title": "ت", "scenes": []}, {"scenes": []}, [("image/jpeg", b"x")], "", lambda m: None); assert r[0]["solo"] and L


def test_zai_overload_is_retried_and_requesty_votes(monkeypatch):
    config.save_keys({"zai": "zai-key-12345678", "requesty": "rq-key-12345678"}); n = []
    def f(*a, **k):
        n.append(1)
        if len(n) < 3: raise ApiError('Z.ai: بلغت الحد (429) {"error":{"code":"1305"', 429)
        return "نعم"
    monkeypatch.setattr(llm, "_openai", f); assert llm.one("zai", "glm-4.7-flash", "s", "u") == "نعم" and len(n) == 3
    assert ("requesty", "nvidia/nemotron-3-ultra-550b-a55b") in council.seats() and llm.line(["requesty"], config.settings()["llm"], False, [("image/jpeg", b"x")]) == [("requesty", "google/gemma-4-31b-it")]
