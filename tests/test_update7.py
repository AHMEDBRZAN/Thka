"""التحديث السابع: الأصوات، اختيار المهارات، الدروس، القتال والمونتاج، ومكتبة القصص."""
import base64, json, pathlib, subprocess
import numpy as np, pytest
from studio import board, channel, config, director, inputs, match, net, skills, voice, voices

ROOT = pathlib.Path(__file__).resolve().parents[1]
@pytest.fixture(autouse=True)
def fresh(tmp_path, monkeypatch):
    for k in ("DATA", "SKILLS", "UPLOADS"): monkeypatch.setattr(config, k, tmp_path / k.lower() if k != "DATA" else tmp_path)
    config.SKILLS.mkdir(); config.UPLOADS.mkdir(); net.COOL.clear(); skills._CACHE.clear(); yield; net.COOL.clear()


def tone(sec=1.2):
    p = config.DATA / "t.wav"; t = np.arange(int(voice.SR * sec)) / voice.SR; voice.save(p, .4 * np.sin(2 * np.pi * 180 * t) * (.6 + .4 * np.sin(9 * t))); return p.read_bytes()


class R:
    def __init__(s, code=200, j=None, b=b""): s.status_code, s.j, s.content, s.text, s.headers = code, j, b, json.dumps(j or {}), {}
    def json(s): return s.j


CH = [{"id": "kid", "voice": "f", "look": {"scale": .75}}, {"id": "old", "voice": "m", "look": {"scale": 1, "beard": "long"}}, {"id": "man", "voice": "m", "look": {"scale": 1}}]


def test_cast_is_distinct_and_stable():
    for e in ("gemini", "orpheus", "edge"):
        n = voices.narrator(e, "auto"); a = voices.cast(e, CH, n); assert a == voices.cast(e, CH, n) and n not in a.values()
        T = voices.table(e); assert [T[a[c["id"]]][0] for c in CH] == ["f", "m", "m"] and len(set(a.values())) == 3
    assert len(voices.GEMINI) == 30 and voices.cast("gemini", CH, "gemini:Charon")["old"] == "gemini:Algenib"


def test_order_prefers_real_voices_over_edge():
    assert voices.chain() == ["edge"]; config.save_keys({"gemini": "g" * 20, "groq": "q" * 20, "eleven": "e" * 20}); config.write_json(voices.FILE(), {"eleven": {"eleven:abc": ["m", "x"]}})
    assert voices.chain() == ["orpheus", "gemini", "edge"] and voices.chain("orpheus:noura")[0] == "orpheus" and voices.chain("eleven:abc")[0] == "eleven" and voices.chain("auto", "none") == []


def test_one_voice_for_whole_film(monkeypatch, tmp_path):
    """ينفد Gemini في السطر الثالث: الفيديو كله يعاد بصوت Orpheus، ولا يختلط صوتان."""
    config.save_keys({"gemini": "g" * 20, "groq": "q" * 20}); W, n = tone(), {"g": 0, "o": []}
    def req(m, u, **k):
        if "generativelanguage" in u:
            n["g"] += 1; return R(200, {"candidates": [{"content": {"parts": [{"inlineData": {"data": base64.b64encode(W).decode()}}]}}]}) if n["g"] < 3 else R(429, {"error": "quota"})
        if "audio/speech" in u: n["o"].append(k["json"]); return R(200, b=W)
        return R(400, {})
    monkeypatch.setattr(net.requests, "request", req); monkeypatch.setattr(net, "nap", lambda s: None); L = [{"text": f"جملة رقم {i} من القصة", "speaker": "man" if i == 1 else "narrator"} for i in range(5)]; log = []
    V = voice.film(L, tmp_path, want="gemini:Charon", chars=CH, log=log.append); assert [v["engine"] for v in V] == ["orpheus"] * 5 and V[1]["voice"] != V[0]["voice"] == V[4]["voice"] and any("لا يتبدل" in x for x in log)
    assert all(len(v["words"]) == 5 for v in V); k = len(n["o"]); net.COOL.fail("tts:gemini", net.ApiError("x", 429)); voice.film(L, tmp_path, want="gemini:Charon", chars=CH, log=log.append); assert len(n["o"]) == k  # محفوظة


def test_gemini_second_way_and_style(monkeypatch):
    config.save_keys({"gemini": "g" * 20}); W, S = tone(), []
    def req(m, u, **k): S.append((u, k["json"])); return R(400, {}) if "generateContent" in u else R(200, {"output_audio": {"data": base64.b64encode(W).decode()}})
    monkeypatch.setattr(net.requests, "request", req); v = voice.one("مرحبا بكم", config.DATA / "o.wav", "gemini:Fenrir", style=voices.style("iraqi", emotion="scared"))
    assert v["engine"] == "gemini" and S[1][0].endswith("/interactions") and S[1][1]["generation_config"]["speech_config"][0]["voice"] == "Fenrir" and "Iraqi" in json.dumps(S[1][1])


def test_orpheus_splits_and_terms(monkeypatch):
    config.save_keys({"groq": "q" * 20}); W, S = tone(), []; t = "هذه جملة طويلة من القصة، وفيها وقفة. " * 12
    monkeypatch.setattr(net.requests, "request", lambda m, u, **k: S.append(k.get("json")) or (R(200, b=W) if "speech" in u else R(400, {}))); voice.one(t, config.DATA / "o.wav", "orpheus:aisha"); S = [s for s in S if s]
    assert len(S) > 2 and all(len(s["input"]) <= 200 and s["voice"] == "aisha" for s in S) and " ".join(s["input"] for s in S).split() == t.split()
    monkeypatch.setattr(net.requests, "request", lambda *a, **k: R(400, {"error": "requires terms acceptance"}))
    with pytest.raises(net.ApiError, match="موافقتك"): voice.orpheus("مرحبا")


def test_hamsa_and_eleven_requests(monkeypatch):
    config.save_keys({"hamsa": "h" * 20, "eleven": "e" * 20}); W, S = tone(), []; monkeypatch.setattr(net.requests, "request", lambda m, u, **k: S.append((u, k)) or R(200, b=W)); voice.one("شلونكم", config.DATA / "o.wav", "hamsa:Lyali", dialect="iraqi"); config.write_json(voices.FILE(), {"eleven": {"eleven:abc": ["m", "x"]}}); voice.one("مرحبا", config.DATA / "o.wav", "eleven:abc")
    assert S[0][1]["json"]["dialect"] == "irq" and S[0][1]["headers"]["Authorization"].startswith("Token ") and S[1][0].endswith("/abc")


def put(sid, words):
    d = config.SKILLS / sid; d.mkdir(); (d / "SKILL.md").write_text("---\nname: x\ndescription: " + words + "\n---\n" + "\n".join(f"# Shot camera motion {i}\n" + (words + " timing easing scene. ") * 45 for i in range(4))); config.write_json(d / "_alf.json", {"id": sid, "title": sid, "enabled": True, "description": words})


def test_only_relevant_skills_are_read():
    for c in skills.CATALOG: put(c["id"], "guide")
    put("stickman-shorts", "stick figure"); put("mine", "camera")
    g, u = skills.context("board", "قصة فتى وثعلب في الصحراء anime أنمي"); assert 1 <= len(u) <= 3 and "<مهارة" in g and not set(u) & {"trader-skill", "pixelfx", "impeccable", "claude-video-vision", "stickman-shorts"}  # العطل القديم: مع ثماني مهارات لم تُقرأ أي واحدة
    assert "trader-skill" in [m["id"] for m in skills.choose("script", "كيف تعمل البورصة ولماذا تهبط الأسهم")] and "trader-skill" not in [m["id"] for m in skills.choose("script", "قصة ساعاتي في بغداد")]
    assert "claude-video-vision" in [m["id"] for m in skills.choose("board", "قلد إيقاعه فيديو مرفق")] and "pixelfx" in [m["id"] for m in skills.choose("board", "بطل لعبة pixel بكسل")]


def test_lessons():
    channel.learn("اجعل المشاهد الليلية أوضح قليلاً"); channel.learn("اجعل المشاهد الليلية أوضح قليلا"); channel.learn("قصير"); assert len(channel.lessons()) == 1 and "الليلية" in director.lessons(); channel.forget(0); assert "الليلية" not in director.lessons()


def test_measure_reference_video():
    p = config.DATA / "v.mp4"; subprocess.run(["ffmpeg", "-y", "-v", "error"] + sum((["-f", "lavfi", "-t", "1", "-i", f"color={c}:s=160x90:r=24"] for c in ("red", "white", "blue", "yellow")), []) + ["-filter_complex", "concat=n=4:v=1:a=0", str(p)], check=True)
    s = inputs.measure({"path": p, "dur": 4, "name": "v"}, lambda x: 0); assert "4 لقطة" in s and "سريع" in s


def fight(n="تقدم البطل نحو خصمه بهدوء وثقة، ثم ضرب ضربة قوية هزت الأرض كلها تحت أقدامهم، فسقط الخصم مذهولا ولم يصدق ما رأى"):
    b, _ = board.clean({"title": "قتال", "style": "anime", "characters": [{"id": "a"}, {"id": "b"}], "scenes": [{"type": "story", "narration": n, "tone": "danger", "wet": True, "transition": "whip", "set": {"name": "city", "time": "dusk"}, "actors": [{"id": "a", "x": 38, "actions": [{"do": "punch", "on": "ضرب", "for": 1.2}]}, {"id": "b", "x": 60, "dir": "left", "actions": [{"do": "fall", "on": "فسقط"}]}], "fx": ["impact"], "camera": [{"shot": "wide"}]}]}); w, d = voice.silent(n); return board.compile(b, [{"file": None, "words": w, "dur": d}])[0]


def test_fight_editing_and_impact():
    q = fight()["scenes"][0]; assert q["tone"] == "danger" and q["wet"] and q["transition"] == "whip" and 1 <= len(q["hits"]) <= 2 and any(h.get("ground") for h in q["hits"])
    A = [c["a"] for c in q["camera"]]; h = q["hits"][0]["a"]; assert len(A) >= 4 and A == sorted(A) and any(-.2 < h - a < .2 for a in A) and min(y - x for x, y in zip(A, A[1:])) < 1 and {"extreme", "wide"} <= {c["shot"] for c in q["camera"]}


def test_no_still_camera_in_stories():
    s = {"type": "story", "narration": "", "actors": [{"id": "a", "x": 50, "actions": []}], "props": [], "camera": [{"a": 0, "shot": "wide", "move": "still"}]}; c = match.cuts(s, 12, [3, 6, 9]); assert all(x["move"] != "still" for x in c[:1]) and len(c) >= 4


def test_engine_draws_update7(tmp_path):
    from studio import render
    f = fight(); f.update(w=360, h=640)
    for sty in ("anime", "chalk", "silhouette", "pixel", "neon"):
        g = {**f, "style": sty}; h = f["scenes"][0]["hits"][0]["a"]
        with render.Stage(g, tmp_path) as st:
            for t in (.4, h + .02, h + .06, h + .2, h + 1): assert len(st.shot(t)) > 3000
            assert not st.errors, st.errors


def test_voice_and_story_routes(monkeypatch):
    """أزرار «استمع» و«القصص» و«الدروس» من الخادم نفسه، لا من الدوال وحدها."""
    import time
    from studio import server
    c = server.app.test_client(); H = {"X-Alf": "1"}; config.save_keys({"gemini": "g" * 20}); W, n = tone(), []
    monkeypatch.setattr(net.requests, "request", lambda m, u, **k: n.append(u) or R(200, {"candidates": [{"content": {"parts": [{"inlineData": {"data": base64.b64encode(W).decode()}}]}}]}))
    def done(r):
        t = r.get_json(); assert r.status_code == 200, t
        for _ in range(100):
            if t["status"] != "working" and t["status"] in ("ok", "error"): break
            time.sleep(.05); t = c.get("/api/task/" + t["id"], headers=H).get_json()
        assert t["status"] == "ok", t; return t["result"]
    for v in ("gemini:Algieba", "auto", "gemini:Algieba"): u = done(c.post("/api/voice/test", json={"voice": v, "dialect": "iraqi"}, headers=H)); assert c.get(u, headers=H).data[:4] == b"RIFF"
    assert len(n) == 2 and c.post("/api/voice/test", json={"voice": "../x"}, headers=H).status_code == 400
    assert len(c.get("/api/stories", headers=H).get_json()) == 13 and c.post("/api/settings", json={"voice": {"name": "gemini:Kore"}}, headers=H).get_json()["voice"]["name"] == "gemini:Kore"
    channel.learn("اجعل النهاية أهدأ من فضلك"); assert c.get("/api/channel", headers=H).get_json()["lessons"]; c.post("/api/lessons/0/forget", headers=H); assert not channel.lessons(); done(c.post("/api/voice/refresh", headers=H))


def test_render_resumes_finished_parts(tmp_path, monkeypatch):
    """انقطاع في منتصف الرسم: ما اكتمل لا يُرسم ثانية، وتغيير الفيلم يبدأ من جديد."""
    from studio import render
    monkeypatch.setattr(render, "ensure_browser", lambda: "x"); n = []
    class Ex:
        def __init__(s, *a, **k): pass
        def __enter__(s): return s
        def __exit__(s, *a): pass
        def submit(s, f, j):
            import concurrent.futures as cf
            q = cf.Future(); n.append(j[3])
            if len(n) == 3: q.set_exception(RuntimeError("انقطاع"))
            else: subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-t", "1", "-i", "color=red:s=64x64", j[6]], check=True); pathlib.Path(j[6] + ".ok").touch(); q.set_result(j[6])
            return q
    monkeypatch.setattr(render.cf, "ProcessPoolExecutor", Ex); f = {"fps": 30, "dur": 30, "x": 1}
    render.render(f, tmp_path, tmp_path / "o.mp4", workers=2); assert n == [0, 180, 360, 540, 720, 360] and (tmp_path / "o.mp4").exists()  # يعيد الجزء الناقص وحده
    assert not (tmp_path / "stop").exists() and render._sign(f, tmp_path, False) != render._sign({**f, "x": 2}, tmp_path, False)


def test_interrupted_project_resumes_alone(monkeypatch, tmp_path):
    from studio import pipeline as pl
    monkeypatch.setattr(config, "PROJECTS", tmp_path / "pr"); config.PROJECTS.mkdir(); monkeypatch.setattr(pl.threading, "Thread", lambda **k: type("T", (), {"start": lambda s: 0})())
    b, _ = board.clean({"title": "x", "scenes": [{"type": "title", "text": "مرحبا", "narration": "مرحبا"}]}); p = pl.create({"topic": "x", "board": b, "voice": "none"}); q = []; monkeypatch.setattr(pl, "Q", type("Q", (), {"put": lambda s, x: q.append(x)})())
    for i in range(4): pl.patch(p["id"], status="working", stage="أرسم"); pl.start()
    assert q == [(p["id"], "make")] * 3 and pl.load(p["id"])["status"] == "stopped"


def test_blender_arabic(tmp_path, monkeypatch):
    """العنوان المجسم: حروف موصولة، بترتيب العين، والأرقام سليمة."""
    import json, pathlib, shutil, subprocess, types
    from studio.adapters import engines
    assert engines.shaped("Hello 3") == "Hello 3" and engines.shaped("سنة 2026").startswith("2026 ")
    v = engines.shaped("لا بيت"); assert v == "\ufe96\ufef4\ufe91 \ufefb"
    seen = {}
    def run(c, **k): seen.update(json.loads(pathlib.Path(c[-1]).read_text("utf8"))); pathlib.Path(seen["out"]).write_bytes(b"x"); return types.SimpleNamespace(stdout="", stderr="", returncode=0)
    monkeypatch.setattr(shutil, "which", lambda n: "/usr/bin/" + n); monkeypatch.setattr(engines, "font_for", lambda s, f: "f.ttf"); monkeypatch.setattr(subprocess, "run", run)
    assert engines.scene("blender", {"text": "لا بيت"}, tmp_path, 4, {"bg": "#000000"}, (100, 100), still=True).exists() and seen["text3d"] == v and seen["font"] == "f.ttf"
    engines.scene("blender", {"text": "ألف قصة وفكرة"}, tmp_path, 4, {"bg": "#000000"}, (1080, 1920), still=True); assert seen["text3d"] == engines.shaped("ألف قصة") + "\n" + engines.shaped("وفكرة")
    engines.scene("blender", {"text": "ألف قصة وفكرة"}, tmp_path, 4, {"bg": "#000000"}, (1920, 1080), still=True); assert "\n" not in seen["text3d"]


# ---- التحديث 1.9: الحركة والذاكرة والأصوات
from studio import memory, motion, render


def _pr(cams=None, act=None, shots=None, hz=.5, n=24, dur=4.):
    at = [{"t": i * dur / n, "cam": cams(i) if cams else [1200, 0, 1], "hz": hz, "act": [act(i)] if act else []} for i in range(n)]
    return [{"i": 0, "dur": dur, "at": at, "shots": shots or [{"a": 0, "shot": "wide", "target": None, "move": "push", "cut": False, "prop": None}]}]


def _bd(**k):
    a = {"id": "a", "x": 50, "actions": []}; return board.clean({"title": "ت", "characters": [{"id": "a", "name": "سعد"}], "scenes": [{"type": "story", "narration": "سار سعد", "speaker": k.pop("speaker", "narrator"), "set": {"name": "village", "time": "day"}, "actors": [a], "camera": [{"shot": "wide", "move": "push"}], **k}]})[0]


def _ac(i, **k): return {"id": "a", "x": 1200, "pc": 50, "sx": .5, "top": .4, "face": .48, "foot": .68, "fw": .1, "turn": 1, "v": 0, "low": 0, "kind": "human", **k}


def test_motion_reviewer_catches_each_fault():
    code = lambda pr, b=None: {x["code"] for x in motion.audit(pr, b or _bd())}
    assert code(_pr(act=lambda i: _ac(i))) == set()
    assert "giant" in code(_pr(act=lambda i: _ac(i, face=.2)))
    assert "shaky" in code(_pr(cams=lambda i: [1200 + 60 * (i % 2), 0, 1]))
    assert "fast" in code(_pr(cams=lambda i: [1200 + 200 * i, 0, 1]))
    assert "backward" in code(_pr(act=lambda i: _ac(i, v=-300)))
    assert "dizzy" in code(_pr(act=lambda i: _ac(i, turn=(-1) ** (i // 4))))
    assert "unseen" in code(_pr(act=lambda i: _ac(i, sx=1.2)), _bd(speaker="a"))
    q = {"shot": "medium", "target": "a", "move": "push", "prop": None}; assert "jump" in code(_pr(shots=[{**q, "a": 0, "cut": False}, {**q, "a": 2, "cut": True}]))
    b, ok = motion.mend(_bd(speaker="a"), [{"code": "unseen", "scene": 1, "id": "a", "text": ""}]); assert ok and b["scenes"][0]["camera"][0]["target"] == "a" and board.clean(b)[0]["scenes"][0]["calm"]


def test_picture_stays_glued_to_people(tmp_path):
    from PIL import Image
    Image.new("RGB", (576, 1024), "#caa").save(tmp_path / "bg.jpg"); b = _bd(camera=[{"shot": "wide", "move": "push"}, {"shot": "medium", "target": "a", "move": "push", "at": .5}]); f, _ = board.compile(b, [{"file": None, "dur": 6., "words": [[0, 1], [1, 2]], "engine": "x"}], aspect="9:16", images={0: "/p/bg.jpg"}, quality=540)
    with render.Stage(f, tmp_path) as st: P = st.probe()[0]["at"]
    r = [(a["hz"] - a["act"][0]["foot"]) / a["cam"][2] for a in P]; assert max(r) - min(r) < 1e-6 and not motion.audit([{"dur": 6.5, "shots": [], "at": P} | {"shots": [{"a": 0, "shot": "wide", "target": None, "move": "push", "cut": False, "prop": None}]}], b)


def test_memory_is_permanent(monkeypatch, tmp_path):
    memory.seen(["shaky"], "أ"); memory.seen(["shaky"], "ب"); L = memory.listing(); assert next(x for x in L if x["k"] == "codes:shaky")["n"] == 2 and memory.CODES["shaky"][1] in director.lessons()
    assert memory.spell("شاب شعر الرجل", "شابَ شَعْرُ الرجل") and "شَعْرُ" in memory.voiced("كان شعر جميل") and memory.voiced("بلا تغيير") == "بلا تغيير"
    memory.note("خلفية فيها سيارات حديثة في قصة قديمة", "أعدت رسمها"); memory.note("خلفية فيها سيارات حديثة في قصة قديمة", ""); assert [x["n"] for x in memory.book()["notes"]][-1] == 2
    for x in memory.listing()[::-1]: memory.forget(x["k"])
    assert memory.listing() == []


def test_each_character_has_own_orpheus_voice_and_name_tag():
    C = [{"id": i, "name": n, "voice": g, "look": {}} for i, n, g in (("a", "سعد", "m"), ("b", "علي", "m"), ("c", "ليلى", "f"), ("d", "نور", "f"))]; w = voices.cast("orpheus", C, "orpheus:sultan"); assert len({*w.values(), "orpheus:sultan"}) == 5
    f, _ = board.compile(_bd(speaker="a"), [voice.caption("سار سعد")], aspect="9:16"); assert f["captions"][0]["who"] == "سعد"


def test_old_backgrounds_survive_new_prompt(monkeypatch):
    from studio import pipeline as pl, images
    from PIL import Image
    p = pl.create({"topic": "x", "board": _bd(), "voice": "none"}); job = pl.Job(p["id"]); w = job.dir / "work"; w.mkdir(); b = pl.load(p["id"])["board"]; k = job.spot(b["scenes"], [0], ("village", "day"), 0, p["brief"], b["style"], True)[1]; assert k != job.spot(b["scenes"], [0], ("village", "day"), 0, p["brief"], b["style"])[1]
    Image.new("RGB", (90, 160)).save(w / f"{k}.jpg"); config.write_json(w / f"{k}.json", {"ok": True}); monkeypatch.setattr(images, "get", lambda *a, **q: 1 / 0); im, cr = job.art(b, {**p["brief"], "images": "ai"}, [{"dur": 2}], w, config.settings(), 1080, 1920, []); assert im[0].endswith(k + ".jpg") and cr[0]["hz"] == .5


# ---- الشخصيات المصوّرة
from studio import cast, tales


def test_every_star_draws_walks_and_talks(tmp_path):
    ids = list(cast.every()); assert len(ids) >= 19
    for m in cast.every().values(): assert m["v"]["front"]["face"]["eyes"] and m["v"]["side"] and m["v"]["back"]
    ch = [{"id": i, "name": cast.meta(i)["name"], "voice": "m", "look": {"puppet": i}} for i in ids]
    sc = [{"type": "story", "narration": "مرحبا يا صديقي", "speaker": i, "set": {"name": "village", "time": "day"}, "actors": [{"id": i, "x": 30, "actions": [{"do": a, "at": .1} if a != "walk" else {"do": "walk", "to": 70, "at": .1}]}]} for i in ids for a in ("walk",)] + [{"type": "story", "narration": "كلام", "set": {"name": "village", "time": "day"}, "actors": [{"id": "fox", "x": 50, "actions": [{"do": a, "at": .05}]}]} for a in board.ACTIONS]
    b, _ = board.clean({"title": "نجوم", "style": "stars", "characters": ch[:12], "scenes": [s for s in sc if s["actors"][0]["id"] in {c["id"] for c in ch[:12]}]}); f, _ = board.compile(b, [voice.caption(s["narration"]) for s in b["scenes"]], aspect="9:16", quality=360); f["env"] = [.6] * 6000
    assert {c["look"]["kind"] for c in b["characters"]} == {"puppet"}
    with render.Stage(f, tmp_path) as st:
        A = [st.shot(s["start"] + s["dur"] * .5) for s in f["scenes"][:-1]]; assert not st.errors and not st.warnings and len(set(A[:12])) == 12


def test_stars_style_casts_everyone_and_keeps_voices_apart():
    b, _ = board.clean({"title": "x", "style": "stars", "characters": [{"id": "j", "name": "جد", "voice": "m", "look": {"beard": "long"}}, {"id": "g", "name": "بنت", "voice": "f", "look": {"scale": .7}}, {"id": "f", "name": "ثعلب", "look": {"kind": "fox"}}], "scenes": [{"type": "title", "text": "س", "narration": "س"}]}); P = [c["look"]["puppet"] for c in b["characters"]]; assert P[0] == "salem" and P[2] == "fox" and cast.meta(P[1])["voice"] == "f"
    w = voices.cast("orpheus", b["characters"], "orpheus:sultan"); t = voices.tints(w, "orpheus:sultan", b["characters"]); assert len({(w[c], t[c]) for c in w}) == 3 and t["g"] > 0 > t["j"]
    assert board.clean({"title": "x", "characters": [{"id": "a", "look": {"kind": "puppet", "puppet": "../../data"}}], "scenes": [{"type": "title", "text": "س", "narration": "س"}]})[0]["characters"][0]["look"]["kind"] == "human" and cast.file("..", "keys.json") is None


def test_new_character_from_picture(monkeypatch, tmp_path):
    from PIL import Image, ImageDraw
    from studio import llm
    im = Image.new("RGB", (500, 900), "white"); d = ImageDraw.Draw(im); d.ellipse((130, 60, 370, 320), fill="#e8b48c"); d.rectangle((160, 310, 340, 600), fill="#3355aa"); d.rectangle((170, 600, 235, 860), fill="#222"); d.rectangle((265, 600, 330, 860), fill="#222"); d.line((210, 260, 290, 260), fill="#702020", width=8); im.save(tmp_path / "a.png")
    def ask(s, u, **k): return k["check"]({"figures": [{"view": "front", "box": [200, 40, 800, 980]}]} if "locate" in s else {"eyes": [[330, 150, 60, 25], [670, 150, 60, 25]], "mouth": [500, 245, 160], "chin": 320, "legs_top": 690})
    monkeypatch.setattr(llm, "ask", ask); i = cast.add(tmp_path / "a.png", "سعيد", "m", "child", print); m = cast.meta(i); assert m["own"] and m["v"]["front"]["face"]["mouth"]
    q = Image.open(cast.file(i, "front.webp")).convert("RGBA"); x, y, _ = m["v"]["front"]["face"]["mouth"]; r = q.getpixel((int(x), int(y))); assert r[0] > 180 and q.getpixel((2, 2))[3] == 0  # الفم مُحي، والخلفية شفافة
    cast.remove(i); assert cast.meta(i) is None
    Image.effect_noise((500, 900), 200).convert("RGB").save(tmp_path / "n.png")
    with pytest.raises(net.ApiError): cast.add(tmp_path / "n.png", "س", "m", "child", print)
    with pytest.raises(net.ApiError): cast.remove("fox")


def test_places_need_no_quota(monkeypatch):
    from studio import pipeline as pl, images
    from PIL import Image
    for n in ("village", "forest", "alley", "office", "sea", "cave", "stage"):
        for t in board.TIMES:
            for a in ("9:16", "16:9", "1:1"): f = images.place(n, t, a); assert f and Image.open(f).size[0 if a == "9:16" else 1] >= 1000
    monkeypatch.setattr(images, "get", lambda *a, **k: None)
    for st, mode in (("stars", "auto"), ("cartoon", "ai")):  # النجوم دائماً، وغيرهم حين تنتهي الحصة
        b = board.clean({**_bd(), "style": st})[0]; p = pl.create({"topic": "x", "board": b, "voice": "none", "aspect": "9:16"}); w = pl.Job(p["id"]).dir / "work"; w.mkdir()
        im, cr = pl.Job(p["id"]).art(b, {**p["brief"], "images": mode}, [{"dur": 2}], w, config.settings(), 1080, 1920, []); assert "place_village_day_p" in im[0] and cr[0]["hz"] == .5 and (w / im[0].split("/")[-1]).exists()


def test_solid_things_replace_flat_ones(tmp_path):
    n = list(cast.THINGS); b, _ = board.clean({"title": "x", "style": "stars", "characters": [{"id": "a", "look": {"puppet": "fox"}}], "scenes": [{"type": "story", "narration": "", "set": {"name": "village", "time": "day"}, "actors": [{"id": "a", "x": 20}], "props": [{"name": k, "x": 70}]} for k in n]}); b["scenes"] = b["scenes"][:60]
    f, _ = board.compile(b, [voice.caption("")] * len(b["scenes"]), aspect="9:16", quality=360); assert set(f["things"]) == set(n) and "things" in f and not board.compile(_bd(), [voice.caption("سار سعد")])[0]["things"]
    with render.Stage(f, tmp_path) as st: st.shot(1); st.shot(f["dur"] / 2); assert not st.errors and not st.warnings


def test_short_scene_never_freezes_a_character():
    b, _ = tales.build(tales.every()["dragon"], 0); V = [{"file": None, "dur": voice.silent(s["narration"])[1], "words": voice.silent(s["narration"])[0], "engine": "caption"} for s in b["scenes"]]
    f, _ = board.compile(b, V, aspect="9:16", fps=24, quality=720, brand={"name": "ألف"})
    assert all(a["actions"] for s in f["scenes"] for a in s.get("actors", []) if s["dur"] > 1.4) and "coldoven" in f["things"]


def test_camera_shows_what_the_narrator_names():
    s = {"type": "story", "narration": "عاد العصفور وبنى عشه فوق الفرن الدافئ", "actors": [{"id": "a", "x": 40, "actions": []}], "props": [{"name": "nestoven", "x": 80}], "camera": [{"a": 0, "shot": "wide", "target": "a", "move": "push"}]}
    c = match.cuts(s, 7, []); assert c[1].get("prop") == "nestoven"


def test_system_learns_from_repeats_rejections_and_owner():
    P = "الجد يظهر بلا نظارة في مشهد القرية"
    assert not memory.suspect(P, "أعد رسمه", "picture", "aaaa1111") and not memory.suspect(P, "", "picture", "aaaa1111") and not memory.book()["notes"]
    assert memory.suspect(P, "أعد رسمه", "picture", "bbbb2222") and any(P in r for r in memory.rules()) and P in director.lessons()
    memory.reject(P); assert not any(P in r for r in memory.rules()) and P in memory.rejected() and not memory.suspect(P, "", "", "cccc3333")
    memory.rate("p1", "قصة", "stars", False, ["bored", "x"]); assert memory.WHY["bored"][1] in memory.rules()
    memory.rate("p1", "قصة", "stars", True); assert memory.WHY["bored"][1] not in memory.rules() and any("«قصة»" in r for r in memory.rules())
    for i in range(6): memory.grade(f"g{i}", "ف", 6 - i, 0, 1)
    assert "يتحسّن" in memory.growth()["say"] and len(memory.growth()["list"]) == 6


@pytest.mark.parametrize("after,kept", [(0, "new"), (3, "old")])
def test_self_improvement_keeps_the_better_version(monkeypatch, after, kept):
    from studio import pipeline as pl, review
    monkeypatch.setattr(pl, "Q", type("Q", (), {"put": lambda s, x: None})())  # عامل خلفي بدأه اختبار سابق كان يلتقط هذا المشروع أحياناً
    b, _ = tales.build(tales.every()["dragon"], 0); board.number(b); p = pl.create({"topic": "x", "style": "stars", "aspect": "9:16", "seconds": 60, "voice": "none"}); pid = p["id"]; J = pl.Job(pid); sid = b["scenes"][2]["sid"]; N = []
    it = lambda k, **o: {"id": f"i{k}", "who": "motion", "scene": 3, "at": 1, "problem": f"الكاميرا قريبة أكثر من اللازم {k}", "fix": "أبعدها", "sev": "warn", "ops": [], "st": "open", **o}
    def fake(s):
        N.append(1); (s.dir / "video.mp4").write_text("old" if len(N) == 1 else "new"); (s.dir / "film.json").write_text("{}")
        I = [it(1, ops=[{"do": "edit", "sid": sid, "set": {"camera": [{"shot": "wide", "move": "push"}]}}]), it(2, ops=[{"do": "delete", "sid": sid}])] if len(N) == 1 else [it(k) for k in range(after)]
        pl.patch(s.id, out={"dur": 1}, status="done", review={"team": [{"who": "motion", "seen": True}], "items": I, "past": [], "pending": 0})
    pl.patch(pid, board=b); monkeypatch.setattr(pl.Job, "_make", fake); J.make(); q = pl.load(pid)
    assert len(N) == 2 and (J.dir / "video.mp4").read_text() == kept and q["status"] == "done" and not (J.dir / "best").exists() and len(q["board"]["scenes"]) == len(b["scenes"])
    assert (q["board"]["scenes"][2]["camera"][0]["shot"] == "wide") == (kept == "new" or b["scenes"][2]["camera"][0]["shot"] == "wide") and bool(memory.book()["notes"]) == (kept == "new") and memory.growth()["list"][0]["fixed"] == (1 if kept == "new" else 0)
    N.clear(); config.save_settings({"learn": {"auto": False}}); J.make(); assert len(N) == 1


def test_cutout_drops_crumbs_and_leg_gap():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (400, 600), "white"); d = ImageDraw.Draw(im); d.rectangle((100, 50, 300, 560), fill="#2255aa"); d.rectangle((170, 480, 215, 545), fill="white"); d.rectangle((150, 120, 200, 160), fill="white"); d.rectangle((20, 300, 34, 312), fill="#884422")
    a = np.asarray(cast._clean(cast._cut(im)))[..., 3]; assert a[510, 190] == 0 and a[140, 175] > 200 and a[306, 27] == 0 and a[300, 200] > 200


def test_rate_route():
    from studio import server, pipeline as pl
    c = server.app.test_client(); p = pl.create({"topic": "x", "style": "stars", "aspect": "9:16", "seconds": 60, "voice": "none"}); H = {"X-Alf": "1"}
    assert c.post(f"/api/projects/{p['id']}/rate", json={"up": False, "why": ["voice"]}, headers=H).status_code == 200 and pl.load(p["id"])["rate"]["why"] == ["voice"] and memory.taste() and "growth" in c.get("/api/channel", headers=H).json and c.get("/api/state", headers=H).json["learn"]["auto"]


def test_3d_turn_passes_through_real_angles():
    """من له مجسّم يلتفت بزوايا متتالية، ومن ليس له يبقى على طريقته."""
    from PIL import Image
    from studio import cast
    from studio.render import Stage
    have = [k for k, m in cast.every().items() if m.get("spin")]; assert {"ahmed", "dragon"} <= set(have)
    for k in have:
        m = cast.meta(k)["spin"]; im = Image.open(cast.file(k, "spin.webp")); assert im.size == (m["w"] * m["cols"], m["h"] * -(-m["n"] // m["cols"])) and im.mode == "RGBA" and f"pup:{k}:spin" in cast.assets([k])
    b, _ = board.clean({"title": "x", "style": "stars", "characters": [{"id": "a", "name": "أ", "voice": "m", "look": {"puppet": "ahmed"}}], "scenes": [{"type": "story", "narration": "التفت الولد إلى الخلف", "actors": [{"id": "a", "x": 50, "dir": "right", "actions": [{"do": "turn", "at": .4, "dir": "back"}]}]}]}, style="stars")
    f, _ = board.compile(b, [{"dur": 4, "words": [[.3 + i * .8, .9 + i * .8] for i in range(4)]}], quality=360, end=False); a = f["scenes"][0]["actors"][0]["actions"][0]["a"]
    with Stage(f) as s:
        s.shot(.1); got = s.pg.evaluate("([a])=>{const A=SCN&&F.scenes[0]._o.actors[0],M={...pupOf(A.L),rig:null};return Array.from({length:24},(_,i)=>pupSpin(A,a-.1+i*.03,M))}", [a]); assert not s.errors
    seq = [x for x in got if x is not None]; assert len(set(seq)) >= 4 and seq == sorted(seq) and got[0] is None and got[-1] is None, got



def test_joints_keep_planted_foot_still(tmp_path):
    """الشخصية ذات المفاصل: ملفاتها كاملة، وقدمها المرتكزة لا تنزلق، وركبتها تنثني للخلف وحدها."""
    import json, subprocess
    from studio import cast, config
    m = cast.meta("ahmed"); assert {"side_leg", "side_arm", "q_arm0", "q_arm1"} <= set(m["rig"]) and len(cast.every()) >= 19 and all(x.get("rig") for x in cast.every().values() if not x["own"])
    assert all(all(cast.file(i, f"{p}.webp") and f"pup:{i}:{p}" in cast.assets([i]) for i, x in cast.every().items() for p in (x.get("rig") or {}).get("parts", [])) for _ in [0])
    js = (config.ROOT / "engine/core.js").read_text("utf8").split("const FILM")[0] + (config.ROOT / "engine/puppet.js").read_text("utf8")
    (tmp_path / "t.js").write_text(js + f";const Q={json.dumps(m['rig']['side_leg'])},L=legLen(Q),D=1.28*L;" + """
const w=[];for(let i=2;i<=11;i++){const q=i/30,s=pupStep(q,0,L,Q);w.push(s[0]+q*D)}
const bend=[];for(let i=0;i<40;i++){const s=pupStep(i/40,0,L,Q);bend.push(pupReach(Q,s[0],L*.95-s[1])[1])}
console.log(JSON.stringify([Math.max(...w)-Math.min(...w),Math.max(...bend),Math.min(...bend)]))""", "utf8")
    slide, hi, lo = json.loads(subprocess.run(["node", str(tmp_path / "t.js")], capture_output=True, text=True, check=True).stdout)
    assert slide < 1 and hi <= .01 and lo < -.6


def test_stickman_lead_and_guide():
    """طلب ستيك مان يجلب دليله وبطله ألوف، ولا يظهر ألوف وحده في القصص الأخرى."""
    from studio import cast, director
    m = cast.meta("alouf"); assert m["solo"] and {"wave", "sit", "lie", "cheer", "run"} <= set(m["v"]) and "face" in m["v"]["side"]
    br = {"topic": "فيديو ستيك مان عن آخر الشهر", "style": ""}; assert director.stick(br) and "ألوف" in director.stickman(br)
    assert not director.stick({"topic": "مات ألوف الجنود في المعركة"}) and not director.stick({"topic": "ستيك مان", "style": "noir"})
    j = director.lead_stick({"characters": [{"id": "narrator"}, {"id": "a", "look": {"kind": "human"}}]}); assert j["characters"][1]["look"]["puppet"] == "alouf"
    c = [{"id": f"k{i}", "voice": "m", "look": {"kind": "human", "scale": .7, "beard": "none", "hair": "#222222"}} for i in range(4)]; assert "alouf" not in {x["look"]["puppet"] for x in cast.assign(c)}


def test_engine_names_do_not_collide_and_every_place_draws():
    """ملفات المحرك تتشارك الأسماء: دالة باسم مكرر تعطل ما قبلها بصمت. وكل مكان يُرسم مع شخصية ذات مفاصل بلا خطأ."""
    import collections, re
    from studio import board, config
    from studio.render import Stage
    html = (config.ROOT / "engine/index.html").read_text("utf8"); names = [n for f in sorted((config.ROOT / "engine").glob("*.js")) if f.name in html for n in re.findall(r"(?m)^\s*(?:async )?function (\w+)", f.read_text("utf8"))]
    assert not [n for n, k in collections.Counter(names).items() if k > 1]
    b, _ = board.clean({"title": "t", "style": "stars", "characters": [{"id": "a", "name": "أ", "voice": "m", "look": {"kind": "puppet", "puppet": "alouf"}}], "scenes": [{"type": "story", "narration": "هذا مكان جميل جدا", "set": {"name": p}, "actors": [{"id": "a", "x": 50, "actions": [{"do": "walk", "to": 70}]}]} for p in board.SETS]}, style="stars")
    f, _ = board.compile(b, [{"dur": 2, "words": [[.2 + i * .3, .45 + i * .3] for i in range(4)]}] * len(b["scenes"]), quality=360, end=False)
    for s, p in zip(f["scenes"], board.SETS): s["set"] = {**s["set"], "name": p}
    with Stage(f) as st:
        for s in f["scenes"]: st.shot(s["start"] + 1)
        assert not st.errors


def test_word_times_follow_the_pauses():
    """بلا تعرّف كلام: وقفات الصوت تقابل الترقيم، فلا يسبق النص الصوت ولا يتأخر عنه بأكثر من ثلث ثانية."""
    import json, pathlib
    from studio import voice
    d = pathlib.Path(__file__).parent / "pauses"; j = json.loads((d / "pauses.json").read_text("utf8")); ws = voice.words_of(j["text"]); T = voice.spread(ws, voice.decode(d / "pauses.mp3")); e = [abs(a - g) for (a, _), g in zip(T, j["at"])]
    assert len(T) == len(ws) == len(j["at"]) and max(e) < .34 and sum(e) / len(e) < .13 and all(a < b for a, b in T) and all(p[1] <= q[0] + .02 for p, q in zip(T, T[1:]))
    import numpy as np
    assert len(voice.spread(["كلمة"], np.zeros(4800))) == 1 and voice.spread([], np.zeros(9)) == [] and len(voice.spread("واحد، اثنان. ثلاثة".split(), np.zeros(48000))) == 3


def test_faith_guard():
    """آية أو حديث بلا مصدر يوقف الصنع للمراجعة. المصدر بأي صيغة شائعة يكفي، والكلام العادي لا يُمس."""
    from studio import board, director, faith
    b = lambda *t: {"scenes": [{"narration": x} for x in t]}
    assert faith.check(b("قال رسول الله ﷺ: إنما الأعمال بالنيات")) and faith.check(b("النبي صلى الله عليه وسلم قال لأصحابه")) and faith.check(b("قال تعالى: فإن مع العسر يسراً"))
    for src in ("صحيح البخاري ١", "رواه مسلم", "متفق عليه", "أخرجه الترمذي 2516"): assert not faith.check(b("قال رسول الله ﷺ: إنما الأعمال بالنيات"), {"notes": src}), src
    for src in ("الشرح ٥", "سورة الشرح", "الشرح: 5", "سُورَةُ الشَّرْحِ، الآية ٥"): assert not faith.check(b("قال تعالى: فإن مع العسر يسراً"), {"notes": src}), src
    assert faith.check(b("قال تعالى: فإن مع العسر يسراً"), {"notes": "رواه مسلم"})  # مصدر الحديث لا يكفي للآية
    for t in ("قال الرجل: افتح الباب", "كل باب أُغلق في وجهك ربما كان يحميك", "أرسل الملك رسولاً إلى المدينة", "الله يستر من هذا الباب"): assert not faith.check(b(t)), t
    q = {"topic": "تذكير عن الصبر", "notes": "", "seconds": 30, "aspect": "9:16", "dialect": "msa"}; assert "لا تكتب آية أو حديثاً" in director._head(q) and "لا تكتب آية" not in director._head({**q, "topic": "قطة تسرق سمكة"}) and faith.quiet(b("اصبر"), q) and not faith.quiet(b("قطة"), {"topic": "قطة"})
    assert board.clean({"title": "t", "music": "none", "scenes": [{"type": "story", "narration": "مرحباً بكم"}]})[0]["music"] == "none"


def test_unsourced_hadith_waits_for_review():
    """حتى مع «اصنع مباشرة» يتوقف النص الديني الذي بلا مصدر عند المراجعة، وبلا موسيقى."""
    from studio import config, pipeline as pl
    config.save_keys({"gemini": ""})
    p = pl.create({"script": "قال رسول الله ﷺ: الكلمة الطيبة صدقة. فابدأ يومك بكلمة طيبة لمن حولك.", "approve": False, "voice": "none"}); made = []
    j = pl.Job(p["id"]); j.make = lambda: made.append(1); j.plan(); q = pl.load(p["id"]); assert not made and q["status"] == "review" and "بلا مصدر" in q["stage"] and q["board"]["music"] == "none"
    p = pl.create({"script": "قال رسول الله ﷺ: الكلمة الطيبة صدقة. فابدأ يومك بكلمة طيبة لمن حولك.", "notes": "متفق عليه", "approve": False, "voice": "none"}); j = pl.Job(p["id"]); j.make = lambda: made.append(1); j.plan(); assert made
