"""الأوامر: python -m studio [serve|setup|doctor|make|skill]"""
import argparse, json, pathlib, shutil, subprocess, sys, time
for s in (sys.stdout, sys.stderr):
    try: s.reconfigure(encoding="utf-8")
    except Exception: pass
from . import config, models3d
from .net import ApiError
FONT = {"bold": "ofl/cairo/Cairo%5Bslnt%2Cwght%5D.ttf", "regular": "ofl/tajawal/Tajawal-Medium.ttf"}


def fonts():
    from . import net
    for k, u in FONT.items():
        if any((config.FONTS / f"{k}.{e}").exists() for e in ("ttf", "otf")): continue
        try: d = net.download("https://raw.githubusercontent.com/google/fonts/main/" + u, 5_000_000, "الخطوط", hosts=["raw.githubusercontent.com"]); (config.FONTS / f"{k}.ttf").write_bytes(d); print(f"✓ خط {k}")
        except ApiError as e: print(f"✗ خط {k}: {e} — ارفع خطك من الإعدادات")


def browser():
    from . import render
    try: render.ensure_browser(); return 0
    except Exception as e: print("✗", e); return 1


def setup(with_skills=True):
    from . import skills
    browser()
    fonts()
    if with_skills:
        have = {m["id"] for m in skills.installed()}
        for c in skills.CATALOG:
            if c["id"] in have: continue
            try: m = skills.install("https://github.com/" + c["repo"], lambda _: None); print(f"✓ مهارة {m['title']} ({m['files']} ملف)")
            except Exception as e: print(f"✗ {c['title']}: {config.redact(e)}")
    doctor()


def doctor():
    bad = 0
    for x in config.doctor():
        print(("✓" if x["ok"] else "✗" if x["required"] else "○"), x["name"], "" if x["ok"] else f"\n    ← {x['fix']}"); bad += not x["ok"] and x["required"]
    print("\nجاهز للعمل" if not bad else f"\nينقصك {bad} أشياء أساسية"); return bad


def make(a):
    from . import pipeline as pl
    pl.start(); b = json.loads(pathlib.Path(a.board).read_text("utf8")) if a.board else None
    script = pathlib.Path(a.script).read_text("utf8") if a.script else ""
    if b: p = pl.create({"topic": b.get("title", "فيديو"), "aspect": a.aspect, "voice": a.voice, "draft": a.draft, "board": b}); pl.go(p["id"], "make")
    else: p = pl.create({"topic": a.topic or "", "script": script, "style": a.style, "aspect": a.aspect, "seconds": a.seconds, "voice": a.voice, "draft": a.draft, "approve": False})
    last = ""
    while True:
        q = pl.load(p["id"]); s = f"{q['stage']} {q['progress']:.0%}"
        if s != last: print(s, flush=True); last = s
        if q["status"] in ("done", "error", "stopped") or (q["status"] == "review" and not b): break
        time.sleep(1)
    for l in q["log"]: print(" ", l["t"], l["m"])
    if q["status"] != "done": print("توقف:", q.get("error")); return 1
    for r in q["out"]["qa"]: print(" ", {"ok": "✓", "warn": "!", "bad": "✗"}[r["s"]], r["t"])
    print(pl.folder(p["id"]) / "video.mp4"); return 0


def blender():
    """تجربة صورة واحدة بعنوان عربي، لتتأكد أن Blender يعمل مع الاستوديو."""
    from .adapters import engines
    t0 = time.time()
    try: f = engines.scene("blender", {"template": "text3d", "text": "ألف قصة وفكرة"}, config.DATA / "blender-test", 4, {"bg": "#170d30", "text": "#fff4dc", "accent": "#ffcf57", "spare": "#3fc1b8"}, (1080, 1920), str(config.font_file(True) or ""), still=True)
    except (ApiError, OSError) as e: print("✗", e); return 1
    print(f"✓ Blender يعمل مع الاستوديو. الصورة الواحدة أخذت {time.time() - t0:.0f} ثانية:", f); return 0


def model(name, shot, video=False):
    """يرسم مجسماً جاهزاً: ثلاث لحظات منه بصورة واحدة، أو مقطعاً كاملاً."""
    from .adapters import engines
    pal = {"bg": "#2a1a55", "text": "#fff4dc", "accent": "#ffcf57", "spare": "#3fc1b8"}; d = config.DATA / "check" / "model"; t0 = time.time(); m = {"use": name, "shot": shot}
    if name.endswith(".json"): m = {**json.loads(pathlib.Path(name).read_text("utf8")), "shot": shot}; name = pathlib.Path(name).stem
    try:
        if video: f = engines.scene("blender", {"template": "model", "model": m}, d, 6, pal, (1080, 1920)); out = config.DATA / "check" / f"{name}-{shot}.mp4"; shutil.copy(f, out)
        else:
            from PIL import Image
            k = models3d.clean(m); L = []; d.mkdir(parents=True, exist_ok=True)
            for at in (.06, .45, .95): L.append(Image.open(engines.model(k, d, 6, pal, (1080, 1920), still=True, at=at)).convert("RGB"))
            I = Image.new("RGB", (sum(x.width for x in L), L[0].height)); [I.paste(x, (i * x.width, 0)) for i, x in enumerate(L)]; out = config.DATA / "check" / f"{name}-{shot}.jpg"; I.save(out, quality=88)
    except (ApiError, OSError, subprocess.SubprocessError) as e: print("✗", e); return 1
    print(f"✓ {out} ({time.time() - t0:.0f} ثانية)"); return 0


def main():
    ap = argparse.ArgumentParser(prog="studio", description="استوديو ألف لصناعة الفيديو"); sp = ap.add_subparsers(dest="c")
    s = sp.add_parser("serve"); s.add_argument("--host", default="127.0.0.1"); s.add_argument("--port", type=int, default=7860); s.add_argument("--no-browser", action="store_true")
    s = sp.add_parser("setup"); s.add_argument("--no-skills", action="store_true"); sp.add_parser("doctor"); sp.add_parser("browser"); sp.add_parser("blender")
    s = sp.add_parser("model"); s.add_argument("name"); s.add_argument("shot", nargs="?", default="explode"); s.add_argument("--video", action="store_true")
    s = sp.add_parser("make"); s.add_argument("topic", nargs="?"); s.add_argument("--script"); s.add_argument("--board"); s.add_argument("--style", default=""); s.add_argument("--aspect", default="9:16", choices=["9:16", "16:9", "1:1"]); s.add_argument("--seconds", type=int, default=60); s.add_argument("--voice", default="auto"); s.add_argument("--draft", action="store_true")
    s = sp.add_parser("skill"); s.add_argument("url"); a = ap.parse_args()
    if a.c == "setup": return setup(not a.no_skills)
    if a.c == "browser": return browser()
    if a.c == "blender": return blender()
    if a.c == "model": return model(a.name, a.shot, a.video)
    if a.c == "doctor": return doctor()
    if a.c == "make": return make(a)
    if a.c == "skill": from . import skills; print(skills.install(a.url)); return 0
    from .server import run
    run(getattr(a, "host", "127.0.0.1"), getattr(a, "port", 7860), not getattr(a, "no_browser", False))
if __name__ == "__main__": sys.exit(main() or 0)
