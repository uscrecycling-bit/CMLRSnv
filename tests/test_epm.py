import pytest
from yixue.model.epm import evaluate, compare

def test_perfect():
    r = evaluate([(0,0),(1,1)])
    assert r["brier"] == 0
    assert r["observed_rate"] == .5
    assert len(r["calibration"]) == 2

def test_baseline():
    r = compare([(0,0),(1,1)], .5)
    assert r["brier_improvement"] == .25
    assert r["release_approved"] is False

@pytest.mark.parametrize("rows", [[], [(float("nan"),1)], [(1.1,1)], [(0.5,2)]])
def test_invalid(rows):
    with pytest.raises(ValueError):
        evaluate(rows)

def test_bins():
    r = evaluate([(.11,0),(.19,1),(1,1)])
    assert r["calibration"][0]["n"] == 2
    assert r["calibration"][0]["observed_rate"] == .5
