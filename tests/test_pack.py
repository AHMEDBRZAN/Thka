import io, zipfile
import pytest
from studio import config, skills
from studio.net import ApiError


def z(F):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as q:
        for n, d in F.items(): q.writestr(n, d)
    return b.getvalue()


def one(n): return z({f"{n}/SKILL.md": f"---\nname: {n}\ndescription: x\n---\n# {n}\n" + "نص " * 40})


def test_one_file_installs_many_skills():
    m = skills.install_file("pack.zip", z({"a.zip": one("aa-one"), "b.skill": one("bb-two"), "bad.zip": b"no", "اقرأ.txt": "x"})); assert m["count"] == 2 and "bad.zip" in m["title"] and {"aa-one", "bb-two"} <= {x["id"] for x in skills.installed()}
    for i in ("aa-one", "bb-two"): skills.remove(i)


def test_a_normal_skill_with_inner_zips_is_one_skill():
    m = skills.install_file("s.zip", z({"cc/SKILL.md": "---\nname: cc-three\n---\nx", "cc/a.zip": one("dd"), "cc/b.zip": one("ee")})); assert m["id"] == "cc-three" and "count" not in m; skills.remove("cc-three")
    with pytest.raises(ApiError): skills.install_file("p.zip", z({"a.zip": b"x", "b.zip": b"y"}))
