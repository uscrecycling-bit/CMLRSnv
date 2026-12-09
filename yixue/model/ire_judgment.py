"""IRE V0.1: 可独立运行的研究判断融合层；不把 GPT 意见当作事实。"""
from collections import defaultdict

def fuse(findings):
    """输入各模型的结构化判断：topic, value, source, kind, rule_id。
    kind 为 calculation / interpretation / hypothesis。
    同一规则的重复引用不增加证据；不把一致性当概率。
    """
    groups = defaultdict(list)
    seen = set()
    for item in findings:
        if item["kind"] not in ("calculation", "interpretation", "hypothesis"):
            raise ValueError("未知判断类型")
        if not all(isinstance(item[k], str) and item[k].strip()
                   for k in ("topic", "value", "source", "rule_id")):
            raise ValueError("需要来源及规则标识")
        key = tuple(item[k] for k in ("topic", "value", "source", "rule_id", "kind"))
        if key not in seen:
            seen.add(key)
            groups[item["topic"]].append(dict(item))
    results = {}
    for topic, rows in sorted(groups.items()):
        facts = {r["value"] for r in rows if r["kind"] == "calculation"}
        views = {r["value"] for r in rows if r["kind"] != "calculation"}
        if len(facts) > 1:
            status = "计算冲突"
        elif len(facts) == 1:
            status = "计算一致"
        elif len(views) > 1:
            status = "解释分歧"
        else:
            status = "仅研究假设"
        results[topic] = {"status": status, "computed": sorted(facts),
                          "views": sorted(views), "evidence": rows,
                          "prediction_probability": None}
    return {"topics": results, "notice": "传统术数，仅供学习研究，不作人生、医疗、投资决策依据。"}
