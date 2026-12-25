"""يرسم صورة معاينة لكل أسلوب في web/styles. أعد تشغيله بعد أي تغيير في engine/figure.js."""
import io, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R))
from PIL import Image
from studio import board, cast, render
CH = {"m": {"look": dict(skin="medium", hair="#3a2230", hairStyle="spiky", outfit="hoodie", top="#e0a23c", pants="#3f4f7a", shoe="#f4ede0", eyes="#8a5a2b")},
      "f": {"voice": "f", "look": dict(skin="light", hair="#7a3b2a", hairStyle="long", outfit="coat", top="#3f7f8c", pants="#5a3a5a", shoe="#5a3030", lashes=True, eyes="#4f9ac0")}}
HC = {"m": {"id": "m", "name": "", "look": dict(skin="tan", hat="turban", hatColor="#f6f0e2", beard="short", top="#3f6f6a")}}
A = lambda i, x, d, em, act: dict(id=i, x=x, dir=d, emotion=em, actions=act, speaks=False)
ACT = {"comic": "crossarms", "rubber": "dance", "clay": "wave", "chibi": "wave"}
SET = {"cinematic": ("mountains", "dusk"), "documentary": ("library", "day"), "clay": ("room", "day"), "paper": ("village", "day"), "rubber": ("stage", "day"), "storybook": ("forest", "dawn"), "anime": ("shore", "dusk"), "comic": ("city", "dusk"), "chibi": ("village", "day"), "history": ("city", "day")}
for st in sys.argv[1:] or board.STYLES:
    if st == "stars":  # الممثلون المجسّمون أنفسهم
        P = ["ahmed", "fox"]; s = dict(type="story", start=0, dur=4, set=dict(name="forest", time="day"), actors=[A("a", 36, "right", "happy", []), A("b", 66, "left", "happy", [dict(do="wave", a=.2, b=3.8)])], camera=[dict(a=0, shot="medium", target="a+b")], transition="cut")
        fl = dict(w=600, h=750, fps=30, dur=4, style="cartoon", look="stars", puppets={i: cast.meta(i) for i in P}, characters={k: {"id": k, "name": "", "look": {"kind": "puppet", "puppet": i}} for k, i in zip("ab", P)}, scenes=[s], env=[0] * 9, envRate=30, palette={}, assets=cast.assets(P), captions=[])
        with render.Stage(fl, R) as g: im = Image.open(io.BytesIO(g.shot(1.75))); assert not g.errors, g.errors
        im.resize((300, 375), Image.LANCZOS).save(R / "web/styles/stars.jpg", quality=84); continue
    n, tm = SET.get(st, ("village", "day"))
    who = "m" if st in ("history", "comic", "rubber", "clay", "cartoon") else "f"
    s = dict(type="story", start=0, dur=4, set=dict(name=n, time=tm), actors=[A(who, 50, "right", "happy", [dict(do="look", dir="camera", a=.1, b=3.9)] * (st != "history") + ([dict(do=ACT[st], a=.2, b=3.8)] if st in ACT else []))], camera=[dict(a=0, shot="close", target=who)], transition="cut")
    fl = dict(w=1080 if st == "history" else 600, h=1350 if st == "history" else 750, fps=30, dur=4, style="paper" if st == "history" else st, **({"engine": "history"} if st == "history" else {}), characters=HC if st == "history" else CH, scenes=[s], env=[0] * 9, envRate=30, palette={}, assets={}, captions=[])
    with render.Stage(fl, R) as g: im = Image.open(io.BytesIO(g.shot(1.75))); assert not g.errors, g.errors
    im.resize((300, 375), Image.LANCZOS).save(R / "web/styles" / f"{st}.jpg", quality=84)
