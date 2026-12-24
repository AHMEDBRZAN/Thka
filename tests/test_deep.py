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


# ---- الرغيف المسروق
from studio import tales, director
def baker(): b, bad = tales.build(tales.every()["baker"], 0); assert not bad, bad; return b
def test_every_loaf_is_accounted_for():
    L = None
    for s in baker()["scenes"]:
        if s["set"]["name"] != "bakery": continue
        k = s["stock"]; assert {"loaves", "ledge", "door", "lit"} <= set(k)
        for w in ("loaves", "ledge"):
            if "b" in k[w]: assert abs(k[w]["b"] - k[w]["a"]) <= 2 and k[w]["on"]  # يتغير على كلمة، لا بين لقطتين
def test_theft_is_seen_before_accusation():
    s = baker()["scenes"][0]; a = next(a for a in s["actors"] if a["id"] == "ali"); assert s["stock"]["loaves"] == {"a": 20, "b": 19, "on": "يختفي"} and [z["do"] for z in a["actions"]] == ["walk", "give", "walk"] and a["x"] > 100 and a["actions"][-1]["to"] > 100
def test_nobody_pops_in():
    seen = set()
    for i, s in enumerate(baker()["scenes"]):
        if i and s["transition"] == "cut":
            for a in s["actors"]:  # الجديد يدخل من الطرف أو من الباب، أو في جواب من يخاطبه
                if a["id"] not in seen: assert a["x"] > 95 or any(z["do"] == "emerge" for z in a["actions"]) or a["id"] == "um", (i, a["id"], a["x"])
        seen = {a["id"] for a in s["actors"]}
def test_loaf_leaves_the_rack(tmp_path):
    f = film(baker()); f["captions"] = []; q = f["scenes"][0]; q["actors"] = []; a, b = shots(f, tmp_path, [q["start"] + q["stock"]["loaves"][2] - .05, q["start"] + q["stock"]["loaves"][2] + .05]); d = np.abs(a - b).max(2) > 40; ys, xs = np.where(d[:, 480:900]); assert 300 < d[:, 480:900].sum() < 9000 and np.ptp(xs) < 420
def test_bread_story_moves_to_bakery(): b = fit([S("كان الخباز يخبز في الزقاق", "village", props=[{"name": "oven", "x": 80}])], [{"id": "a", "name": "الخباز", "look": {}}]); assert b["scenes"][0]["set"]["name"] == "bakery" and not b["scenes"][0]["props"]
def test_craft_guide_is_always_given(): assert "stock" in director.guide("craft") and 'guide("craft")' in pathlib.Path(director.__file__).read_text("utf8")


# ---- الوعد الذي حمل السيف
def sword(): b, bad = tales.build(tales.parse((pathlib.Path(__file__).parents[1] / "tools/sword.txt").read_text("utf8")), 0); assert not bad, bad; return b
def test_dialogue_is_spoken_by_its_owner():
    for s in sword()["scenes"]:
        if s["speaker"] != "narrator": assert s["speaker"] in {a["id"] for a in s["actors"]}, s["narration"]
def test_scenes_dissolve_without_black(tmp_path):
    f = film(sword()); f["captions"] = []; q = next(q for q in f["scenes"][1:] if q["transition"] == "fade"); r = shots(f, tmp_path, [q["start"] + x for x in (-.2, -.02, .04, .2, .38, .8)]); assert min(x.mean() for x in r) > 90
def test_tree_falls_over_the_river(tmp_path):
    f = film(sword()); f["captions"] = []; q = next(q for q in f["scenes"] if q["set"]["name"] == "riverside"); t = q["stock"]["bridge"][2]; a, b, c = shots(f, tmp_path, [q["start"] + x for x in (t - 1.2, t - .1, t + 1.4)]); assert np.abs(a - c)[700:1300].mean() > 3 and np.abs(b - c)[700:1300].mean() > 1.5
def test_bear_and_deer_are_known(): assert match.BEASTS["bear"] and "bear" in board.KINDS and board.ALIAS.get("bear") is None
def test_forest_rules():
    b = {"characters": [{"id": "k", "name": "كين", "look": {"outfit": "shirt"}}], "scenes": [{"type": "story", "speaker": "narrator", "narration": "سأعود إليك يا أمي", "set": {"name": "forest", "time": "day"}, "fx": ["confetti", "petals", "speedlines"], "props": [{"name": "house", "x": 40}, {"name": "tree", "x": 9}], "actors": [{"id": "k", "x": 40, "actions": [{"do": "talk"}]}]}]}
    match.sensible(b); s = b["scenes"][0]; assert s["set"]["name"] == "glade" and not s["props"] and not s["fx"] and s["speaker"] == "k"
def test_two_people_fit_in_portrait_medium(tmp_path):
    """من يخاطبه المتكلم يظهر بجسمه كاملاً: بنطاله الأزرق لا يلمس حافة اللقطة."""
    b = sword(); f = film(b); f["captions"] = []; i = next(i for i, s in enumerate(b["scenes"]) if s["speaker"] == "mother" and "اذهب" in s["narration"]); q = f["scenes"][i]
    x = shots(f, tmp_path, [q["start"] + q["dur"] * .7])[0].astype(int); h, w = x.shape[:2]; x = x[int(h * .42):int(h * .72)]; blue = (x[..., 2] - x[..., 0] > 35) & (x[..., 2] < 175) & (x[..., 0] < 110); cols = np.where(blue.sum(0) > 40 * h / 1920)[0]
    assert len(cols) > w * .04 and cols.max() < w * .95
def test_wall_sign_is_not_screen_text(tmp_path):
    b, _ = tales.build(tales.every()["baker"], 0); f = film(b); f["captions"] = []; q = next(q for q in f["scenes"] if "ثم صرت" in q.get("narration", "") or q["set"]["name"] == "bakery")
    with render.Stage(f, tmp_path) as st: T = st.pg.evaluate("t=>texts(t)", q["start"] + 1)
    assert not [x for x in T if "فُرْن" in str(x)]


# ---- صقيع بغداد الأخير
def ice(): b, bad = tales.build(tales.parse((pathlib.Path(__file__).parents[1] / "tools/ice.txt").read_text("utf8")), 0); assert not bad, bad; return b
def test_ice_blocks_never_come_back():
    n = 5
    for s in ice()["scenes"]:
        if q := (s.get("stock") or {}).get("blocks"): assert q["a"] <= n; n = q.get("b", q["a"]); assert n <= q["a"]
    assert n == 0
def test_ice_leaves_the_table(tmp_path):
    f = film(ice()); f["captions"] = []; q = next(q for q in f["scenes"] if q["set"]["name"] == "iceshop" and q["set"]["time"] == "dusk"); a, b = shots(f, tmp_path, [q["start"] + .45, q["start"] + q["dur"] - .1]); assert np.abs(a.astype(int) - b)[900:1300, 350:800].mean() > 4
def test_old_ice_seller_gets_his_shop():
    b = {"characters": [{"id": "k", "name": "سليم", "look": {"outfit": "robe", "hat": "turban"}}], "scenes": [{"type": "story", "speaker": "narrator", "narration": "باع سليم الثلج في سوق بغداد بألف درهم", "set": {"name": "souk", "time": "day"}, "fx": [], "props": [{"name": "table", "x": 60}], "actors": [{"id": "k", "x": 40, "actions": []}]}]}
    match.sensible(b); s = b["scenes"][0]; assert s["set"]["name"] == "iceshop" and s["stock"]["blocks"]["a"] == 5 and not s["props"]
def test_phone_can_pick_skill_files():
    """آيفون لا يعرف ‎.skill، وأي accept على زر المهارات يجعلها باهتة لا تُختار."""
    import re
    js = (pathlib.Path(__file__).parents[1] / "web/app.js").read_text("utf8"); L = re.findall(r'<input type="file" id="sk1?"[^>]*>', js); assert len(L) == 2 and not any("accept" in x for x in L) and sum("multiple" in x for x in L) == 1
