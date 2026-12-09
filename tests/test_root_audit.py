from yixue.model.root_audit import audit


def test_fictional_root_blocks_follow_weak():
    # 人工构造四柱，仅用于规则边界测试，不代表真实个人。
    r = audit("丙戌 丁酉 甲寅 庚午", "戊戌 壬子")
    assert r["本气通根"]
    assert r["基线从弱"]
    assert r["候选阻止从弱"]
    assert r["基线"]["用神"] != r["候选"]["用神"]
    assert len(r["候选"]["大运"]) == 2


def test_no_root_keeps_baseline():
    r = audit("丙戌 丁酉 甲戌 庚午")
    assert not r["本气通根"]
    assert not r["候选阻止从弱"]
    assert r["候选"] == r["基线"]
