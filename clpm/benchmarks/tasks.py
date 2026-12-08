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
PARAM_TASKS = {"bazi_yongshen", "bazi_yun"}          # 八字模型可以带一组参数（learn_bazi.with_params）


def model_params(entry):
    """注册表条目里的参数文件（model_registry/params/*.json）；没有返回 None。"""
    import json
    from clpm.core.registry import ROOT as RR
    for a in (entry or {}).get("artifacts", []):
        if a.startswith("model_registry/params/"):
            return json.loads((RR / a).read_text(encoding="utf-8"))["params"]
    return None


def predictor(task, entry=None):
    """返回逐题判对错的函数。entry 为注册表条目（默认 = 该任务稳定版）；带参数的版本自动套用参数，用完恢复。"""
    from clpm.core import registry as R
    if entry is None:
        try:
            entry = R.stable(task)
        except KeyError:
            entry = None
    params = model_params(entry) if task in PARAM_TASKS else None
    base = PREDICT[task]
    if not params:
        return base
    from yixue.model import learn_bazi as LB

    def fn(r):
        saved = LB.with_params(params)
        try:
            return base(r)
        finally:
            LB.restore(saved)
    return fn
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


def score(task, rows, train_rows, entry=None):
    major = Counter(r[LABEL[task]] for r in train_rows).most_common(1)[0][0]
    out = {"n": len(rows), "majority_label": major}
    k = sum(r[LABEL[task]] == major for r in rows)
    out["majority"] = {"k": k, "acc": round(k / len(rows), 3) if rows else None, "ci95": wilson(k, len(rows))}
    if task in PREDICT:
        f = predictor(task, entry)
        k = sum(f(r) for r in rows)
        out["stable_model"] = {"k": k, "acc": round(k / len(rows), 3) if rows else None, "ci95": wilson(k, len(rows))}
    return out
