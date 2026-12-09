import pytest
from yixue.model.ire_judgment import fuse

def row(value, kind="calculation", rule="r1"):
    return dict(topic="示例", value=value, source="合成测试", rule_id=rule, kind=kind)

def test_disagreement_and_dedup():
    a = row("甲")
    result = fuse([a, a, row("乙", rule="r2")])["topics"]["示例"]
    assert result["status"] == "计算冲突"
    assert len(result["evidence"]) == 2
    assert result["prediction_probability"] is None

def test_gpt_not_fact():
    result = fuse([row("甲"), row("乙", "hypothesis")])["topics"]["示例"]
    assert result["computed"] == ["甲"]
    assert result["views"] == ["乙"]
    assert fuse([row("乙", "hypothesis")])["topics"]["示例"]["status"] == "仅研究假设"

def test_invalid():
    with pytest.raises(ValueError):
        fuse([row("甲", "prediction")])
    assert fuse([])["topics"] == {}
