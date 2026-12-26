import json, stat, sys
import pytest
from studio import claudecode as cc, codex, config, council, llm, net
from studio.net import ApiError


@pytest.fixture
def fake(tmp_path, monkeypatch):
    b = tmp_path / "claude"; b.write_text(f"""#!{sys.executable}
import sys,os,json,pathlib
a=sys.argv[1:]; H=pathlib.Path(os.environ["CLAUDE_CONFIG_DIR"]); T=pathlib.Path({str(tmp_path)!r})
if a[:2]==["auth","status"]: sys.exit(0 if (H/".credentials.json").exists() else 1)
if a[0]=="-p":
    f=a[a.index("--system-prompt-file")+1]
    (T/"seen.json").write_text(json.dumps(dict(a=a,q=json.loads(sys.stdin.readline()),s=open(f,encoding="utf8").read(),env=dict(os.environ))))
    print(json.dumps(dict(type="system"))); e=T/"err"
    print(json.dumps(dict(type="result",subtype="success",is_error=e.exists(),result=(e if e.exists() else T/"say").read_text())))
"""); b.chmod(b.stat().st_mode | stat.S_IEXEC); monkeypatch.setattr(cc, "binary", lambda: str(b)); monkeypatch.setattr(codex, "linked", lambda fresh=False: False); monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-secret"); cc.HOME().mkdir(parents=True, exist_ok=True); (cc.HOME() / ".credentials.json").write_text("{}"); cc._SEEN.update(at=0, ok=False); net.COOL.clear(); yield tmp_path
    (cc.HOME() / ".credentials.json").unlink(missing_ok=True); cc._SEEN.update(at=0, ok=False); net.COOL.clear(); config.save_settings({"llm": {"cc": "after"}})


def test_claude_subscription_writes_without_tools_or_keys(fake):
    (fake / "say").write_text('{"a": 1}'); assert llm.ask("أنت كاتب", "اكتب", js=True, only=["claudecode"], images=[("image/jpeg", b"xy")]) == {"a": 1}
    j = json.loads((fake / "seen.json").read_text()); a = j["a"]; assert "ANTHROPIC_API_KEY" not in j["env"] and "sk-ant-secret" not in json.dumps(j) and a[a.index("--tools") + 1] == "" and "أنت كاتب" in j["s"] and [x["type"] for x in j["q"]["message"]["content"]] == ["image", "text"]


def test_order_with_chatgpt_and_free_brains(fake, monkeypatch):
    S = lambda: config.settings()["llm"]; L = ["codex", "claudecode", "gemini"]; first = lambda **k: [p for p, _ in llm.line(L, S(), k.get("light", False), k.get("images", ()))]
    assert first()[:2] == ["codex", "claudecode"] and first(light=True)[0] == "gemini" and first(images=[("image/jpeg", b"x")])[0] == "gemini"
    config.save_settings({"llm": {"cc": "first"}}); assert first()[:2] == ["claudecode", "codex"]; assert "claudecode" in llm.available(); config.save_settings({"llm": {"cc": "off"}}); assert "claudecode" not in llm.available(); config.save_settings({"llm": {"cc": "after"}})
    assert all(p != "claudecode" for p, _ in council.seats())


def test_limit_and_expired_login(fake):
    (fake / "err").write_text("You've hit your session limit · resets 5pm")
    with pytest.raises(ApiError) as e: cc.ask("sonnet", "s", "u", False, (), 0, 20)
    assert e.value.status == 429 and e.value.daily; (fake / "err").write_text("Not logged in · Please run /login")
    with pytest.raises(ApiError) as e: cc.ask("sonnet", "s", "u", False, (), 0, 20)
    assert e.value.status == 401


def test_gemini_card():
    from studio import server
    c = server.app.test_client(); H = {"X-Alf": "1"}; config.save_keys({"gemini": "gem-key-12345678"}); post = lambda **k: c.post("/api/settings", json={"gemini": k}, headers=H); L = lambda **k: llm.line(["codex", "claudecode", "gemini", "groq"], config.settings()["llm"], k.get("light", False), ())
    assert [p for p, _ in L()][:3] == ["codex", "claudecode", "gemini"] and L()[2][1] == "gemini-4-hydrogen"; post(when="first", model="gemini-3.8-flash"); assert L()[0] == ("gemini", "gemini-3.8-flash") and "lite" in L(light=True)[0][1] or L(light=True)[0][0] != "codex"
    j = c.get("/api/gemini", headers=H).get_json(); assert j["linked"] and j["when"] == "first" and "gem-key" not in str(j); post(when="after", model="gemini-4-hydrogen"); config.save_keys({"gemini": ""})
