"""候选模型晋升的统计门槛（研究用途，不是命理预测规则）。

同一冻结测试集上比较候选、正式模型与基准；独立统计单位为人/案例组。
调用方必须预先锁定预测、标签、组标识和显著性阈值。
"""
from dataclasses import dataclass
from math import comb, isfinite


@dataclass(frozen=True)
class CaseResult:
    group: str
    candidate: bool
    incumbent: bool
    baseline: bool


def paired_p_value(wins: int, losses: int) -> float:
    """单侧精确配对符号检验：H0 候选胜率不超过 1/2。"""
    if type(wins) is not int or type(losses) is not int or min(wins, losses) < 0:
        raise ValueError("wins/losses 必须为非负整数")
    n = wins + losses
    if not n:
        return 1.0
    return sum(comb(n, k) for k in range(wins, n + 1)) / (2 ** n)


def check_split(train_groups, test_groups):
    train, test = set(train_groups), set(test_groups)
    if not train or not test or any(not isinstance(g, str) or not g.strip() for g in train | test):
        raise ValueError("训练和测试组必须非空且有有效标识")
    if train & test:
        raise ValueError("训练/测试组泄漏")
    return True


def evaluate(rows, *, train_groups, min_cases=50, alpha=0.05, min_gain=0.02):
    """仅供二分类正确性比较；多题/人须事先定义组级终点。

    两个对照使用 Bonferroni 校正。门槛通过不等于已获准晋升。
    """
    rows = tuple(rows)
    if type(min_cases) is not int or min_cases < 1 or not (
        isfinite(alpha) and 0 < alpha < 1 and isfinite(min_gain) and 0 <= min_gain <= 1
    ):
        raise ValueError("无效门槛")
    groups = [r.group for r in rows]
    check_split(train_groups, groups)
    if len(set(groups)) != len(groups):
        raise ValueError("测试组重复：须预先聚合为独立组级终点")
    if any(type(v) is not bool for r in rows for v in (r.candidate, r.incumbent, r.baseline)):
        raise ValueError("正确性必须是 bool")
    n = len(rows)
    comparisons = {}
    for key in ("incumbent", "baseline"):
        wins = sum(r.candidate and not getattr(r, key) for r in rows)
        losses = sum(not r.candidate and getattr(r, key) for r in rows)
        gain = (wins - losses) / n
        p = paired_p_value(wins, losses)
        comparisons[key] = {"wins": wins, "losses": losses, "gain": gain, "p": p,
                            "pass": gain > 0 and gain >= min_gain and p <= alpha / 2}
    return {"n": n, "comparisons": comparisons,
            "eligible_for_review": n >= min_cases and all(c["pass"] for c in comparisons.values()),
            "automatic_promotion": False}
