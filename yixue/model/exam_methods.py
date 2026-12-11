"""每日方法考试 + 规则证据学习（2026-12-11 用户批准：「1」免费版自动学习）。

做三件事，每天由自主运行的 methods 阶段调用：
1. 方法考试：多方法报告里每一种方法（扶抑、调候、格局、病药、从格通关、盲派、李虚中、玉照、纳音上下）
   分别答「贵贱题」和「大运吉凶题」，只用 train + dev（封存集不碰）；成绩写进 reports/methods/history.csv，看趋势。
2. 规则证据：把每张命盘命中的规则（格局成败忌救、病药有无、从格、盲派各条、玉照条文、神煞……）列成特征，
   **只在 train 上**算「命中这条规则的人，贫贱 / 凶的比例和全体差多少」（拉普拉斯平滑的对数优势），
   再拿 dev 检验：用 train 学到的权重给 dev 打分，看能不能把贫贱 / 凶排在前面（AUC，0.5 = 随机）。
3. 结果写 knowledge/rule_evidence.json 和 docs/规则证据.md；多方法报告读它，给命中的规则标上考试证据。
原则：不投票、不替人下结论；证据只说明「这条规则在古书命例上有没有分辨力」。新书入库 → 新命例 → 证据每天自动更新。
用法：python -m yixue.model.exam_methods
"""
from __future__ import annotations

import csv
import json
import math
import os
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVID = ROOT / "knowledge" / "rule_evidence.json"
POS = ("吉", "喜", "带药", "得", "开", "生药")
NEG = ("凶", "忌", "添病", "助病", "伤药", "不见")


def _splits():
    try:
        return json.loads((ROOT / "datasets/splits-v1.json").read_text(encoding="utf-8"))["cases"]
    except FileNotFoundError:
        return {}


def _rows(name):
    p = ROOT / "cases" / name
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def features(bz: str) -> list:
    """一张命盘命中的规则（字符串 id）。"""
    from . import geju_zp as GZ, bingyao as BY, congge as CG, mangpai as MP, gufa as GF
    from .. import shensha as SS
    p = bz.split()
    f = []
    gz = GZ.analyze(p)
    f += [f"格局·{gz['格局']}"]
    f += [f"格局{x['类']}·{x['原文'][:16]}" for x in gz["逐条核对"] if x["本盘"] == "成立"]
    by = BY.analyze(p)
    f.append("病药·原局有药" if any(y["原局位置"] for y in by["药"]) else "病药·原局无药")
    f.append(f"从格·{CG.cong(p)['判断']}")
    if CG.tongguan(p).get("相战"):
        f.append("通关·有相战")
    mp = MP.analyze(p)
    f += [f"盲派·{k['宾主']}位{k['库']}{'开' if k['开'] else '闭'}" for k in mp["墓库"]]
    f += [f"盲派·{k}" for k in ("从宾拿财", "主位做功") if mp[k]]
    f.append(f"盲派·{mp['党势']['判断']}")
    f += [f"玉照·第{h['行']}行" for h in GF.yuzhao(p)]
    f += [f"神煞·{x['name']}" for x in SS.find([(g[0], g[1]) for g in p])]
    return sorted(set(f))


def _auc(scores, ys):
    pos = [s for s, y in zip(scores, ys) if y]
    neg = [s for s, y in zip(scores, ys) if not y]
    if not pos or not neg:
        return float("nan")
    win = sum((a > b) + 0.5 * (a == b) for a in pos for b in neg)
    return win / (len(pos) * len(neg))


def learn(task_rows, bad_label):
    """train 上学权重、dev 上验证。task_rows: [{bazi, label, split}]。"""
    tr = [r for r in task_rows if r["split"] == "train"]
    dv = [r for r in task_rows if r["split"] == "dev"]
    for r in tr + dv:
        r["_f"] = features(r["bazi"])
    base = (sum(r["label"] == bad_label for r in tr) + 1) / (len(tr) + 2)
    cnt = defaultdict(lambda: [0, 0])
    for r in tr:
        for k in r["_f"]:
            cnt[k][0] += 1
            cnt[k][1] += r["label"] == bad_label
    lo = lambda p: math.log(p / (1 - p))
    w = {}
    for k, (n, b) in cnt.items():
        if n >= 3:
            rate = (b + 2 * base) / (n + 2)  # 向全体比例收缩
            w[k] = {"n": n, "坏结局": b, "比例": round(b / n, 3), "全体": round(base, 3), "权重": round(lo(rate) - lo(base), 3)}
    score = lambda r: sum(w[k]["权重"] for k in r["_f"] if k in w)
    auc = _auc([score(r) for r in dv], [r["label"] == bad_label for r in dv])
    return {"train": len(tr), "dev": len(dv), "dev坏结局": sum(r["label"] == bad_label for r in dv), "全体坏结局比例": round(base, 3), "dev_AUC": round(auc, 3) if auc == auc else None,
            "规则": dict(sorted(w.items(), key=lambda kv: -abs(kv[1]["权重"])))}


def _yun_answer(text: str) -> str:
    p, n = sum(text.count(k) for k in POS), sum(text.count(k) for k in NEG)
    return "吉" if p > n else ("凶" if n > p else "不定")


def method_exam(sp) -> dict:
    from . import exam_guijian as E
    from . import multi as MU
    res = {}
    gj = E.run()["rows"]
    gj = [r for r in gj if r["split"] in ("train", "dev")]
    for k in ("格局", "病药", "李虚中", "玉照", "纳音上下", "基准"):
        s = E.score(gj, k)
        res[f"贵贱·{k}"] = {"n": s["n"], "作答": s["作答"], "准确率": s["准确率"], "判贫贱精确率": s["判贫贱的精确率"],
                          "基础比例": s["贫贱题数"] / s["n"] if s["n"] else float("nan")}
    yun = [dict(r, split=sp.get(r["id"], {}).get("split", "未划分")) for r in _rows("bazi_yun_labels.jsonl")]
    yun = [r for r in yun if r["split"] in ("train", "dev")]
    ans = defaultdict(list)
    for r in yun:
        p = r["bazi"].split()
        fy, th = MU.fuyi(p), MU.TH.analyze(p)
        gz = MU.GZ.analyze(p)
        v = MU.yun_views(p, r["yun"], fy, th, gz)
        for k in ("扶抑", "调候", "格局", "病药", "从格通关", "盲派"):
            ans[k].append((_yun_answer(v[k]), r["label"]))
    for k, xs in ans.items():
        dec = [(a, y) for a, y in xs if a != "不定"]
        res[f"大运·{k}"] = {"n": len(xs), "作答": len(dec),
                          "准确率": sum(a == y for a, y in dec) / len(dec) if dec else float("nan")}
    return res


def run():
    from . import exam_guijian as E
    sp = _splits()
    exam = method_exam(sp)
    gj = [dict(r, split=sp.get(r["id"], {}).get("split", "未划分")) for r in E.extract()]
    yun = [dict(r, split=sp.get(r["id"], {}).get("split", "未划分")) for r in _rows("bazi_yun_labels.jsonl")]
    ev = {"说明": "train 上学、dev 上验；权重 = 命中该规则者坏结局对数优势 − 全体（收缩后）。正 = 更偏坏结局。只作研究证据。",
          "贵贱": learn(gj, "贫贱"), "大运": learn(yun, "凶")}
    EVID.write_text(json.dumps(ev, ensure_ascii=False, indent=1), encoding="utf-8")
    day = os.environ.get("CMLRS_DAY", "")
    if not day:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        day = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
    hist = ROOT / "reports" / "methods" / "history.csv"
    hist.parent.mkdir(parents=True, exist_ok=True)
    old = list(csv.reader(hist.open(encoding="utf-8"))) if hist.exists() else [["日期", "项目", "题数", "作答", "准确率", "判贫贱精确率"]]
    old = [old[0]] + [r for r in old[1:] if r[0] != day]
    for k, v in exam.items():
        old.append([day, k, v["n"], v["作答"], _f(v["准确率"]), _f(v.get("判贫贱精确率"))])
    old += [[day, f"规则证据·{t}·dev_AUC", ev[t]["dev"], ev[t]["train"], _f(ev[t]["dev_AUC"]), ""] for t in ("贵贱", "大运")]
    with hist.open("w", encoding="utf-8", newline="") as fo:
        csv.writer(fo).writerows(old)
    _doc(day, exam, ev)
    return exam, ev


def _f(x):
    return "" if x is None or x != x else f"{x:.3f}"


def _pct(x):
    return "—" if x is None or x != x else f"{x:.0%}"


def _doc(day, exam, ev):
    L = [f"# 规则证据与方法每日考试（{day}，自动生成）", "",
         "只用 train + dev，封存集不碰。权重在 train 上学，dev 上验证；AUC 0.5 = 随机，越高越能把坏结局排在前面。", "",
         "## 方法成绩", "", "| 项目 | 题数 | 作答 | 准确率 | 判贫贱精确率（基础比例） |", "|---|---|---|---|---|"]
    for k, v in exam.items():
        extra = f"{_pct(v.get('判贫贱精确率'))}（{_pct(v.get('基础比例'))}）" if "基础比例" in v else ""
        L.append(f"| {k} | {v['n']} | {v['作答']} | {_pct(v['准确率'])} | {extra} |")
    for t, bad in (("贵贱", "贫贱"), ("大运", "凶")):
        e = ev[t]
        L += ["", f"## 规则证据：{t}（train {e['train']} 题学，dev {e['dev']} 题验，其中{bad} {e['dev坏结局']} 题；dev AUC {e['dev_AUC']}）", "",
              *(["**dev 里" + bad + "不到 10 题，AUC 不可信，只看趋势。**", ""] if e["dev坏结局"] < 10 else []),
              f"全体{bad}比例 {_pct(e['全体坏结局比例'])}。下表是 train 上偏离最多的 15 条（命中 ≥3 次）。", "",
              f"| 规则 | 命中 | 其中{bad} | 比例 | 权重 |", "|---|---|---|---|---|"]
        for k, v in list(e["规则"].items())[:15]:
            L.append(f"| {k} | {v['n']} | {v['坏结局']} | {_pct(v['比例'])} | {v['权重']:+.2f} |")
    L += ["", "_题少时权重很不稳定；只作研究证据，不对真人下结论。_"]
    (ROOT / "docs/规则证据.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def evidence_for(bz: str, top=8) -> list:
    """多方法报告用：本盘命中且有证据的规则。"""
    if not EVID.exists():
        return []
    ev = json.loads(EVID.read_text(encoding="utf-8"))
    f = set(features(bz))
    out = []
    for t, bad in (("贵贱", "贫贱"), ("大运", "凶")):
        for k, v in ev[t]["规则"].items():
            if k in f and abs(v["权重"]) >= 0.2:
                out.append(f"{t}题：「{k}」train 命中 {v['n']} 次，{bad} {v['比例']:.0%}（全体 {v['全体']:.0%}）")
    return out[:top]


def main():
    exam, ev = run()
    print((ROOT / "docs/规则证据.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
