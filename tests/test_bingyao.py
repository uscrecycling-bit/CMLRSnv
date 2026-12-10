"""病药法与 EIR 整盘配偶星。只用虚拟四柱。"""
from yixue.model import bingyao as BY, eir, multi as MU

P = ["乙亥", "己丑", "辛未", "戊子"]          # 虚拟：印重身强、枭神多


def test_bing_is_heavy_yin_and_yao_is_wood():
    a = BY.analyze(P, ["壬辰", "甲午"])
    assert a["病"]["十神"] == "印" and a["病"]["五行"] == "土"
    assert a["药"][0]["五行"] == "木" and a["药"][0]["原局位置"] == ["年干乙"]
    assert a["助病"]["五行"] == "火" and "一害两重" in a["助病"]["提示"]
    assert any("枭神夺食" in n for n in a["备注"])
    assert a["与调候"] and "助病" in a["与调候"][0]
    yun = {v["运"]: v["看法"] for v in a["大运"]}
    assert "添病土" in yun["壬辰"] and any("带药木" in x for x in yun["甲午"])


def test_weak_chart_bing_is_drain():
    a = BY.analyze(["癸亥", "甲子", "辛卯", "辛卯"])
    assert a["病"]["十神"] in ("财", "食伤")


def test_eir_whole_chart_spouse_star():
    r = eir.compare("癸亥 甲子 辛卯 辛卯", " ".join(P), "男", "女")
    m = r["配偶星互见"]
    assert m["A配偶星即B日主"] is False                 # 只比日主：不互见
    assert m["A配偶星在B盘"]["有"] and "年乙" in m["A配偶星在B盘"]["透干"]   # 整盘：B 年干透乙木


def test_multi_report_has_bingyao_and_fixed_yinge():
    a = MU.analyze(P, ["庚寅", "甲午"])
    assert "病药" in a["大运"][0]
    assert "忌比劫" in a["大运"][0]["格局"]              # 印重身强：庚金比劫为忌
    assert "喜财" in a["大运"][1]["格局"]
