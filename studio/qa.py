"""الفاحص: يقيس الملف النهائي نفسه، لا ما كنا نتوقعه."""
from __future__ import annotations
import re, subprocess
from . import audio, inputs, llm
from .net import ApiError


def _ff(path, *a): return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), *a, "-f", "null", "-"], capture_output=True, text=True, encoding="utf8", errors="ignore")


def check(path, film):
    out = []; add = lambda ok, t, sev="bad": out.append({"s": "ok" if ok else sev, "t": t}); i = inputs.probe(path)
    add(abs(i["dur"] - film["dur"]) < .4, f"المدة {i['dur']:.1f} ثانية"); add((i["w"], i["h"]) == (film["w"], film["h"]), f"المقاس {i['w']}×{i['h']}"); add(i["audio"], "مسار الصوت موجود")
    r = _ff(path, "-vf", "scale=320:-2,blackdetect=d=0.7:pic_th=0.985,freezedetect=n=-62dB:d=1.6", "-an").stderr; end = film["dur"] - 3.4
    bl = [float(x) for x in re.findall(r"black_start:([\d.]+)", r) if float(x) < end]; fr = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", r) if float(x) < end]
    add(not bl, f"شاشة سوداء عند {', '.join(f'{x:.0f}ث' for x in bl[:4])}" if bl else "لا شاشات سوداء"); add(not fr, f"صورة جامدة عند {', '.join(f'{x:.0f}ث' for x in fr[:4])}" if fr else "لا لقطات جامدة", "warn")
    m = audio.loudness(path); lu = float(m.get("input_i", -99)); tp = float(m.get("input_tp", 9)); add(-15.5 <= lu <= -12.8, f"مستوى الصوت {lu:.1f} LUFS (هدف يوتيوب ‎-14)", "warn"); add(tp <= -.5, f"ذروة الصوت {tp:.1f} dBTP", "warn")
    fast = [q for q in film["captions"] if q["b"] - q["a"] > .1 and len(" ".join(q["w"])) / (q["b"] - q["a"]) > 27]; add(not fast, f"{len(fast)} سطور تمر بسرعة على القارئ" if fast else "سرعة النص على الشاشة مريحة", "warn"); e = _ff(path, "-v", "error").stderr.strip(); add(not e, "الملف سليم من أوله لآخره" if not e else "أخطاء في الملف: " + e[:120]); return out


def eye(path, film, log):
    """نظرة ناقد على إطارات حقيقية، إن توفر نموذج يرى الصور."""
    try: j = llm.ask("أنت مراقب جودة بصري صارم وواقعي. اذكر العيوب الواضحة فقط.", 'هذه 8 إطارات متتابعة من فيديو كرتوني. ابحث عن: نص مقصوص أو متداخل، وجه مغطى، شخصية خارج الإطار، مشهد فارغ. أعد JSON: {"issues":[{"frame":1,"problem":""}]} وقائمة فارغة إن كان سليماً.', js=True, images=inputs.frames(path, film["dur"], 8), temp=.1, log=log)
    except ApiError: return []
    return [{"s": "warn", "t": f"قرب الثانية {film['dur'] * (min(8, max(1, int(x.get('frame', 1)))) - .5) / 8:.0f}: {str(x.get('problem', ''))[:120]}"} for x in (j.get("issues") or [])[:4] if isinstance(x, dict) and str(x.get("frame", 1)).isdigit()]
