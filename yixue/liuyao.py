"""六爻纳甲排盘：卦名解析、纳甲、八宫、世应、六亲、旬空、动爻与变爻。

规则依《增删卜易》卷一（八宫章、浑天甲子章、六亲歌章、世应章）。
"""
import re
from dataclasses import dataclass, field

from .common import GAN, ZHI, load, relation, zhi_wuxing

BAGUA = {b["name"]: b for b in load("bagua")["items"]}
HEX = load("hexagrams")["items"]
NATURE = {b["nature"]: b["name"] for b in BAGUA.values()}

# 浑天甲子（纳甲）：每卦 内卦三爻、外卦三爻 的地支，自下而上
NAJIA_ZHI = {
    "乾": ("子寅辰", "午申戌"), "坎": ("寅辰午", "申戌子"), "艮": ("辰午申", "戌子寅"),
    "震": ("子寅辰", "午申戌"), "巽": ("丑亥酉", "未巳卯"), "离": ("卯丑亥", "酉未巳"),
    "坤": ("未巳卯", "丑亥酉"), "兑": ("巳卯丑", "亥酉未"),
}
NAJIA_GAN = {"乾": ("甲", "壬"), "坤": ("乙", "癸"), "震": ("庚", "庚"), "巽": ("辛", "辛"),
             "坎": ("戊", "戊"), "离": ("己", "己"), "艮": ("丙", "丙"), "兑": ("丁", "丁")}
LIUQIN = {"同": "兄弟", "生我": "父母", "我生": "子孙", "我克": "妻财", "克我": "官鬼"}
CHONG = {a: b for a, b in [("子", "午"), ("丑", "未"), ("寅", "申"), ("卯", "酉"), ("辰", "戌"), ("巳", "亥")]}
CHONG.update({b: a for a, b in list(CHONG.items())})
HE = {a: b for a, b in [("子", "丑"), ("寅", "亥"), ("卯", "戌"), ("辰", "酉"), ("巳", "申"), ("午", "未")]}
HE.update({b: a for a, b in list(HE.items())})
MU = {"水": "辰", "木": "未", "火": "戌", "金": "丑", "土": "辰"}   # 五行入墓（土随水）
CHANGSHENG = {"木": "亥", "火": "寅", "金": "巳", "水": "申", "土": "申"}


def _palaces():
    """八宫六十四卦：本宫、一世…五世、游魂、归魂。返回 lines -> (宫, 世爻位置)。"""
    table = {}
    for name, b in BAGUA.items():
        lines = b["lines"] + b["lines"]
        seq = [(lines.copy(), 6)]
        cur = lines.copy()
        for k in range(5):                       # 一世到五世：从初爻起依次变
            cur[k] ^= 1
            seq.append((cur.copy(), k + 1))
        you = cur.copy()
        you[3] ^= 1                              # 游魂：四爻变回
        seq.append((you, 4))
        gui = you.copy()
        gui[0:3] = b["lines"]                    # 归魂：内卦变回本宫
        seq.append((gui, 3))
        for ls, shi in seq:
            table[tuple(ls)] = (name, shi)
    assert len(table) == 64
    return table


PALACE = _palaces()


def find_hexagram(name: str) -> dict:
    name = name.strip()
    for h in HEX:
        if name in (h["full_name"], h["name"]):
            return h
    if name in NATURE:                           # “天”“泽” 等指八纯卦
        n = NATURE[name]
        return next(h for h in HEX if h["upper"] == n and h["lower"] == n)
    if len(name) == 2 and all(c in NATURE for c in name):     # “火山” = 上火下山
        return next(h for h in HEX if h["upper"] == NATURE[name[0]] and h["lower"] == NATURE[name[1]])
    for h in sorted(HEX, key=lambda x: -len(x["name"])):     # 按卦名结尾认（原书偶有象名笔误）
        if name.endswith(h["name"]) and len(h["name"]) >= 1 and name[-len(h["name"]):] == h["name"]:
            return h
    raise ValueError(f"认不出卦名：{name}")


def parse_gua(text: str):
    """'泽风大过之火风鼎'、'离变旅'、'火地晋' → (本卦, 变卦或 None)"""
    parts = re.split(r"[之变]", text, maxsplit=1)
    ben = find_hexagram(parts[0])
    bian = find_hexagram(parts[1]) if len(parts) > 1 and parts[1] else None
    return ben, bian


def xunkong(day_gz: str) -> tuple:
    """旬空：日干支所在旬缺的两个地支。"""
    g, z = GAN.index(day_gz[0]), ZHI.index(day_gz[1])
    start = (z - g) % 12                         # 本旬甲所配地支
    return ZHI[(start + 10) % 12], ZHI[(start + 11) % 12]


@dataclass
class Yao:
    pos: int            # 1-6
    yang: bool
    gan: str
    zhi: str
    wuxing: str
    liuqin: str
    moving: bool = False
    bian_zhi: str = ""
    bian_liuqin: str = ""


@dataclass
class LiuyaoChart:
    ben: dict
    bian: dict
    palace: str
    palace_wx: str
    shi: int
    ying: int
    month: str          # 月建地支
    day: str            # 日辰干支
    kong: tuple
    yaos: list = field(default_factory=list)

    def by_liuqin(self, lq):
        return [y for y in self.yaos if y.liuqin == lq]


def _najia(hexagram):
    lo, up = hexagram["lower"], hexagram["upper"]
    zhi = NAJIA_ZHI[lo][0] + NAJIA_ZHI[up][1]
    gan = NAJIA_GAN[lo][0] * 3 + NAJIA_GAN[up][1] * 3
    return gan, zhi


def paipan(gua_text: str, month: str, day: str) -> LiuyaoChart:
    """gua_text 如 '明夷之小过'；month 月建地支如 '申'；day 日辰干支如 '丙子'。"""
    ben, bian = parse_gua(gua_text)
    palace, shi = PALACE[tuple(ben["lines"])]
    pwx = BAGUA[palace]["wuxing"]
    gan, zhi = _najia(ben)
    bgan, bzhi = _najia(bian) if bian else ("", "")
    yaos = []
    for i in range(6):
        wx = zhi_wuxing(zhi[i])
        y = Yao(i + 1, bool(ben["lines"][i]), gan[i], zhi[i], wx, LIUQIN[relation(pwx, wx)])
        if bian and bian["lines"][i] != ben["lines"][i]:
            y.moving = True
            y.bian_zhi = bzhi[i]
            y.bian_liuqin = LIUQIN[relation(pwx, zhi_wuxing(bzhi[i]))]
        yaos.append(y)
    return LiuyaoChart(ben, bian, palace, pwx, shi, (shi + 2) % 6 + 1, month, day, xunkong(day), yaos)


def parse_when(when: str):
    """'申月丙子日' → ('申', '丙子')"""
    m = re.search(r"([子丑寅卯辰巳午未申酉戌亥])月([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])日", when)
    if not m:
        raise ValueError(f"认不出月日：{when}")
    return m.group(1), m.group(2)


def chart_text(c: LiuyaoChart) -> str:
    names = ["初", "二", "三", "四", "五", "上"]
    head = (f"{c.ben['full_name']}" + (f" 之 {c.bian['full_name']}" if c.bian else "") +
            f"（{c.palace}宫·{c.palace_wx}）　{c.month}月 {c.day}日　旬空 {''.join(c.kong)}")
    rows = [head]
    for y in reversed(c.yaos):
        mark = "世" if y.pos == c.shi else ("应" if y.pos == c.ying else "  ")
        line = "━━━" if y.yang else "━ ━"
        mv = (" ○" if y.yang else " ×") if y.moving else "  "
        bian = f" → {y.bian_liuqin}{y.bian_zhi}{zhi_wuxing(y.bian_zhi)}" if y.moving else ""
        rows.append(f"{names[y.pos-1]}爻 {line}{mv} {y.liuqin}{y.gan}{y.zhi}{y.wuxing} {mark}{bian}")
    from .common import yaoci
    for y in c.yaos:
        if y.moving:
            z = yaoci(c.ben["no"], y.pos)
            rows.append(f"　{z['label']}：{z['text']}")
    return "\n".join(rows)
