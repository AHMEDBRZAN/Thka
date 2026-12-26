"""كلمات لها معنيان: عقرب الساعة ليس حيواناً، و«جدي» ليس ماعزاً."""
import pytest
from studio import match as m


@pytest.mark.parametrize("t", ["قال جدي إن الساعة لا تكذب", "مشى جدي في الحقل", "زار جدي المزرعة", "رأيت جمال المدينة في الليل", "أحب جمال الصحراء", "الجمال في البساطة", "كتب ثلاث جمل قصيرة", "دبّ الخوف في قلبه", "دب النشاط في القرية", "دفع مهر العروس", "طلب المهر من أبيها", "كان له صديق اسمه فهد", "هو من برج الأسد", "لم ير مثلها قط"])
def test_not_an_animal(t): assert m.kinds(t) == []


@pytest.mark.parametrize("t,k", [("قفز جدي صغير فوق السور", "goat"), ("هرب الجدي من الحظيرة", "goat"), ("سارت الجمال في القافلة", "camel"), ("ركب الجمل وانطلق", "camel"), ("ظهر دب ضخم في الغابة", "bear"), ("خرج الدب من الكهف", "bear"), ("ركض حصان في الحقل", "horse"), ("ولد مهر جديد في الإسطبل", "horse"), ("زأر أسد في الليل", "lion"), ("نام القط قرب النار", "cat")])
def test_still_an_animal(t, k): assert m.kinds(t) == [k]


def board(*say, chars=()): return {"title": "ساعتي التي لا تثبت شيئاً", "style": "cartoon", "characters": [{"id": i, "name": n, "voice": "m", "look": {"kind": "human"}} for i, n in chars], "scenes": [{"type": "story", "narration": t, "actors": [], "props": [{"name": "clock"}], "set": {"name": "room"}} for t in say]}


def test_clock_hand_is_not_a_scorpion():
    G = lambda *t: [x for x in m.gaps(board(*t)) if "لا رسم عندي" in x]
    assert not G("نظرت إلى ساعتي فتوقف العقرب", "ثم تحرك العقرب الصغير إلى الخلف وحده") and not G("كان عقرب الثواني يرتجف", "عقرب الدقائق سبق أخاه")
    assert len(G("كانت ساعتي معي", "لدغه عقرب تحت الحجر")) == 1 and len(G("رأيت بومة على الشجرة")) == 1


def test_grandfather_and_fahd_stay_people():
    b = board("مشى جدي إلى الباب", "قال جدي إنه متعب", "دخل فهد إلى الغرفة", "جلس فهد قربه", chars=[("g", "جدي"), ("f", "فهد")]); m.animals(b); assert [(c["id"], c["look"]["kind"]) for c in b["characters"]] == [("g", "human"), ("f", "human")]
    assert m.doer(m.words_of("مشى جدي إلى الباب"), 0) is None and m.doer(m.words_of("ركض حصان في الحقل"), 0) == "horse"
