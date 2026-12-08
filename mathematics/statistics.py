"""统计检验与评价指标（设计 §4.4、§7）。纯 Python，无第三方依赖；所有随机过程都要传 seed。

区间：wilson；检验：binom_test（精确二项）、sign_test（配对）、permutation_test、group_bootstrap_ci；
多重比较：benjamini_hochberg；分类指标：accuracy、balanced_accuracy、macro_f1；概率指标：brier、calibration_bins、ece。
"""
import math
import random
from collections import Counter, defaultdict


# ---------- 区间 ----------
def wilson(k: int, n: int, z: float = 1.96):
    """二项比例 Wilson 区间（小样本比正态近似可靠）。"""
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


# ---------- 检验 ----------
def binom_pmf(k, n, p):
    return math.comb(n, k) * p ** k * (1 - p) ** (n - k)


def binom_test(k: int, n: int, p: float = 0.5, alternative: str = "greater") -> float:
    """精确二项检验。alternative：greater（k 偏大）、less、two-sided（按概率不大于观测值的结果求和）。"""
    if n == 0:
        return 1.0
    if alternative == "greater":
        return min(1.0, sum(binom_pmf(i, n, p) for i in range(k, n + 1)))
    if alternative == "less":
        return min(1.0, sum(binom_pmf(i, n, p) for i in range(0, k + 1)))
    obs = binom_pmf(k, n, p)
    return min(1.0, sum(binom_pmf(i, n, p) for i in range(n + 1) if binom_pmf(i, n, p) <= obs * (1 + 1e-7)))


def sign_test(a_only: int, b_only: int) -> float:
    """配对比较：A 对 B 错的题数、A 错 B 对的题数；单边检验 A 更好。"""
    return binom_test(a_only, a_only + b_only, 0.5, "greater")


def permutation_test(x, y, stat=None, n: int = 5000, seed: int = 0) -> float:
    """两组独立样本置换检验（单边：stat(x) - stat(y) 偏大）。stat 默认均值。"""
    stat = stat or (lambda v: sum(v) / len(v))
    rng = random.Random(seed)
    obs = stat(x) - stat(y)
    pool, nx = list(x) + list(y), len(x)
    hit = 0
    for _ in range(n):
        rng.shuffle(pool)
        if stat(pool[:nx]) - stat(pool[nx:]) >= obs - 1e-12:
            hit += 1
    return (hit + 1) / (n + 1)


def group_bootstrap_ci(values, groups, stat=None, n: int = 2000, alpha: float = 0.05, seed: int = 0):
    """按组重抽样的自助法区间（同一人 / 同一来源的记录一起抽，避免低估误差）。"""
    stat = stat or (lambda v: sum(v) / len(v))
    by = defaultdict(list)
    for v, g in zip(values, groups):
        by[g].append(v)
    keys = list(by)
    rng = random.Random(seed)
    boots = []
    for _ in range(n):
        sample = [v for g in (rng.choice(keys) for _ in keys) for v in by[g]]
        boots.append(stat(sample))
    boots.sort()
    lo = boots[int(alpha / 2 * n)]
    hi = boots[min(n - 1, int((1 - alpha / 2) * n))]
    return (lo, hi)


def benjamini_hochberg(pvals, q: float = 0.05):
    """BH 控制错误发现率。返回与输入同序的布尔列表（True = 拒绝原假设，即「算发现」）。"""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    k_max = 0
    for rank, i in enumerate(order, 1):
        if pvals[i] <= rank / m * q:
            k_max = rank
    keep = set(order[:k_max])
    return [i in keep for i in range(m)]


# ---------- 分类指标 ----------
def accuracy(y_true, y_pred):
    return sum(a == b for a, b in zip(y_true, y_pred)) / len(y_true) if y_true else None


def balanced_accuracy(y_true, y_pred):
    """各类召回率的平均——类别不平衡时比准确率公平（永远猜多数类只得 1/类数）。"""
    labels = sorted(set(y_true))
    rec = []
    for c in labels:
        idx = [i for i, t in enumerate(y_true) if t == c]
        rec.append(sum(y_pred[i] == c for i in idx) / len(idx))
    return sum(rec) / len(rec) if rec else None


def macro_f1(y_true, y_pred):
    labels = sorted(set(y_true) | set(y_pred))
    f1s = []
    for c in labels:
        tp = sum(t == c and p == c for t, p in zip(y_true, y_pred))
        fp = sum(t != c and p == c for t, p in zip(y_true, y_pred))
        fn = sum(t == c and p != c for t, p in zip(y_true, y_pred))
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * prec * rec / (prec + rec) if prec + rec else 0.0)
    return sum(f1s) / len(f1s) if f1s else None


def majority_baseline(train_labels, test_labels):
    m = Counter(train_labels).most_common(1)[0][0]
    return m, accuracy(test_labels, [m] * len(test_labels))


# ---------- 概率指标 ----------
def brier(probs, outcomes):
    """二分类 Brier 分数：越小越好；永远报 0.5 得 0.25。"""
    return sum((p - o) ** 2 for p, o in zip(probs, outcomes)) / len(probs)


def calibration_bins(probs, outcomes, bins: int = 10):
    """返回 [(区间下界, 区间上界, 样本数, 平均预测, 实际频率)]。"""
    out = []
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i, p in enumerate(probs) if lo <= p < hi or (b == bins - 1 and p == 1.0)]
        if idx:
            out.append((lo, hi, len(idx), sum(probs[i] for i in idx) / len(idx),
                        sum(outcomes[i] for i in idx) / len(idx)))
    return out


def ece(probs, outcomes, bins: int = 10):
    """期望校准误差：各区间 |平均预测 - 实际频率| 按样本数加权。"""
    n = len(probs)
    return sum(c / n * abs(mp - fr) for _, _, c, mp, fr in calibration_bins(probs, outcomes, bins))
