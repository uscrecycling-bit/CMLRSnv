import pytest
from yixue.model.validation_gate import CaseResult, check_split, evaluate, paired_p_value


def test_exact_p():
    assert paired_p_value(0, 0) == 1
    assert paired_p_value(5, 0) == 1 / 32
    assert paired_p_value(0, 5) == 1


def test_overlap_rejected():
    with pytest.raises(ValueError):
        check_split(["same"], ["same"])


def test_gate_passes_only_for_review():
    rows = [CaseResult(str(i), True, False, False) for i in range(50)]
    r = evaluate(rows, train_groups=["train"])
    assert r["eligible_for_review"]
    assert not r["automatic_promotion"]


def test_gate_rejects_weak_or_small():
    rows = [CaseResult(str(i), True, True, False) for i in range(50)]
    assert not evaluate(rows, train_groups=["train"])["eligible_for_review"]
    assert not evaluate([CaseResult("x", True, False, False)], train_groups=["train"])["eligible_for_review"]


def test_duplicate_group_rejected():
    with pytest.raises(ValueError):
        evaluate([CaseResult("x", True, False, False)] * 2, train_groups=["train"])
