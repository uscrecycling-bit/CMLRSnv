"""紫微斗数·富贵贫贱（2026-12-16 用户「研究这些书籍」）。

依《紫微斗数全书》：
- 〈定富贵贫贱十等论〉（books/紫微斗数全书.md 第 1229 行起）：十类各列一组星，「三方四正守照拱冲」即主其事。
- 〈论诸星同垣各司所宜〉各星的庙旺陷（第 3939–4381 行），程序启动时从原文解析，不手抄。
- 〈十二宫诸星得地合格诀〉〈失陷破格诀〉（第 1251、1277 行）：命宫所在宫位的原句，照录作参考。

本模块只做三件事：查三方四正有哪些吉凶星、命宫主星庙旺还是落陷、按十等论列出命中的类别；
「富贵分 − 贫贱分」给出 贵富 / 贫贱 / 不定，供考试用。未经验证，只作参考。
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from ..common import ZHI
from .. import ziwei as Z

BOOK = Path(__file__).resolve().parents[2] / "books" / "紫微斗数全书.md"
SRC = "紫微斗数全书·定富贵贫贱十等论（第 1229 行起）；庙旺陷见〈论诸星同垣各司所宜〉（第 3939–4381 行）"

# 十等论：类别 → (原文所列星, 原文条件的简述)。化禄与禄存都算「禄」。
SHIDENG = {
    "福寿": (["天同", "天梁", "紫微", "武曲", "破军", "贪狼"], "坐命庙旺"),
    "聪明": (["文昌", "文曲", "天相", "天府", "武曲", "破军", "左辅", "右弼"], "三合拱照"),
    "威勇": (["武曲", "文昌", "擎羊", "七杀"], "坐命，三方得权禄，紫府左右拱照"),
    "文职": (["文昌", "文曲", "左辅", "右弼", "天魁", "天钺"], "坐命旺宫，三方四正科权禄"),
    "武职": (["武曲", "七杀"], "坐命庙旺，加权禄、魁钺"),
    "刑名": (["擎羊", "陀罗", "火星", "铃星", "武曲", "破军"], "三方四正无凶不陷"),
    "富贵": (["紫微", "天府", "天相", "禄", "化权", "化科", "太阴", "太阳", "文昌", "文曲", "左辅", "右弼", "天魁", "天钺"],
           "守照拱冲"),
    "贫贱": (["擎羊", "陀罗", "廉贞", "七杀", "武曲", "破军", "天空", "地劫", "化忌"], "守照拱冲，诸凶并犯陷地"),
    "疾夭": (["贪狼", "廉贞", "擎羊", "陀罗", "天空", "地劫", "火星", "铃星", "化忌"], "三方守照"),
    "僧道": (["天机", "天梁", "七杀", "破军", "天空", "地劫"], "并犯帝座紫微，或耗杀加临"),
}
PAT = re.compile(r"^(\S{2}) (庙\S+)( 旺\S+)?( (?:地|利|平)\S+)?( 陷\S+| 无\S*陷)?\s*$")


@lru_cache(maxsize=1)
def brightness() -> dict:
    """{星: {地支序号: 庙/旺/地/利/平/陷}}，从全书原文解析（贪狠 = 贪狼）。"""
    out = {}
    for line in BOOK.read_text(encoding="utf-8").split("\n")[3930:4400]:
        m = PAT.match(line.strip())
        if not m:
            continue
        star = m.group(1).replace("贪狠", "贪狼")
        table = {}
        for part in m.groups()[1:]:
            if not part or "无" in part:
                continue
            part = part.strip()
            for ch in part[1:]:
                if ch in ZHI:
                    table[ZHI.index(ch)] = part[0]
        out[star] = table
    return out


def sanfang(c: Z.Chart) -> list:
    """命宫三方四正：命、财帛（命后八位，三合）、官禄（三合）、迁移（对宫）。"""
    m = c.ming
    return [m, (m + 4) % 12, (m + 8) % 12, (m + 6) % 12]


def _labels(c: Z.Chart, b: int) -> set:
    s = set(c.stars[b])
    for star, hua in c.sihua.items():
        if star in c.stars[b]:
            s.add(hua)
    if "化禄" in s or "禄存" in s:
        s.add("禄")
    return s


def analyze(c: Z.Chart) -> dict:
    br = brightness()
    pos = sanfang(c)
    seen = set().union(*(_labels(c, b) for b in pos))
    ming_main = [x for x in c.stars[c.ming] if x in Z.MAIN]
    ming_br = {x: br.get(x, {}).get(c.ming, "平") for x in ming_main}
    hits = {k: sorted(set(v) & seen) for k, (v, _) in SHIDENG.items()}
    good = len(hits["富贵"]) + sum(v in "庙旺" for v in ming_br.values())
    bad = len(hits["贫贱"]) + sum(v == "陷" for v in ming_br.values())
    xian = [x for b in pos for x in c.stars[b] if br.get(x, {}).get(b) == "陷"]
    if xian and hits["贫贱"]:
        bad += 1  # 「诸凶并犯陷地」：三方四正有凶星，又有星落陷
    verdict = "贵富" if good - bad >= 3 else ("贫贱" if bad - good >= 2 else "不定")
    return {"三方四正": [ZHI[b] for b in pos], "命宫主星": ming_br, "命中": hits, "落陷": xian,
            "富贵分": good, "贫贱分": bad, "判断": verdict, "出处": SRC}


def answer(c: Z.Chart) -> str:
    return analyze(c)["判断"]


def report(c: Z.Chart) -> str:
    a = analyze(c)
    L = ["## 富贵贫贱（紫微斗数全书·十等论）",
         f"- 三方四正：{'、'.join(a['三方四正'])}；命宫主星：{'、'.join(f'{k}（{v}）' for k, v in a['命宫主星'].items()) or '空宫'}"]
    for k, v in a["命中"].items():
        if v:
            L.append(f"- {k}论：{'、'.join(v)}（原文条件：{SHIDENG[k][1]}）")
    if a["落陷"]:
        L.append(f"- 三方四正落陷的星：{'、'.join(a['落陷'])}")
    L.append(f"- 富贵分 {a['富贵分']}，贫贱分 {a['贫贱分']} → **{a['判断']}**（未经验证，只作参考）")
    L.append(f"- 出处：{a['出处']}")
    return "\n".join(L)
