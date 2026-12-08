"""优化（设计 §4.4、CLPM「数学核心」）：带 L2 正则的逻辑回归，和「非负、加总为 1」的融合权重。

规矩：权重只在训练集拟合；本模块不读任何数据，调用方负责只传 train。
"""
import math


def _sig(z):
    return 1 / (1 + math.exp(-max(-35.0, min(35.0, z))))


def fit_logistic(X, y, l2: float = 1.0, lr: float = 0.1, steps: int = 2000):
    """X：特征列表（每行一个 list），y：0/1。返回 (权重, 截距)。全量梯度下降，结果确定、可复现。"""
    n, d = len(X), len(X[0])
    w, b = [0.0] * d, 0.0
    for _ in range(steps):
        gw, gb = [0.0] * d, 0.0
        for xi, yi in zip(X, y):
            e = _sig(sum(a * c for a, c in zip(w, xi)) + b) - yi
            for j in range(d):
                gw[j] += e * xi[j]
            gb += e
        w = [wj - lr * (gw[j] / n + l2 * wj / n) for j, wj in enumerate(w)]
        b -= lr * gb / n
    return w, b


def predict_proba(w, b, X):
    return [_sig(sum(a * c for a, c in zip(w, xi)) + b) for xi in X]


def simplex_weights(P, y, steps: int = 3000, lr: float = 0.5):
    """融合权重 α：α≥0、Σα=1，最小化 Brier。P：每行是各子模型给出的概率。
    用指数梯度法（乘性更新后归一化），天然保持在单纯形上。"""
    k = len(P[0])
    a = [1.0 / k] * k
    n = len(P)
    for _ in range(steps):
        g = [0.0] * k
        for pi, yi in zip(P, y):
            e = sum(aj * pj for aj, pj in zip(a, pi)) - yi
            for j in range(k):
                g[j] += 2 * e * pi[j] / n
        a = [aj * math.exp(-lr * gj) for aj, gj in zip(a, g)]
        s = sum(a)
        a = [aj / s for aj in a]
    return a
