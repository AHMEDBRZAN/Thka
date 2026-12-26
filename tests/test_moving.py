import json, os, pathlib, stat, sys, time
import numpy as np, pytest
from PIL import Image, ImageDraw
from studio import codex, config, council, llm, moving, net
from studio.net import ApiError


def person(bg="white", noisy=False):
    im = Image.new("RGB", (420, 640), bg); d = ImageDraw.Draw(im); w = 26
    d.line([(210, 190), (210, 370)], fill="#c0392b", width=90); d.line([(180, 210), (60, 230)], fill="#e0a884", width=w); d.line([(240, 210), (360, 230)], fill="#e0a884", width=w)
    d.line([(190, 380), (180, 590)], fill="#2c3e50", width=w + 6); d.line([(230, 380), (240, 590)], fill="#2c3e50", width=w + 6); d.ellipse([150, 40, 270, 170], fill="#e0a884", outline="black", width=4)
    if noisy: a = np.asarray(im).astype(float); a *= np.linspace(1, .72, 420)[None, :, None]; im = Image.fromarray(a.astype(np.uint8))
    return im


def test_every_motion_keeps_the_body_whole():
    c = moving.ink(person()); a = np.asarray(c).astype(np.float32); J = moving.guess(a[..., 3]); moving.check(J, *c.size); R = moving.Rig(a[..., 3], J); a[..., :3] *= a[..., 3:] / 255; n0 = (a[..., 3] > 128).sum()
    for m in moving.motions():
        for f in (0, 17, 60):
            A, y, o = moving.frame(R, m, f, 5); X = R.pose(A); L = np.linalg.norm(X[R.E[:, 0]] - X[R.E[:, 1]], axis=1) / np.abs(R.e); assert np.isfinite(X).all() and np.percentile(L, 98) < 1.5 and L.max() < 4, (m, f)
            g = moving.paint(a, R, X + [200, 200], np.zeros((1100, 900, 3), np.float32), o); assert (g.sum(2) > 60).sum() > n0 * .55, (m, f)
    s = [moving.frame(R, "dance", f, 5)[0]["left_hand"] for f in (moving.library()["dance"]["n"] - 1, moving.library()["dance"]["n"])]; assert abs((s[0] - s[1] + 180) % 360 - 180) < 25  # تعود إلى أولها بلا قفزة


def test_drawing_on_shaded_paper_and_bad_pictures(tmp_path):
    c = moving.ink(person("#f4f1ea", noisy=True)); al = np.asarray(c)[..., 3] > 128; assert .1 < al.mean() < .5 and not al[:8].any()
    with pytest.raises(ApiError): moving.ink(Image.fromarray(np.random.default_rng(1).integers(0, 255, (300, 300, 3), np.uint8)))
    with pytest.raises(ApiError): moving.where("../../etc")
    with pytest.raises(ApiError): moving.make("0" * 10, {})


def test_add_then_make_a_real_video(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "available", lambda role="": []); person().save(tmp_path / "p.png"); r = moving.add(tmp_path / "p.png"); assert r["by"] == "shape" and r["joints"]["right_hand"][0] < r["joints"]["left_hand"][0]
    monkeypatch.setitem(moving.SIZES, "1:1", (320, 320)); moving.make(r["id"], {"motion": "jump", "aspect": "1:1", "sec": 4, "bg": "paper", "joints": r["joints"]}); f = moving.file(r["id"], "out.mp4")
    from studio import inputs
    q = inputs.probe(f); assert q["w"] == 320 and 3.8 < q["dur"] < 4.2 and moving.listing()[0]["video"]
    with pytest.raises(ApiError): moving.make(r["id"], {"joints": {**r["joints"], "neck": [9999, 0]}})
    moving.remove(r["id"]); assert not moving.listing()


@pytest.fixture
def fake(tmp_path, monkeypatch):
    """أداة Codex مزيّفة: تسجّل ما وصلها، وترد بما في ملف."""
    b = tmp_path / "codex"; b.write_text(f"""#!{sys.executable}
import sys,os,json,time,pathlib
a=sys.argv[1:]; H=pathlib.Path(os.environ["CODEX_HOME"]); T=pathlib.Path({str(tmp_path)!r})
if a[:2]==["login","status"]: sys.exit(0 if (H/"auth.json").exists() else 1)
if a[0]=="login":
    print("Follow these steps:\\n   \\x1b[94mhttps://auth.openai.com/codex/device\\x1b[0m\\n   \\x1b[94mABCD-12345\\x1b[0m",flush=True)
    for _ in range(100):
        time.sleep(.05)
        if (T/"approve").exists(): (H/"auth.json").write_text("{{}}"); sys.exit(0)
    sys.exit(1)
if a[0]=="exec":
    (T/"seen.json").write_text(json.dumps(dict(a=a,q=sys.stdin.read(),env=dict(os.environ))))
    e=(T/"err")
    if e.exists(): print(e.read_text()); sys.exit(1)
    if (T/"slow").exists(): time.sleep(30)
    pathlib.Path(a[a.index("-o")+1]).write_text((T/"say").read_text())
"""); b.chmod(b.stat().st_mode | stat.S_IEXEC); monkeypatch.setattr(codex, "binary", lambda: str(b)); monkeypatch.setenv("GEMINI_API_KEY", "secret-gem"); codex.HOME().mkdir(parents=True, exist_ok=True); (codex.HOME() / "auth.json").unlink(missing_ok=True); codex._SEEN.update(at=0, ok=False); net.COOL.clear(); yield tmp_path
    codex.stop(); (codex.HOME() / "auth.json").unlink(missing_ok=True); codex._SEEN.update(at=0, ok=False); net.COOL.clear()


def test_link_chatgpt_with_a_code(fake):
    assert "codex" not in llm.available(); s = codex.login(); assert s["code"] == "ABCD-12345" and s["url"] == "https://auth.openai.com/codex/device" and not s["linked"]
    (fake / "approve").touch()
    for _ in range(60):
        if codex.linked(True): break
        time.sleep(.1)
    assert llm.available()[0] == "codex" and codex.status()["linked"]; config.save_settings({"llm": {"codex": "off"}}); assert "codex" not in llm.available(); config.save_settings({"llm": {"codex": "first"}}); codex.logout(); assert not codex.linked()


def test_chatgpt_answers_safely(fake):
    (codex.HOME() / "auth.json").write_text("{}"); (fake / "say").write_text('{"a": 1}'); assert llm.ask("أنت كاتب", "اكتب", js=True) == {"a": 1}
    j = json.loads((fake / "seen.json").read_text()); a = j["a"]; assert "GEMINI_API_KEY" not in j["env"] and "secret-gem" not in json.dumps(j) and a[a.index("-s") + 1] == "read-only" and "shell_tool" in a and "--ephemeral" in a and "أنت كاتب" in j["q"]
    S = config.settings()["llm"]; assert llm.line(["codex", "gemini"], S, False, ())[0][0] == "codex" and llm.line(["codex", "gemini"], S, True, ())[0][0] == "gemini" and llm.line(["codex", "gemini"], S, False, [("image/jpeg", b"x")])[0][0] == "gemini" and all(p != "codex" for p, _ in llm.line(["codex", "gemini"], S, False, [("video/mp4", b"x")])) and all(p != "codex" for p, _ in council.seats())


def test_chatgpt_limit_falls_back(fake, monkeypatch):
    (codex.HOME() / "auth.json").write_text("{}"); (fake / "err").write_text("ERROR: You've hit your usage limit. Upgrade to Plus"); config.save_keys({"gemini": "gem-key-12345678"}); monkeypatch.setattr(llm, "_gemini", lambda *a: "من جيميني"); assert llm.ask("s", "u") == "من جيميني" and not net.COOL.ready("llm:codex") and "حد" in codex.status()["why"]; config.save_keys({"gemini": ""}); net.COOL.clear()
    (fake / "err").unlink(); (fake / "slow").touch(); t = time.time()
    with pytest.raises(ApiError): codex.ask("auto", "s", "u", False, (), 0, wait=2)
    assert time.time() - t < 6


def test_codex_runs_without_node(tmp_path, monkeypatch):
    """شُغّل الاستوديو بلا node في مساره، ففشل الربط برسالة تتهم حساب صاحبه. البرنامج الأصلي يعمل وحده، وينزل ببصمة مطابقة."""
    import base64, hashlib, io, json, tarfile, requests
    monkeypatch.setattr(codex, "BOX", lambda: tmp_path); monkeypatch.setattr(codex.shutil, "which", lambda n: None); js = tmp_path / "node_modules/.bin/codex"; js.parent.mkdir(parents=True); js.write_text("#!/usr/bin/env node\n"); assert codex.binary() is None
    n = tmp_path / "node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex"; n.parent.mkdir(parents=True); n.write_text("x"); assert codex.binary() == str(n) and os.access(n, os.X_OK); n.unlink()
    B = io.BytesIO(); t = tarfile.open(fileobj=B, mode="w:gz"); i = tarfile.TarInfo("package/vendor/x86_64-unknown-linux-musl/bin/codex"); i.size = 4; i.mode = 0o755; t.addfile(i, io.BytesIO(b"real")); t.close(); B = B.getvalue(); good = ["sha512-" + base64.b64encode(hashlib.sha512(B).digest()).decode()]
    class R:
        def __init__(s, j=None): s.j = j
        def json(s): return s.j
        def raise_for_status(s): pass
        def iter_content(s, n): yield B
        def __enter__(s): return s
        def __exit__(s, *a): pass
    monkeypatch.setattr(requests, "get", lambda u, **k: R({"version": "1.0.0"}) if u.endswith("/latest") else R({"dist": {"tarball": codex.REG + "-/p.tgz", "integrity": good[0]}}) if "1.0.0-" in u else R())
    codex.install(lambda m: None); assert pathlib.Path(codex.binary()).read_bytes() == b"real"
    codex.shutil.rmtree(tmp_path / "native"); good[0] = "sha512-bad"
    with pytest.raises(net.ApiError, match="البصمة"): codex.install(lambda m: None)
    b = tmp_path / "broken"; b.write_text("#!/usr/bin/env nodexyz\n"); b.chmod(0o755); monkeypatch.setattr(codex, "binary", lambda: str(b))
    with pytest.raises(net.ApiError, match="ليست من حسابك"): codex.login(lambda m: None)
