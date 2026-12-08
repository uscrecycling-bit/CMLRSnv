import pytest
from yixue.model.suyao import STARS, natal_star, relation, compare, natal_map

def test_classical_examples():
    assert natal_star(2,5) == "毕"
    assert natal_star(2,13) == "翼"
    assert natal_star(2,14) == "轸"
    assert natal_star(2,15) == "角"
    assert natal_star(2,17) == "氐"
    assert relation("毕","轸")["relation"] == "业宿"
    assert relation("毕","女")["relation"] == "胎宿"
    assert relation("毕","壁")["relation"] == "危宿"

def test_all_directions():
    for a in STARS:
        assert relation(a,a)["relation"] == "命宿"
        for b in STARS:
            r=compare(a,b)
            assert (r["a_to_b"]["offset"]+r["b_to_a"]["offset"])%27 == 0
            assert r["past_life"] is None
            assert r["relationship_prediction"] is None
    assert len(natal_map(2,5)["relations"]) == 27

@pytest.mark.parametrize("m,d",[(0,1),(13,1),(1,0),(1,31),(True,1)])
def test_invalid(m,d):
    with pytest.raises(ValueError):
        natal_star(m,d)

def test_leap_and_niu():
    with pytest.raises(ValueError):
        natal_star(2,5,leap=True)
    with pytest.raises(ValueError):
        relation("牛","角")
