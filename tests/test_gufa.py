import json
from pathlib import Path

from yixue.model import gufa as GF

GAN, ZHI = "甲乙丙丁戊己庚辛壬癸", "子丑寅卯辰巳午未申酉戌亥"


def test_table_has_all_sixty():
    t = GF.table()
    assert len(t) == 60 and all(GAN[i % 10] + ZHI[i % 12] in t for i in range(60))


def test_lines_point_to_book():
    book = Path("books/李虚中命书.md").read_text(encoding="utf-8").split("\n")
    for jz, x in GF.table().items():
        assert book[x["line"] - 1].startswith(jz)


def test_report_virtual_chart():
    out = GF.report(["甲子", "丙寅", "戊辰", "庚申"])
    assert "年柱（禄命） 甲子" in out and "日柱 戊辰" in out and "未经验证" in out


def test_yuzhao_lines_exist_and_not_excluded():
    import json
    d = json.loads(Path("knowledge/yuzhao_jing.json").read_text(encoding="utf-8"))
    assert len(d["items"]) > 200
    ex = [x for x in d["items"] if "exclude" in x]
    assert ex and all("私情" not in x["text"] or "exclude" in x for x in d["items"])
    # 每条规则引用的行都能找到、且不是被排除的条文
    for line in (71, 77, 79, 112, 113, 115, 116, 118, 265, 359, 360, 362, 371, 383, 384, 386, 387):
        assert GF._yz_line(line)


def test_yuzhao_virtual_chart():
    hits = GF.yuzhao(["甲辰", "庚戌", "己丑", "壬申"])
    lines = {h["行"] for h in hits}
    assert {71, 362, 384, 371} <= lines
    assert all("性" not in h["类"] or h["类"] == "性情" for h in hits)
    assert "玉照定真经" in GF.report(["甲辰", "庚戌", "己丑", "壬申"])


def test_yuzhao_excludes_sensitive():
    hits = GF.yuzhao(["癸卯", "乙酉", "壬子", "丙申"])
    assert all(h["行"] not in (81, 361, 236, 198) for h in hits)
