"""أماكن القصص القديمة ومنطق المشهد: من أخطاء فيديوهي «صقيع بغداد الأخير» و«ملك النجوم»."""
import io, sys, pathlib
import numpy as np, pytest
from PIL import Image
from studio import board, match, voice, render, audio, motion
sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "tools"))
import king_film
KING = {"id": "a", "name": "الملك", "look": {"hat": "crown", "outfit": "robe"}}
def S(t, n="room", **k): return {"type": "story", "narration": t, "speaker": "narrator", "set": {"name": n, "time": "night"}, "actors": [{"id": "a", "x": 40}], **k}
def fit(scenes, chars=None, style="cartoon"): b, _ = board.clean({"title": "ت", "style": style, "characters": chars or [KING], "scenes": scenes}); return match.fit(b)[0]
def film(b, asp="9:16"): board.number(b); return board.compile(b, [dict(zip(("words", "dur"), voice.silent(s["narration"]))) for s in b["scenes"]], aspect=asp, fps=30, brand={"name": "x", "mark": False}, palette={})[0]
def shots(f, tmp, T):
    with render.Stage(f, tmp) as st: r = [np.asarray(Image.open(io.BytesIO(st.shot(t))).convert("RGB")).astype(int) for t in T]; assert not st.errors, st.errors; return r

def test_old_story_gets_fixed_places():
    b = fit([S("سار الملك", "alley"), S("جلس الملك", "palace"), S("وقف الملك", "room")]); assert [s["set"]["name"] for s in b["scenes"]] == ["souk", "hall", "chamber"]
    b = fit([S("سار الولد", "alley")], [{"id": "a", "name": "ولد", "look": {"hat": "cap"}}]); assert b["scenes"][0]["set"]["name"] == "alley"  # قصة حديثة
def test_no_stars_in_rain():
    b = fit([S("كان الملك يحب تأمل النجوم", "terrace", fx=["rain"]), S("وفي ليلة ممطرة دخل الملك قصره")]); assert "rain" not in b["scenes"][0]["fx"] and "rain" in b["scenes"][1]["fx"]
def test_knock_makes_the_king_turn():
    s = fit([S("سمع الملك طرقاً على الباب")])["scenes"][0]; assert any(p["name"] == "door" for p in s["props"]) and any(x["name"] == "knock" for x in s["sfx"]) and any(z["do"] == "look" and z["dir"] == "right" for z in s["actors"][0]["actions"])
@pytest.mark.parametrize("t,seen", [("سمع صوت حوافر حصان يركض في الخارج", False), ("شاهد حصاناً يركض تحت المطر", True)])
def test_heard_horse_is_not_seen_and_king_never_runs(t, seen):
    s = fit([S(t)])["scenes"][0]; assert bool(s.get("outside")) == seen and not any(z["do"] == "run" for a in s["actors"] for z in a["actions"])
    if not seen: assert any(x["name"] == "gallop" for x in s["sfx"])
def test_same_place_is_cut_and_continuous():
    f = film(match.fit(board.clean(king_film.B)[0])[0]); q = f["scenes"]; assert [x["transition"] for x in q[2:7]] == ["cut"] * 5
    for a, z in zip(q[1:6], q[2:7]): assert z["actors"][0]["x"] == next((w["to"] for w in reversed(a["actors"][0]["actions"]) if "to" in w), a["actors"][0]["x"])
def test_horse_crosses_window_whole_then_fades(tmp_path):
    f = film(match.fit(board.clean(king_film.B)[0])[0]); f["captions"] = []; q = f["scenes"][6]; T = [q["start"] + x for x in (.05, 2.0, 5.2)]; a, b, z = shots(f, tmp_path, T); w = lambda x: x[560:880, 260:640]
    brown = lambda x: ((w(x)[..., 0] - w(x)[..., 2] > 60) & (w(x)[..., 0] > 90)).sum(); assert brown(b) > 4 * max(brown(a), brown(z), 200)
def test_door_shakes_on_each_knock(tmp_path):
    f = film(match.fit(board.clean(king_film.B)[0])[0]); f["captions"] = []; q = f["scenes"][2]; k = next(x["a"] for x in q["sfx"] if x["name"] == "knock"); a, b = shots(f, tmp_path, [q["start"] + k + .02, q["start"] + k + .05]); assert np.abs(a - b)[300:900, 760:1060].mean() > .5
@pytest.mark.parametrize("asp", ["9:16", "16:9"])
def test_places_draw_and_pass_motion_audit(asp, tmp_path):
    b = fit([S("وقف الملك هنا", n, props=[{"name": "door", "x": 80}]) for n in ("souk", "hall", "chamber", "terrace")]); f = film(b, asp); f["captions"] = []; r = shots(f, tmp_path, [q["start"] + 1 for q in f["scenes"][:4]]); assert all(x.std() > 25 for x in r) and all(np.abs(x - y).mean() > 8 for x, y in zip(r, r[1:]))
def test_sleeper_is_on_his_bed(): a = film(fit([S("نام الملك على سرير")]))["scenes"][0]["actors"][0]; assert a["y"] > 100
def test_guard_wears_a_warrior_helmet(): assert fit([S("وقف الملك")], [KING, {"id": "g", "name": "الحارس", "look": {"hat": "helmet", "outfit": "armor"}}])["characters"][1]["look"]["hat"] == "warrior"
def test_gallop_sound(): x = audio._sfx("gallop", np.random.default_rng(1)); assert len(x) > 2 * audio.SR and np.abs(x).max() > .1
def test_no_fade_to_dark_at_end(tmp_path):
    f = film(fit([S("وقف الملك")])); e = f["scenes"][-1]; a, b = shots(f, tmp_path, [e["start"] + 2, e["start"] + e["dur"] - .04]); assert abs(a.mean() - b.mean()) < 3
