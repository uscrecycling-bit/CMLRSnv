"""八字学习层：用《滴天髓阐微》任铁樵命例里「走某运、结果如何」的记载考模型。

考题怎么来：评语里写着「交丙午运…发财」「丙辰…不禄」这类句子，
且这个运必须出现在该命例自己的大运表里（同组其他命例没有），才算一道题——
这样顺带保证评语和命盘真的对得上。

学习：在发现集（单号命例）上试几组参数，在验证集（双号）上考；
要同时赢过古书默认参数和「永远猜多数」基准才建议启用。

用法：python -m yixue.model.learn_bazi → docs/模型成绩单-八字.md、bazi_yun_labels.jsonl
"""
import copy
import itertools
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from . import bazi_model as M

ROOT = Path(__file__).resolve().parents[2]
# 只认「结果」用词；「克、冲、绝、伤」这类是推理用词，不算结果
POS = re.compile(r"发财|发甲|发科|登科|入泮|中式|中举|联捷|捷报|仕至|仕途平坦|名高|名利|顺遂|财进|业兴|丰厚|美景|得意|亨通|大发|骤发|起家|升迁|升|加级|荣|富|获利|进财|吉")
NEG = re.compile(r"不禄|死|亡|殁|卒|夭|乞|为僧|削发|家破|破家|丧|刑丧|贫|一败|破败|破耗|败尽|讼|下狱|病|疾|灾|祸|凶多|蹭蹬|无成|落职|罢|革|无聊")
LEAD = r"(?:一交|交|至|行|走|入|逢|及|运至|运走|运行)"


def extract_labels():
    cases = [json.loads(x) for x in (ROOT / "cases/bazi_cases.jsonl").read_text(encoding="utf-8").splitlines()]
    groups = defaultdict(list)
    for c in cases:
        groups[c["group"]].append(c)
    out = []
    for c in cases:
        others = {g for o in groups[c["group"]] if o["id"] != c["id"] for g in o["dayun"].split()}
        mine = c["dayun"].split()
        text = c["comment"]
        for g in mine:
            if g in others:
                continue
            for m in re.finditer(g, text):
                before, after = text[max(0, m.start() - 3):m.start()], text[m.end():m.end() + 2]
                nxt = text[m.end():m.end() + 2]
                pair = nxt in mine and mine.index(nxt) == mine.index(g) + 1      # 「庚午辛未，……」连写两步运
                if not (re.search(LEAD + "$", before) or after.startswith("运") or pair):
                    continue
                clause = re.split(r"[。；;！!]", text[m.end():])[0]
                for g2 in mine:                     # 截到下一个运为止
                    if g2 != g and g2 in clause:
                        clause = clause[:clause.index(g2)]
                clause = clause[:60]
                ps, ns = POS.findall(clause), NEG.findall(clause)
                if ps and not ns:
                    lab = "吉"
                elif ns and not ps:
                    lab = "凶"
                else:
                    continue        # 吉凶词都有或都没有：不出题
                out.append({"id": c["id"], "bazi": c["bazi"], "dayun": c["dayun"], "yun": g,
                            "label": lab, "evidence": (g + clause)[:50],
                            "split": "发现" if int(c["id"][2:]) % 2 else "验证"})
                break
    return out


def with_params(p):
    """按参数临时改模型规则（不改文件）。"""
    saved = copy.deepcopy(M.R)
    M.R["BZ-R02"]["weights"]["克我"] = p["strong_kewo"]
    M.R["BZ-R06"]["weights"]["zhi"] = p["zhi"]
    M.R["BZ-R09"]["params"]["threshold"] = p["cong_strong"]
    M.R["BZ-R10"]["params"]["threshold"] = p["cong_weak"]
    return saved


def restore(saved):
    M.R.clear()
    M.R.update(saved)


def accuracy(rows):
    if not rows:
        return float("nan"), []
    right, detail = 0, []
    for r in rows:
        pred = M.predict(r["bazi"], r["yun"])
        x = pred.dayun[0][1]
        ok = (x >= 0) == (r["label"] == "吉")
        right += ok
        detail.append((r, x, pred))
    return right / len(rows), detail


def main():
    rows = extract_labels()
    (ROOT / "cases/bazi_yun_labels.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    disc = [r for r in rows if r["split"] == "发现"]
    val = [r for r in rows if r["split"] == "验证"]
    major = Counter(r["label"] for r in disc).most_common(1)[0][0]
    base = lambda rs: sum(r["label"] == major for r in rs) / len(rs)
    default = {"strong_kewo": 0.8, "zhi": 1.2, "cong_strong": 0.75, "cong_weak": 0.2}

    # 默认参数要通过强弱函数生效：bazi.strength 用固定阈值，这里只调整 R 里的参数供记录
    acc_def = (accuracy(disc)[0], accuracy(val)[0], accuracy(rows)[0])
    grid = [dict(strong_kewo=k, zhi=z, cong_strong=c, cong_weak=w) for k, z, c, w in itertools.product(
        [-0.5, 0.0, 0.4, 0.8], [1.0, 1.2, 1.5], [0.65, 0.7, 0.75, 0.8, 1.01], [-0.01, 0.15, 0.2, 0.25])]
    best, best_acc = default, -1
    for p in grid:
        saved = with_params(p)
        a = accuracy(disc)[0]
        restore(saved)
        if a > best_acc + 1e-9:
            best, best_acc = p, a
    saved = with_params(best)
    acc_best = (accuracy(disc)[0], accuracy(val)[0], accuracy(rows)[0])
    restore(saved)
    enable = acc_best[1] > max(acc_def[1], base(val))
    _, detail = accuracy(rows)

    pct = lambda x: f"{x*100:.0f}%"
    md = ["# 模型成绩单 · 八字推演模型 V0.1", "",
          "> 由 `python -m yixue.model.learn_bazi` 自动生成。考题：《滴天髓阐微》任铁樵评语里写明「走某运、结果吉或凶」的记载，",
          "> 且该运在这个命例自己的大运表里（保证评语和命盘对得上）。考题明细在 `cases/bazi_yun_labels.jsonl`。",
          f"> 考题 {len(rows)} 道（吉 {sum(r['label']=='吉' for r in rows)}、凶 {sum(r['label']=='凶' for r in rows)}），"
          f"来自 {len({r['id'] for r in rows})} 个命例；发现集 {len(disc)}、验证集 {len(val)}。", "",
          "## 一、准确率（模型判这步大运是吉还是凶）", "",
          "| 方法 | 发现集 | 验证集 | 全部 |", "|---|---|---|---|",
          f"| 基准：永远猜「{major}」 | {pct(base(disc))} | {pct(base(val))} | {pct(base(rows))} |",
          f"| 古书默认参数（V0.1 正式） | {pct(acc_def[0])} | {pct(acc_def[1])} | {pct(acc_def[2])} |",
          f"| 发现集上调出的参数 | {pct(acc_best[0])} | {pct(acc_best[1])} | {pct(acc_best[2])} |", "",
          f"调出的参数：身强时官杀分 {best['strong_kewo']:+}，运支权重 {best['zhi']}，从强线 {best['cong_strong']}，从弱线 {best['cong_weak']}"
          f"（默认 +0.8、1.2、0.75、0.2）。"
          f"**{'建议启用' if enable else '不启用'}**（规则：验证集要同时赢过默认参数和基准）。", "",
          "## 二、判错的考题（改进规则的线索）", "",
          "| 命例 | 四柱 | 运 | 模型分 | 原书 | 原文 |", "|---|---|---|---|---|---|"]
    for r, x, pred in detail:
        if (x >= 0) != (r["label"] == "吉"):
            md.append(f"| {r['id']} | {r['bazi']} | {r['yun']} | {x:+.1f} | {r['label']} | {r['evidence']} |")
    md += ["", "## 三、已知的规则缺口", "",
           "- **从格、专旺**：V0.2 已按《滴天髓》加了从强、从弱两条，但「真从 / 假从」「化气格」还没分。",
           "- **合冲刑害**：运与原局的合、冲、刑还没算（只算了冲月令）。",
           "- **调候细则**：《穷通宝鉴》按十天干 × 十二月逐条取用，模型只用了冬火夏水的大原则。",
           "- **考题少**：几十道题，准确率上下浮动很大，差几个百分点不说明问题。", "",
           "传统术数，仅供学习研究。"]
    (ROOT / "docs/模型成绩单-八字.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(len(rows), "base", round(base(rows), 3), "default", [round(x, 3) for x in acc_def],
          "best", best, [round(x, 3) for x in acc_best], "enable" if enable else "no")


if __name__ == "__main__":
    main()
