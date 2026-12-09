"""六亲（父母）研究考试 V0.1：古书父母规则能不能从命盘指出「哪一步大运丧亲」。

考题：《滴天髓阐微》任铁樵评语里写明「某运丧父 / 丧母 / 父母双亡 / 丁艰」的命例（人工核对，原文摘句逐条检查）。
任务：给命盘和大运表，把各步大运按「父母受伤」程度排序，看排第一的是不是原书写的那步运。
规则（knowledge/family_classical_candidates.json 的落地，全部古书默认权重 1）：
  F1 比劫运克偏财（父）——渊海子平·论大运「甲乙得寅卯运，名曰劫财败财，主克父母」；FAM-P03 偏财为父
  F2 财运坏正印（母）——渊海子平·伤官说「财多身弱，克父母」；FAM-P03 正印为母
  F3 运支冲年支或月支——渊海子平·六亲总篇「年为祖上，月为父母」
  F4 运为忌神——滴天髓阐微·任氏「为日主之忌……」（FAM-P02），用八字模型 V0.3 的用神论运分
研究用：不输出任何真实个体父母寿命或死亡结论；n 太小，不晋升。
用法：python -m yixue.model.learn_family
"""
import itertools
import json
from pathlib import Path

from ..common import load, shishen
from .bazi_model import CHONG, predict

ROOT = Path(__file__).resolve().parents[2]

# (命例, 原书摘句, 丧的是谁, 原书指的大运（可多步：原文写「初运某某某某」两步连说）)
# 父 = 外艰 / 丧父；母 = 内艰 / 丧母；双亲 = 父母双亡、椿萱并谢；亲 = 丁艰（未说父或母）
LABELS = [
    ("BZ0087", "卯运椿萱并谢", "双亲", ["丁卯"]),
    ("BZ0091", "初运辛卯庚寅，东方木地，萱椿凋谢", "双亲", ["辛卯", "庚寅"]),
    ("BZ0132", "甲午运木死于午，合已化土，丁外艰", "父", ["甲午"]),
    ("BZ0168", "壬运丁艰", "亲", ["壬寅"]),
    ("BZ0174", "癸丑寒气通根，叹椿萱之并逝", "双亲", ["癸丑"]),
    ("BZ0179", "一交己未，火土并旺，父母双亡", "双亲", ["己未"]),
    ("BZ0188", "初交丁未，年逢戊午，天克地冲，财杀两旺，父母双亡", "双亲", ["丁未"]),
    ("BZ0216", "一交丙子，火不通根，父母双亡", "双亲", ["丙子"]),
    ("BZ0217", "初交己丑戊子，生金泄火，幼丧父母", "双亲", ["己丑", "戊子"]),
    ("BZ0272", "酉运丁艰", "亲", ["丁酉"]),
    ("BZ0300", "一交乙巳，运转南方，父母并亡", "双亲", ["乙巳"]),
    ("BZ0403", "至巳运逢财坏印，丁艰回籍", "亲", ["辛巳"]),
]
# 没出题的（写在成绩单里）：BZ0113「丁运外艰」大运表里没有丁运；BZ0212「幼年丧父」、BZ0058「父母早亡」没说哪步运；
# 「刑丧」不分父母妻子，不出题。

DEFAULT = {"F1": 1.0, "F2": 1.0, "F3": 1.0, "F4": 1.0}
_BENQI = {z["name"]: z["canggan"][0] for z in load("ganzhi")["dizhi"]}


def build_labels():
    cases = {c["id"]: c for c in map(json.loads, (ROOT / "cases/bazi_cases.jsonl").read_text(encoding="utf-8").splitlines())}
    out = []
    for cid, quote, who, yun in LABELS:
        c = cases[cid]
        if quote not in c["comment"]:
            raise ValueError(f"{cid} 摘句不在原文里：{quote}")
        if not set(yun) <= set(c["dayun"].split()):
            raise ValueError(f"{cid} 大运不在大运表里：{yun}")
        out.append({"id": cid, "bazi": c["bazi"], "dayun": c["dayun"], "who": who, "yun": yun,
                    "evidence": quote, "book": c["book"],
                    "split": "发现" if int(cid[2:]) % 2 else "验证"})
    return out


def features(bazi: str, gz: str, ys: str, who: str) -> dict:
    """一步大运对父 / 母的伤害（每项都是古书条文的直接计数，不调参）。"""
    day = bazi.split()[2][0]
    ten = [shishen(day, gz[0]), shishen(day, _BENQI[gz[1]])]
    year_zhi, month_zhi = bazi.split()[0][1], bazi.split()[1][1]
    f = {
        "F1": sum(t in ("比肩", "劫财") for t in ten) if who != "母" else 0,
        "F2": sum(t in ("正财", "偏财") for t in ten) if who != "父" else 0,
        "F3": int(CHONG[gz[1]] in (year_zhi, month_zhi)),
        "F4": 0.0,
    }
    from .bazi_model import yun_score_v3
    f["F4"] = max(0.0, -yun_score_v3(gz, ys))
    return f


def rank(row: dict, w: dict = DEFAULT) -> list:
    """按伤害分从高到低排大运；同分时早的运排前（父母多在前半生过世，这是唯一的先验，成绩单里单独考它）。"""
    ys = predict(row["bazi"]).yongshen
    yun = row["dayun"].split()
    sc = [(sum(w[k] * v for k, v in features(row["bazi"], g, ys, row["who"]).items()), -i, g) for i, g in enumerate(yun)]
    return [g for _, _, g in sorted(sc, reverse=True)]


def score(rows, ranker) -> dict:
    if not rows:
        return {"n": 0, "top1": float("nan"), "mrr": float("nan")}
    top1 = mrr = 0.0
    for r in rows:
        order = ranker(r)
        pos = min(order.index(g) for g in r["yun"]) + 1
        top1 += pos == 1
        mrr += 1 / pos
    return {"n": len(rows), "top1": top1 / len(rows), "mrr": mrr / len(rows)}


def first_yun(r):
    return r["dayun"].split()


def chance(rows) -> dict:
    """完全瞎猜的期望：随机排序时排第一的命中率、倒数名次的期望。"""
    if not rows:
        return {"n": 0, "top1": float("nan"), "mrr": float("nan")}
    t = m = 0.0
    for r in rows:
        n, k = len(r["dayun"].split()), len(r["yun"])
        t += k / n
        # 随机排列中 k 个正确项的最高名次的期望倒数
        m += sum(1 / p * (_p_best(n, k, p)) for p in range(1, n - k + 2))
    return {"n": len(rows), "top1": t / len(rows), "mrr": m / len(rows)}


def _p_best(n, k, p):
    from math import comb
    return comb(n - p, k - 1) / comb(n, k)


def tune(rows):
    """只在发现集上网格搜权重（按 MRR）。"""
    grid = (0.0, 0.5, 1.0, 2.0)
    best = None
    for vals in itertools.product(grid, repeat=4):
        w = dict(zip(("F1", "F2", "F3", "F4"), vals))
        if not any(vals):
            continue
        s = score(rows, lambda r, w=w: rank(r, w))
        key = (s["mrr"], s["top1"], -sum(vals))
        if best is None or key > best[0]:
            best = (key, w)
    return best[1]


def _pct(x):
    return "—" if x != x else f"{x:.0%}"


def main():
    rows = build_labels()
    (ROOT / "cases/bazi_parent_labels.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    disc = [r for r in rows if r["split"] == "发现"]
    val = [r for r in rows if r["split"] == "验证"]
    w = tune(disc)
    methods = [
        ("瞎猜（随机排序的期望）", lambda S: chance(S)),
        ("基准：永远猜第一步运", lambda S: score(S, first_yun)),
        ("**古书规则 F1–F4，默认权重（研究用）**", lambda S: score(S, rank)),
        ("发现集上调出的权重", lambda S: score(S, lambda r: rank(r, w))),
    ]
    res = {name: [f(disc), f(val), f(rows)] for name, f in methods}
    rule_v, base_v, tuned_v = res[methods[2][0]][1], res[methods[1][0]][1], res[methods[3][0]][1]
    enable = (len(rows) >= 15 and tuned_v["top1"] > rule_v["top1"] and tuned_v["top1"] > base_v["top1"])
    lines = [
        "# 模型成绩单 · 六亲（父母）研究考试 V0.1",
        "",
        "> 由 `python -m yixue.model.learn_family` 自动生成。考题：《滴天髓阐微》任铁樵评语里写明某步大运丧父、丧母、父母双亡或丁艰的命例，"
        f"人工核对、程序逐条查原文摘句。考题 {len(rows)} 道：发现集（单号）{len(disc)}、验证集（双号）{len(val)}。明细见 `cases/bazi_parent_labels.jsonl`。",
        "> 任务：把命盘的各步大运按「父母受伤」程度排序，看排第一的是不是原书那步运。**研究用，不输出真实个体的父母寿命或死亡结论。**",
        "",
        "## 成绩",
        "",
        "| 方法 | 发现集 排第一命中 | 验证集 排第一命中 | 全部 排第一命中 | 全部 MRR |",
        "|---|---|---|---|---|",
    ]
    for name, (d, v, a) in res.items():
        lines.append(f"| {name} | {_pct(d['top1'])} | {_pct(v['top1'])} | {_pct(a['top1'])} | {a['mrr']:.2f} |")
    lines += [
        "",
        "MRR = 原书那步运排第几名的倒数的平均（排第一 = 1，第二 = 0.5……）。",
        "",
        f"发现集调出的权重：{w}（默认全为 1）。"
        + ("**建议启用**。" if enable else "**不启用**：考题不到 15 道（AGENTS.md 第 2 节门槛），或验证集没有同时赢过默认规则和基准。"),
        "",
        "## 规则",
        "",
        "| 编号 | 规则 | 出处 |",
        "|---|---|---|",
        "| F1 | 运干、运支本气为比肩劫财 → 克偏财（父） | 渊海子平·论大运「甲乙得寅卯运，名曰劫财败财，主克父母」；FAM-P03 |",
        "| F2 | 运干、运支本气为正偏财 → 坏正印（母） | 渊海子平·伤官说「财多身弱，克父母」；FAM-P03 |",
        "| F3 | 运支冲年支或月支 | 渊海子平·六亲总篇「年为祖上，月为父母伯叔兄弟门户」 |",
        "| F4 | 运为忌神（八字模型 V0.3 用神论运分为负） | 滴天髓阐微·任氏论父母（FAM-P02） |",
        "",
        "丧父只算 F1，丧母只算 F2，父母双亡或丁艰两项都算；F3、F4 都算。同分时早的运排前。",
        "",
        "## 逐题",
        "",
        "| 命例 | 集 | 四柱 | 谁 | 原书的运 | 规则排序（前三） | 原书摘句 |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        order = rank(r)
        pos = min(order.index(g) for g in r["yun"]) + 1
        lines.append(f"| {r['id']} | {r['split']} | {r['bazi']} | {r['who']} | {'、'.join(r['yun'])}（规则排第 {pos}） "
                     f"| {' '.join(order[:3])} | {r['evidence']} |")
    lines += [
        "",
        "## 没出题的",
        "- BZ0113「丁运外艰」：大运表（乙丑起）里没有丁运，对不上，不出题。",
        "- BZ0212「幼年丧父」、BZ0058「父母早亡」：没说哪步运。",
        "- 「刑丧」「刑丧破耗」不分父母、妻、子，不出题。",
        "",
        "## 结论（如实）",
        "- 考题只有 " + str(len(rows)) + " 道，一两题的差别就能让百分比跳 10 个点以上，任何结果都不能当成规则有效的证据。",
        "- 下一步要的是更多写明「哪步运丧父 / 丧母」的命例（《三命通会》《子平真诠评注》命例、地方志人物传等），不是调参。",
        "",
        "> 传统术数，仅供学习研究，不作人生、医疗、投资决策依据。",
    ]
    (ROOT / "docs/模型成绩单-父母.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for name, (d, v, a) in res.items():
        print(f"{name}: 发现 {_pct(d['top1'])} 验证 {_pct(v['top1'])} 全部 {_pct(a['top1'])} MRR {a['mrr']:.2f}")
    print("调出权重", w, "启用" if enable else "不启用")


if __name__ == "__main__":
    main()
