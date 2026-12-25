"""خيار ثلاثي الأبعاد: الاختيار، والتنويع، وفيديو كامل، وأن المسار العادي لم يتغير."""
import json, pathlib, subprocess
from studio import board, film3d, inputs, pipeline as pl

W = lambda t, **k: {"type": "story", "narration": t, "set": {"name": "village", "time": "night"}, "actors": [{"id": "a", "x": 40, "emotion": k.pop("emo", "happy"), "actions": []}], **k}


def test_plan_matches_words_and_never_repeats():
    S = [W("هل فكرت يوماً في هذا"), W("كانت ساعة الجد القديمة تدق"), W("ضحك وقال شيئاً"), W("ساعدني صديقي على الطعام"), W("حزن كثيراً", emo="sad"), W("مر الوقت"), W("ثم مرت سنوات"), {"type": "chart", "narration": "أرقام"}, W("ابتسم"), W("ابتسم مرة أخرى")]
    P = film3d.plan(S); assert P[0] == "boy_rise" and P[1].startswith("watch") and P[5] != P[6] and 7 not in P and P[4].startswith("boy_down")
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
