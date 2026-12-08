import pytest
from yixue.model.eir import symbols, PEACH

def test_peach_mapping():
    assert len(PEACH) == 12
    assert PEACH["寅"] == "卯" and PEACH["丑"] == "午"
    assert PEACH["申"] == "酉" and PEACH["未"] == "子"

def test_symbol_only():
    r = symbols("甲子 丙寅 戊辰 壬子", "癸酉")
    assert all(h["流年命中"] for h in r["桃花取象"])
    assert r["性欲"] is None and r["夫妻生活质量"] is None

def test_invalid():
    with pytest.raises(ValueError):
        symbols("甲丑 丙寅 戊辰 壬子")
