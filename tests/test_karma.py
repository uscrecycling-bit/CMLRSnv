from yixue.model.karma import compare
import pytest

# 人工构造的符号组合，不对应任何个人档案。
A = ["甲子", "丙寅", "戊辰", "庚午"]
B = ["己丑", "丁卯", "辛酉", "壬子"]


def test_pairs_and_group():
    r = compare(A, B)
    assert any(h["pattern"] == "甲己" for h in r["pair_hits"])
    assert any(h["pattern"] == "子丑" for h in r["pair_hits"])
    assert any(g["pattern"] == "寅卯辰" and g["requires_both"] for g in r["groups"])
    assert r["day_master_relation"] == "A生B"


def test_swap_symmetry():
    a, b = compare(A, B), compare(B, A)
    assert a["pair_counts"] == b["pair_counts"]
    assert a["distinct_pattern_counts"] == b["distinct_pattern_counts"]
    assert a["day_master_relation"] == "A生B"
    assert b["day_master_relation"] == "B生A"


def test_duplicates():
    r = compare(["甲子"] * 4, ["己丑"] * 4)
    assert r["pair_counts"]["天干五合"] == 16
    assert r["distinct_pattern_counts"]["天干五合"] == 1


def test_no_prediction():
    r = compare(A, B)
    assert r["past_life"] is None
    assert r["relationship_prediction"] is None
    assert r["transformation"] == "not_evaluated"


@pytest.mark.parametrize("bad", [[], ["甲丑"] * 4, ["甲子", "丙寅", "戊辰", None], "甲子"])
def test_invalid(bad):
    with pytest.raises(ValueError):
        compare(bad, B)
