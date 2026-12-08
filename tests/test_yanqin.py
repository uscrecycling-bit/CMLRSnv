import pytest
from yixue.model.yanqin import STARS, advance, month_star, hour_star

def test_cycles():
    assert len(set(STARS))==28
    assert advance("轸",1)=="角"
    assert month_star("角",1)=="角"
    assert month_star("角",12)=="危"
    assert hour_star("轸","丑")=="角"
    for s in STARS:
        assert hour_star(s,"子")==s
        assert advance(s,28)==s
        assert len({advance(s,i) for i in range(28)})==28

def test_invalid():
    for m in (0,13,True):
        with pytest.raises(ValueError):
            month_star("角",m)
    with pytest.raises(ValueError):
        month_star("角",1,leap=True)
    with pytest.raises(ValueError):
        hour_star("角","猫")
