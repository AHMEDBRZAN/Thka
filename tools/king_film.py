"""«ملك النجوم وطرقة الباب» بالنص المصحح: python tools/king_film.py يصنعه في الاستوديو، ومع board يطبع اللوحة فقط."""
import sys, time, json, pathlib
T = "ملك النجوم وطرقة الباب"
K = {"id": "a", "name": "الملك", "look": {"hat": "crown", "outfit": "robe", "top": "#3f86b5", "hair": "#4a2b45", "hairStyle": "spiky", "skin": "medium", "shoe": "#7a3b3a"}}
def S(t, n, x, d, acts, emo="neutral", **k): return {"type": "story", "narration": t, "speaker": "narrator", "set": {"name": n, "time": "night"}, "actors": [{"id": "a", "x": x, "dir": d, "emotion": emo, "actions": acts}], "calm": True, **k}
door = [{"name": "door", "x": 86}]
B = {"title": T, "style": "cartoon", "music": "mystery", "characters": [K], "scenes": [
    S("كان ملك المدينة يحب تأمّل النجوم.", "terrace", 40, "right", [{"do": "look", "dir": "up", "for": 9}, {"do": "point", "dir": "up", "on": "تأمل", "for": 2.4}], "happy", props=[{"name": "telescope", "x": 70}], camera=[{"shot": "wide", "move": "push"}], key=["النجوم"]),
    S("وفي ليلة ممطرة، كان داخل قصره.", "chamber", 34, "left", [{"do": "look", "dir": "left", "for": 2.2}, {"do": "walk", "to": 58, "on": "كان"}], fx=["rain"], props=door, camera=[{"shot": "wide", "move": "push"}], key=["ممطرة"]),
    S("وفجأة، سمع طرقاً على الباب!", "chamber", 58, "right", [{"do": "look", "dir": "right", "on": "طرقا", "emotion": "surprised", "for": 4}], fx=["rain"], props=door, sfx=[{"name": "knock", "on": "طرقا"}], camera=[{"shot": "medium", "target": "a", "move": "push"}], key=["طرقا"]),
    S("التفت الملك نحو الباب بدهشة.", "chamber", 58, "right", [{"do": "walk", "to": 70, "on": "نحو", "emotion": "surprised"}], "surprised", fx=["rain"], props=door, camera=[{"shot": "wide", "move": "push"}], key=["الباب"]),
    S("ثم سمع صوت حوافر حصان يركض في الخارج.", "chamber", 70, "right", [{"do": "turn", "dir": "left", "on": "صوت", "emotion": "scared"}, {"do": "look", "dir": "left", "on": "صوت", "for": 6}], "surprised", fx=["rain"], props=door, sfx=[{"name": "gallop", "on": "حوافر"}], camera=[{"shot": "medium", "target": "a", "move": "push"}], key=["حوافر"]),
    S("اتجه الملك نحو النافذة ليرى ما يحدث.", "chamber", 70, "left", [{"do": "walk", "to": 63, "on": "اتجه", "emotion": "curious"}, {"do": "look", "dir": "left", "on": "ليرى", "for": 4}], "curious", fx=["rain"], props=door, camera=[{"shot": "wide", "move": "push"}], key=["النافذة"]),
    S("شاهد حصاناً يركض تحت المطر، ثم اختفى في الظلام.", "chamber", 63, "left", [{"do": "look", "dir": "left", "for": 9, "emotion": "surprised"}, {"do": "point", "dir": "left", "on": "يركض", "for": 1.8}], "surprised", fx=["rain"], props=door, outside={"kind": "horse", "on": "شاهد"}, sfx=[{"name": "gallop", "on": "شاهد"}], camera=[{"shot": "wide", "move": "push"}], key=["حصانا"], hold=5.4)]}
if __name__ == "__main__":
    A = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(pathlib.Path(__file__).parent))
    from try_books import call
    import urllib.request
    old = next((p for p in call("projects") if p["title"] == T), None); i = old["id"] if old else call("projects", {"title": T, "topic": "ملك يحب النجوم", "images": "code", "board": B})["id"]
    if old: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:7860/api/projects/{i}/board", json.dumps(B).encode(), {"Content-Type": "application/json", "X-Alf": "1"}, method="PUT"), timeout=60).read()
    call(f"projects/{i}/make", {"draft": False, "images": "code"})
    while call(f"projects/{i}")["status"] in ("working", "queued"): time.sleep(5)
    p = call(f"projects/{i}"); print(i, p["status"], p["stage"], (p.get("out") or {}).get("dur"), p.get("error"))
    for x in p["log"][-30:]: print(x["t"], x["m"][:120])
    for q in (p.get("out") or {}).get("qa", []): print(q["s"], q.get("t", "")[:110])
    for x in (p.get("review") or {}).get("items", []): print("*", x["who"], x["st"], x["problem"][:150])
