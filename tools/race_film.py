"""للمطوّر: حلقة «الأرنب والسلحفاة» بلوحة مكتوبة، تجربة للحيوانات الجديدة. python tools/race_film.py [board]"""
import json, sys, urllib.request
def A(i, x, d="right", e="neutral", *acts): return {"id": i, "x": x, "dir": d, "emotion": e, "actions": [dict(zip(("do", "on", "to"), a)) if isinstance(a, tuple) else {"do": a} for a in acts]}
def S(n, name, actors, shot="medium", target=None, move="still", time="day", sp="narrator", **k): return {"type": "story", "narration": n, "speaker": sp, "set": {"name": name, "time": time}, "actors": actors, "camera": [{"shot": shot, "target": target, "move": move}], **k}
W, R = "walk", "run"
B = {"title": "الأرنب والسلحفاة", "style": "cartoon", "music": "playful", "exact": True, "matched": 5, "youtube": {},
 "characters": [{"id": "rabbit", "name": "الأرنب", "voice": "m", "look": {"kind": "rabbit", "scale": 1.35}}, {"id": "turtle", "name": "السلحفاة", "voice": "f", "look": {"kind": "turtle", "scale": 1.1}}, {"id": "fox", "name": "الثعلب", "voice": "m", "look": {"kind": "fox", "scale": 1.1}}, {"id": "frog", "name": "الضفدع", "voice": "m", "look": {"kind": "frog", "scale": 1.2}}],
 "scenes": [
  S("كيف تسبق السلحفاة أسرع أرنب في الغابة؟", "glade", [A("rabbit", 8, "right", "smug", (R, "أسرع", 78)), A("turtle", 26, "right", "neutral", (W, "تسبق", 42))], "wide", None, "push"),
  S("يا سلحفاة، متى تصلين؟ بعد عام؟", "glade", [A("rabbit", 34, "right", "smug", "talk"), A("turtle", 70, "left", "sad")], "medium", "rabbit", sp="rabbit"),
  S("سابقني إذن، ولنرَ من يصل أولاً.", "glade", [A("rabbit", 32, "right", "surprised"), A("turtle", 68, "left", "determined", "talk")], "medium", "turtle", sp="turtle"),
  S("وقف الثعلب عند خط البداية وأعطى الإشارة.", "riverside", [A("fox", 78, "left", "happy", "nod"), A("rabbit", 10, "right", "determined"), A("turtle", 38, "right", "determined")], "wide", None, "push"),
  S("انطلق الأرنب كالسهم، واختفى بين الأشجار.", "forest", [A("rabbit", 4, "right", "determined", (R, "الأرنب", 56), (R, "واختفى", 118))], "wide", None, "still", fx=["dust"]),
  S("أما السلحفاة فمشت خطوة بعد خطوة، ولم تتوقف.", "forest", [A("turtle", 22, "right", "determined", (W, "مشت", 66))], "medium", "turtle", "follow"),
  S("نظر الأرنب خلفه فلم يرَ أحداً، فنام تحت شجرة.", "riverside", [A("rabbit", 48, "right", "smug", ("sleep", "فنام"))], "medium", "rabbit", "push", time="dusk", props=[{"name": "tree", "x": 80}]),
  S("ومرّت السلحفاة بجانبه بهدوء.", "riverside", [A("turtle", 4, "right", "happy", (W, "ومرّت", 40)), A("rabbit", 74, "right", "tired", ("sleep", "ومرّت"))], "wide", None, "still", time="dusk", props=[{"name": "tree", "x": 94}]),
  S("استيقظ الأرنب وركض بكل قوته، لكنه تأخر.", "forest", [A("rabbit", 10, "right", "scared", (R, "وركض", 96))], "medium", "rabbit", "follow", time="dusk"),
  S("وصلت السلحفاة! وصلت السلحفاة!", "glade", [A("frog", 20, "right", "happy", "talk", "jump"), A("turtle", 50, "right", "proud")], "medium", None, "push", sp="frog", time="dusk", props=[{"name": "flag", "x": 80}], fx=["confetti"]),
  S("من يمشي ولا يتوقف، يسبق من يركض وينام.", "glade", [A("turtle", 56, "right", "happy"), A("rabbit", 26, "right", "shy")], "wide", None, "push", time="dusk")]}
if __name__ == "__main__":
    if sys.argv[1:] == ["board"]: print(json.dumps(B, ensure_ascii=False)); sys.exit()
    import pathlib, time
    sys.argv = ["x"]; sys.path.insert(0, str(pathlib.Path(__file__).parent))
    from try_books import call
    old = next((p for p in call("projects") if p["title"] == B["title"]), None); i = old["id"] if old else call("projects", {"title": B["title"], "topic": "حكاية قديمة من حكايات إيسوب عن المثابرة", "images": "code", "board": B})["id"]
    if old: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:7860/api/projects/{i}/board", json.dumps(B).encode(), {"Content-Type": "application/json", "X-Alf": "1"}, method="PUT"), timeout=60).read()
    call(f"projects/{i}/make", {"draft": False, "images": "code"})
    while call(f"projects/{i}")["status"] in ("working", "queued"): time.sleep(5)
    p = call(f"projects/{i}"); print(i, p["status"], p["stage"], (p.get("out") or {}).get("dur"), p.get("error")); [print(x["t"], x["m"][:120]) for x in p["log"][-14:]]
