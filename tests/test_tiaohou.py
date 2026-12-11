"""调候法（穷通宝鉴）逐句核对。全部用虚拟四柱，不含真人生辰。"""
from yixue.model import tiaohou as T


def _hit(a, text):
    return next(h for h in a["逐句核对"] if text in h["原文"])


def test_every_stem_month_has_text():
    sec = T.sections()
    missing = [(m, g) for g in T.S for m in range(1, 13) if (m, g) not in sec]
    assert len(missing) <= 2                       # 书中缺五月甲木、十二月乙木
    for m, g in missing:
        a = T.analyze([f"甲子", "庚" + "寅卯辰巳午未申酉戌亥子丑"[m - 1], g + "子", "甲子"])
        assert a["缺文"] and a["原文"]


def test_autumn_jia_ding_geng():
    a = T.analyze(["丁卯", "己酉", "甲子", "庚午"])          # 八月甲木，丁庚两透，无癸透
    assert a["月"] == 8 and a["取用次序"][:3] == ["丁", "丙", "庚"]
    assert _hit(a, "一丁一庚")["结论"] == "成立"
    assert _hit(a, "癸水一透")["结论"] == "不成立"
    assert _hit(a, "丙庚两透")["结论"] == "不成立"
    assert _hit(a, "有癸制丙")["结论"] == "不成立"            # 有癸但无丙，谈不上制
    assert _hit(a, "戊己一透")["条件"][0]["本盘"] == "成立"   # 其中一个透出即可


def test_absent_and_ju():
    a = T.analyze(["癸亥", "辛酉", "甲申", "癸酉"])          # 八月甲木，透藏都无丙丁
    assert _hit(a, "丙丁全无")["结论"] == "成立"
    ju = next(x for x in _hit(a, "支成金局")["条件"] if "金局" in x["条件"])
    assert ju["本盘"] == "部分"   # 申酉半会，不成全局


def test_report_has_marks():
    r = T.report(["丁卯", "己酉", "甲子", "庚午"])
    assert "✅" in r and "穷通宝鉴" in r


def test_explicit_priority_excludes_later_conditions():
    for variant in ('先丙後壬', '先丙后壬', '先丙火，后用壬水'):
        lines = [('十二月辛', variant + '，丙壬两透，若戊己出干，又有丁。')]
        assert T.order(lines, '辛') == ['丙', '壬']
    assert T.order([('八月甲', '丁火为先，次用丙火，庚金再次')], '甲') == ['丁', '丙', '庚']
