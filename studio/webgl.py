"""المجسمات السريعة: Three.js (رخصة MIT) داخل متصفح الرسم نفسه، بلا Blender وبلا كرت شاشة. الوصف هو وصف models3d ذاته."""
from __future__ import annotations
import base64, pathlib, subprocess, urllib.parse
from . import config, render

PAGE = config.ROOT / "engine/three"
ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--disable-background-networking", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]


def _route(r):
    f = PAGE / pathlib.PurePosixPath(urllib.parse.urlparse(r.request.url).path).name
    if f.is_file(): r.fulfill(status=200, body=f.read_bytes(), content_type="text/javascript" if f.suffix == ".js" else "text/html; charset=utf-8")
    else: r.fulfill(status=404, body="")


def film(p, times, sink):
    """يرسم اللحظات المطلوبة بالترتيب ويسلّم كل صورة JPEG إلى sink."""
    from playwright.sync_api import sync_playwright
    exe = render.ensure_browser()  # قبل فتح الجلسة: الفحص يفتح متصفحاً خاصاً به
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe, args=ARGS)
        try:
            g = b.new_page(viewport={"width": 640, "height": 360}); bad = []; g.set_default_timeout(120_000)
            g.on("pageerror", lambda e: bad.append(str(e))); g.route("**/*", _route); g.goto(render.BASE + "/model.html"); g.wait_for_function("window.READY||0", timeout=30_000)
            g.evaluate("P=>boot(P)", p)
            for t in times: sink(base64.b64decode(g.evaluate("([t,d])=>frame(t,d)", [t, p["dur"]])))
            if bad: raise RuntimeError(bad[0][:200])
        finally: b.close()


def still(p, at, out):
    film(p, [p["dur"] * at], pathlib.Path(out).write_bytes); return out


def video(p, out, size):
    """30 صورة حقيقية في الثانية، فلا حاجة إلى تخمين حركة بين الصور."""
    W, H = size; n = round(p["dur"] * p["fps"]); tmp = pathlib.Path(out).with_suffix(".part.mp4")
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(p["fps"]), "-i", "-", "-vf", f"scale={W}:{H}:flags=lanczos", "-pix_fmt", "yuv420p", "-crf", "15", str(tmp)], stdin=subprocess.PIPE)
    try: film(p, [i / p["fps"] for i in range(n)], enc.stdin.write)
    finally: enc.stdin.close(); code = enc.wait()
    if code: raise RuntimeError("ffmpeg")
    tmp.replace(out); return out
