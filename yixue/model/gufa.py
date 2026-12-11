"""古法（李虚中、玉照定真经）：六十甲子各柱的性情与喜忌，照《李虚中命书》卷上原文。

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
    yz = yuzhao(pillars)
    if yz:
        L.append("- 玉照定真经：")
        L += [f"  - 「{x['条文']}」：{x['大意']}〔玉照定真经第 {x['行']} 行〕" for x in yz]
    L.append("- 说明：唐宋古法以年柱为主，原文照录、未经验证，只作参考。")
    return "\n".join(L)


# ---- 玉照定真经：可以直接从四柱干支查到的条文（经文原句 + 行号；注里的解释用自己的话概括） ----
YZ_DATA = Path(__file__).resolve().parents[2] / "knowledge" / "yuzhao_jing.json"
LIUHE_XING = {frozenset("丑戌"), frozenset("丑未"), frozenset("戌未")}


KEY = {371: "壬來朝甲", 359: "乙庚旺方", 362: "甲巳同交", 265: "辰多"}


def _yz_line(n: int) -> str:
    for x in json.loads(YZ_DATA.read_text(encoding="utf-8"))["items"]:
        if x["line"] == n and "exclude" not in x and KEY.get(n, "") in x["text"]:
            return x["text"]
    raise KeyError(n)


def yuzhao(pillars) -> list:
    """返回命中的条文：[{条文, 行, 大意, 类}]。只收职业、官讼、六亲和疾病旧说；性与横死类不收。"""
    p = [x if isinstance(x, str) else "".join(x) for x in pillars]
    gans, zhis = [x[0] for x in p], [x[1] for x in p]
    G, Z = set(gans), set(zhis)
    hits = []

    def add(line, meaning, kind):
        hits.append({"条文": _yz_line(line), "行": line, "大意": meaning, "类": kind})

    if {"辰", "戌"} <= Z:
        add(71, "辰戌（魁罡）同见：旧说多与公门、刑狱、争讼打交道", "职业/官讼")
    if zhis.count("辰") >= 2:
        add(265, "辰多：旧说易有争讼、官非", "官讼")
    if (Z & {"寅", "申"}) and (G & {"庚", "甲"}):
        add(77, "寅申见庚甲：旧说为奔走道路的商人或吏员", "职业")
    if (Z & {"子", "午"}) and (G & {"庚", "甲"}):
        add(79, "子午见庚甲：旧说离乡在外立业", "职业")
    if "壬" in G and "甲" in G:
        add(371, "壬来生甲：旧说有真官、得贵", "六亲")
    if {"甲", "己"} <= G:
        add(362, "甲己相合：旧说为人守信", "性情")
    if {"乙", "庚"} <= G:
        add(359, "乙庚相合：旧说在外有声名", "性情")
    if {"戊", "癸"} <= G:
        add(360, "戊癸相合：旧说多礼", "性情")
    if {"子", "卯"} <= Z:
        add(383, "子卯相刑：旧说家中礼数欠缺", "六亲")
    if any(pair <= Z for pair in LIUHE_XING) and "丑" in Z:
        add(384, "丑与戌、未相刑：旧说四肢旧患难愈（传统说法，不是医疗意见）", "疾病")
    if {"辰", "卯"} <= Z:
        add(386, "辰卯相加：旧说防刑狱与腰脚之患", "官讼")
    if {"寅", "巳"} <= Z:
        add(387, "寅巳相加：旧说为子孙忧心", "六亲")
    days = {p[2], p[3]}
    for pair, line, mean in ((("庚午", "辛巳"), 112, "日时见庚午、辛巳：旧说心血之病"),
                             (("甲申", "乙酉"), 113, "日时见甲申、乙酉：旧说肝经之病"),
                             (("辛卯", "庚寅"), 115, "日时见辛卯、庚寅：旧说筋骨劳损")):
        if days & set(pair):
            add(line, mean + "（传统说法，不是医疗意见）", "疾病")
    if {"己卯", "己酉"} <= set(p):
        add(116, "己卯、己酉同见：旧说腰脚沉滞（传统说法，不是医疗意见）", "疾病")
    if {"申", "巳"} <= Z:
        add(118, "申巳同见：旧说遇刑则臂膀有患（传统说法，不是医疗意见）", "疾病")
    return hits
