"""خيار ثلاثي الأبعاد: الاختيار، والتنويع، وفيديو كامل، وأن المسار العادي لم يتغير."""
import json, pathlib, subprocess
from studio import board, film3d, inputs, pipeline as pl

W = lambda t, **k: {"type": "story", "narration": t, "set": {"name": "village", "time": "night"}, "actors": [{"id": "a", "x": 40, "emotion": k.pop("emo", "happy"), "actions": []}], **k}


def test_plan_matches_words_and_never_repeats():
    S = [W("هل فكرت يوماً في هذا"), W("كانت ساعة الجد القديمة تدق"), W("ضحك وقال شيئاً"), W("ساعدني صديقي على الطعام"), W("حزن كثيراً", emo="sad"), W("مر الوقت"), W("ثم مرت سنوات"), {"type": "chart", "narration": "أرقام"}, W("ابتسم"), W("ابتسم مرة أخرى")]
    P = film3d.plan(S); assert P[0] == "talk" and P[1].startswith("watch") and P[5] != P[6] and 7 not in P and P[4] == "talk_near"
    assert not P[3].startswith("watch"), "ساعدني والطعام ليسا وقتاً"
    L = [P[i] for i in sorted(P)]; assert all(a != b for a, b in zip(L, L[1:]))


def test_shot_fills_the_line(tmp_path):
    for k, n in (("boy_look_near", 6.5), ("watch_wide", 3), ("watch_low", 11)):
        f = film3d.build(k, n, tmp_path / f"{k}.mp4"); m = inputs.probe(f); assert abs(m["dur"] - n) < .15, (k, m["dur"])


def test_normal_video_is_untouched():
    p = pl.create({"script": "قصة قصيرة عن ولد يحب الكتب. كان يقرأ كل ليلة.", "style": "anime"}); pl.Q.get(); assert not p["brief"]["d3"] and p["brief"]["style"] == "anime"
    p = pl.create({"script": "قصة قصيرة عن ولد يحب الكتب. كان يقرأ كل ليلة.", "style": "anime", "d3": "on"}); pl.Q.get(); assert p["brief"]["d3"] and p["brief"]["style"] == "cinematic"


def test_full_3d_video():
    B = {"title": "ساعة الجد", "style": "cartoon", "characters": [{"id": "a", "name": "سامي"}], "scenes": [W("وجد سامي ساعة جده القديمة"), W("نظر إليها طويلاً وتذكر صوته", emo="sad"), {"type": "number", "value": "50", "text": "خمسون سنة", "narration": "عمرها خمسون سنة"}, W("ثم ابتسم")]}
    p = pl.create({"board": B, "voice": "none", "draft": True, "aspect": "9:16", "d3": "on"}); pl.patch(p["id"], status="working"); pl.Job(p["id"]).make(); q = pl.load(p["id"]); d = pl.folder(p["id"])
    assert q["status"] == "done" and not [r for r in q["out"]["qa"] if r["s"] == "bad"], q["out"]["qa"]; assert len(list((d / "work").glob("d3_*.mp4"))) >= 3 and (d / "video.mp4").exists()
    assert [s["type"] for s in q["board"]["scenes"]] == ["story", "story", "number", "story"], "اللوحة الأصلية تبقى قابلة للتعديل"
    subprocess.run(["cp", str(d / "video.mp4"), "/tmp/d3_test.mp4"])


def test_missing_shots_fall_back(monkeypatch, tmp_path):
    monkeypatch.setattr(film3d, "SRC", tmp_path / "none.mp4"); m = []; assert film3d.dress({"scenes": [W("شيء")]}, [{"dur": 2}], tmp_path, lambda *a: 1 / 0, m.append) == 0 and m


def test_resumed_review_does_not_hang_as_working(monkeypatch):
    """«سر القوة»: دقّق الأربعة وانتهوا، وبقي المشروع «يعمل» 99% لأن التدقيق استؤنف بعد انقطاع."""
    import threading, time
    p = pl.create({"board": {"title": "علق", "scenes": [W("شيء")]}, "voice": "none"}); T = [{"who": w, "name": w, "say": "", "by": "", "seen": True} for w in "abcd"]
    pl.patch(p["id"], out={"qa": []}, status="queued", step="review", progress=.99); monkeypatch.setattr(pl.review, "run", lambda job, q: {"team": T, "items": [], "past": [], "pending": 0})
    monkeypatch.setattr(pl, "Q", pl.queue.Queue()); pl.Q.put((p["id"], "review")); threading.Thread(target=pl.worker, daemon=True).start(); pl.Q.join(); assert pl.load(p["id"])["status"] == "done"
    pl.patch(p["id"], status="stopped", stage="انقطع العمل؛ اضغط متابعة"); monkeypatch.setattr(pl.config, "cleanup", lambda: None); monkeypatch.setattr(pl, "worker", lambda: None); pl.start(); assert pl.load(p["id"])["status"] == "done"


def test_only_supported_options_enter_3d():
    p = pl.create({"topic": "ساعة", "d3": "on", "aspect": "16:9", "seconds": 480, "parts": 4, "kit": "route", "images": "ai", "style": "anime"}); pl.Q.get(); b = p["brief"]
    assert (b["aspect"], b["seconds"], b["parts"], b["kit"], b["images"], b["style"]) == ("9:16", 90, 1, "", "auto", "cinematic")
    p = pl.create({"topic": "ساعة", "aspect": "16:9", "seconds": 480, "parts": 4, "kit": "route", "style": "anime"}); pl.Q.get(); b = p["brief"]; assert (b["aspect"], b["seconds"], b["parts"], b["kit"], b["style"]) == ("16:9", 480, 4, "route", "anime")


def test_mouth_follows_the_words():
    M = film3d.mouths("بابا هووو", [[0, .5], [1.0, 1.6]], 3); assert len(M) == 36 and not any(M[:4]) and "A" in M[4:11] and not any(M[11:16]) and "O" in M[16:23] and not any(M[24:])
    assert not any(film3d.mouths("", [], 2)), "الصمت فم مغلق"


def test_boy_talks_on_screen(tmp_path):
    assert film3d.talk_set(), "إطارات الكلام مفقودة"; near, B = film3d.talk_set(); assert set(near) == set(range(1, 41))
    import numpy as np
    f = next(iter(near.values())); x0, y0, x1, y1 = B[str(f)]; a, c = [np.asarray(film3d.face(f, k), float) for k in (None, "A")]; d = np.abs(a - c).mean(2); assert d[y0:y1, x0:x1].mean() > 1; d[max(0, y0 - 3):y1 + 3, max(0, x0 - 3):x1 + 3] = 0; assert d.max() == 0, "يتغير الفم وحده"
    for k in film3d.TALKS: m = inputs.probe(film3d.talk(k, 4.5, "كان عندي ساعة", [[0, .4], [.5, .9], [1, 1.5]], tmp_path / f"{k}.mp4", 24)); assert abs(m["dur"] - 4.5) < .15


def test_removed_styles_move_to_the_nearest_one():
    assert len(board.STYLES) == 12 and not set(board.GONE) & set(board.STYLES) and set(board.GONE.values()) <= set(board.STYLES)
    for a, z in board.GONE.items(): assert board.clean({"title": "x", "style": a, "scenes": [W("شيء")]})[0]["style"] == z
    from studio import config
    assert {p.stem for p in (config.ROOT / "web/styles").glob("*.jpg")} == set(board.STYLES) | {c["img"] for c in film3d.CHARS}
