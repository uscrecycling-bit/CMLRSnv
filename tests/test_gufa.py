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
