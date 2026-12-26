"""أدلة النظام في مكان واحد: يراها صاحب القناة وينزّلها، ويكتب بجانبها قواعده هو للمخرج."""
from __future__ import annotations
import re, time
from . import config, memory, playbook, skills

# ما يخص الإخراج، بالترتيب الذي يفكر به المخرج: القصة ثم اللقطة ثم الحركة ثم التفاصيل
DIRECTOR = ("concept", "story", "telling", "endings", "teller", "script", "board", "board_motion", "board_editing", "board_characters", "board_details", "craft", "styles", "critic")
MINE = lambda: config.DATA / "my_rules.md"
MOST = 8000


def mine():
    """قواعد كتبها صاحب القناة بيده. مقدّمة على كل دليل."""
    try: return MINE().read_text("utf8")[:MOST].strip()
    except OSError: return ""


def save(t):
    t = re.sub(r"[^\S\n]+", " ", str(t or "").replace("\r", "")).strip(); 
    if len(t) > MOST: raise skills.ApiError(f"القواعد أطول من {MOST} حرف. اختصرها، أو ارفع الدليل الطويل كمهارة", fatal=True)
    MINE().parent.mkdir(parents=True, exist_ok=True); MINE().write_text(t, "utf8"); return t


def rules():
    """ما يُحقن في كل خطوة من عمل المخرج."""
    t = mine(); return "\n\n# قواعد صاحب القناة: مقدّمة على كل ما قبلها، ولا تغيّر صيغة الرد المطلوبة\n" + t if t else ""


def listing():
    out = []
    for f in sorted(skills.BUILTIN.glob("*.md"), key=lambda f: (DIRECTOR.index(f.stem) if f.stem in DIRECTOR else 99, f.stem)):
        t = f.read_text("utf8"); out.append({"id": f.stem, "title": re.sub(r"^#+\s*", "", t.split("\n", 1)[0]), "director": f.stem in DIRECTOR, "text": t})
    return out


def _down(t): return re.sub(r"(?m)^(#+ )", r"#\1", t).strip()  # العناوين درجة أصغر داخل الملف المجمّع


def text(which):
    """director دليل المخرج، و all كل شيء مع قواعد المدققين."""
    from . import __version__
    G = [g for g in listing() if which == "all" or g["director"]]; head = "دليل المخرج: القصة والكاميرا والحركة" if which == "director" else "كل مهارات استوديو ألف وقواعده"
    P = [f"# {head}\n\nاستوديو ألف {__version__} · {time.strftime('%Y-%m-%d')} · {len(G)} دليلاً", *[_down(g["text"]) for g in G]]
    P.append("## دروس ثابتة من فيديوهاتنا\n" + "\n".join("- " + x for x in memory.BORN)); P.append("## أخطاء الحركة والكاميرا والكتابة، وكيف تُمنع\n" + "\n".join(f"- **{n}**: {r}" for n, r, _ in memory.CODES.values()))
    if which == "all": P.append("## كيف يكشف المدققون الأخطاء\n" + "\n".join(f"- **{r['name']}**\n  - يكشفه: {r['sign']}\n  - يصلحه: {r['fix']}" for r in playbook.born()["rules"])); P.append("## مهارات إضافية تُثبّت من GitHub بزر واحد\n" + "\n".join(f"- **{c['title']}** (`{c['repo']}`): {c['role']}" for c in skills.CATALOG))
    else: P.append("## ما يمنعه المخرج قبل أن يقع\n" + playbook.prevent(99))
    if new := [x for x in memory.rules() if x not in memory.BORN and x not in {c[1] for c in memory.CODES.values()}]: P.append("## تعلّمه هذا الجهاز من فيديوهاتك\n" + "\n".join("- " + x for x in new))
    if mine(): P.append("## قواعدك أنت\n" + mine())
    return "\n\n".join(P) + "\n"
