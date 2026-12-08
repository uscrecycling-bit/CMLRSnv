"""各任务的稳定版预测函数与多数类基准（复用 yixue 现有模型，不另写规则）。"""
from collections import Counter
from math import sqrt

from yixue.model import bazi_model as M
from yixue.model import learn as LL


def _yongshen(r):
    return M.predict(r["bazi"]).yongshen == r["yongshen"]


def _yun(r):
    return ("吉" if M.predict(r["bazi"], r["yun"]).dayun[0][1] >= 0 else "凶") == r["label"]


def _liuyao(r):
    return ("吉" if LL.score(r, LL.DEFAULT_W) >= 0 else "凶") == r["label"]


PREDICT = {"bazi_yongshen": _yongshen, "bazi_yun": _yun, "liuyao_jixiong": _liuyao}
LABEL = {"bazi_yongshen": "yongshen", "bazi_yun": "label", "bazi_wealth": "label", "liuyao_jixiong": "label"}


def wilson(k, n, z=1.96):
    """二项比例的 Wilson 95% 区间。"""
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0, c - h), 3), round(min(1, c + h), 3))


def score(task, rows, train_rows):
    major = Counter(r[LABEL[task]] for r in train_rows).most_common(1)[0][0]
    out = {"n": len(rows), "majority_label": major}
    k = sum(r[LABEL[task]] == major for r in rows)
    out["majority"] = {"k": k, "acc": round(k / len(rows), 3) if rows else None, "ci95": wilson(k, len(rows))}
    if task in PREDICT:
        k = sum(PREDICT[task](r) for r in rows)
        out["stable_model"] = {"k": k, "acc": round(k / len(rows), 3) if rows else None, "ci95": wilson(k, len(rows))}
    return out
