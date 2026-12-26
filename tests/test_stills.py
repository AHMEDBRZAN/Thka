"""فيديو من الصور وعرض المنتج: الترتيب، ولا صورة تضيع، والقص، وفيديو كامل، وصفحة رفع الصور بعد الكتابة."""
import io, pathlib, shutil, tempfile
import numpy as np, pytest
from PIL import Image, ImageDraw, ImageFilter
from studio import board, director, inputs, llm, pipeline as pl, stills
from studio.net import ApiError


def put(im, name): f = pathlib.Path(tempfile.mkdtemp()) / name; im.save(f); return inputs.add(name, io.BytesIO(f.read_bytes()), f.stat().st_size)["id"]
def photo(i, w=800, h=1200):
    a = np.linspace(0, 1, h)[:, None, None] * np.array([90 + i * 30 % 160, 60, 160 - i * 20 % 150]) + 40; im = Image.fromarray(np.repeat(a, w, 1).clip(0, 255).astype("uint8")); d = ImageDraw.Draw(im)
    for k in range(6): d.ellipse((60 + k * 120, 200 + (k * 173 + i * 60) % 700, 190 + k * 120, 330 + (k * 173 + i * 60) % 700), fill=(250 - k * 30, 200, 90 + k * 20))
    return im
def bottle():
    im = Image.new("RGB", (900, 1200), "white"); d = ImageDraw.Draw(im); d.rounded_rectangle((300, 380, 600, 1080), 50, fill=(38, 24, 66)); d.rounded_rectangle((390, 250, 510, 390), 14, fill=(212, 168, 70)); d.rectangle((330, 640, 570, 860), fill=(236, 214, 170)); d.rectangle((322, 420, 345, 1040), fill=(96, 74, 150)); return im.filter(ImageFilter.GaussianBlur(1))


SAY = "كان الساعاتي يفتح دكانه قبل الفجر. ثم دخل ولد يحمل ساعة قديمة. نظر إليها طويلاً وابتسم. قال إن الزمن لا يُصلح بل يُحفظ. وعاد الولد إلى بيته يسمع دقاتها."


def make(b): p = pl.create({"script": SAY, "voice": "none", **b}); pl.Q.get(); pl.patch(p["id"], status="working"); pl.Job(p["id"]).plan(); return pl.load(p["id"])


@pytest.fixture(autouse=True)
def nobrain(monkeypatch): monkeypatch.setattr(llm, "available", lambda *a: [])


def test_every_picture_is_used_in_order():
    for n, k in ((5, 5), (5, 12), (6, 2), (1, 4), (4, 0)):
        P = [{"id": str(i)} for i in range(k)]; L = stills.share(n, P); assert len(L) == n; seen = [m["id"] for q in L for m in q]; assert sorted(set(seen), key=int) == [str(i) for i in range(k)] and [int(x) for x in seen] == sorted(int(x) for x in seen)
    ids = [put(photo(i), f"{n}.png") for i, n in enumerate(("scene 3", "scene 1", "scene 2"))]; assert [m["name"] for m in stills.pics({"files": ids})] == ["scene 1.png", "scene 2.png", "scene 3.png"], "الرقم في الاسم يحكم الترتيب"


def test_photos_video(tmp_path):
    ids = [put(photo(i, *((800, 1200) if i % 3 else (1400, 800))), f"{i + 1}.png") for i in range(7)]; q = make({"kit": "photos", "files": ids, "parts": 3}); S = q["board"]["scenes"]
    assert q["brief"]["parts"] == 1 and all(s["type"] == "image" for s in S); used = [x for s in S for x in [s["media"], *s.get("more", [])]]; assert set(used) == set(ids), "لا صورة تضيع"
    assert board.clean(q["board"])[0]["scenes"][0]["media"] == S[0]["media"] and board.clean(q["board"])[0]["clean"]
    pl.patch(q["id"], brief={**q["brief"], "draft": True}); pl.Job(q["id"]).make(); d = pl.folder(q["id"]); z = pl.load(q["id"]); assert (d / "video.mp4").exists() and not [r for r in z["out"]["qa"] if r["s"] == "bad"], z["out"]["qa"]; shutil.copy(d / "video.mp4", "/tmp/photos.mp4")


def test_write_first_then_upload():
    q = make({"kit": "photos"}); b, br = q["board"], q["brief"]; L = stills.prompts(b, br); n = len(L); assert n == len(b["scenes"]) and not any(x["have"] for x in L) and all("vertical 9:16" in x["prompt"] and "No text" in x["prompt"] for x in L)
    b, br = stills.place(q, [put(photo(20), "a.png")]); assert [x["have"] for x in stills.prompts(b, br)] == [True] + [False] * (n - 1), "صورة واحدة تملأ أول ناقص"
    b, br = stills.place({"board": b, "brief": br}, [put(photo(30 + i), f"{i + 1}.png") for i in range(n)]); assert all(x["have"] for x in stills.prompts(b, br)) and len({s["media"] for s in b["scenes"]}) == n
    with pytest.raises(ApiError): stills.place(q, [])


def test_cutout(tmp_path):
    f = tmp_path / "b.jpg"; bottle().save(f, quality=95); assert stills.cut(f, tmp_path / "c.png"); a = np.asarray(Image.open(tmp_path / "c.png")); assert a.shape[2] == 4 and a[5, 5, 3] == 0 and a[a.shape[0] // 2, a.shape[1] // 2, 3] == 255 and a.shape[0] > a.shape[1] * 2
    Image.effect_noise((600, 600), 90).convert("RGB").save(f); assert not stills.cut(f, tmp_path / "n.png"), "خلفية مزدحمة تبقى كما هي"


def test_product_video():
    with pytest.raises(ApiError): pl.create({"topic": "عطر", "kit": "product"})
    q = make({"kit": "product", "files": [put(bottle(), "p.jpg")], "script": "هل تبحث عن عطر واحد يبقى معك من الصباح إلى آخر الليل؟ هذه زجاجة صغيرة صُنعت لمن يحب الهدوء في كل شيء. رائحة العود فيها هادئة لا تسبق صاحبها إلى المكان. تحملها في جيبك أينما ذهبت ولا تأخذ من مكانك شيئاً. تناسب المساء مع الأصدقاء كما تناسب يوم العمل الطويل. جرّبها اليوم واحكم بنفسك على رائحة العود الهادئة."}); S = q["board"]["scenes"]; H = [s["shot"] for s in S]
    assert H[0] == "reveal" and H[-1] == "final" and all(a != b for a, b in zip(H, H[1:])) and all(s["type"] == "product" and s["media"] for s in S)
    S[2].update(shot="points", items=[{"text": "رائحة العود"}, {"text": "هادئة"}]); S[3]["shot"] = "drop"; b = board.clean(q["board"])[0]; assert b["scenes"][2]["items"] and b["scenes"][3]["shot"] == "drop"
    pl.patch(q["id"], board=b, brief={**q["brief"], "draft": True}); pl.Job(q["id"]).make(); d = pl.folder(q["id"]); z = pl.load(q["id"]); assert not [r for r in z["out"]["qa"] if r["s"] == "bad"], z["out"]["qa"]; shutil.copy(d / "video.mp4", "/tmp/product.mp4")


def test_iraqi_stays_iraqi(monkeypatch):
    """مدقق الفصحى كان يصحح «شلون» و«ماكو»."""
    got = []; monkeypatch.setattr(llm, "ask", lambda who, t, **k: got.append(who + t) or {"fixes": []}); scr = {"lines": [{"say": "شلونك يا ولد؟ ماكو أحد هنا."}]}
    director.proof(scr, lambda m: None, "iraqi"); assert "لا تحوّل أي كلمة عامية إلى فصحى" in got[0]; director.proof(scr, lambda m: None); assert "عامية" not in got[1] and "فصحى" in got[1]
    br = {"topic": "x", "seconds": 60, "aspect": "9:16", "dialect": "iraqi", "voice": "auto", "voiceName": "auto"}; assert "البغدادية" in director._head(br) and "البغدادية" not in director._head({**br, "dialect": "msa"})
