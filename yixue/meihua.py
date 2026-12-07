"""梅花易数起卦：时间起卦（年月日时）与数字起卦，含互卦、变卦、体用生克。"""
from dataclasses import dataclass
from lunar_python import Solar

from .common import load, relation, yaoci

XIAN = {b["xiantian"]: b for b in load("bagua")["items"]}


def _gua_by_num(n: int) -> dict:
    n %= 8
    return XIAN[8 if n == 0 else n]


def _trigram(lines) -> dict:
    return next(b for b in load("bagua")["items"] if b["lines"] == list(lines))


def hexagram(lines) -> dict:
    return next(h for h in load("hexagrams")["items"] if h["lines"] == list(lines))


@dataclass
class Gua:
    method: str
    detail: str
    upper: dict
    lower: dict
    moving: int        # 动爻 1-6，自下而上
    ben: dict
    hu: dict
    bian: dict
    ti: dict
    yong: dict


def _build(method, detail, up_n, lo_n, mv_n) -> Gua:
    up, lo = _gua_by_num(up_n), _gua_by_num(lo_n)
    moving = mv_n % 6 or 6
    lines = lo["lines"] + up["lines"]
    hu_lines = lines[1:4] + lines[2:5]
    bian_lines = lines.copy()
    bian_lines[moving - 1] ^= 1
    ti, yong = (up, lo) if moving <= 3 else (lo, up)   # 动爻所在为用，另一卦为体
    return Gua(method, detail, up, lo, moving, hexagram(lines), hexagram(hu_lines),
               hexagram(bian_lines), ti, yong)


def by_time(year, month, day, hour, minute=0) -> Gua:
    """时间起卦：(年支数+农历月+农历日)÷8 取上卦；再加时支数 ÷8 取下卦；总数 ÷6 取动爻。"""
    lunar = Solar.fromYmdHms(year, month, day, hour, minute, 0).getLunar()
    y = lunar.getYearZhiIndex() + 1
    m = abs(lunar.getMonth())
    d = lunar.getDay()
    h = lunar.getTimeZhiIndex() + 1
    detail = (f"农历{lunar.getYearInGanZhi()}年{m}月{d}日{lunar.getTimeZhi()}时："
              f"年支{y}+月{m}+日{d}={y+m+d}，加时支{h}={y+m+d+h}")
    return _build("时间起卦", detail, y + m + d, y + m + d + h, y + m + d + h)


def by_counts(up: int, lo: int, mv: int, detail: str = "") -> Gua:
    """直接给 上卦数、下卦数、动爻数（古籍占例核对用）。"""
    return _build("按数起卦", detail or f"上{up} 下{lo} 动{mv}", up, lo, mv)


def by_numbers(a: int, b: int, hour_zhi: int = 0) -> Gua:
    """数字起卦：第一个数取上卦，第二个数取下卦，(两数和+时支数)÷6 取动爻。"""
    detail = f"上数{a}，下数{b}" + (f"，加时支数{hour_zhi}" if hour_zhi else "")
    return _build("数字起卦", detail, a, b, a + b + hour_zhi)


TIYONG = {"同": ("比和", "吉：事情顺利，彼此同心"),
          "生我": ("用生体", "大吉：有进益、得助力"),
          "我克": ("体克用", "吉：事可成，但要费些力气"),
          "我生": ("体生用", "不利：有耗损、付出多"),
          "克我": ("用克体", "凶：阻力大，事难成")}


def report(g: Gua) -> str:
    rel = relation(g.ti["wuxing"], g.yong["wuxing"])
    name, judge = TIYONG[rel]
    bian_yong_name = g.bian["upper"] if g.moving > 3 else g.bian["lower"]
    bian_yong = next(b for b in load("bagua")["items"] if b["name"] == bian_yong_name)
    bian_rel = relation(g.ti["wuxing"], bian_yong["wuxing"])
    out = [f"## 梅花易数 · {g.method}", f"- {g.detail}",
           f"- 上卦 {g.upper['name']}{g.upper['symbol']}（{g.upper['nature']}），"
           f"下卦 {g.lower['name']}{g.lower['symbol']}（{g.lower['nature']}），动爻 第{g.moving}爻", "",
           "| | 卦 | 卦辞 |", "|---|---|---|",
           f"| 本卦（开始） | {g.ben['symbol']} {g.ben['full_name']} | {g.ben['guaci']} |",
           f"| 互卦（过程） | {g.hu['symbol']} {g.hu['full_name']} | {g.hu['guaci']} |",
           f"| 变卦（结果） | {g.bian['symbol']} {g.bian['full_name']} | {g.bian['guaci']} |", "",
           f"动爻爻辞（{g.ben['full_name']}·{yaoci(g.ben['no'], g.moving)['label']}）：{yaoci(g.ben['no'], g.moving)['text']}"
           + (f"　象曰：{yaoci(g.ben['no'], g.moving)['xiaoxiang']}" if yaoci(g.ben['no'], g.moving)['xiaoxiang'] else ""), "",
           "## 体用断（💭 传统规则）",
           f"- 体卦 {g.ti['name']}（{g.ti['wuxing']}）代表自己，用卦 {g.yong['name']}（{g.yong['wuxing']}）代表所问之事。",
           f"- {name} → {judge}。",
           f"- 变卦后的用卦对体卦：{TIYONG[bian_rel][0]}（看事情最后的走向）。"]
    return "\n".join(out)
