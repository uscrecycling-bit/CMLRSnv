from yixue.model.ire_research import research

def test_research_does_not_promote():
    r=research()
    assert r["gpt_count"] >= 15 and r["family_count"] >= 7
    assert r["promoted_rules"] == 0
    for t in r["fusion"]["topics"].values():
        assert t["prediction_probability"] is None
        assert not t["computed"]
