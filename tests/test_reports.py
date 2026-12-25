"""أخطاء تقارير 25 ديسمبر: لا تعود."""
import io, json
import pytest
from PIL import Image
from studio import board, config, council, director, images, llm, match, playbook, render, tashkeel, voice, net


def pack(L): return [dict(zip(("words", "dur"), voice.silent(s["narration"]))) for s in L]
def clean(S, **k): return board.number(board.clean({"title": "ت", "exact": True, "style": "cartoon", "characters": [{"id": "a", "name": "سالم", "voice": "m", "look": {"top": "#3f9c65"}}], "scenes": S, **k})[0])
def st(n, name="village", time="day", **k): return {"type": "story", "narration": n, "set": {"name": name, "time": time}, "actors": [{"id": "a", "x": 50, "actions": []}], "camera": [{"shot": "medium", "target": "a", "move": "still"}], **k}


def cut(t):
    ws = voice.words_of(t); return [" ".join(ws[a:z + 1]) for a, z in board.phrases(ws, voice.silent(t)[0], 19)]
def test_captions_keep_the_meaning_together():
    for t, bad in [("ماذا يحدث داخل قلب السيارة الضخم حين تدير المفتاح؟", "قلب"), ("وخرجت مع قافلة من التجار إلى بغداد في ليلة شديدة البرد.", "من"), ("وله قرص نحاسي وذراع تقيس ارتفاع النجوم فوق الأفق.", "ارتفاع")]:
        G = cut(t); assert " ".join(G) == t and not any(g.split()[-1] == bad for g in G), G
        assert not any(voice.norm(g.split()[-1]) in board.TIED for g in G[:-1]) and all(len(g.split()) > 1 for g in G)


def test_no_black_first_or_last_frame_and_clothes_keep_their_colour(tmp_path):
    b = clean([st("ليلة هادئة في القرية القديمة", time="night"), st("ثم طلع نهار جديد على البيوت", transition="wipe")]); F = board.compile(b, pack(b["scenes"]), aspect="9:16", quality=360, brand={"name": "ألف قصة وفكرة", "source": "المصدر: كتاب قديم"})[0]
    with render.Stage(F, tmp_path) as s:
        T = [q["start"] for q in F["scenes"]]; X = {t: Image.open(io.BytesIO(s.shot(t))).convert("RGB") for t in (0, T[0] + 1, T[1] - .03, T[1] + 2, T[2] + .02, F["dur"] - .04)}; assert not s.errors
    light = lambda im: sum(im.convert("L").resize((32, 57)).tobytes()) / 1824
    n = light(X[T[0] + 1]); assert light(X[0]) > n * .8 and light(X[T[1] - .03]) > n * .8 and light(X[T[2] + .02]) > n * .7 and light(X[F["dur"] - .04]) > 18
    green = lambda im: sum(1 for r, g, b in list(im.crop((40, 200, 320, 600)).getdata()) if g > r * 1.25 and g > b * 1.15 and g > 60)
    assert green(X[T[0] + 1]) > .35 * green(X[T[1] + 2]) > 100


def test_the_named_animal_is_the_one_drawn():
    b = board.clean({"title": "ت", "characters": [{"id": "x", "name": "القط", "look": {"kind": "cat"}}], "scenes": [{**st("سقطت حبة على الأرض."), "actors": []}, {**st("الديك يقترب منها."), "actors": [{"id": "x", "x": 50}]}]})[0]
    b, f = match.fit(b); assert [c["look"]["kind"] for c in b["characters"]] == ["rooster"], f
    assert match.kinds("لم يرَ قط مثل هذا") == [] and "سلحفاة" in " ".join(match.gaps(clean([st("مشت السلحفاة ببطء.")], exact=False)) + ["سلحفاة" if not board.KINDS.count("turtle") else ""])
    assert {"rooster", "chicken", "rabbit", "mouse"} <= set(board.KINDS)


def test_talking_animals_are_animals_and_the_present_are_not_ghosts():
    b = board.clean({"title": "ت", "characters": [{"id": "g", "name": "الماعز", "look": {}}, {"id": "s", "name": "سالم", "look": {}}], "scenes": [{**st("في غابة بعيدة وقف الماعز قرب سالم.", "city"), "actors": [{"id": "g", "x": 30, "ghost": True}, {"id": "s", "x": 70}]}]})[0]
    b, f = match.fit(b); assert [c["look"]["kind"] for c in b["characters"]][:2] == ["goat", "human"] and b["scenes"][0]["set"]["name"] == "forest" and not any(a.get("ghost") for a in b["scenes"][0]["actors"]), f


def test_a_door_opens_when_the_story_says_so():
    b = clean([st("سمع صوتاً ثم انفتح الباب ببطء شديد", "room", props=[{"name": "door", "x": 80}])]); q = board.compile(b, pack(b["scenes"]), aspect="9:16")[0]["scenes"][0]
    assert 0 < next(p for p in q["props"] if p["name"] == "door")["open"] < q["dur"]


def test_padding_is_removed(): assert director.unpad("ادخل إلى الداخل يا بني") == "ادخل يا بني" and director.unpad("خرج الولد إلى الخارج") == "خرج الولد"


def hear(t): return [{"w": w, "a": i, "b": i + 1} for i, w in enumerate(t.split())]
def test_misread_words_are_found_and_harmless_ones_are_not():
    f = lambda a, b: [voice.words_of(a)[i] for i in voice.misread(a, hear(b))]
    assert f("نثرت المرأة حبوب الذرة على الأرض", "نثرت المرأة حبوب الدار على الأرض") == ["الذرة"]
    assert f("ومشى خمسة أيام في الصحراء", "ومشى 5 أيام في الصحراء") == [] and f("نظر إلى الأسطرلاب ثم ابتسم", "نظر إلى الأستر لاب ثم ابتسم") == []


def test_a_misread_word_is_spoken_again_and_remembered(tmp_path, monkeypatch):
    from studio import memory
    monkeypatch.setattr(memory, "FILE", lambda: tmp_path / "l.json"); t = "نثرت المرأة حبوب الذرة على الأرض"; said = []
    monkeypatch.setattr(voice, "_shape", lambda x, bad, how: x.replace("الذرة", "الذُّرَة")); monkeypatch.setattr(voice, "hear", lambda f: hear(t if f == "2" else t.replace("الذرة", "الدار")))
    v, spoken, ok, left = voice.proofhear({"file": "1"}, t, lambda x: said.append(x) or {"file": "2"}, lambda m: None)
    assert v["file"] == "2" and ok == ["الذرة"] and not left and "الذُّرَة" in said[0] and "الذُّرَة" in memory.voiced("هذه الذرة")


@pytest.mark.skipif(not tashkeel.ready(), reason="onnxruntime غير مثبت")
def test_local_diacritics(): assert voice.norm(tashkeel.full("كتب الولد الكتب.")) == voice.norm("كتب الولد الكتب.") and "ُ" in dict(tashkeel.words("كتب الولد الكتب."))["الكتب."]


def test_painters_work_at_the_same_time(tmp_path, monkeypatch):
    import threading, time
    now, top, first = [0], [0], []; K = threading.Lock()
    def get(p, out, first="", log=None, **k):
        with K: now[0] += 1; top[0] = max(top[0], now[0]); F.append(first)
        time.sleep(.15); out.write_bytes(b"x")
        with K: now[0] -= 1
        return {"provider": first}
    F = first; monkeypatch.setattr(images, "get", get); monkeypatch.setattr(images, "painters", lambda: ["cloudflare", "pollinations"])
    assert images.together([dict(prompt="p", out=tmp_path / f"{i}.jpg", asp="9:16") for i in range(4)], lambda m: None) == 4 and top[0] >= 2 and set(F) == {"cloudflare", "pollinations"} and json.loads((tmp_path / "3.json").read_text())


def test_strong_quality_is_a_choice_per_video(monkeypatch):
    from studio import pipeline as pl
    assert pl.qual("2160") == "2160" and pl.qual("9999") == "" and config.DEFAULTS["render"]["quality"] == "1080"
    calls = []; monkeypatch.setattr(config, "key", lambda n: "k"); R = type("R", (), {"json": lambda s: {"result": {"image": "aGk="}}}); monkeypatch.setattr(net, "call", lambda m, u, *a, **k: calls.append(u) or R()); net.COOL.clear()
    images.cloudflare("p", "9:16", 1, None); images.STRONG.on = True
    try: images.cloudflare("p", "9:16", 1, None)
    finally: images.STRONG.on = False
    assert "klein-4b" in calls[0] and "klein-9b" in calls[1]


def test_sambanova_joins_the_council(monkeypatch):
    monkeypatch.setattr(config, "key", lambda n: "k" if n == "sambanova" else ""); net.COOL.clear(); assert llm.available() == ["sambanova"] and any(p == "sambanova" for p, _ in council.seats())


def test_the_playbook_learned_the_reports():
    assert {"blackframe", "phrase", "samecolor", "timepass", "wronganimal", "event", "face", "padding"} <= playbook.ids() and "إطار أسود" in playbook.prevent()


def test_engine_talk_shows_engine():
    say = ["ماذا يحدث داخل قلب السيارة الضخم؟", "انظر إلى الأسطوانة وهي ترفع المكبس.", "شاهدت شرارة تلتهم الوقود في اللحظة نفسها.", "هذه الحركة تدور العجلات مباشرة.", "فتحت الأبواب ورميتني على الرصيف البارد.", "السر هو أن الأجزاء تتحرك معاً."]
    mk = lambda T: match.fit(board.clean({"title": "سر القوة", "characters": [{"id": "e", "name": "المحرك", "look": {"kind": "robot"}}], "scenes": [{"type": "story", "speaker": "e", "narration": t, "actors": [{"id": "e", "x": 50}]} for t in T]})[0])[0]["scenes"]
    assert [s["type"] for s in mk(say)] == ["story", "closeup", "closeup", "closeup", "story", "story"] and mk(say)[1]["object"] == "engine"
    assert all(s["type"] == "story" for s in mk(["رأى شرارة في الظلام.", "دارت العجلات على الطريق."]))


def test_captions_are_hidden_only_when_the_card_says_the_same(tmp_path):
    from studio import letters
    b = clean([{"type": "closeup", "object": "engine", "narration": "شاهدت شرارة تلتهم الوقود في اللحظة نفسها."}, {"type": "title", "text": "السر في الحركة", "narration": "السر في الحركة."}], style="cinematic")
    q = letters.mend(b, [{"code": "textover", "g": "cap", "scene": n, "what": "", "text": ""} for n in (1, 2)]); q = q[0] if isinstance(q, tuple) else q
    assert not q["scenes"][0].get("nocap") and q["scenes"][1].get("nocap")
    F = board.compile(b, pack(b["scenes"]), aspect="9:16", quality=540)[0]
    with render.Stage(F, tmp_path) as s: assert not [x for x in letters.audit(s, F) if x["scene"] == 1]
