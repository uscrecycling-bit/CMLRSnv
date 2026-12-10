"""盲派思路：只用虚拟四柱。"""
from yixue.model import mangpai as MP, multi as MU


def test_ku_and_open():
    a = MP.analyze(["乙亥", "己丑", "辛未", "戊子"])
    ku = {k["支"]: k for k in a["墓库"]}
    assert ku["未"]["库"] == "财库" and ku["未"]["宾主"] == "主" and ku["未"]["开"]   # 丑未冲开
    assert any(f["等级"] == "A" for f in a["发现"])


def test_closed_ku_and_no_gong():
    a = MP.analyze(["甲子", "丙寅", "甲辰", "丙寅"])
    assert any(not k["开"] for k in a["墓库"])


def test_yun_view_opens_ku():
    assert any(t.startswith("开日支未") for t in MP.yun_view(["乙亥", "己丑", "辛未", "戊子"], "癸丑"))

