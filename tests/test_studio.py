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
    net.COOL.clear(); (config.DATA / "keys.json").unlink(missing_ok=True); (config.DATA / "settings.json").unlink(missing_ok=True); monkeypatch.setattr(net, "nap", lambda s: None); monkeypatch.setattr(llm, "_ollama", lambda u: False)


def test_json_repair():
    assert llm.parse_json('كلام ```json\n{"a":[1,2,],}\n``` شكراً') == {"a": [1, 2]}
    assert llm.parse_json('<think>{"x":1}</think>{"a":1}') == {"a": 1}
    j = llm.parse_json('{"scenes":[{"a":1},{"b":2},{"c":"مقطو'); assert j["scenes"][:2] == [{"a": 1}, {"b": 2}]
    with pytest.raises(ValueError): llm.parse_json("لا شيء")


@pytest.mark.parametrize("bad", [{"scenes": [None, 5, "x", {"type": "zzz"}]}, {"scenes": [{"type": "chart", "data": "x"}], "characters": 7}, {"scenes": [{"type": "story", "actors": [{"id": "ghost"}], "camera": "wide", "fx": {"a": 1}, "set": "market", "props": [None, {"name": 3}], "sfx": 1}]}, {"scenes": [{"type": "number", "value": "abc"}, {"type": "list", "items": []}, {"type": "compare"}]}])
def test_board_never_breaks(bad):
    b, _ = board.clean(bad); f, _ = board.compile(b, [voice.speak(s["narration"], "", engine="none") for s in b["scenes"]]); assert f["dur"] > 2 and all(math.isfinite(s["dur"]) for s in f["scenes"])
def test_board_aliases():
    b, _ = board.clean({"characters": [{"id": "سليم", "name": "سليم"}], "scenes": [{"type": "story", "set": {"name": "market", "time": "sunset"}, "actors": [{"id": "سليم", "actions": ["walk", {"do": "speak"}]}]}]}); s = b["scenes"][0]; assert s["set"] == {"name": "village", "time": "dusk"} and [a["do"] for a in s["actors"][0]["actions"]] == ["walk"]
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
def test_seven_skills(): assert len(skills.CATALOG) == 13 and all(skills.parse("https://github.com/" + c["repo"]) for c in skills.CATALOG)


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
    monkeypatch.setattr(net, "download", lambda *a, **k: _zip({"p-main/README.md": "# pixelfx " * 9, "p-main/tools/render.mjs": js, "p-main/s.json": "{}", "p-main/src/fx/fire/torch.js": "1"})); skills.install("https://github.com/patch-gg/pixelfx"); monkeypatch.setenv("GEMINI_API_KEY", "x" * 12); m = engines.pixel("fire/torch", tmp_path / "o.png"); assert m["cols"] == 2 and m["count"] == 2 and m["py"] == 30 and "fire/torch" in director._pixels("pixel") and director._pixels("cartoon") == ""; skills.remove("pixelfx")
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
    assert q["status"] == "review" and q["board"]["style"] == "documentary" and len(q["board"]["scenes"]) == 8 and q["concepts"]["best"] == 1 and q["board"]["facts"][0]["url"].startswith("https://ar.wiki")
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


# ---------- دروس من أول فيديو حقيقي «همس من الغد»
WELL = {"title": "همس من الغد", "style": "cartoon", "music": "mystery", "characters": [{"id": "layla", "name": "ليلى", "voice": "f", "look": {"hairStyle": "long", "outfit": "dress", "top": "#d9584a", "scale": .82, "lashes": True, "skin": "light"}}, {"id": "future", "name": "ليلى الغد", "voice": "f", "look": {"hairStyle": "long", "outfit": "dress", "top": "#8fd0ff", "scale": .82, "lashes": True, "skin": "light"}}, {"id": "sheikh", "name": "الشيخ", "look": {"outfit": "robe", "top": "#3b4663", "hat": "turban", "beard": "long", "hair": "#e8e4dc"}}],
 "scenes": [
 {"type": "story", "narration": "قبل أن يردم أهل القرية البئر المرعبة، تسللت ليلى بفانوسها.", "set": {"name": "village", "time": "night"}, "actors": [{"id": "sheikh", "x": 8, "emotion": "angry", "actions": [{"do": "point", "on": "البئر", "for": 2}]}, {"id": "layla", "x": 44, "emotion": "curious", "actions": [{"do": "walk", "to": 56, "on": "تسللت"}]}], "props": [{"name": "well", "x": 64}, {"name": "lantern", "x": 40}], "fx": ["fog", "fireflies"], "key": ["قبل"], "image": {"prompt": "old village at night, a stone well, a scared girl"}},
 {"type": "story", "narration": "أطلت في الفوهة، فصرخ القاع: تراجعي!", "set": {"name": "mountains", "time": "night"}, "actors": [{"id": "layla", "x": 45, "emotion": "curious", "actions": [{"do": "look", "dir": "down"}]}], "props": [{"name": "well", "x": 58}], "fx": ["shockwave"], "sfx": [{"name": "hit", "on": "فصرخ"}], "key": ["تراجعي"], "transition": "cut"},
 {"type": "story", "narration": "قفزت للخلف، فهوت صخرة ضخمة حيث كانت تقف.", "set": {"name": "mountains", "time": "night"}, "actors": [{"id": "layla", "x": 45, "emotion": "scared", "actions": [{"do": "jump", "on": "قفزت"}]}], "props": [{"name": "well", "x": 80}, {"name": "rock", "x": 52}, {"name": "lantern", "x": 20}], "key": ["صخرة"], "transition": "cut"},
 {"type": "story", "narration": "لكن كيف عرف الصوت بالخطر قبل وقوعه؟", "set": {"name": "village", "time": "night"}, "actors": [{"id": "layla", "x": 50, "emotion": "curious", "actions": [{"do": "think", "on": "كيف"}]}], "props": [{"name": "lantern", "x": 35}], "fx": ["bokeh"], "key": ["كيف"], "camera": [{"shot": "medium", "target": "layla"}], "image": {"prompt": "close-up of a girl's face, half in shadow"}, "transition": "cut"},
 {"type": "story", "narration": "لم يكن صوت البئر، بل كان صوتها هي، يناديها من الغد!", "set": {"name": "cave", "time": "night"}, "actors": [{"id": "layla", "x": 24, "emotion": "surprised", "actions": [{"do": "raise", "prop": "lantern", "on": "البئر"}]}, {"id": "future", "x": 78, "dir": "left", "ghost": True, "emotion": "happy", "actions": [{"do": "wave", "on": "يناديها"}]}], "props": [{"name": "lantern", "x": 30}], "fx": ["godrays"], "pixel": ["arcane/rune"], "key": ["الغد"]},
 {"type": "story", "narration": "لو سمعت صوتك من الغد، ماذا تتمنى أن يخبرك؟", "set": {"name": "village", "time": "dawn"}, "actors": [{"id": "layla", "x": 40, "emotion": "happy", "actions": [{"do": "look", "dir": "camera", "on": "ماذا"}]}], "props": [{"name": "well", "x": 55}], "key": ["يخبرك"]}]}
def test_lessons_continuity():
    b, fx = board.clean(json.loads(json.dumps(WELL))); S = b["scenes"]; assert {s["set"]["name"] for s in S} == {"village"}
    assert not any(p["name"] == "lantern" for s in S for p in s["props"]) and S[0]["actors"][1]["carry"] == "lantern"
    assert S[2]["actors"][0]["actions"][0]["do"] == "dodge" and next(p for p in S[2]["props"] if p["name"] == "rock")["drop"]
    assert "كيف" not in S[3]["key"] and S[4]["pixel"] == [] and S[4]["actors"][1]["ghost"] and S[1]["actors"][0]["carry"] == "lantern" and "carry" not in S[5]["actors"][0]
def test_lessons_spacing_and_life():
    b, _ = board.clean(json.loads(json.dumps(WELL))); f, _ = board.compile(b, [voice.speak(s["narration"], "", engine="none") for s in b["scenes"]], aspect="9:16")
    for s in f["scenes"][:-1]:
        for p in s["props"]:
            if p.get("drop"): assert abs(p["x"] - s["actors"][0]["x"]) < 8; continue
            for a in s["actors"]: assert min(abs(p["x"] - x) for x in [a["x"]] + [z["to"] for z in a["actions"] if "to" in z]) >= 20, (p, a["x"])
        for a in s["actors"]:
            t = [0] + sorted(z["a"] for z in a["actions"]) + [s["dur"]]; assert max(y - x for x, y in zip(t, t[1:])) < 4.2
    assert not any(len(c["w"]) == 1 and len(d["w"]) >= 3 and abs(c["a"] - d["b"]) < .1 and not re.search("[.!؟]", d["w"][-1]) for d, c in zip(f["captions"], f["captions"][1:]))
def test_backdrop_prompt_has_nobody():
    p = images.backdrop_prompt("misty old village at night, a scared girl beside a stone well, close-up of her face, twisted dead tree", "village", "night", ["well"]); body = p.split("deserted")[0]; assert "girl" not in body and "well" not in body and "face" not in body and "twisted dead tree" in body
def test_one_look_for_all_places(monkeypatch, tmp_path):
    config.save_keys({"cloudflare": "cf-token-123456", "cloudflare_account": "acc"}); n = []
    def get(pr, out, **k):
        n.append(pr)
        if "sunset" in pr: return None
        out.write_bytes(jpg(w=540, h=960)); return {"source": "x", "license": "y", "ai": True}
    monkeypatch.setattr(images, "get", get); bd = json.loads(json.dumps(WELL)); bd["scenes"] = bd["scenes"][:2]; p = pl.create({"board": bd, "voice": "none", "draft": True}); pl.patch(p["id"], status="working"); pl.Job(p["id"]).make(); assert len(n) == 1 and "girl" not in n[0] and pl.load(p["id"])["status"] == "done"


# ---------- دروس من التعليق على 62%
def test_stop_interrupts_waiting_model(monkeypatch):
    import threading
    config.save_keys({"gemini": "gem-key-12345678"}); monkeypatch.setattr(net.requests, "request", lambda *a, **k: threading.Event().wait(30)); t0 = time.time(); flag = {"x": 0}
    def halt():
        flag["x"] += 1
        if flag["x"] > 3: raise pl.Stopped()
    net.LOCAL.cancel = halt
    try:
        with pytest.raises(pl.Stopped): llm.ask("s", "u")
    finally: net.LOCAL.cancel = None
    assert time.time() - t0 < 5
def test_hung_model_moves_on(monkeypatch):
    import threading
    config.save_keys({"gemini": "gem-key-12345678", "groq": "gsk-key-12345678"}); monkeypatch.setattr(llm, "_left", lambda: 1); real = net._send
    def req(m, u, **k):
        if "googleapis" in u: raise net.requests.Timeout()
        return R(200, {"choices": [{"message": {"content": "تم"}}]})
    monkeypatch.setattr(net.requests, "request", req); L = []; assert llm.ask("s", "u", log=L.append) == "تم" and any("لم يردّ خلال" in x for x in L)
def test_weak_answer_is_kept(monkeypatch):
    config.save_keys({"gemini": "gem-key-12345678"}); n = []
    monkeypatch.setattr(net.requests, "request", lambda m, u, **k: n.append(1) or R(200, {"candidates": [{"content": {"parts": [{"text": '{"v":%d}' % len(n)}]}}]}))
    def chk(j): raise llm.Weak("قصير", j)
    assert llm.ask("s", "u", js=True, check=chk) == {"v": 2} and len(n) == 2
def test_total_deadline(monkeypatch):
    config.save_keys({"gemini": "gem-key-12345678"}); monkeypatch.setattr(llm, "TOTAL", -1)
    with pytest.raises(ApiError): llm.ask("s", "u")
def test_resume_from_saved_script(monkeypatch):
    config.save_keys({"gemini": "gem-key-12345678"}); seen = []
    def req(m, u, **k):
        if "googleapis" in u: seen.append(k["json"]["contents"][0]["parts"][0]["text"][:4000])
        return brain(m, u, **k)
    monkeypatch.setattr(net.requests, "request", req); p = pl.create({"topic": "ساعاتي", "seconds": 20}); pl.patch(p["id"], status="working"); pl.Job(p["id"]).plan(); assert pl.load(p["id"])["status"] == "review"; pl.patch(p["id"], board=None, status="working"); seen.clear(); pl.Job(p["id"]).plan(); assert not any("needs_facts" in x for x in seen) and pl.load(p["id"])["board"]


def test_missing_browser_is_downloaded(monkeypatch):
    from studio import render
    have, calls = [], []
    class R: returncode = 0
    def run(cmd, **k):
        calls.append(cmd)
        if "playwright" in cmd: have.append("/x/chrome")
        return R()
    monkeypatch.setattr(render, "GOOD", set()); monkeypatch.setattr(render, "find_browser", lambda: have[0] if have else None)
    monkeypatch.setattr(render, "works", lambda e: True); monkeypatch.setattr(render.subprocess, "run", run)
    assert render.ensure_browser() == "/x/chrome" and any("install" in c for c in calls)
    n = len(calls); render.ensure_browser(); assert len(calls) == n


def test_failed_browser_download_is_clear(monkeypatch):
    from studio import render
    class R: returncode = 1
    monkeypatch.setattr(render, "GOOD", set()); monkeypatch.setattr(render, "find_browser", lambda: None)
    monkeypatch.setattr(render.subprocess, "run", lambda *a, **k: R())
    with pytest.raises(RuntimeError, match="run.sh"): render.ensure_browser()


def _doc(n=3):
    return board.clean({"title": "لغز القفل", "style": "documentary", "characters": [{"id": "a"}], "scenes": [{"type": "newspaper", "text": "اختفاء الساعة", "narration": "اختفت الساعة في صباح هادئ"}, {"type": "closeup", "object": "قفل", "narration": "كان القفل سليماً"}, {"type": "story", "set": {"name": "room"}, "actors": [{"id": "a", "x": 40, "actions": [{"do": "look"}]}], "narration": "وقف الحارس حائراً"}][:n]})[0]


def test_documentary_board():
    b = _doc(); assert [s["type"] for s in b["scenes"]] == ["newspaper", "closeup", "story"] and b["scenes"][1]["object"] in board.CLOSE + board.PROPS
    assert [s["sid"] for s in b["scenes"]] == ["s1", "s2", "s3"]
    b["scenes"].insert(0, b["scenes"].pop()); assert [s["sid"] for s in board.clean(b)[0]["scenes"]] == ["s3", "s1", "s2"]
    o = director.offline({"script": "اختفت الساعة من القصر. بحث الحارس في كل غرفة. وجد مفتاحاً غريباً تحت الباب. ثم رن الهاتف في الليل.", "style": "documentary"}); assert "newspaper" in [s["type"] for s in o["scenes"]]


def test_claude_brain(monkeypatch):
    config.save_keys({"anthropic": "sk-ant-test-1234567890", "gemini": "gem-key-12345678"}); seen = {}
    class R:
        def json(self): return {"content": [{"type": "thinking", "thinking": "x"}, {"type": "text", "text": '{"a":1}'}], "usage": {"input_tokens": 1_0000, "output_tokens": 2000}, "stop_reason": "end_turn"}
    def call(m, u, who, **k): seen.update(u=u, k=k, who=who); return R()
    monkeypatch.setattr(net, "call", call); llm.spent()
    assert llm.ask("s", "u", js=True, images=[("image/jpeg", b"x")]) == {"a": 1} and "anthropic.com" in seen["u"] and "temperature" not in seen["k"]["json"]
    assert abs(llm.spent() - .002) < 1e-9 and llm.spent() == 0
    config.save_settings({"llm": {"claude": "review"}}); assert llm.available()[0] == "gemini" and llm.available("review")[0] == "claude"
    config.save_settings({"llm": {"claude": "backup"}}); assert llm.available()[-1] == "claude"
    assert "1234567890" not in config.redact("x sk-ant-test-1234567890")


def test_claude_without_credit_falls_back(monkeypatch):
    config.save_keys({"anthropic": "sk-ant-test-1234567890", "gemini": "gem-key-12345678"}); log = []
    def call(m, u, who, **k):
        if who == "Claude": raise ApiError("Claude: 400 Your credit balance is too low", 400, fatal=True)
        class R:
            def json(self): return {"candidates": [{"content": {"parts": [{"text": "جاهز"}]}}]}
        return R()
    monkeypatch.setattr(net, "call", call); assert llm.ask("s", "u", log=log.append) == "جاهز" and any("رصيد" in x for x in log)


def test_review_ops_are_safe():
    from studio import review
    b = _doc(); ops = review.bind([{"do": "edit", "scene": 3, "set": {"set": {"time": "night"}, "evil": 1}}, {"do": "delete", "scene": 9}, {"do": "rm", "scene": 1}, {"do": "insert", "after": 1, "set": {"type": "closeup", "object": "key", "narration": "وجدوا مفتاحاً"}}, {"do": "delete", "scene": 2}, "x"], b)
    assert [o["do"] for o in ops] == ["edit", "insert", "delete"] and "evil" not in ops[0]["set"]
    r = review.apply(b, ops); assert [s["type"] for s in r["scenes"]] == ["newspaper", "closeup", "story"] and r["scenes"][1]["object"] == "key" and r["scenes"][2]["set"] == {"name": "room", "time": "night"} and r["scenes"][2]["sid"] == "s3"
    assert b["scenes"][2]["set"]["time"] == "day"
    assert review.bind([{"do": "delete", "scene": 1}, {"do": "edit", "scene": 1, "set": {"narration": "x"}}], b, True) == []
    f = {"dur": 9, "scenes": [{"sid": s["sid"], "start": i * 3, "dur": 3, "talk": 2} for i, s in enumerate(b["scenes"])]}
    L = review.items({"issues": [{"scene": 2, "problem": "قفل", "fix": "ليل", "ops": [{"do": "edit", "scene": 2, "set": {"object": "lock"}}]}, {"scene": 3, "problem": "بلا أثر", "ops": [{"do": "edit", "scene": 3, "set": {"set": {"name": "room"}}}]}, {"problem": ""}]}, b, "story", f, False)
    assert len(L) == 2 and L[0]["ops"] and L[0]["at"] == 3 and not L[1]["ops"]
    with pytest.raises(ValueError): review.items({"x": 1}, b, "story", f, False)


def test_three_reviewers_and_fix(monkeypatch):
    """فيديو حقيقي، ثم ملاحظات، ثم «أصلحه»، ثم نسخة جديدة، ثم تراجع."""
    from studio import review
    c = server.app.test_client(); H = {"X-Alf": "1"}; p = pl.create({"topic": "x", "board": _doc(), "voice": "none", "aspect": "9:16"}); i = p["id"]; job = pl.Job(i); asked = []
    pl.patch(i, brief={**p["brief"], "draft": True}, board={**p["board"], "previewed": 1}); config.save_keys({"gemini": "gem-key-12345678"})
    def ask(sys, user, **k):
        asked.append((sys.split(" في ")[0], [m for m, _ in k.get("images", ())]))
        if "صاحب القناة على لوحة" in sys: return k["check"]({"say": "صار ليلاً", "ops": [{"do": "edit", "scene": 3, "set": {"set": {"time": "night"}}}]})
        k["log"]("العقل: gemini / test"); return k["check"]({"summary": "جيد", "issues": [{"scene": 2, "problem": "القفل غير واضح " + str(len(asked)), "fix": "سأغيّره", "ops": [{"do": "edit", "scene": 2, "set": {"object": "watch"}}]}]})
    monkeypatch.setattr(llm, "ask", ask); job.make(); q = pl.load(i)
    assert q["status"] == "done" and len(q["review"]["team"]) == 4 and all(t["seen"] for t in q["review"]["team"]) and asked[1][1] == ["image/jpeg"] * 3 and asked[2][1] == ["audio/mpeg"]
    x = next(x for x in q["review"]["items"] if x["ops"] and x["scene"] == 2); r = c.post(f"/api/projects/{i}/fix", json={"ids": [x["id"]]}, headers=H).get_json(); assert r == {"done": 1, "failed": []}
    q = pl.load(i); assert q["board"]["scenes"][1]["object"] == "watch" and q["review"]["pending"] == 1 and q["status"] == "done"
    y = next(x for x in q["review"]["items"] if x["st"] == "open"); c.post(f"/api/projects/{i}/ignore", json={"id": y["id"]}, headers=H)
    assert review.tell(i, "اجعله ليلاً", print) == "صار ليلاً" and pl.load(i)["board"]["scenes"][2]["set"]["time"] == "night"
    c.post(f"/api/projects/{i}/undo", json={}, headers=H); assert pl.load(i)["board"]["scenes"][2]["set"]["time"] == "day"
    job.make(); q = pl.load(i); assert q["review"]["pending"] == 0 and y["problem"] in q["review"]["past"]


def test_review_failure_keeps_video(monkeypatch):
    from studio import review
    p = pl.create({"topic": "x", "board": _doc(2), "voice": "none"}); pl.patch(p["id"], brief={**p["brief"], "draft": True}); monkeypatch.setattr(review, "run", lambda *a: 1 / 0)
    pl.Job(p["id"]).make(); q = pl.load(p["id"]); assert q["status"] == "done" and q["out"]["dur"] > 0 and (pl.folder(p["id"]) / "video.mp4").exists()


def test_reviewers_without_brain():
    b = _doc(); p = pl.create({"topic": "x", "board": b, "voice": "none"}); pl.patch(p["id"], brief={**p["brief"], "draft": True}); pl.Job(p["id"]).make(); q = pl.load(p["id"])
    assert q["status"] == "done" and len(q["review"]["team"]) == 4 and not any(t["seen"] for t in q["review"]["team"])


# ---------- المطابقة: لوحتان حقيقيتان فشلتا سابقاً
import real_boards
from studio import match


def test_words_not_substrings():
    w = lambda t: [n for n, _, _ in match.things({"narration": t})]
    assert w("وقف أمام مرآته") == ["mirror"] and w("دخل القطار للنفق") == ["train", "tunnel"] and w("أضاءت المنارة البحر") == [] and w("عاد بعد ساعة") == [] and "clock" in w("دقت ساعة المدينة")
    assert match.root("يغلق") == match.root("أغلق") and w("سار بلا خريطة") == []


def test_real_boards_match_their_words():
    for bb in (real_boards.TRAIN, real_boards.SHADOW):
        b = board.clean(bb)[0]; assert match.gaps(b); z, fx = match.fit(b); assert not match.gaps(z) and fx and board.clean(z)[0]["scenes"][0]["props"] == z["scenes"][0]["props"]
    z = match.fit(board.clean(real_boards.TRAIN)[0])[0]; one = {p["name"]: p for p in z["scenes"][0]["props"]}
    assert {"train", "tunnel", "rails"} <= set(one) and one["train"]["to"] > 100 and "rock" not in one and z["scenes"][1]["set"]["name"] == "station" and z["scenes"][1]["props"][0]["still"]
    assert not any(p["name"] in ("lamp",) for s in z["scenes"] for p in s["props"])
    y = match.fit(board.clean(real_boards.SHADOW)[0])[0]; assert y["characters"][1]["look"]["kind"] == "shadow" and [s["set"]["name"] for s in y["scenes"]].count("room") == 6
    r = next(q for q in y["scenes"][4]["actors"][0]["actions"] if q["do"] == "run"); assert abs(r["to"] - y["scenes"][4]["actors"][0]["x"]) > 60 and r["on"] == "اندفع"
    assert match.fit(y)[0]["scenes"][1]["props"] == y["scenes"][1]["props"]


def test_new_shot_every_few_seconds():
    b = match.fit(board.clean(real_boards.SHADOW)[0])[0]; V = [dict(zip(("words", "dur"), voice.silent(s["narration"])), file=None) for s in b["scenes"]]; f, _ = board.compile(b, V)
    for s in f["scenes"][:-1]: t = [c["a"] for c in s["camera"]] + [s["dur"]]; assert max(y - x for x, y in zip(t, t[1:])) < 5.8


def test_fit_time_and_pace(tmp_path):
    p = pl.create({"topic": "x", "board": _doc(), "voice": "gemini", "seconds": 20}); j = pl.Job(p["id"]); w = [[i * .8, i * .8 + .7] for i in range(20)]
    V = [{"file": None, "dur": 16., "words": w, "engine": "gemini"}] * 2; O = j.fit_time(V, p["brief"], tmp_path); assert 12 < O[0]["dur"] < 14 and O[0]["words"][-1][1] < 14
    assert j.fit_time(V, {**p["brief"], "script": "نصي"}, tmp_path) is V
    config.write_json(config.DATA / "pace.json", {"gemini": 1.2}); config.save_keys({"gemini": "gem-key-12345678"}); assert director.pace({"voice": "gemini"}) == 1.2 and director.pace({"voice": "edge"}) == 1.85; (config.DATA / "pace.json").unlink()


def test_only_bad_backdrop_is_redone(monkeypatch):
    from studio import images
    from PIL import Image
    p = pl.create({"topic": "x", "board": real_boards.TRAIN, "voice": "none", "images": "ai"}); pl.patch(p["id"], brief={**p["brief"], "draft": True}); made, seen = [], {}
    def get(pr, out, **k): made.append(pr); Image.effect_noise((400, 700), 60).convert("RGB").save(out); return {"source": "t", "license": "t", "provider": "t", "ai": True}
    def look(f, pr): seen[f] = seen.get(f, 0) + 1; return False if len(seen) == 2 else "dup" if len(seen) == 3 else True
    monkeypatch.setattr(images, "get", get); monkeypatch.setattr(images, "look", look); pl.Job(p["id"]).make(); q = pl.load(p["id"]); L = " ".join(x["m"] for x in q["log"])
    assert q["status"] == "done" and "أعيد توليدها وحدها" in L and "رسمتها كلها" not in L and not any("train" in x or "tunnel" in x for x in made)


def test_preview_fixes_picture_before_render(monkeypatch):
    p = pl.create({"topic": "x", "board": _doc(), "voice": "none"}); pl.patch(p["id"], brief={**p["brief"], "draft": True}); config.save_keys({"gemini": "gem-key-12345678"}); n = []
    def ask(sys, user, **k):
        n.append(len(k.get("images", ()))); pre = "قبل صناعة الفيديو" in user
        return k["check"]({"summary": "ملاحظة", "issues": [{"scene": 3, "problem": "المشهد نهار", "fix": "ليل", "ops": [{"do": "edit", "scene": 3, "set": {"set": {"time": "night"}, "narration": "نص آخر"}}, {"do": "delete", "scene": 1}]}] if pre else []})
    monkeypatch.setattr(llm, "ask", ask); pl.Job(p["id"]).make(); q = pl.load(p["id"]); s = q["board"]["scenes"]
    assert n[0] == 3 and len(s) == 3 and s[2]["set"]["time"] == "night" and s[2]["narration"] == "وقف الحارس حائراً" and q["undo"] and q["board"]["previewed"]
    k = len(n); pl.Job(p["id"]).make(); assert len(n) == k + 4  # لا يعيد النظرة على اللوحة نفسها


def test_busy_reviewer_retries_and_says_so(monkeypatch):
    from studio import review
    b = board.number(_doc()); p = pl.create({"topic": "x", "board": b, "voice": "none"}); job = pl.Job(p["id"]); n = []
    def flaky(): n.append(1); return "ok" if len(n) == 3 else (_ for _ in ()).throw(ApiError("Gemini: عطل مؤقت في الخادم (503)", 503))
    assert review.again(job, "م", flaky) == "ok" and len(n) == 3
    with pytest.raises(ApiError): review.again(job, "م", lambda: (_ for _ in ()).throw(ApiError("المفتاح غير صحيح (401)", 401)))
    config.save_keys({"gemini": "gem-key-12345678"}); monkeypatch.setattr(llm, "ask", lambda *a, **k: (_ for _ in ()).throw(ApiError("Gemini (503)", 503))); pl.patch(p["id"], brief={**p["brief"], "draft": True}); job.make(); q = pl.load(p["id"])
    assert q["status"] == "done" and not any(t["seen"] for t in q["review"]["team"]) and "لم يفحص" in " ".join(x["m"] for x in q["log"]) and not q["board"].get("previewed")


def test_easy_questions_save_the_strong_model(monkeypatch):
    config.save_keys({"gemini": "gem-key-12345678", "cloudflare": "cf-key-12345678", "cloudflare_account": "a" * 32}); L = []
    monkeypatch.setattr(llm, "_gemini", lambda m, *a: L.append(m) or "نعم"); llm.ask("s", "u", light=True); llm.ask("s", "u"); assert "lite" in L[0] and "lite" not in L[1]
    monkeypatch.setattr(llm, "_gemini", lambda *a: (_ for _ in ()).throw(ApiError("x (503)", 503))); monkeypatch.setattr(llm, "_openai", lambda b, k, w, m, *a: L.append(m) or "نعم"); llm.ask("s", "u", images=[("image/jpeg", b"x")]); assert "gemma" in L[-1]
