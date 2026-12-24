"""الكلمات المتشابهة: لا يُضاف شيء إلى المشهد لأن حروفه وردت داخل كلمة أخرى."""
import pytest
from studio.match import THINGS, _has
from studio.voice import words_of


def seen(t): return {n for n, _, _ in _has(words_of(t), THINGS)}


@pytest.mark.parametrize("t", ["العمّة ذات القدم الكبيرة", "رجل كبير وحزن كبير", "طرق ثلاث مرات", "دفع عشرين فرنك", "نفقة الأولاد", "للمرات القادمة", "وكبيرة هي الفرحة"])
def test_nothing_added(t): assert seen(t) == set()


@pytest.mark.parametrize("t,n", [("سقط في البئر", "well"), ("نظر إلى بئر قديمة", "well"), ("وقف أمام المرآة", "mirror"), ("نظرت في مرآتها", "mirror"), ("أشعل النار", "fire"), ("صعد إلى الفنار", "lighthouse"), ("فنارة بعيدة", "lighthouse"), ("دخل النفق", "tunnel"), ("خرج الخبز من الفرن", "oven")])
def test_still_added(t, n): assert n in seen(t)


def test_fire_and_lighthouse_apart(): assert seen("النار") == {"fire"} and seen("والفنار") == {"lighthouse"}
