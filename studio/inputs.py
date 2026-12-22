"""استقبال الصور والفيديو والصوت والمستندات، وفهمها."""
from __future__ import annotations
import hashlib, io, json, pathlib, re, shutil, subprocess, zipfile
from xml.etree import ElementTree as ET
from PIL import Image, ImageOps
from . import config, llm, voice
from .net import ApiError

KIND = {**{e: "image" for e in "jpg jpeg png webp bmp gif".split()}, **{e: "video" for e in "mp4 mov webm mkv avi m4v 3gp".split()}, **{e: "audio" for e in "mp3 wav m4a ogg opus aac flac".split()}, **{e: "text" for e in "txt md srt csv json pdf docx".split()}, **{e: "font" for e in "ttf otf".split()}}
LIMIT = {"image": 40, "video": 1500, "audio": 300, "text": 40, "font": 15}


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(p)], capture_output=True, text=True)
    try: j = json.loads(r.stdout)
    except ValueError: j = {}
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), None); return {"dur": float(j.get("format", {}).get("duration") or 0), "video": bool(v), "audio": any(s.get("codec_type") == "audio" for s in j.get("streams", [])), "w": (v or {}).get("width"), "h": (v or {}).get("height")}


def read_text(p):
    ext = p.suffix.lower()
    if ext == ".docx":
        with zipfile.ZipFile(p) as z:
            i = z.getinfo("word/document.xml")
            if i.file_size > 30_000_000: raise ApiError("المستند كبير جداً", fatal=True)
            raw = z.read(i)
        if b"<!DOCTYPE" in raw[:2000]: raise ApiError("مستند غير آمن", fatal=True)
        n = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"; return "\n".join("".join(t.text or "" for t in q.iter(n + "t")) for q in ET.fromstring(raw).iter(n + "p"))
    if ext == ".pdf":
        try: from pypdf import PdfReader
        except ImportError: raise ApiError("لقراءة PDF: python -m pip install pypdf", fatal=True)
        t = "\n".join((g.extract_text() or "") for g in PdfReader(str(p)).pages[:200])
        if len(t.strip()) < 40: raise ApiError("ملف PDF صور ممسوحة بلا نص؛ ارفع صور الصفحات بدله", fatal=True)
        return t
    raw = p.read_bytes()
    for e in ("utf-8-sig", "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "cp1256"):
        try: t = raw.decode(e); break
        except UnicodeError: continue
    else: t = raw.decode("utf-8", "ignore")
    return re.sub(r"(?m)^\d+\s*$|^\d\d:\d\d:\d\d[,.]\d+ -->.*$", "", t) if ext == ".srt" else t


def add(name, src, size):
    """src: ملف مفتوح. يعيد وصف الملف بعد فحصه من محتواه لا من اسمه."""
    ext = pathlib.Path(name).suffix.lower().lstrip("."); kind = KIND.get(ext)
    if not kind: raise ApiError(f"نوع غير مدعوم: .{ext or '؟'}", fatal=True)
    if size and size > LIMIT[kind] * 1e6: raise ApiError(f"الملف أكبر من {LIMIT[kind]}MB", fatal=True)
    tmp = config.UPLOADS / f".in-{hashlib.sha1(name.encode()).hexdigest()[:10]}.{ext}"; h, n = hashlib.sha256(), 0
    try:
        with open(tmp, "wb") as f:
            while ch := src.read(1 << 20):
                n += len(ch); h.update(ch)
                if n > LIMIT[kind] * 1e6: raise ApiError(f"الملف أكبر من {LIMIT[kind]}MB", fatal=True)
                f.write(ch)
        if not n: raise ApiError("الملف فارغ", fatal=True)
        if kind == "font":
            from PIL import ImageFont
            try: ImageFont.truetype(str(tmp), 20)
            except OSError: raise ApiError("ملف الخط تالف", fatal=True)
            b = "bold" if re.search(r"(?i)bold|black|heavy", name) else "regular"; shutil.copy(tmp, config.FONTS / f"{b}.{ext}"); return {"id": "", "kind": "font", "name": name, "note": "صار خط الفيديوهات"}
        fid = h.hexdigest()[:14]; m = {"id": fid, "name": pathlib.Path(name).name[:90], "kind": kind, "size": n}
        if kind == "image":
            try: im = ImageOps.exif_transpose(Image.open(tmp)).convert("RGB")
            except Exception: raise ApiError("الصورة تالفة أو صيغتها غير مدعومة (حوّل HEIC إلى JPG)", fatal=True)
            im.thumbnail((2600, 2600)); m.update(file=f"{fid}.jpg", w=im.width, h=im.height); im.save(config.UPLOADS / m["file"], "JPEG", quality=93)
        elif kind == "text":
            t = re.sub(r"\n{3,}", "\n\n", read_text(tmp)).strip()
            if not t: raise ApiError("لم أجد نصاً في الملف", fatal=True)
            m.update(file=f"{fid}.txt", chars=len(t)); (config.UPLOADS / m["file"]).write_text(t, "utf8")
        else:
            i = probe(tmp)
            if kind == "video" and not i["video"] or not i["dur"]: raise ApiError("لا أستطيع قراءة هذا الملف", fatal=True)
            m.update(file=f"{fid}.{ext}", **i); shutil.copy(tmp, config.UPLOADS / m["file"])
            if kind == "video": subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(min(1, i["dur"] / 3)), "-i", str(tmp), "-frames:v", "1", "-vf", "scale=480:-2", str(config.UPLOADS / f"{fid}.thumb.jpg")])
        config.write_json(config.UPLOADS / f"{fid}.json", m); return m
    finally: tmp.unlink(missing_ok=True)


def get(fid):
    m = config.read_json(config.UPLOADS / f"{re.sub(r'[^0-9a-f]', '', str(fid))}.json"); return {**m, "path": str(config.UPLOADS / m["file"])} if m else None


def frames(path, dur, n=8, w=640):
    out = []
    for i in range(n):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{dur * (i + .5) / n:.2f}", "-i", str(path), "-frames:v", "1", "-vf", f"scale={w}:-2", "-f", "image2pipe", "-c:v", "mjpeg", "-"], capture_output=True)
        if r.stdout: out.append(("image/jpeg", r.stdout))
    return out


def measure(m, log=print):
    """يقيس الفيديو المرجعي بدل التخمين: عدد القطعات، طول اللقطة، والحركة."""
    import re, statistics, subprocess
    try: r = subprocess.run(["ffmpeg", "-hide_banner", "-t", "300", "-i", str(m["path"]), "-an", "-vf", "fps=12,scale=160:-2,select='gt(scene,0.27)',showinfo", "-f", "null", "-"], capture_output=True, text=True, timeout=240)
    except (OSError, subprocess.TimeoutExpired): return ""
    if r.returncode: return ""
    d = min(300, float(m.get("dur") or 0)); T = [0.]
    for x in re.findall(r"pts_time:([\d.]+)", r.stderr):
        if float(x) - T[-1] > .25: T.append(float(x))
    L = [b - a for a, b in zip(T, T[1:] + [d]) if b > a]
    if not L or d < 2: return ""
    k = statistics.median(L); log(f"قست «{m['name'][:24]}»: {len(L)} لقطة، وسيط اللقطة {k:.1f} ثانية")
    return f"قياس الفيديو المرجعي: {len(L)} لقطة في {d:.0f} ثانية، وسيط طول اللقطة {k:.1f} ثانية، وأقصرها {min(L):.1f}. {'إيقاع سريع: لقطات أقل من ثانيتين' if k < 2 else 'إيقاع متوسط' if k < 4.5 else 'إيقاع هادئ بلقطات طويلة'}. خذ الإيقاع والتقنية، لا الشخصيات ولا الشعار.\n"


def understand(m, log=print):
    """ملخص يفهمه المخرج، ويُحفظ حتى لا يُعاد كل مرة."""
    if m.get("summary"): return m["summary"]
    s = ""
    if m["kind"] == "text": s = pathlib.Path(m["path"]).read_text("utf8")[:14000]
    elif m["kind"] in ("image", "video"):
        im = [("image/jpeg", pathlib.Path(m["path"]).read_bytes())] if m["kind"] == "image" else frames(m["path"], m["dur"])
        try: s = llm.ask("أنت مساعد مخرج. صف ما تراه بدقة وباختصار، بلا تخمين لأسماء الأشخاص.", "صف المحتوى والأسلوب البصري والألوان والحركة، ثم كيف يفيد فيديو يوتيوب. سبعة أسطر كحد أقصى.", images=im, temp=.3)
        except ApiError as e: log(f"لم أستطع تحليل «{m['name']}» بصرياً: {e}"); s = f"{'صورة' if m['kind'] == 'image' else 'فيديو'} بعنوان {m['name']}"
        if m["kind"] == "video": s = measure(m, log) + s
        if m["kind"] == "video" and m.get("audio"):
            try: s += "\nالكلام في الفيديو: " + voice.transcribe(m["path"])[0][:4000]
            except ApiError as e: log(str(e))
    elif m["kind"] == "audio": s = f"ملف صوتي مدته {m['dur']:.0f} ثانية: {m['name']}"
    j = config.read_json(config.UPLOADS / f"{m['id']}.json"); j["summary"] = s; config.write_json(config.UPLOADS / f"{m['id']}.json", j); return s
