from yixue import ziwei as Z
from yixue.model import ziwei_shideng as S


def test_brightness_parsed_from_book():
    br = S.brightness()
    assert len(br) == 20 and br["紫微"][6] == "庙" and br["太阳"][0] == "陷" and br["贪狼"][5] == "陷"


def test_analyze_virtual_chart():
    c = Z.paipan(1980, 5, 10, 9, 0, "男")
    a = S.analyze(c)
    assert len(a["三方四正"]) == 4 and a["判断"] in ("贵富", "不定", "贫贱")
    assert set(a["命中"]) == set(S.SHIDENG)
    assert "十等论" in S.report(c)


def test_exam_ziwei_synthetic():
    from yixue.model import exam_ziwei as E
    ps = [((1950 + i, 1 + i % 12, 1 + i % 27, i % 24, 0), "男" if i % 2 else "女") for i in range(6)]
    r = E.run(ps, n_shuffle=3)
    assert r["n"] == 6 and r["shuffles"] == 3 and sum(r["dist"].values()) == 6
