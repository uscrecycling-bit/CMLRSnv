"""双人传统合盘：仅计算符号关系，不推断前世或现实结局。"""
from itertools import product
from collections import Counter

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
CYCLE = {STEMS[i % 10] + BRANCHES[i % 12] for i in range(60)}
# 传统出处候选：《三命通会》论十干合、论支元六合、论支元三合、
# 论六冲、论六害；章节与版本待独立核对，未启用预测权重。
PAIRS = {
    "天干五合": ("甲己", "乙庚", "丙辛", "丁壬", "戊癸"),
    "地支六合": ("子丑", "寅亥", "卯戌", "辰酉", "巳申", "午未"),
    "地支六冲": ("子午", "丑未", "寅申", "卯酉", "辰戌", "巳亥"),
    "地支六害": ("子未", "丑午", "寅巳", "卯辰", "申亥", "酉戌"),
}
GROUPS = {
    "三合": ("申子辰", "亥卯未", "寅午戌", "巳酉丑"),
    "三会": ("亥子丑", "寅卯辰", "巳午未", "申酉戌"),
}
ELEMENTS = dict(zip(STEMS, "木木火火土土金金水水"))
GENERATES = dict(zip("木火土金水", "火土金水木"))
CONTROLS = dict(zip("木火土金水", "土金水木火"))


def _validate(chart):
    if not isinstance(chart, (tuple, list)) or len(chart) != 4:
        raise ValueError("需要四柱列表")
    if any(not isinstance(p, str) or p not in CYCLE for p in chart):
        raise ValueError("无效干支")
    return tuple(chart)


def compare(a, b):
    """输入四柱（不需要姓名、生日）；返回跨盘证据及明确的未知结论。"""
    a, b = _validate(a), _validate(b)
    hits = []
    for kind, pairs in PAIRS.items():
        pos = 0 if kind == "天干五合" else 1
        for i, j in product(range(4), repeat=2):
            x, y = a[i][pos], b[j][pos]
            for pair in pairs:
                if {x, y} == set(pair):
                    hits.append({"kind": kind, "pattern": pair, "a_index": i,
                                 "b_index": j, "a_symbol": x, "b_symbol": y})
    sa, sb = {p[1] for p in a}, {p[1] for p in b}
    groups = []
    for kind, patterns in GROUPS.items():
        for pattern in patterns:
            s = set(pattern)
            if s <= sa | sb:
                groups.append({"kind": kind, "pattern": pattern,
                               "requires_both": not (s <= sa or s <= sb),
                               "a_symbols": sorted(s & sa), "b_symbols": sorted(s & sb)})
    ea, eb = ELEMENTS[a[2][0]], ELEMENTS[b[2][0]]
    relation = ("同类" if ea == eb else "A生B" if GENERATES[ea] == eb
                else "B生A" if GENERATES[eb] == ea else "A克B"
                if CONTROLS[ea] == eb else "B克A")
    counts = Counter(h["kind"] for h in hits)
    unique = {(h["kind"], h["pattern"]) for h in hits}
    return {
        "version": "0.1-research", "status": "experimental",
        "pair_hits": hits, "pair_counts": dict(counts),
        "distinct_pattern_counts": dict(Counter(k for k, _ in unique)),
        "groups": groups, "day_master_relation": relation,
        "transformation": "not_evaluated",
        "past_life": None, "relationship_prediction": None,
        "notice": "传统术数，仅供学习研究，不作人生、医疗、投资决策依据。",
    }
