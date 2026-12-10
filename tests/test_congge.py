"""从格与通关（滴天髓）。只用虚拟四柱。"""
from yixue.model import congge as CG, multi as MU


def test_true_cong_when_no_help_at_all():
    c = CG.cong(["庚午", "辛巳", "甲午", "庚午"])          # 虚拟：日主甲木，干支（含藏干）无比劫、印
    assert c["判断"] == "真从" and c["从神"] in ("从儿", "从杀")
    assert CG.cong(["庚申", "戊申", "甲申", "庚午"])["判断"] == "假从"   # 申藏壬水印：暗生，从之不真


def test_root_cut_by_clash_and_ju():
    # 年支寅（日主甲之本气根）被紧贴的申冲：根拔
    assert [r[0] for r in CG.roots(["庚寅", "甲申", "甲午", "丙寅"])] == ["时"]
    # 辰在寅卯辰东方局里，对癸水日主不算库根
    assert not any(r[1] == "辰" for r in CG.roots(["丁卯", "壬寅", "癸卯", "丙辰"]))


def test_not_cong_when_rooted():
    assert CG.cong(["甲寅", "丙寅", "甲寅", "乙亥"])["判断"] == "不从"


def test_tongguan_middle_element():
    t = CG.tongguan(["庚申", "甲寅", "庚申", "甲寅"])       # 虚拟：金木相战
    assert t["相战"] == "金克木" and t["通关神"] == "水"


def test_multi_report_has_new_sections():
    r = MU.report(["乙亥", "己丑", "辛未", "戊子"], ["壬辰"])
    assert "五、从格" in r and "六、通关" in r and "从格通关" in r
