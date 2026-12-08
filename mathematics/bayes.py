"""贝叶斯更新（设计 §4.4）：Beta–二项共轭，用于「这条规则命中时，事件发生的概率」这种小样本估计。

先验默认 Beta(1,1)（均匀）；也可用多数类基准作先验，避免几道题就把规则说成很准。
"""
import math


def beta_posterior(k: int, n: int, a: float = 1.0, b: float = 1.0):
    """返回后验 (a', b')。"""
    return a + k, b + n - k


def beta_mean(a: float, b: float) -> float:
    return a / (a + b)


def _betacf(a, b, x):
    # 连分式（Numerical Recipes），用于不完全 Beta 函数
    tiny, qab, qap, qam = 1e-30, a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > tiny else tiny)
        c = 1 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > tiny else tiny)
        c = 1 + aa / c
        c = c if abs(c) > tiny else tiny
        de = d * c
        h *= de
        if abs(de - 1) < 1e-12:
            break
    return h


def beta_cdf(x: float, a: float, b: float) -> float:
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lbeta + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1 - front * _betacf(b, a, 1 - x) / b


def beta_interval(a: float, b: float, level: float = 0.95):
    """等尾可信区间（二分法求分位数）。"""
    def q(p):
        lo, hi = 0.0, 1.0
        for _ in range(80):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if beta_cdf(mid, a, b) < p else (lo, mid)
        return (lo + hi) / 2
    t = (1 - level) / 2
    return q(t), q(1 - t)


def prob_better_than(k: int, n: int, baseline: float, a: float = 1.0, b: float = 1.0) -> float:
    """后验下「真实命中率 > baseline」的概率。"""
    pa, pb = beta_posterior(k, n, a, b)
    return 1 - beta_cdf(baseline, pa, pb)
