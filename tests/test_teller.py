"""«الراوي» يفتتح القصة ويختمها، والنهايات، وصور ChatGPT."""
import json, stat, sys
import numpy as np, pytest
from PIL import Image
from studio import board, codex, config, director, film3d, images, inputs, llm, net, pipeline as pl, review, stills
from studio.net import ApiError
SAY = lambda who, *t: [{"speaker": who, "say": x} for x in t]


def test_teller_only_opens_and_closes():
    L = director.fronted(SAY("teller", "طرق الباب رجل غريب", "لم يعرفه أحد") + SAY("ali", "من أنت؟") + SAY("teller", "في الوسط") + SAY("omar", "أنا أخوك") + SAY("teller", "وقف علي صامتاً", "والبقية لاحقاً"))
    assert [x.get("tell") for x in L] == ["open", "open", None, None, None, "end", "end"] and {x["speaker"] for x in L} == {"narrator", "ali", "omar"} and [x.get("tell") for x in director.fronted(L)] == ["open", "open", None, None, None, "end", "end"]
    n = [x.get("tell") for x in director.fronted(SAY("narrator", *"abcdefgh"))]; assert n[0] == "open" and n[-1] == "end" and n.count(None) >= 3  # نسي الكاتب؟ تُعلَّم وحدها ويبقى وسط
    assert not any(x.get("tell") for x in director.fronted(SAY("ali", "أ", "ب", "ج")))


def test_storyboard_keeps_his_words_out_of_the_drawing(monkeypatch):
    seen = []
    def ask(s, u, **k): seen.append(u); return {"title": "x", "style": "cartoon", "music": "mystery", "characters": [], "scenes": [{"type": "story", "narration": "مشى علي في السوق", "actors": [], "props": [], "set": {"name": "souk"}}]}
    monkeypatch.setattr(llm, "ask", ask); L = director.fronted(SAY("teller", "سر قديم في السوق") + SAY("ali", "مشى علي في السوق", "ثم وقف", "ونظر") + SAY("teller", "وانتهت الحكاية"))
    b = director.storyboard({"topic": "x", "seconds": 60, "aspect": "9:16", "dialect": "msa", "style": "cartoon", "teller": True}, {"title": "x", "style": "cartoon"}, {"title": "x", "lines": L}, "", print); S = b["scenes"]
    assert S[0]["tell"] == "open" and S[-1]["tell"] == "end" and S[1]["transition"] == "flash" and not any("سر قديم" in u for u in seen); c = board.clean({**b, "characters": []})[0]; assert [s.get("tell") for s in c["scenes"]][::len(c["scenes"]) - 1] == ["open", "end"]
    b9 = board.number(c) or c; one = lambda **o: review.bind([{"do": "edit", "scene": 1, "set": {"narration": "نص", "type": "story", "camera": []}, **o}], c); assert one()[0]["set"] == {"narration": "نص"} and not one(do="redraw") and not one(do="delete")


def test_guides_and_endings_reach_the_writer(monkeypatch):
    seen = {}
    def ask(s, u, **k): seen.update(s=s, u=u); raise ApiError("كفى")
    monkeypatch.setattr(llm, "ask", ask); go = lambda **o: pytest.raises(ApiError, director.script, {"topic": "ساعة", "seconds": 60, "dialect": "msa", "aspect": "9:16", **o}, {"title": "x"}, [], "", print)
    go(teller=True, ending="cliff"); assert "الراوي أمام الكاميرا" in seen["s"] and "فن الحكي" in seen["s"] and "نهاية كل جزء" in seen["s"] and "معلّقة" in seen["u"]
    go(); assert "الراوي أمام الكاميرا" not in seen["s"] and "نوع النهاية" not in seen["u"]
    go(ending="sad", saga={"n": 1, "of": 3}); assert "نوع النهاية" not in seen["u"]  # الأجزاء الأولى تنتهي بسؤال، والاختيار للجزء الأخير


def test_brief_options():
    mk = lambda **k: (pl.create({"topic": "قصة", **k}), pl.Q.get())[0]["brief"]
    b = mk(teller="on", ending="twist", pics="ai", kit="photos"); assert b["teller"] and b["ending"] == "twist" and b["pics"] == "ai"; b = mk(teller="off", ending="x", pics="ai"); assert not b["teller"] and b["ending"] == "" and b["pics"] == ""; assert not mk(teller="on", d3="on")["teller"]


def test_photos_never_replace_the_teller():
    T = {"type": "image", "tell": "open", "narration": "مرحبا بالسر", "speaker": "narrator"}; b = {"title": "x", "style": "cinematic", "characters": [], "scenes": [dict(T), {"type": "image", "narration": "رجل في السوق", "image": {"prompt": "an old man walking in a market at dawn"}, "fx": []}, {**T, "tell": "end"}]}
    b = stills.fit(b, {"kit": "photos", "files": []}); assert b["scenes"][0] == T and len(stills.prompts(b, {"aspect": "9:16"})) == 1


def test_teller_clips(tmp_path):
    G, B, d = film3d.talk_set(); assert set(G) == {"idle1", "idle2", "open", "heart", "hush"} and sum(z for _, z in G.values()) + len(film3d.awake()) == len(B) and all((film3d.TALK / f"m_{f:03}_{k}.jpg").is_file() for f in range(len(B) - len(film3d.awake())) for k in "AEOS")
    f = 9; x0, y0, x1, y1 = B[f]; a, c = [np.asarray(film3d.face(f, k), float) for k in (None, "A")]; d = np.abs(a - c).mean(2); assert d[y0:y1, x0:x1].mean() > 1; d[max(0, y0 - 3):y1 + 3, max(0, x0 - 3):x1 + 3] = 0; assert d.max() == 0
    for asp, size in ((9 / 16, (270, 480)), (16 / 9, (480, 270)), (1, (300, 300))):
        p = film3d.tell("full", 3, "كان عندي سر", [[0, .4], [.5, .9], [1, 1.5]], tmp_path / f"{size[0]}.mp4", size, 0, True, True); m = inputs.probe(p); assert abs(m["dur"] - 3) < .1
    S = [{"tell": "open", "narration": "ليلة"}, {"tell": "open", "narration": "كان"}, {}, {"tell": "end", "narration": "وقف"}, {"tell": "end", "narration": "سر"}, {"tell": "end", "narration": "كبر"}]; P = film3d.faces(S)
    assert P[1][1] and not P[0][1] and P[3][2] and P[0][0] == "full" and P[5][0] == "bye" and all(P[i][0] != P[i + 1][0] for i in (0, 3, 4))


def test_teller_never_jumps():
    """تقرير المراجعة: لا قفز في الذراعين ولا في الفم، ولا تقريب يقص الرأس أو اليدين أو الكتاب."""
    G, B, _ = film3d.talk_set(); pic = lambda f: np.asarray(film3d.face(f, None).resize((108, 192)), float); rest = pic(0)
    for k, (a, n) in G.items(): assert np.abs(pic(a) - rest).max() < 40 and np.abs(pic(a + n - 1) - rest).mean() < 1.5, f"{k}: يبدأ وينتهي بوضعية السكون"
    where = {f: (k, f - a, n) for k, (a, n) in G.items() for f in range(a, a + n)}
    for name in film3d.GEST:
        for secs in (2.6, 4.1, 5, 8.3, 15):
            A = film3d.acts(name, round(secs * 24), 1); assert len(A) == round(secs * 24) and where[A[0]][1] == 0 and where[A[-1]][1] >= where[A[-1]][2] - 2
            back = {v: f for f, v in film3d.awake().items()}; shut = [i for i, f in enumerate(A) if f in film3d.awake() or f - G["open"][0] in (9, 10) or f - G["heart"][0] in (9, 10) or f - G["hush"][0] in (11, 12)]; assert all(q - p <= 9 or q - p > film3d.REST - 9 for p, q in zip(shut, shut[1:])), f"{name} {secs}: رمشتان متقاربتان"
            A = [back.get(f, f) for f in A]
            for x, y in zip(A, A[1:]): (k, i, n), (q, j, _) = where[x], where[y]; assert 0 <= y - x <= 2 if k == q and j >= i else i >= n - 2 and j == 0
        H = [film3d.lens(name, u, 5, .5625, True, True) for u in np.linspace(0, 5, 121)]; assert max(abs(p[2] - q[2]) for p, q in zip(H, H[1:])) < .002
        for x, y, h, g in H: assert y - h / 2 <= film3d.SAFE[0] and y + h / 2 >= film3d.SAFE[1] - 1e-6 and 0 <= g <= 1
    for x in film3d.ZOOM:  # اللقطة المتصلة تبدأ من حجم سابقتها، والضوء لا يترك شاشة فارغة
        for y in film3d.ZOOM: end = film3d.lens(x, 5, 5, .5625); assert np.allclose(end[:3], film3d.lens(y, 0, 5, .5625, a=film3d.ZOOM[x][1])[:3])
    flat = [np.asarray(film3d.glow(Image.new("RGB", (270, 480)), film3d.lens("deep", i / 24, 119 / 24, .5625, True)[3], 135, 420)).min() > 60 for i in range(120)]; assert not any(flat), "لا شاشة فارغة"
    x, y = film3d.gate("deep", True, (1080, 1920)); assert x == .5 and .8 < y < .95 and film3d.gate("near", False, (1920, 1080))[1] < .97
    M = film3d.speak("بابا قال لي سرا كبيرا هووو", [[i * .4, i * .4 + .36] for i in range(6)], 4); assert "A" in M and "O" in M and M[0] is None and M[-1] is None and all(a == b or b in film3d.NEXT[a] for a, b in zip(M, M[1:]))


@pytest.fixture
def fake(tmp_path, monkeypatch):
    b = tmp_path / "codex"; b.write_text(f"""#!{sys.executable}
import sys,os,json,pathlib
from PIL import Image
a=sys.argv[1:]; T=pathlib.Path({str(tmp_path)!r}); q=sys.stdin.read(); (T/"seen.json").write_text(json.dumps(dict(a=a,q=q,env=dict(os.environ))))
print(json.dumps(dict(type="thread.started",thread_id="abc-12345678")))
if (T/"err").exists(): print((T/"err").read_text()); sys.exit(1)
d=pathlib.Path(os.environ["CODEX_HOME"])/"generated_images"/"abc-12345678"; d.mkdir(parents=True,exist_ok=True); im=Image.radial_gradient("L").resize((900,1600)).convert("RGB"); im.save(d/"ig.png")
"""); b.chmod(b.stat().st_mode | stat.S_IEXEC); monkeypatch.setattr(codex, "binary", lambda: str(b)); monkeypatch.setattr(codex, "linked", lambda fresh=False: True); codex._USED.clear(); net.COOL.clear(); yield tmp_path
    images.PRO.on = False; net.COOL.clear()


def test_chatgpt_paints_with_the_subscription(fake, monkeypatch):
    ref = fake / "ref.jpg"; Image.new("RGB", (50, 50), "red").save(ref); monkeypatch.setenv("OPENAI_API_KEY", "sk-secret"); out = fake / "o.jpg"
    images.PRO.on = False; assert images.chatgpt("x", "9:16", 1, None) is None  # لا يُستعمل إلا بطلب صاحب القناة
    images.PRO.on = True; c = images.get("an old man", out, asp="9:16", style="cinematic", ref=ref); j = json.loads((fake / "seen.json").read_text()); a = j["a"]
    assert c["provider"] == "chatgpt" and out.exists() and "-i" in a and a[a.index("--enable") + 1] == "image_generation" and "shell_tool" in a and "OPENAI_API_KEY" not in j["env"] and "reference sheet" in j["q"] and "9:16" in j["q"] and not list((codex.HOME() / "generated_images").rglob("*.png"))


def test_free_plan_falls_back(fake, monkeypatch):
    (fake / "err").write_text("no tool"); images.PRO.on = True; said = []
    monkeypatch.setitem(images.PROVIDERS, "cloudflare", lambda *a: (_png(), "FLUX", "x")); c = images.get("x", fake / "o.jpg", asp="9:16", log=said.append); assert c["provider"] == "cloudflare" and any("Plus" in x for x in said) and not net.COOL.ready("img:chatgpt")


def _png():
    import io
    b = io.BytesIO(); Image.radial_gradient("L").resize((600, 900)).convert("RGB").save(b, "PNG"); return b.getvalue()


def test_full_video_with_the_teller(monkeypatch):
    L = []; real = film3d.front; monkeypatch.setattr(film3d, "front", lambda b, *a: (real(b, *a), L.extend(dict(s) for s in b["scenes"]))[0])
    st = {"type": "story", "narration": "وقف أحمد أمام علي في السوق", "set": {"name": "souk", "time": "dusk"}, "actors": [{"id": "a", "x": 32, "dir": "right"}, {"id": "b", "x": 68, "dir": "left"}], "transition": "flash"}
    B = {"title": "المفتاح", "style": "cartoon", "characters": [{"id": "a", "name": "أحمد"}, {"id": "b", "name": "علي"}], "scenes": [{"type": "image", "tell": "open", "narration": "في تلك الليلة طرق الباب رجل غريب"}, st, {"type": "image", "tell": "end", "narration": "أما ماذا اختار أحمد فأحكيه لكم لاحقاً"}]}
    p = pl.create({"board": B, "voice": "none", "draft": True, "aspect": "9:16", "teller": "on"}); pl.patch(p["id"], status="working"); pl.Job(p["id"]).make(); q = pl.load(p["id"]); d = pl.folder(p["id"])
    assert q["status"] == "done" and not [r for r in q["out"]["qa"] if r["s"] == "bad"], q["out"]["qa"]; assert len(list((d / "work").glob("tell4_*.mp4"))) == 2 and [s.get("tell") for s in q["board"]["scenes"]] == ["open", None, "end"]
    import shutil; shutil.copy(d / "video.mp4", "/tmp/teller_test.mp4")
    P = [s.get("portal") for s in L]; assert P[0] is None and P[1]["k"] == "in" and P[2]["k"] == "out" and L[1]["transition"] == "fade"  # القصة تنفتح من ضوء الكتاب وترجع إليه
    import subprocess
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(d / "video.mp4"), "-vf", "scale=54:96", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout; F = np.frombuffer(raw, np.uint8).reshape(-1, 96, 54, 3); assert F.astype(float).std((1, 2)).max(1)[5:-5].min() > 14, "إطار بلون واحد"
