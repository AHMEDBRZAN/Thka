"""تشكيل عربي محلي: نموذج Libtashkeel الصغير (رخصة MIT) يعمل على المعالج بلا مفتاح ولا إنترنت.
يستعمله الصوت حين يخطئ النطق، ويصوّت مع العقول على الكلمات التي تُقرأ بمعنيين."""
from __future__ import annotations
import functools, json, pathlib, re
from .voice import norm, words_of
D = pathlib.Path(__file__).parent / "tashkeel_model"
MARKS = "\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652"


@functools.lru_cache(1)
def _engine():
    try:
        import numpy as np, onnxruntime as ort
        o = ort.SessionOptions(); o.intra_op_num_threads = 1; o.log_severity_level = 3; M = json.loads((D / "maps.json").read_text("utf8"))
        return ort.InferenceSession(str(D / "model.onnx"), o, providers=["CPUExecutionProvider"]), M["input"], {v: k for k, v in M["target"].items()}, M["hint"], np
    except Exception: return None


def ready(): return _engine() is not None


def full(text):
    """النص كاملاً بحركاته. ما كتبه صاحب النص من حركات يبقى ويُستعمل دليلاً."""
    E = _engine()
    if not E or not text.strip(): return text
    S, I, T, H, np = E; ch, hint, at = [], [], []; order = lambda m: "".join(sorted(m, key=lambda c: c == "\u0651"))
    for i, c in enumerate(text):
        if c in MARKS:
            if at and at[-1] == max([j for j in range(i) if text[j] not in MARKS], default=-1): hint[-1] += c
            continue
        k = "#" if c.isdigit() else c
        if k in I: ch.append(I[k]); hint.append(""); at.append(i)
    if not ch: return text
    h = [H.get(m, H.get(order(m), H.get(m[::-1], H[""]))) for m in hint]
    P = S.run(None, {"char_inputs": np.array([ch], np.int64), "diac_inputs": np.array([h], np.int64), "input_lengths": np.array([len(ch)], np.int64)})[0][0]
    put = {i: (m or T.get(int(p), "").replace("_", "")) for i, m, p in zip(at, hint, P)}
    return "".join(c + put.get(i, "") for i, c in enumerate(text) if c not in MARKS)


def words(text):
    """كلمة بكلمة: (الكلمة كما كُتبت، الكلمة مشكولة)."""
    a, b = words_of(text), words_of(full(text)); return list(zip(a, b)) if len(a) == len(b) else [(w, w) for w in a]


def soften(w):
    """يخفف التشكيل: يُبقي ما يحسم النطق (الشدة والضم والكسر) ويحذف الفتح والسكون الواضحين وحركة الآخر."""
    P = re.findall(rf"([^{MARKS}])([{MARKS}]*)", w)
    return "".join(c + ("" if i == len(P) - 1 else "".join(m for m in d if m in "\u0651\u064f\u0650")) for i, (c, d) in enumerate(P))
