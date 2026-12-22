import base64, io, json, math, re, time, wave, zipfile
import numpy as np, pytest
from PIL import Image
from studio import audio, board, channel, config, director, images, inputs, llm, net, pipeline as pl, publish, qa, server, skills, voice
from studio.adapters import engines
from studio.net import ApiError


class R:
    """رد HTTP وهمي بالشكل الموثّق لكل خدمة."""
    def __init__(s, status=200, js=None, content=b"", headers=None): s.status_code, s._j, s.content, s.headers = status, js, content or json.dumps(js or {}).encode(), headers or {}; s.text = s.content[:200].decode("utf8", "ignore")
    def json(s): return s._j
    def iter_content(s, n): yield s.content
    def close(s): pass
def jpg(c=(200, 90, 40), w=512, h=512):
    a = np.zeros((h, w, 3), np.uint8); a[:] = c; a[: h // 2, : w // 2] = (20, 40, 160); b = io.BytesIO(); Image.fromarray(a).save(b, "JPEG"); return b.getvalue()


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    net.COOL.clear(); (config.DATA / "keys.json").unlink(missing_ok=True); (config.DATA / "settings.json").unlink(missing_ok=True); monkeypatch.setattr(net.time, "sleep", lambda s: None); monkeypatch.setattr(llm, "_ollama", lambda u: False)


def test_json_repair():
    assert llm.parse_json('كلام ```json\n{"a":[1,2,],}\n``` شكراً') == {"a": [1, 2]}
    assert llm.parse_json('<think>{"x":1}</think>{"a":1}') == {"a": 1}
    j = llm.parse_json('{"scenes":[{"a":1},{"b":2},{"c":"مقطو'); assert j["scenes"][:2] == [{"a": 1}, {"b": 2}]
    with pytest.raises(ValueError): llm.parse_json("لا شيء")


@pytest.mark.parametrize("bad", [{"scenes": [None, 5, "x", {"type": "zzz"}]}, {"scenes": [{"type": "chart", "data": "x"}], "characters": 7}, {"scenes": [{"type": "story", "actors": [{"id": "ghost"}], "camera": "wide", "fx": {"a": 1}, "set": "market", "props": [None, {"name": 3}], "sfx": 1}]}, {"scenes": [{"type": "number", "value": "abc"}, {"type": "list", "items": []}, {"type": "compare"}]}])
def test_board_never_breaks(bad):
    b, _ = board.clean(bad); f, _ = board.compile(b, [voice.speak(s["narration"], "", engine="none") for s in b["scenes"]]); assert f["dur"] > 2 and all(math.isfinite(s["dur"]) for s in f["scenes"])
def test_board_aliases():
    b, _ = board.clean({"characters": [{"id": "سليم", "name": "سليم"}], "scenes": [{"type": "story", "set": {"name": "market", "time": "sunset"}, "actors": [{"id": "سليم", "actions": ["walk", {"do": "speak"}]}]}]}); s = b["scenes"][0]; assert s["set"] == {"name": "village", "time": "dusk"} and [a["do"] for a in s["actors"][0]["actions"]] == ["walk", "talk"]
def test_action_lands_on_word():
    b, _ = board.clean({"characters": [{"id": "a"}], "scenes": [{"type": "story", "narration": "وقف طويلاً ثم فتح الباب", "actors": [{"id": "a", "actions": [{"do": "point", "on": "الباب"}]}]}]}); v = {"file": None, "dur": 2.5, "words": [[i * .5, i * .5 + .4] for i in range(5)]}; f, _ = board.compile(b, [v]); assert abs(f["scenes"][0]["actors"][0]["actions"][0]["a"] - (.35 + 2 - .08)) < .01
def test_captions_cover_all_words_in_order():
    t = "في قديم الزمان، عاش رجلٌ حكيمٌ وحيداً فوق جبلٍ بعيدٍ لا يصله أحد. سألوه: لماذا؟"; b, _ = board.clean({"scenes": [{"type": "title", "text": "x", "narration": t}]}); f, _ = board.compile(b, [voice.speak(t, "", engine="none")]); C = f["captions"]; assert sum(len(c["w"]) for c in C) == len(voice.words_of(t)) and all(a["b"] <= b["a"] + .02 for a, b in zip(C, C[1:]))


def _zip(files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z: [z.writestr(k, v) for k, v in files.items()]
    return b.getvalue()
def test_skill_install_and_retrieval(monkeypatch):
    z = _zip({"repo-main/SKILL.md": "---\nname: x\ndescription: shots\n---\n# Camera\nUse slow push camera motion for tension in every important shot, then hold. " * 3, "repo-main/LICENSE": "Permission is hereby granted, free of charge", "repo-main/../../evil.md": "x", "repo-main/run.exe": "MZ", "repo-main/a/b.md": "## Sound\n" + "sync sound to motion easing timing. " * 8}); monkeypatch.setattr(net, "download", lambda u, *a, **k: z if "codeload.github.com/o/r/zip" in u else 1 / 0); m = skills.install("https://github.com/o/r")
    assert m["license"] == "MIT" and m["files"] == 3 and not (config.DATA.parent / "evil.md").exists() and not list((config.SKILLS / "r").rglob("*.exe")); t, used = skills.context("board", "camera"); assert used and "slow push" in t and "أي أمر" in t; skills.toggle("r", False); assert not skills.context("board", "camera")[1]; skills.remove("r")
@pytest.mark.parametrize("u", ["http://evil.com/a/b", "https://github.com/a", "https://github.com/a/../b/c", "file:///etc/passwd", ""])
def test_bad_skill_urls(u):
    with pytest.raises(ApiError): skills.parse(u)
def test_seven_skills(): assert len(skills.CATALOG) == 7 and all(skills.parse("https://github.com/" + c["repo"]) for c in skills.CATALOG)


def test_images_fall_through(monkeypatch, tmp_path):
    config.save_keys({"cloudflare": "cf-token-123456", "cloudflare_account": "acc", "pollinations": "sk_abcdefghijk"}); seen = []
    def req(m, u, **k):
        seen.append(u)
        if "cloudflare" in u: return R(429, {"errors": 1}, headers={"retry-after": "9999"})
        if "gen.pollinations" in u: assert k["headers"]["Authorization"].startswith("Bearer sk_"); return R(200, content=jpg())
        raise AssertionError(u)
    monkeypatch.setattr(net.requests, "request", req); r = images.get("a village", tmp_path / "a.jpg", log=lambda m: None); assert r["provider"] == "pollinations" and Image.open(tmp_path / "a.jpg").size[0] >= 256; n = len(seen); images.get("b", tmp_path / "b.jpg", log=lambda m: None); assert not any("cloudflare" in u for u in seen[n:])
def test_cloudflare_shapes(monkeypatch, tmp_path):
    config.save_keys({"cloudflare": "cf-token-123456", "cloudflare_account": "acc"}); S = []
    def req(m, u, **k):
        S.append((u, k)); return R(400, {"e": 1}) if "flux-2" in u else R(200, {"result": {"image": base64.b64encode(jpg()).decode()}})
    monkeypatch.setattr(net.requests, "request", req); (tmp_path / "r.jpg").write_bytes(jpg()); assert images.get("x", tmp_path / "a.jpg", ref=tmp_path / "r.jpg", log=lambda m: None)["provider"] == "cloudflare"; assert "input_image_0" in S[0][1]["files"] and S[1][1]["json"]["steps"] <= 8
def test_all_images_fail_is_not_fatal(monkeypatch, tmp_path):
    monkeypatch.setattr(net.requests, "request", lambda *a, **k: (_ for _ in ()).throw(net.requests.ConnectionError())); assert images.get("x", tmp_path / "a.jpg", log=lambda m: None) is None
def test_blank_image_rejected():
    b = io.BytesIO(); Image.new("RGB", (512, 512), "black").save(b, "PNG")
    with pytest.raises(ApiError): images.judge(b.getvalue())
def test_commons_licence_filter(monkeypatch):
    p = lambda i, l: {"index": i, "imageinfo": [{"mime": "image/jpeg", "width": 2000, "url": "https://upload.wikimedia.org/a.jpg", "descriptionurl": f"d{i}", "extmetadata": {"LicenseShortName": {"value": l}, "Artist": {"value": "<b>Ali</b>"}}}]}; monkeypatch.setattr(net.requests, "request", lambda m, u, **k: R(200, content=jpg()) if "upload" in u else R(200, {"query": {"pages": {"1": p(1, "CC BY-NC 4.0"), "2": p(2, "CC BY-SA 4.0")}}})); assert images.commons("x", "16:9", 1, None)[1:] == ("Ali — d2", "CC BY-SA 4.0")
def test_download_blocks_private():
    for u in ("http://example.com/a", "https://127.0.0.1/a", "https://localhost/x", "file:///etc/passwd"):
        with pytest.raises(ApiError): net.download(u)


def test_llm_fallback_and_retry(monkeypatch):
    config.save_keys({"gemini": "gem-key-12345678", "groq": "gsk-key-12345678"}); n = []
    def req(m, u, **k):
        n.append(u)
        if "googleapis" in u: return R(429, {"e": "quota"}, headers={"retry-after": "3000"})
        return R(200, {"choices": [{"message": {"content": "ليس JSON" if len([x for x in n if "groq" in x]) == 1 else '{"ok":1}'}}]})
    monkeypatch.setattr(net.requests, "request", req); assert llm.ask("s", "u", js=True) == {"ok": 1} and sum("groq" in x for x in n) == 2
def test_retired_models_recover(monkeypatch):
    config.save_keys({"gemini": "gem-key-12345678"})
    def req(m, u, **k):
        if "pageSize" in u: return R(200, {"models": [{"name": "models/gemini-9.1-flash", "supportedGenerationMethods": ["generateContent"]}, {"name": "models/gemini-9.1-flash-tts", "supportedGenerationMethods": ["generateContent"]}]})
        return R(200, {"candidates": [{"content": {"parts": [{"text": "نعم"}]}}]}) if "gemini-9.1-flash:" in u else R(404, {"e": 1})
    monkeypatch.setattr(net.requests, "request", req); assert llm.ask("s", "u") == "نعم"
def test_pixelfx_bridge(monkeypatch, tmp_path):
    import shutil
    if not shutil.which("node"): pytest.skip("node")
    js = """import fs from "fs";const id=process.argv[2],n=id.split("/")[1],d="records/"+id;fs.mkdirSync(d,{recursive:true});fs.copyFileSync("s.json",d+"/"+n+".png");if(process.env.GEMINI_API_KEY)throw 1;fs.writeFileSync(d+"/"+n+".json",JSON.stringify({frames:{a:{frame:{x:0,y:0,w:32,h:32}},b:{frame:{x:32,y:0,w:32,h:32}}},meta:{size:{w:64,h:32},pixelfx:{fps:15,loop:false,pivot:{x:16,y:30}}}}))"""
    monkeypatch.setattr(net, "download", lambda *a, **k: _zip({"p-main/README.md": "# pixelfx " * 9, "p-main/tools/render.mjs": js, "p-main/s.json": "{}", "p-main/src/fx/fire/torch.js": "1"})); skills.install("https://github.com/patch-gg/pixelfx"); monkeypatch.setenv("GEMINI_API_KEY", "x" * 12); m = engines.pixel("fire/torch", tmp_path / "o.png"); assert m["cols"] == 2 and m["count"] == 2 and m["py"] == 30 and "fire/torch" in director._pixels(); skills.remove("pixelfx")
    with pytest.raises(ApiError): engines.pixel("../x/y", tmp_path / "o.png")
def test_key_never_leaks():
    config.save_keys({"gemini": "AIzaSECRETKEY999"}); assert "AIzaSECRET" not in str(ApiError("فشل https://x?key=AIzaSECRETKEY999")); assert "AIzaSECRET" not in json.dumps(config.key_status())


def test_expression_sandbox():
    assert engines.expression("sin(x)^2+1") == "sin(x)**2+1"
    for e in ("__import__('os')", "x.__class__", "open('a')", "(lambda:1)()", "[1 for a in x]", "9**9999999"):
        with pytest.raises(ApiError): engines.expression(e)
def test_analytics():
    c = "المحتوى,عنوان الفيديو,المشاهدات,نسبة النقر إلى الظهور للمرات (%),متوسط نسبة المشاهدة (%)\nالإجمالي,,900,5,40\n" + "\n".join(f"v{i},قصة {i},{100 * i},{2 if i == 3 else 6},{60 if i == 3 else 40}" for i in range(1, 7)); r = channel.analyze(c); assert r["count"] == 6 and any("غيّر العنوان" in t for t in r["tips"])
    with pytest.raises(ApiError): channel.analyze("a,b\n1,2")
def test_similarity():
    b, _ = board.clean({"title": "الباب السري", "scenes": [{"type": "title", "text": "x", "narration": "وجد سليم باباً سرياً خلف المكتبة القديمة فدخل"}]}); channel.remember("p1", b); assert channel.similarity(b, "p2")[0] > .9 and channel.similarity(b, "p1")[0] == 0


def _wav(p, parts):
    x = np.concatenate([np.zeros(int(voice.SR * d)) if k == 0 else .3 * np.sin(2 * np.pi * 180 * np.arange(int(voice.SR * d)) / voice.SR) for k, d in parts]); voice.save(p, x)
def test_split_recording(tmp_path):
    _wav(tmp_path / "r.wav", [(0, .5), (1, 2), (0, .8), (1, 3), (0, .5)]); v = voice.split_recording(tmp_path / "r.wav", ["جملة أولى قصيرة هنا.", "وهذه جملة ثانية أطول قليلاً منها."], tmp_path, lambda m: None); assert abs(v[0]["dur"] - 2) < .5 and abs(v[1]["dur"] - 3) < .5
def test_gemini_tts(monkeypatch, tmp_path):
    config.save_keys({"gemini": "gem-key-12345678"}); _wav(tmp_path / "a.wav", [(1, 1.5)]); raw = (tmp_path / "a.wav").read_bytes(); S = []
    monkeypatch.setattr(net.requests, "request", lambda m, u, **k: S.append(k["json"]) or R(200, {"candidates": [{"content": {"parts": [{"inlineData": {"data": base64.b64encode(raw).decode()}}]}}]})); v = voice.speak("مرحبا بكم جميعاً", tmp_path / "o.wav", engine="gemini", log=lambda m: None); assert v["engine"] == "gemini" and len(v["words"]) == 3 and S[0]["generationConfig"]["speechConfig"]["voiceConfig"]["voice"] == "Charon"
def test_beats(tmp_path):
    x = np.zeros(voice.SR * 12); k = np.sin(2 * np.pi * 60 * np.arange(6000) / voice.SR) * np.exp(-np.arange(6000) / 1500)
    for i in range(24): x[int(i * .5 * voice.SR):][:6000] += k[:len(x[int(i * .5 * voice.SR):][:6000])]
    voice.save(tmp_path / "b.wav", x); b, _ = audio.beats(tmp_path / "b.wav"); assert abs(np.median(np.diff(b)) - .5) < .03


def test_files(tmp_path):
    assert inputs.add("a.png", io.BytesIO(jpg()), 0)["kind"] == "image"; assert inputs.get(inputs.add("ملف.txt", io.BytesIO("مرحبا".encode("cp1256")), 0)["id"])["chars"] == 5
    for n, d in (("a.exe", b"x"), ("a.png", b"not image"), ("a.mp4", b"bad"), ("a.txt", b"")):
        with pytest.raises(ApiError): inputs.add(n, io.BytesIO(d), 0)
def test_server_security():
    c = server.app.test_client(); assert c.get("/api/state").status_code == 200; assert c.get("/api/state", headers={"Host": "evil.com"}).status_code == 403; assert c.post("/api/projects", json={"topic": "x"}).status_code == 403
    for u in ("/api/projects/..%2f..%2fetc/file/video.mp4", "/../studio/config.py", "/keys.json", "/api/files/..%2f..%2fkeys"): assert c.get(u).status_code >= 400
    server.ACCESS["token"] = "pw123"
    try: assert c.get("/api/state").status_code == 401; assert c.post("/login", data={"p": "no"}).status_code == 200; assert c.get("/api/state").status_code == 401; c.post("/login", data={"p": "pw123"}); assert c.get("/api/state").status_code == 200
    finally: server.ACCESS["token"] = ""


# ---------- الرحلة كاملة بعقل وهمي ثم رسم وفحص حقيقيين
LINES = ["من يسرق دقيقة من المدينة كل ليلة؟", "كان آدم ساعاتياً عجوزاً لا ينام.", "في منتصف الليل رأى عقارب الساعة تعود إلى الخلف.", "ركض إلى البرج وحمل فانوسه.", "وهناك وجد طفلاً يخبئ الدقائق في صندوق.", "قال الطفل: أجمعها لأمي المريضة.", "صمت آدم، ثم أضاف دقيقة من عنده.", "فهل تعطي أنت دقيقة لمن يحتاجها؟"]
def brain(m, u, **k):
    if "wikipedia" in u: return R(200, {"query": {"pages": {"1": {"title": "ساعة", "fullurl": "https://ar.wikipedia.org/x", "extract": "الساعة آلة لقياس الوقت."}}}})
    if "googleapis" not in u: raise net.requests.ConnectionError()
    t = k["json"]["contents"][0]["parts"][0]["text"]
    if "needs_facts" in t: j = {"needs_facts": True, "queries": [{"q": "ساعة", "lang": "ar"}]}
    elif "concepts" in t: j = {"concepts": [{"title": f"فكرة {i}", "hook": "h", "angle": "a", "world": "برج الساعة", "style": "noir"} for i in range(3)], "best": 1}
    elif "حوّل هذا الجزء" in t: j = {"title": "سارق الدقائق", "style": "noir", "music": "mystery", "characters": [{"id": "adam", "name": "آدم", "look": {"outfit": "suit", "beard": "long", "hair": "#cccccc"}}, {"id": "kid", "name": "الطفل", "look": {"scale": .75}}], "scenes": [{"type": "story", "narration": l, "set": {"name": ["room", "village", "lab"][i % 3], "time": "night"}, "actors": [{"id": "adam", "x": 35, "actions": [{"do": ["think", "walk", "raise"][i % 3], "prop": "lantern"}]}] + ([{"id": "kid", "x": 70, "dir": "left", "actions": [{"do": "talk"}]}] if i > 3 else [])} for i, l in enumerate(LINES)]}
    elif "titles" in t: j = {"titles": ["سارق الدقائق", "من يسرق الوقت؟", "دقيقة واحدة"], "description": "وصف", "tags": ["قصص"], "hashtags": ["قصص"], "comment": "؟", "thumbnail": {"texts": ["من السارق؟"], "scene": 2}}
    elif "issues" in t: j = {"issues": []}
    else: j = {"title": "سارق الدقائق", "characters": [{"id": "adam", "name": "آدم"}], "lines": [{"speaker": "narrator", "say": l} for l in LINES], "facts": [{"claim": "الساعة آلة", "source": 1}], "notes": ["قصّرت البداية"]}
    return R(200, {"candidates": [{"content": {"parts": [{"text": json.dumps(j, ensure_ascii=False)}]}}]})


def test_whole_journey(monkeypatch):
    config.save_keys({"gemini": "gem-key-12345678"}); monkeypatch.setattr(net.requests, "request", brain); p = pl.create({"topic": "ساعاتي عجوز", "seconds": 20, "aspect": "16:9", "voice": "none", "draft": True, "approve": True}); pl.Q.get(); pl.patch(p["id"], status="working"); pl.Job(p["id"]).plan(); q = pl.load(p["id"])
    assert q["status"] == "review" and q["board"]["style"] == "noir" and len(q["board"]["scenes"]) == 8 and q["concepts"]["best"] == 1 and q["board"]["facts"][0]["url"].startswith("https://ar.wiki")
    b = q["board"]; b["scenes"] = b["scenes"][:3]; pl.edit(p["id"], b); pl.patch(p["id"], status="working"); pl.Job(p["id"]).make(); q = pl.load(p["id"]); assert q["status"] == "done" and not [r for r in q["out"]["qa"] if r["s"] == "bad"], q["out"]["qa"]; d = pl.folder(p["id"]); assert (d / "thumb2.jpg").exists() and "ar.wikipedia" in (d / "publish.txt").read_text("utf8") and "-->" in (d / "captions.srt").read_text("utf8")
def test_stop(monkeypatch):
    p = pl.create({"script": " ".join(LINES), "draft": True}); pl.Q.get(); (pl.folder(p["id"]) / "stop").touch()
    with pytest.raises(pl.Stopped): pl.Job(p["id"]).plan()
def test_offline_needs_text():
    with pytest.raises(ApiError): director.offline({"script": "قصير"})
def test_media_scene(monkeypatch, tmp_path):
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x240:d=3", "-f", "lavfi", "-i", "sine=d=3", "-shortest", str(tmp_path / "c.mp4")], check=True); m = inputs.add("c.mp4", open(tmp_path / "c.mp4", "rb"), 0); im = inputs.add("a.jpg", io.BytesIO(jpg()), 0)
    p = pl.create({"board": {"title": "وسائط", "scenes": [{"type": "clip", "media": m["id"]}, {"type": "image", "media": im["id"], "text": "صورتي", "narration": "هذه صورتي هنا"}, {"type": "manim", "expression": "sin(x)", "text": "موجة", "narration": "وهذه موجة"}]}, "voice": "none", "draft": True, "aspect": "1:1"}); pl.patch(p["id"], status="working"); pl.Job(p["id"]).make(); q = pl.load(p["id"]); assert q["status"] == "done" and not [r for r in q["out"]["qa"] if r["s"] == "bad"], q["out"]["qa"]
