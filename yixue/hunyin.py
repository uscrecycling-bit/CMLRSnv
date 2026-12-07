"""婚期与子女应期：逐年给出「婚动指数」「子女指数」及依据。

取法（出处）：
- 男命以财为妻、官杀为子；女命以官杀为夫、食伤为子（渊海子平·论妻妾、论子息；子平真诠·论妻子）
- 日支为夫妻宫，时柱为子女宫（滴天髓阐微·夫妻、子女）
- 应期：流年或大运引出配偶星 / 子女星，或合、冲夫妻宫 / 子女宫；逢红鸾、天喜、桃花（三命通会·卷六·红鸾天印；卷二·论咸池）
传统术数，仅供学习研究；本模块还没有用案例检验。
"""
from dataclasses import dataclass, field

from .common import ZHI, gan_wuxing, load, relation, zhi_wuxing
from .liunian import CHONG, LIUHE, SANHE, year_gz

SOURCE_STAR = "渊海子平·论妻妾、论子息；子平真诠·论妻子"
SOURCE_PALACE = "滴天髓阐微·夫妻、子女"
SOURCE_SS = "三命通会·卷六·红鸾天印；卷二·论咸池"


@dataclass
class YearSign:
    year: int
    gz: str
    age: int
    romance: float = 0.0          # 感情机会：异性缘、有人示好（红鸾、天喜、桃花、合夫妻宫）
    why_r: list = field(default_factory=list)
    marriage: float = 0.0         # 成婚：配偶星有力、夫妻宫动，再扣掉比劫夺财等阻力
    child: float = 0.0
    why_m: list = field(default_factory=list)
    why_c: list = field(default_factory=list)


def _stars(day_gan, gender):
    me = gan_wuxing(day_gan)
    by = lambda rel: next(w for w in "木火土金水" if relation(me, w) == rel)
    if gender == "男":
        return by("我克"), "财星（妻）", by("克我"), "官杀（子女）"
    return by("克我"), "官杀（夫）", by("我生"), "食伤（子女）"


def analyze(pillars, dayun, birth_year, gender="男", ages=(18, 50)):
    dg = pillars[2][0]
    me_wx = gan_wuxing(dg)
    dz, hz, yz = pillars[2][1], pillars[3][1], pillars[0][1]
    canon = {d["name"]: d["canggan"] for d in load("ganzhi")["dizhi"]}
    spouse, spouse_name, kid, kid_name = _stars(dg, gender)
    hong = ZHI[(3 - ZHI.index(yz)) % 12]
    xi = ZHI[(ZHI.index(hong) + 6) % 12]
    tri = next(t for t, _ in SANHE if yz in t)
    tao = {"申子辰": "酉", "寅午戌": "卯", "巳酉丑": "午", "亥卯未": "子"}[tri]
    out = []
    for yr in range(birth_year + ages[0], birth_year + ages[1] + 1):
        gz = year_gz(yr)
        g, z = gz
        Y = YearSign(yr, gz, yr - birth_year)
        cur = [d for d in dayun if d[1] <= yr]
        yun = cur[-1][2] if cur else ""
        # —— 婚动 ——
        if gan_wuxing(g) == spouse:
            Y.marriage += 2
            Y.why_m.append(f"流年天干{g}是{spouse_name}〔{SOURCE_STAR}〕")
        if zhi_wuxing(z) == spouse or gan_wuxing(canon[z][0]) == spouse:
            Y.marriage += 1.5
            Y.why_m.append(f"流年地支{z}是{spouse_name}")
        if frozenset((z, dz)) in LIUHE and z != dz:
            Y.marriage += 2
            Y.why_m.append(f"流年{z}合日支{dz}（夫妻宫被合动）〔{SOURCE_PALACE}〕")
        if CHONG[z] == dz:
            Y.marriage += 1
            Y.why_m.append(f"流年{z}冲日支{dz}（夫妻宫动：结婚或感情变动）")
        if z == hong:
            Y.marriage += 1.5
            Y.why_m.append(f"红鸾年（{z}）〔{SOURCE_SS}〕")
        if z == xi:
            Y.marriage += 1.5
            Y.why_m.append(f"天喜年（{z}）")
        if z == tao:
            Y.marriage += 1
            Y.why_m.append(f"桃花年（{z}）")
        if yun and (gan_wuxing(yun[0]) == spouse or zhi_wuxing(yun[1]) == spouse
                    or frozenset((yun[1], dz)) in LIUHE):
            Y.marriage += 1
            Y.why_m.append(f"大运{yun}引动配偶星或夫妻宫")
        # —— 感情机会（不扣阻力）——
        for cond, pts, why in (
                (z == hong, 2.0, f"红鸾年（{z}）：异性缘到、有人示好〔{SOURCE_SS}〕"),
                (z == xi, 1.5, f"天喜年（{z}）"),
                (z == tao, 1.5, f"桃花年（{z}）〔三命通会·卷二·论咸池〕"),
                (frozenset((z, dz)) in LIUHE and z != dz, 1.0, f"流年{z}合日支{dz}"),
                (gan_wuxing(g) == spouse, 1.0, f"流年天干{g}是{spouse_name}")):
            if cond:
                Y.romance += pts
                Y.why_r.append(why)
        # —— 成婚：三合成财局加分；比劫夺财扣分 ——
        for t, e in SANHE:
            if z in t and dz in t and z != dz and e == spouse:
                Y.marriage += 1.5
                Y.why_m.append(f"流年{z}与日支{dz}会成{t}{e}局（配偶星成局）")
            if yun and yun[1] in t and dz in t and yun[1] != dz and e == spouse:
                Y.marriage += 1.0
                Y.why_m.append(f"大运{yun}与日支{dz}会成{e}局")
        if yun and relation(me_wx, gan_wuxing(yun[0])) == "同":
            Y.marriage -= 2.0
            Y.why_m.append(f"大运{yun}比劫当头，夺财阻婚〔渊海子平·论妻妾：比肩分夺；三命通会·六辛日辛卯时：妻子难为遇比肩〕")
        if relation(me_wx, gan_wuxing(g)) == "同":
            Y.marriage -= 1.0
            Y.why_m.append(f"流年{g}比劫，分夺配偶星")
        # —— 子女 ——
        if gan_wuxing(g) == kid:
            Y.child += 2
            Y.why_c.append(f"流年天干{g}是{kid_name}〔{SOURCE_STAR}〕")
        if zhi_wuxing(z) == kid:
            Y.child += 1.5
            Y.why_c.append(f"流年地支{z}是{kid_name}")
        if frozenset((z, hz)) in LIUHE and z != hz:
            Y.child += 1.5
            Y.why_c.append(f"流年{z}合时支{hz}（子女宫被合动）〔{SOURCE_PALACE}〕")
        if CHONG[z] == hz:
            Y.child += 1
            Y.why_c.append(f"流年{z}冲时支{hz}（子女宫动）")
        if z == xi:
            Y.child += 0.5
            Y.why_c.append("天喜年")
        if yun and (gan_wuxing(yun[0]) == kid or zhi_wuxing(yun[1]) == kid):
            Y.child += 0.5
            Y.why_c.append(f"大运{yun}有{kid_name}")
        out.append(Y)
    return out


def obstacles(pillars):
    """命局里的婚姻阻力（静态），出处见各条。"""
    from .bazi import changsheng
    dg, dz = pillars[2][0], pillars[2][1]
    me = gan_wuxing(dg)
    out = []
    bj = [p for i, p in enumerate(pillars) if i != 2 and gan_wuxing(p[0]) == me]
    if bj:
        out.append(f"比劫透干（{'、'.join(bj)}）分夺配偶星〔渊海子平·论妻妾：比肩分夺〕")
    if pillars[2] in {"丙子", "丁丑", "戊寅", "辛卯", "壬辰", "癸巳", "丙午", "丁未", "戊申", "辛酉", "壬戌", "癸亥"}:
        out.append(f"日柱{pillars[2]}为阴差阳错，婚姻、亲缘易有波折（通行说法）")
    cs = changsheng(dg, dz)
    if cs in ("绝", "死", "墓"):
        out.append(f"日主坐夫妻宫为{cs}地，婚事多迟、多劳心")
    return out


def report(rows, top=6, pillars=None) -> str:
    m = sorted(rows, key=lambda r: -r.marriage)[:top]
    rr = sorted(rows, key=lambda r: -r.romance)[:top]
    c = sorted(rows, key=lambda r: -r.child)[:top]
    lines = []
    if pillars:
        ob = obstacles(pillars)
        if ob:
            lines += ["## 婚姻阻力（命局本身）", ""] + [f"- {x}" for x in ob] + [""]
    lines += ["## 感情机会（有人靠近、异性缘到）", "", "| 年份 | 年龄（周岁） | 指数 | 依据 |", "|---|---|---|---|"]
    for r in sorted(rr, key=lambda r: r.year):
        lines.append(f"| {r.year} {r.gz} | {r.age} | {r.romance:.1f} | {'；'.join(r.why_r)} |")
    lines += ["", "## 成婚（扣除阻力后的成婚指数，💭 传统应期法，未经案例检验）", "",
             "| 年份 | 年龄（周岁） | 指数 | 依据 |", "|---|---|---|---|"]
    for r in sorted(m, key=lambda r: r.year):
        lines.append(f"| {r.year} {r.gz} | {r.age} | {r.marriage:.1f} | {'；'.join(r.why_m)} |")
    lines += ["", "## 子女（子女指数最高的年份）", "", "| 年份 | 年龄（周岁） | 指数 | 依据 |", "|---|---|---|---|"]
    for r in sorted(c, key=lambda r: r.year):
        lines.append(f"| {r.year} {r.gz} | {r.age} | {r.child:.1f} | {'；'.join(r.why_c)} |")
    return "\n".join(lines)
