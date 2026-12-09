from yixue.model import tdle
import pytest

def test_synthetic_questions():
    rows = list(tdle.questions())
    assert len(rows) == 60
    assert len({r["case_id"] for r in rows}) == 60
    assert all(r["kind"] == "synthetic_symbolic" for r in rows)

def test_comparison_quarantined():
    q = next(tdle.questions())
    teacher = dict(q["student"])
    teacher["用神"] = "不同意见"
    r = tdle.compare(q, teacher, "GPT-test-fixture", ["测试占位出处"])
    assert len(r["differences"]) == 1
    assert not r["ground_truth"] and not r["eligible_for_release"]
    assert r == tdle.compare(q, teacher, "GPT-test-fixture", ["测试占位出处"])

def test_invalid_input():
    q = next(tdle.questions())
    with pytest.raises(ValueError):
        tdle.compare(q, q["student"], "GPT-test-fixture", [])
    with pytest.raises(ValueError):
        tdle.compare({}, q["student"], "GPT-test-fixture", ["测试"])
