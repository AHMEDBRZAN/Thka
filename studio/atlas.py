"""الخريطة: أين يقع كل بلد ومدينة. الأسماء والحدود من Natural Earth (ملك عام)، فلا يخمّن الذكاء مكاناً على الخريطة."""
from __future__ import annotations
import functools, json, math, re
from . import config
from .voice import norm

ALSO = {"امريكا": "US", "الولايات المتحدة الامريكية": "US", "انجلترا": "GB", "انكلترا": "GB", "المملكة المتحدة": "GB", "المملكة العربية السعودية": "SA", "الامارات العربية المتحدة": "AE", "سلطنة عمان": "OM", "هنغاريا": "HU", "مدينة الفاتيكان": "VA", "كوت ديفوار": "CI", "بورما": "MM", "الحبشة": "ET", "فارس": "IR", "بلاد فارس": "IR", "الاندلس": "ES", "اسبانيا": "ES", "مكة": "Makkah", "المدينة": "Medina", "قرطبة": (-4.78, 37.88), "غرناطة": (-3.6, 37.18), "اسطنبول": "Istanbul", "القسطنطينية": "Istanbul", "سامراء": (43.88, 34.2), "الكوفة": (44.4, 32.03), "بابل": (44.42, 32.54), "سمرقند": "Samarkand", "بخارى": (64.42, 39.77), "طنجة": (-5.83, 35.77), "فاس": (-5.0, 34.03), "تمبكتو": (-3.0, 16.77), "البتراء": (35.44, 30.33), "تدمر": (38.27, 34.55), "العلا": (37.92, 26.61), "القيروان": (10.1, 35.68), "البندقية": (12.33, 45.44), "صقلية": (14.2, 37.5), "دلهي": "Delhi", "بكين": "Beijing", "جزر المالديف": "MV", "اربيل": (44.01, 36.19), "السليمانية": (45.44, 35.56), "كربلاء": (44.02, 32.61), "دبي": "Dubai", "الدمام": (50.1, 26.43)}
ARAB = "SA AE QA KW BH OM YE IQ SY LB JO PS EG SD LY TN DZ MA MR SO DJ KM".split(); GULF = "SA AE QA KW BH OM".split()
VIEWS = {"العالم": (-168, -56, 180, 76), "الوطن العربي": (-18, -3, 60, 39), "العالم العربي": (-18, -3, 60, 39), "الدول العربية": (-18, -3, 60, 39), "الخليج": (34, 12, 61, 33), "الشرق الاوسط": (24, 11, 64, 43), "العراق": (38, 28.5, 49.5, 38), "افريقيا": (-19, -36, 53, 38), "اوروبا": (-13, 34, 45, 71), "اسيا": (28, -10, 146, 56), "امريكا الجنوبية": (-83, -56, -33, 14), "امريكا الشمالية": (-168, 7, -52, 72), "البحر المتوسط": (-8, 28, 38, 48), "بلاد الشام": (33, 28.5, 43, 38), "المغرب العربي": (-18, 17, 26, 39)}
key = lambda t: re.sub(r"^(دولة|مدينة|جمهورية|مملكة)\s+", "", re.sub(r"\s+", " ", " ".join(norm(w) for w in str(t or "").split())).strip())


@functools.lru_cache(1)
def world():
    w = json.loads((config.ROOT / "engine/world.json").read_text("utf8")); C = {c["i"]: c for c in w["countries"]}; N = {}
    for n, e, x, y, i in w["cities"]:
        for k in (key(n), e.lower()): N.setdefault(k, {"name": n, "at": [x, y]})
    for c in w["countries"]:  # اسم البلد يغلب اسم المدينة: الكويت وتونس والجزائر
        for k in (key(c["a"]), key(c["e"]) or c["e"].lower(), c["e"].lower()): N[k] = {"name": c["a"], "iso": c["i"], "at": c["p"], "box": c["b"]}
    for k, v in ALSO.items(): k9 = key(k); N[k9] = {"name": k, "at": list(v)} if isinstance(v, tuple) else {**(N.get(v.lower()) or {"name": C[v]["a"], "iso": v, "at": C[v]["p"], "box": C[v]["b"]})}
    return C, N


def find(place, lon=None, lat=None):
    """البلد أو المدينة ← موقعها. المجهول يُقبل بإحداثيات صريحة فقط."""
    C, N = world(); t = str(place or "").strip()
    if t.upper() in C and len(t) in (2, 3): c = C[t.upper()]; return {"name": c["a"], "iso": c["i"], "at": c["p"], "box": c["b"]}
    k = key(t); hit = N.get(k) or N.get(t.lower()) or N.get("ال" + k) or (N.get(k[2:]) if k.startswith("ال") else None)
    if hit: return dict(hit)
    try: x, y = float(lon), float(lat)
    except (TypeError, ValueError): return None
    return {"name": t, "at": [round(x, 2), round(y, 2)]} if t and -180 <= x <= 180 and -60 <= y <= 78 and (x or y) and math.isfinite(x + y) else None


def view(t):
    k = key(t); V = {key(a): list(b) for a, b in VIEWS.items()}; return V.get(k) or V.get("ال" + k) or (find(t) or {}).get("box") if k else None
