"""للمطوّر: يجرّب السمع والرسامين بالمفاتيح الحقيقية، ولا يطبع أي مفتاح. python tools/senses.py [strong]"""
import pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from studio import config, images, tashkeel, voice
from PIL import Image
D = config.DATA / "check" / "senses"; D.mkdir(parents=True, exist_ok=True); [f.unlink() for f in D.glob("*")]; say = lambda m: print("  ", str(m)[:150], flush=True)
print("ears", voice.ears(), "| tashkeel", tashkeel.ready(), "| painters", images.painters(), flush=True)
T = ["علّقت ليلى الأسطرلاب، ووجّهت ذراعه نحو نجم الشمال.", "نُثرت حبوب الذرة على أرض بيت صياد فقير.", "كتب الشيخ في الرقّ أن من ملك علماً ملك طريقه."]
t = time.time(); V = voice.film([{"text": x, "speaker": "narrator"} for x in T], D, want="auto", engine="edge", log=say); print("voice", round(time.time() - t), "s", [len(v["words"]) for v in V], flush=True)
if voice.ears():  # كل سمّاعة وحدها
    f = V[0]["file"]; print("heard:", " ".join(w["w"] for w in voice.hear(f) or []))
    if config.key("cloudflare"):
        import subprocess; subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f, "-ar", "16000", "-b:a", "48k", str(D / "a.mp3")])
        try: x = voice.hear_cloudflare((D / "a.mp3").read_bytes()); print("cloudflare:", x[0][:120], len(x[1]))
        except Exception as e: print("cloudflare X", config.redact(e)[:160])
images.STRONG.on = "strong" in sys.argv; P = ["a wooden courtyard of an old Baghdad house, empty", "a caravan camp site in the desert, empty tents, nobody", "an old observatory room with shelves, empty"]
t = time.time(); n = images.together([dict(prompt=p, out=D / f"p{i}.jpg", asp="9:16", style="cartoon", seed=7 + i) for i, p in enumerate(P)], say); print("painters", n, round(time.time() - t), "s", [(config.read_json(f) or {}).get("source") for f in sorted(D.glob("p*.json"))])
L = [Image.open(f).convert("RGB") for f in sorted(D.glob("p*.jpg"))]; print([x.size for x in L])
if L: W = Image.new("RGB", (540 * len(L), 960)); [W.paste(x.resize((540, 960)), (540 * i, 0)) for i, x in enumerate(L)]; W.save(config.DATA / "check" / "senses.jpg", quality=88)
