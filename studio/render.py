"""الرسم: يفتح محرّك الرسوم في متصفح مخفي، ويلتقط كل إطار ويضغطه بـ ffmpeg على أكثر من عملية."""
from __future__ import annotations
import base64, concurrent.futures as cf, hashlib, json, mimetypes, multiprocessing as mp, os, pathlib, shutil, subprocess, sys, threading, urllib.parse
from . import cast, config

BASE = "http://alf.local"
LOCK, GOOD = threading.Lock(), set()


def find_browser():
    env = os.environ.get("ALF_BROWSER")
    if env and pathlib.Path(env).exists(): return env
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            if pathlib.Path(p.chromium.executable_path).exists(): return p.chromium.executable_path
    except Exception: pass
    for n in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        if shutil.which(n): return shutil.which(n)
    for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if pathlib.Path(p).exists(): return p
    return None


def works(exe):
    """هل يفتح المتصفح فعلاً؟ قد يوجد الملف وتنقصه مكتبات النظام."""
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p: p.chromium.launch(executable_path=exe, args=["--no-sandbox"]).close()
        return True
    except Exception: return False


def ensure_browser():
    """يعيد متصفحاً يعمل، وينزّله إن مُسح (يحدث حين يُعاد بناء Codespace)."""
    with LOCK:
        exe = find_browser()
        if exe and (exe in GOOD or works(exe)): GOOD.add(exe); return exe
        print("متصفح الرسم ناقص. أنزّله الآن، قد يستغرق دقائق…", flush=True)
        root = sys.platform == "linux" and shutil.which("apt-get") and (os.geteuid() == 0 or shutil.which("sudo") and subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode == 0)
        for deps in ([["--with-deps"], []] if root else [[]]):
            try: r = subprocess.run([sys.executable, "-m", "playwright", "install", *deps, "chromium"], stdin=subprocess.DEVNULL, timeout=900)
            except subprocess.TimeoutExpired: continue
            exe = find_browser()
            if r.returncode == 0 and exe and works(exe): GOOD.add(exe); return exe
        raise RuntimeError("تعذّر تجهيز متصفح الرسم. أوقف الاستوديو ثم نفّذ في الطرفية: bash run.sh")


class Stage:
    """صفحة رسم واحدة. الملفات تُقدَّم من الذاكرة فلا يُفتح منفذ على الشبكة."""
    def __init__(self, film, folder=None, browser=None):
        self.film, self.folder, self.exe, self.errors = film, pathlib.Path(folder or config.ROOT).resolve(), browser, []

    def _route(self, route):
        path = urllib.parse.unquote(urllib.parse.urlparse(route.request.url).path)
        f = None
        if path == "/": f = config.ROOT / "engine/index.html"
        elif path.startswith("/engine/beasts/"): f = config.ROOT / "engine/beasts" / pathlib.PurePosixPath(path).name
        elif path.startswith("/engine/"): f = config.ROOT / "engine" / pathlib.PurePosixPath(path).name
        elif path.startswith("/fonts/"): f = config.font_file("bold" in path)
        elif path.startswith("/cast/"): f = cast.file(*path[6:].split("/", 1)) if path.count("/") == 3 else None
        elif path.startswith("/things/"): f = config.ROOT / "things" / pathlib.PurePosixPath(path).name
        elif path == "/logo": f = next((p for p in (config.DATA / "logo.png", config.ROOT / "assets/channel/logo.png") if p.exists()), None)
        elif path.startswith("/p/"):
            q = (self.folder / path[3:]).resolve()
            if q.is_relative_to(self.folder): f = q
        if f and f.is_file():
            route.fulfill(status=200, body=f.read_bytes(), content_type=("image/webp" if f.suffix == ".webp" else mimetypes.guess_type(f.name)[0]) or "application/octet-stream",
                          headers={"access-control-allow-origin": "*"})
        else: route.fulfill(status=404, body="")

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self.exe = self.exe or ensure_browser()
        self.pw = sync_playwright().start()
        try:
            self.br = self.pw.chromium.launch(executable_path=self.exe, args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-background-networking", "--disable-sync", "--disable-component-update"])
            self.pg = self.br.new_page(viewport={"width": self.film["w"], "height": self.film["h"]} if self.film.get("engine") == "history" else {"width": 640, "height": 360})
            self.pg.set_default_timeout(120_000)
            self.pg.on("pageerror", lambda e: self.errors.append(str(e)))
            self.pg.route("**/*", self._route)
            self.pg.goto(BASE + "/")
            self.pg.evaluate("f=>boot(f)", self.film)
            self.warnings = self.pg.evaluate("window.WARN||[]")
        except Exception:
            self.__exit__(); raise
        return self

    def __exit__(self, *a):
        for x in ("br", "pw"):
            try: getattr(self, x).close() if x == "br" else getattr(self, x).stop()
            except Exception: pass

    def shot(self, t, q=.92):
        if self.film.get("engine") == "history":  # رسم SVG خلف اللوح: تُلتقط الصفحة نفسها
            self.pg.evaluate("t=>pose(t)", t); return self.pg.screenshot(type="jpeg", quality=round(q * 100))
        return base64.b64decode(self.pg.evaluate("([t,q])=>shot(t,q)", [t, q]))
    def steps(self): return self.pg.evaluate("steps()")
    def probe(self, fps=6): return self.pg.evaluate("f=>probe(f)", fps)


def _segment(args):
    film, folder, exe, a, b, fps, out, crf, preset, stop = args
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(fps), "-i", "-", "-c:v", "libx264",
                            "-preset", preset, "-crf", str(crf), "-maxrate", (m9 := "45M" if min(film["w"], film["h"]) > 1500 else "24M" if min(film["w"], film["h"]) > 1100 else "10M"), "-bufsize", str(int(m9[:-1]) * 2) + "M", "-pix_fmt", "yuv420p", "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-g", str(fps * 2), "-r", str(fps), out],
                           stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        with Stage(film, folder, exe) as s:
            for i in range(a, b):
                if i % 15 == 0:
                    pathlib.Path(out + ".n").write_text(str(i - a))
                    if pathlib.Path(stop).exists() or pathlib.Path(out).with_name("abort").exists(): raise InterruptedError("أُوقف العمل")
                enc.stdin.write(s.shot(i / fps))
            if s.errors: raise RuntimeError("خطأ في الرسم: " + s.errors[0][:300])
        enc.stdin.close()
        err = enc.stderr.read().decode("utf8", "ignore")
        if enc.wait(): raise RuntimeError("ffmpeg: " + err[-300:])
    except BaseException:
        enc.kill(); raise
    pathlib.Path(out + ".n").write_text(str(b - a)); pathlib.Path(out + ".ok").touch()
    return out


def _sign(film, folder, draft):
    """بصمة الفيلم والمحرّك والصور: تتغير إن تغيّر أي شيء، فلا يُخلط قديم بجديد."""
    h = hashlib.sha1(json.dumps([film, draft], sort_keys=True, ensure_ascii=False, default=str).encode())
    for f in sorted((config.ROOT / "engine").glob("*.js")) + sorted((pathlib.Path(folder) / "work").glob("img*.*")): h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()


def _pool(jobs, w, n, progress, work):
    with cf.ProcessPoolExecutor(w, mp_context=mp.get_context("spawn")) as ex:
        fut = [ex.submit(_segment, j) for j in jobs if not pathlib.Path(j[6] + ".ok").exists()]  # جزء قصير كل 6 ثوانٍ: ما اكتمل لا يُعاد
        try:
            while True:
                done, wait = cf.wait(fut, timeout=1, return_when=cf.FIRST_EXCEPTION); got = 0
                for j in jobs:
                    try: got += int(pathlib.Path(j[6] + ".n").read_text() or 0)
                    except (OSError, ValueError): pass
                if progress: progress(min(1, got / max(1, n)))
                bad = [f.exception() for f in done if f.exception()]  # الخطأ الأصلي قبل ما نتج عنه
                if bad: raise next((e for e in bad if not isinstance(e, InterruptedError)), bad[0])
                if not wait: break
        except BaseException:
            (work / "abort").touch(); raise  # يوقف بقية الأجزاء دون أن يُكتب أن صاحب القناة أوقفه


def render(film, folder, out, *, progress=None, stop=None, workers=0, draft=False):
    folder, out = pathlib.Path(folder), pathlib.Path(out)
    fps, n = film["fps"], round(film["dur"] * film["fps"])
    work = folder / "work" / "seg"; sig = _sign(film, folder, draft)
    if (work / "sig").exists() and (work / "sig").read_text() == sig: print("أكمل الرسم من الأجزاء الجاهزة")
    else: shutil.rmtree(work, ignore_errors=True); work.mkdir(parents=True); (work / "sig").write_text(sig)
    (work / "abort").unlink(missing_ok=True); exe = ensure_browser()
    w = workers or max(1, min(4, os.cpu_count() or 2)); w = min(w, max(1, n // 60))
    step = min(-(-n // w), max(150, fps * 6)); stop = str(stop or work / "stop")
    jobs = [(film, str(folder), exe, i, min(n, i + step), fps, str(work / f"{j:03}.mp4"), 23 if draft else 18, "veryfast" if draft else "medium", stop)
            for j, i in enumerate(range(0, n, step))]
    for turn in range(3):  # سقوط متصفح أو ضيق ذاكرة لا يُسقط الفيديو: يُعاد الجزء الناقص وحده، وبعملية واحدة
        try: _pool(jobs, w if turn == 0 else 1, n, progress, work); break
        except InterruptedError: raise
        except Exception as e:
            if pathlib.Path(stop).exists(): raise InterruptedError("أُوقف العمل")
            print(f"تعثر الرسم ({type(e).__name__}: {str(e)[:300]})" + ("؛ أعيد الجزء الناقص" if turn < 2 else ""), flush=True)
            if turn == 2: raise
            (work / "abort").unlink(missing_ok=True)
    lst = work / "list.txt"; lst.write_text("".join(f"file '{pathlib.Path(j[6]).name}'\n" for j in jobs), "utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    shutil.rmtree(work, ignore_errors=True)
    return out
