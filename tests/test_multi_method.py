"""多方法分析（扶抑、调候、格局、神煞、各法看大运）。全部用虚拟四柱 / 虚拟生辰，不含真人数据。"""
import random

from lunar_python import Solar

from yixue.model import geju_zp as GZ, multi as MU

P = ["丁卯", "己酉", "甲子", "庚午"]


def test_geju_rules_cite_book_and_check():
    a = GZ.analyze(P)
    assert a["格局"] == "正官格"
    byt = {r["原文"][:6]: r for r in a["逐条核对"]}
    assert byt["官逢伤克刑冲"]["本盘"] == "成立"          # 伤官透、卯冲酉
    assert all("子平真诠" in r["出处"] for r in a["逐条核对"])


def test_every_geju_has_rules_on_random_charts():
    random.seed(1)
    seen = set()
    for _ in range(300):
        s = Solar.fromYmdHms(random.randint(1950, 2020), random.randint(1, 12), random.randint(1, 28), random.randint(0, 23), 0, 0)
        e = s.getLunar().getEightChar()
        a = GZ.analyze([e.getYear(), e.getMonth(), e.getDay(), e.getTime()])
        seen.add(a["格局"])
        assert a["逐条核对"] or a["格局"] == "月劫格"
    assert len(seen) >= 9


def test_multi_report_keeps_methods_separate():
    a = MU.analyze(P, ["丁未", "癸卯"])
    assert {"扶抑", "调候", "格局", "神煞", "大运", "方法冲突"} <= set(a)
    assert a["大运"][0]["调候"].startswith("得首要调候用神丁")
    assert "喜印" in a["大运"][1]["格局"]
    assert any("调候以丁" in c for c in a["方法冲突"])
    r = MU.report(P, ["丁未"])
    assert "不投票" in r and "| 丁未 |" in r


def test_cli_multi_with_birth_time(capsys):
    from yixue.__main__ import main
    main(["multi", "1990-05-15", "10:30", "男"])
    out = capsys.readouterr().out
    assert "## 十、大运" in out and "## 八、古法" in out and "## 三、格局" in out


def test_geju_he_rules_follow_text():
    from yixue.model import geju_zp as GZ
    # 癸日见戊官，戊癸合：本身之合，不为合去（论十干合而不合第 55 行）
    assert GZ.Chart(["己酉", "戊辰", "癸酉", "丙辰"]).he("官") is False
    # 甲日辛官在年，丙在月合辛：合去
    assert GZ.Chart(["辛卯", "丙子", "甲子", "甲子"]).he("官") is True
    # 煞逢食制、印来护煞、财去印：救应成立（第 90 行）
    a = GZ.analyze(["丙寅", "戊戌", "壬戌", "辛丑"])
    assert a["格局"] == "七杀格"
    assert any(x["类"] == "救" and "去印存食" in x["原文"] and x["本盘"] == "成立" for x in a["逐条核对"])
