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


def test_xishen_and_shangyao():
    a = BY.analyze(P, ["壬辰", "庚寅"])
    assert a["喜神"]["五行"] == ["水"] and a["喜神"]["原局位置"]["水"]     # 木药，水生木
    assert "金" in a["伤药"]["五行"]                                       # 金克木
    yun = {v["运"]: v["看法"] for v in a["大运"]}
    assert any("喜神水" in x for x in yun["壬辰"]) and any("伤药金" in x for x in yun["庚寅"])
    assert "喜神" in BY.report(P)


def test_xie_remedy_has_no_separate_xishen():
    a = BY.analyze(["甲寅", "丙寅", "甲寅", "乙亥"])          # 虚拟：比劫成病
    if a["病"]["十神"] == "比劫":
        assert a["喜神"]["备注"]                                         # 食伤泄药由比劫生：不另立喜神


def test_wushen_in_multi():
    assert MU.wushen("木") == {"用神": "木", "喜神": "水", "忌神": "金", "仇神": "土", "闲神": "火"}
    r = MU.report(P, ["壬辰"])
    assert "五神：用神" in r
