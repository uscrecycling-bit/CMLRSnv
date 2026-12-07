"""学习层：用古籍卦例检验六爻模型，并尝试从案例里学权重。

科学做法：
- 案例按编号分成「发现集」（单号）和「验证集」（双号）。权重只在发现集上学，在验证集上考。
- 和「永远猜吉」这种笨办法（基准）比，赢不了基准就不算学会。
- 学到的权重只有在验证集上比古书默认权重更准，才标记为可启用；否则只记录，不使用。

用法：python -m yixue.model.learn   → 写 docs/模型成绩单-六爻.md 和 weights_liuyao_learned.json
"""
import json
import math
from collections import Counter
from pathlib import Path

from .. import liuyao as L
from . import liuyao_model as M
from .labels import labels

ROOT = Path(__file__).resolve().parents[2]
RULE_IDS = [r["id"] for r in M.RULES["rules"]]
DEFAULT_W = {r["id"]: r["weight"] for r in M.RULES["rules"]}


def dataset():
    cases = [json.loads(x) for x in (ROOT / "cases/liuyao_cases.jsonl").read_text(encoding="utf-8").splitlines()]
    lb = labels(cases)
    rows = []
    for c in cases:
        lab, why = lb[c["id"]]
        if lab is None:
            continue
        try:
            mon, day = L.parse_when(c["when"])
            chart = L.paipan(c["gua"], mon, day)
        except ValueError:
            continue
        lq, y, fired = M.features(chart, c["question"])
        rows.append({"id": c["id"], "case": c, "label": lab, "why": why, "yongshen": lq, "fired": fired,
                     "split": "发现" if int(c["id"][2:]) % 2 else "验证"})
    return rows


def score(row, w, bias=0.0):
    return bias + sum(w[r] for r in row["fired"])


def accuracy(rows, w, bias=0.0):
    if not rows:
        return float("nan")
    return sum((score(r, w, bias) >= 0) == (r["label"] == "吉") for r in rows) / len(rows)


def fit_logistic(rows, l2=1.0, steps=3000, lr=0.1):
    """极小数据的 L2 正则逻辑回归（纯 Python），从古书默认权重出发、往默认权重收缩。"""
    w = dict(DEFAULT_W)
    b = 0.0
    for _ in range(steps):
        gw = {k: 0.0 for k in w}
        gb = 0.0
        for r in rows:
            y = 1.0 if r["label"] == "吉" else 0.0
            p = 1 / (1 + math.exp(-max(-30, min(30, score(r, w, b)))))
            for f in r["fired"]:
                gw[f] += (p - y)
            gb += (p - y)
        n = len(rows)
        for k in w:
            w[k] -= lr * (gw[k] / n + l2 / n * (w[k] - DEFAULT_W[k]))
        b -= lr * gb / n
    return {k: round(v, 2) for k, v in w.items()}, round(b, 2)


def main():
    rows = dataset()
    disc = [r for r in rows if r["split"] == "发现"]
    val = [r for r in rows if r["split"] == "验证"]
    base = Counter(r["label"] for r in disc).most_common(1)[0][0]
    base_acc = lambda rs: sum(r["label"] == base for r in rs) / len(rs)
    w_learn, b_learn = fit_logistic(disc)
    res = {
        "default": (accuracy(disc, DEFAULT_W), accuracy(val, DEFAULT_W), accuracy(rows, DEFAULT_W)),
        "learned": (accuracy(disc, w_learn, b_learn), accuracy(val, w_learn, b_learn), accuracy(rows, w_learn, b_learn)),
        "baseline": (base_acc(disc), base_acc(val), base_acc(rows)),
    }
    enable = res["learned"][1] > max(res["default"][1], res["baseline"][1])
    (ROOT / "yixue/model/weights_liuyao_learned.json").write_text(json.dumps(
        {"status": "可启用" if enable else "未启用（验证集没有赢过古书默认权重和基准）",
         "trained_on": f"发现集 {len(disc)} 例", "bias": b_learn, "weights": w_learn}, ensure_ascii=False, indent=1),
        encoding="utf-8")

    stats = []
    for rid in RULE_IDS:
        hit = [r for r in rows if rid in r["fired"]]
        good = sum(r["label"] == "吉" for r in hit)
        stats.append((rid, len(hit), good, len(hit) - good))
    pct = lambda x: f"{x*100:.0f}%"
    md = ["# 模型成绩单 · 六爻推演模型 V0.1", "",
          "> 由 `python -m yixue.model.learn` 自动生成。考题：《增删卜易》卦例里有明确应验（吉 / 凶）的部分。",
          f"> 可用考题 {len(rows)} 例（吉 {sum(r['label']=='吉' for r in rows)}、凶 {sum(r['label']=='凶' for r in rows)}）；"
          f"发现集 {len(disc)}、验证集 {len(val)}。标注是从原文「果……」句自动抽的，少数人工改过（`label_overrides.json`）。", "",
          "## 一、准确率", "", "| 方法 | 发现集 | 验证集 | 全部 |", "|---|---|---|---|",
          f"| 基准：永远猜「{base}」 | {pct(res['baseline'][0])} | {pct(res['baseline'][1])} | {pct(res['baseline'][2])} |",
          f"| 古书默认权重（V0.1 正式） | {pct(res['default'][0])} | {pct(res['default'][1])} | {pct(res['default'][2])} |",
          f"| 从发现集学到的权重 | {pct(res['learned'][0])} | {pct(res['learned'][1])} | {pct(res['learned'][2])} |", "",
          f"学到的权重：**{'可启用' if enable else '未启用'}**（规则：验证集要同时赢过古书默认权重和基准）。", "",
          "## 二、每条规则的成绩（全部考题）", "",
          "| 规则 | 名称 | 古书权重 | 学到的权重 | 命中 | 其中应验吉 | 其中应验凶 |", "|---|---|---|---|---|---|---|"]
    for rid, n, g, bad in stats:
        md.append(f"| {rid} | {M.RULE[rid]['name']} | {DEFAULT_W[rid]:+} | {w_learn[rid]:+} | {n} | {g} | {bad} |")
    md += ["", "## 三、判错的考题（拿来改进规则）", "", "| 编号 | 所问 | 卦 | 用神 | 模型 | 实际 | 命中规则 |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        pred = "吉" if score(r, DEFAULT_W) >= 0 else "凶"
        if pred != r["label"]:
            c = r["case"]
            md.append(f"| {r['id']} | {c['question']} | {c['when']} {c['gua']} | {r['yongshen']} | {pred} | {r['label']} | {' '.join(r['fired'])} |")
    md += ["", "## 四、怎么读", "",
           "- 考题少（几十例），准确率上下浮动很大，差几个百分点不说明问题。",
           "- 判错的题逐个对照原书断语，看是用神取错了、规则缺了，还是权重不对；改了规则要重跑本成绩单。",
           "- 传统术数，仅供学习研究。"]
    (ROOT / "docs/模型成绩单-六爻.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({k: [round(x, 3) for x in v] for k, v in res.items()}, ensure_ascii=False), len(rows), len(disc), len(val), "enable" if enable else "no")


if __name__ == "__main__":
    main()
