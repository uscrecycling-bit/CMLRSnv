"""紫微斗数小考：Celebrity 50 名人（有出生时辰者）的命盘，十等论「富贵分 − 贫贱分」是否高于打乱生日。

名人都算「贵富」一端：若十等论有分辨力，真实生日的平均分应明显高于「保留出生年、打乱月日时」的对照。
数据同 exam_celebrity（运行时下载到 .cache/，不入仓库）；成绩写 docs/模型成绩单-紫微.md，不写人名、生辰。
用法：python -m yixue.model.exam_ziwei
"""
from __future__ import annotations

import random
from pathlib import Path

from .. import ziwei as Z
from . import exam_celebrity as C
from . import ziwei_shideng as S

ROOT = Path(__file__).resolve().parents[2]


def people_with_hour(data):
    out = []
    for p in data:
        b = p["profile"]["birth"]
        if b.get("hour") is None:
            continue
        out.append(((b["year"], b["month"], b["day"], b["hour"], b.get("minute") or 0),
                    "男" if p["profile"]["gender"] == "male" else "女"))
    return out


def score(birth, gender):
    try:
        a = S.analyze(Z.paipan(*birth, gender=gender))
    except Exception:
        return None
    return a["富贵分"] - a["贫贱分"], a["判断"]


def run(ps=None, n_shuffle=200, seed=11):
    ps = ps if ps is not None else people_with_hour(C.load_data())
    real = [score(b, g) for b, g in ps]
    real = [r for r in real if r]
    obs = sum(s for s, _ in real) / len(real)
    rng = random.Random(seed)
    null = []
    for _ in range(n_shuffle):
        sh = ps[:]
        rng.shuffle(sh)
        vals = []
        for (b, g), (b2, _) in zip(ps, sh):
            r = score((b[0],) + b2[1:], g)
            if r:
                vals.append(r[0])
        null.append(sum(vals) / len(vals))
    p = (sum(x >= obs for x in null) + 1) / (len(null) + 1)
    dist = {k: sum(v == k for _, v in real) for k in ("贵富", "不定", "贫贱")}
    return {"n": len(real), "obs": obs, "null_mean": sum(null) / len(null), "null_max": max(null), "p": p,
            "shuffles": len(null), "dist": dist}


def write(r):
    L = ["# 模型成绩单 · 紫微斗数小考（Celebrity 50 名人，十等论）", "",
         "由 `python -m yixue.model.exam_ziwei` 生成。数据同网上考试一（运行时下载，不入仓库，不写人名、生辰），只用有出生时辰的人。", "",
         "**考法**：名人都在「贵富」一端。十等论的「富贵分 − 贫贱分」若有分辨力，真实生日应高于「保留出生年、打乱月日时」。", "",
         "| 人数 | 真实生日平均分 | 打乱后平均 / 最高 | p 值 |", "|---|---|---|---|",
         f"| {r['n']} | {r['obs']:+.2f} | {r['null_mean']:+.2f} / {r['null_max']:+.2f} | {r['p']:.2f} |", "",
         f"真实生日的判断分布：贵富 {r['dist']['贵富']}、不定 {r['dist']['不定']}、贫贱 {r['dist']['贫贱']}。",
         f"p 值 = 打乱 {r['shuffles']} 次中平均分不低于真实的比例；p < 0.05 才算有分辨力。人数少，只当初步结果。"]
    (ROOT / "docs/模型成绩单-紫微.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    r = run()
    write(r)
    print(r)
