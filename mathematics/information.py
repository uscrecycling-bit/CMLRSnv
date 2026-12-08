"""信息论（设计 §4.4）：熵、互信息、KL 散度——用来衡量一个特征（规则命中与否）对结果带来多少信息。"""
import math
from collections import Counter


def entropy(labels) -> float:
    n = len(labels)
    return -sum(c / n * math.log2(c / n) for c in Counter(labels).values()) if n else 0.0


def mutual_information(x, y) -> float:
    """离散变量互信息（比特）。0 = 特征对结果毫无信息。"""
    n = len(x)
    pxy, px, py = Counter(zip(x, y)), Counter(x), Counter(y)
    return sum(c / n * math.log2((c / n) / (px[a] / n * py[b] / n)) for (a, b), c in pxy.items())


def kl_divergence(p: dict, q: dict, eps: float = 1e-12) -> float:
    """KL(p‖q)，p、q 为同一组类别上的概率字典。"""
    return sum(pv * math.log2(pv / max(q.get(k, 0.0), eps)) for k, pv in p.items() if pv > 0)
