"""古法（李虚中）：六十甲子各柱的性情与喜忌，照《李虚中命书》卷上原文。

唐宋古法以年柱（禄命）为主、日柱为辅，按纳音五行看一柱的「体」和所喜所忌；
这里只把原文按柱查出来，放进多方法报告作参考，不打分、不参与其他方法，未经考试验证。
数据：knowledge/lixuzhong_60jiazi.json（四库本，Kanseki Repository，CC BY-SA 4.0）。
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "knowledge" / "lixuzhong_60jiazi.json"


@lru_cache(maxsize=1)
def table() -> dict:
    d = json.loads(DATA.read_text(encoding="utf-8"))
    return {x["jiazi"]: x for x in d["items"]}


def lookup(jz: str) -> dict | None:
    return table().get(jz)


def analyze(pillars) -> list:
    pillars = [p if isinstance(p, str) else "".join(p) for p in pillars]
    out = []
    for role, jz in (("年柱（禄命）", pillars[0]), ("日柱", pillars[2])):
        x = lookup(jz)
        if x:
            out.append({"位置": role, "柱": jz, "名": x["name"], "原文": x["text"], "注": x["note"],
                        "出处": f"李虚中命书卷上第 {x['line']} 行"})
    return out


def report(pillars) -> str:
    L = ["## 古法（李虚中·六十甲子）"]
    for x in analyze(pillars):
        note = f"（注：{x['注']}）" if x["注"] else ""
        L.append(f"- {x['位置']} {x['柱']}「{x['名']}」：{x['原文']}{note}〔{x['出处']}〕")
    L.append("- 说明：唐宋古法以年柱为主，原文照录、未经验证，只作参考。")
    return "\n".join(L)
