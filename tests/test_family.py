"""六亲（父母）研究考试：考题和原文对得上，特征按古书条文计数。"""
import json
from pathlib import Path

from yixue.model import learn_family as F
from yixue.model.bazi_model import predict

ROOT = Path(__file__).resolve().parents[1]


def test_labels_quote_source_and_dayun():
    rows = F.build_labels()          # 摘句不在原文或运不在大运表里会直接报错
    assert len(rows) == 12
    assert {r["split"] for r in rows} == {"发现", "验证"}
    assert all(r["book"] == "滴天髓阐微" for r in rows)
    saved = [json.loads(x) for x in (ROOT / "cases/bazi_parent_labels.jsonl").read_text(encoding="utf-8").splitlines()]
    assert saved == rows


def test_features_hand_checked():
    # BZ0403 癸日：壬午运 = 壬劫财（克财→父）+ 午本气丁偏财（坏印→母）；辛巳运 = 巳本气丙正财（原书「逢财坏印，丁艰」）
    b = "乙酉 丙戌 癸酉 丁巳"
    ys = predict(b).yongshen
    assert F.features(b, "壬午", ys, "亲")["F1"] == 1 and F.features(b, "壬午", ys, "亲")["F2"] == 1
    assert F.features(b, "辛巳", ys, "亲")["F2"] == 1
    assert F.features(b, "壬午", ys, "父")["F2"] == 0      # 只问父，不算坏印
    assert F.features(b, "庚辰", ys, "亲")["F3"] == 1      # 辰冲年月？年酉月戌：辰戌冲
    assert F.features(b, "乙酉", ys, "亲")["F3"] == 0


def test_rank_is_permutation_and_scores_bounded():
    for r in F.build_labels():
        order = F.rank(r)
        assert sorted(order) == sorted(r["dayun"].split())
    s = F.score(F.build_labels(), F.rank)
    assert 0 <= s["top1"] <= 1 and 0 < s["mrr"] <= 1
    c = F.chance(F.build_labels())
    assert 0 < c["top1"] < 1 and c["top1"] < c["mrr"] <= 1


def test_not_enabled_below_sample_threshold():
    text = (ROOT / "docs/模型成绩单-父母.md").read_text(encoding="utf-8")
    assert "不启用" in text and "不输出真实个体" in text
