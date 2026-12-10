"""紫微斗数排盘：命宫、身宫、十二宫干支、五行局、十四主星、六吉星、禄存羊陀、四化、大限；
天马、火铃、空劫、刑姚、鸾喜、伤使、截空、旬空；小限、流年（流禄羊陀、四飞星、流年四化、斗君）。

安星依《紫微斗数全书》卷二安星诸诀。农历闰月按全书〈安身命例〉作下一个月（各派有不同）。
"""
from dataclasses import dataclass
from lunar_python import Solar
from lunar_python.util import LunarUtil

from .common import GAN, ZHI, load

PALACES = load("ziwei_stars")["palaces"]
JU_NAME = {2: "水二局", 3: "木三局", 4: "金四局", 5: "土五局", 6: "火六局"}
YIN_START = {"甲": "丙", "己": "丙", "乙": "戊", "庚": "戊", "丙": "庚", "辛": "庚",
             "丁": "壬", "壬": "壬", "戊": "甲", "癸": "甲"}
LUCUN = {"甲": 2, "乙": 3, "丙": 5, "丁": 6, "戊": 5, "己": 6, "庚": 8, "辛": 9, "壬": 11, "癸": 0}
KUI_YUE = {"甲": (1, 7), "戊": (1, 7), "庚": (1, 7), "乙": (0, 8), "己": (0, 8),
           "丙": (11, 9), "丁": (11, 9), "辛": (6, 2), "壬": (3, 5), "癸": (3, 5)}


def palace_stem(year_gan: str, branch: int) -> str:
    """全书卷二〈起五行寅例〉第 1456 行：「甲己之岁起丙寅……」从寅宫起，顺排到丑宫（寅→丑十二宫连续）。
    2026-12-10 修正：原写法 (branch-2)%10 把子、丑两宫倒推成上一轮天干（排盘对照考试发现）。"""
    start = GAN.index(YIN_START[year_gan])
    return GAN[(start + (branch - 2) % 12) % 10]


def ziwei_pos(ju: int, day: int) -> int:
    """紫微星位置（地支序号，子=0）。"""
    x = 0
    while (day + x) % ju:
        x += 1
    q = (day + x) // ju
    base = 2 + q - 1
    return (base - x) % 12 if x % 2 else (base + x) % 12


@dataclass
class Chart:
    solar: str
    lunar: str
    gender: str
    year_gz: str
    ming: int
    shen: int
    ju: int
    stars: dict        # 地支序号 -> [星名]
    stems: dict        # 地支序号 -> 宫干
    palace_of: dict    # 地支序号 -> 宫名
    sihua: dict        # 星名 -> 化禄/化权/化科/化忌
    daxian: dict       # 地支序号 -> (起, 止) 岁


# ---------- 全书卷二〈安星诀〉补充诸星 ----------
_SANHE = {z: g for g, zs in {"寅午戌": "寅午戌", "申子辰": "申子辰", "巳酉丑": "巳酉丑", "亥卯未": "亥卯未"}.items()
          for z in zs}
TIANMA = {"寅午戌": 8, "申子辰": 2, "巳酉丑": 11, "亥卯未": 5}        # 安天马星诀
HUOLING = {"寅午戌": (1, 3), "申子辰": (2, 10), "巳酉丑": (3, 10), "亥卯未": (9, 10)}   # 安火铃二星诀（起点）
JIEKONG = {"甲": (8, 9), "己": (8, 9), "乙": (6, 7), "庚": (6, 7), "丙": (4, 5), "辛": (4, 5),
           "丁": (2, 3), "壬": (2, 3), "戊": (0, 1), "癸": (0, 1)}                  # 安截路空亡诀
XIAOXIAN_START = {"寅午戌": 4, "申子辰": 10, "巳酉丑": 7, "亥卯未": 1}               # 安小限诀


def xunkong(gan: str, zhi: str) -> tuple:
    """旬中空亡：所在旬的旬首 → 空的两支（安旬中空亡诀）。"""
    head = (ZHI.index(zhi) - GAN.index(gan)) % 12          # 旬首（甲X）的地支序号
    return ((head + 10) % 12, (head + 11) % 12)


def extra_stars(yg, yz, m, h, ming) -> dict:
    """出处：紫微斗数全书·卷二·安星诸诀。火铃原文只给起点，「从子时起顺数至生时」为通行数法（待考）。
    天空地劫：全书称「天空」，后世多作「地空」。"""
    g = _SANHE[yz]
    fire0, bell0 = HUOLING[g]
    return {"天马": TIANMA[g],
            "火星": (fire0 + h) % 12, "铃星": (bell0 + h) % 12,
            "地劫": (11 + h) % 12, "天空": (11 - h) % 12,             # 天空地劫诀：亥上起子顺安劫，逆向天空
            "天刑": (9 + m - 1) % 12, "天姚": (1 + m - 1) % 12,       # 安天刑天姚星诀
            "红鸾": (3 - ZHI.index(yz)) % 12, "天喜": (9 - ZHI.index(yz)) % 12,   # 卯上起子逆数，对宫天喜
            "天伤": (ming - 7) % 12, "天使": (ming - 5) % 12,         # 命前六位奴仆宫、命后六位疾厄宫
            "截空": JIEKONG[yg], "旬空": xunkong(yg, yz)}


def paipan(year, month, day, hour, minute=0, gender="男") -> Chart:
    solar = Solar.fromYmdHms(year, month, day, hour, minute, 0)
    lunar = solar.getLunar()
    m = abs(lunar.getMonth())
    if lunar.getMonth() < 0:
        # 全书·安身命例：「闰月正月生者要在二月内起安身命，凡有闰月具要依此为例」→ 闰月按下一个月排
        # （流派分歧：另有以十五日为界、前半月作本月者；本库照全书原文）
        m = m % 12 + 1
    d = lunar.getDay()
    h = lunar.getTimeZhiIndex()
    yg, yz = lunar.getYearGan(), lunar.getYearZhi()

    ming = (2 + (m - 1) - h) % 12
    shen = (2 + (m - 1) + h) % 12
    stems = {b: palace_stem(yg, b) for b in range(12)}
    palace_of = {(ming - i) % 12: PALACES[i] for i in range(12)}
    nayin = LunarUtil.NAYIN[stems[ming] + ZHI[ming]]
    ju = load("ziwei_stars")["wuxingju"][nayin[-1]]

    stars = {b: [] for b in range(12)}
    z = ziwei_pos(ju, d)
    for name, off in [("紫微", 0), ("天机", -1), ("太阳", -3), ("武曲", -4), ("天同", -5), ("廉贞", -8)]:
        stars[(z + off) % 12].append(name)
    f = (4 - z) % 12
    for name, off in [("天府", 0), ("太阴", 1), ("贪狼", 2), ("巨门", 3), ("天相", 4),
                      ("天梁", 5), ("七杀", 6), ("破军", 10)]:
        stars[(f + off) % 12].append(name)
    aux = {"文昌": (10 - h) % 12, "文曲": (4 + h) % 12,
           "左辅": (4 + m - 1) % 12, "右弼": (10 - (m - 1)) % 12}
    lc = LUCUN[yg]
    aux.update({"禄存": lc, "擎羊": (lc + 1) % 12, "陀罗": (lc - 1) % 12,
                "天魁": KUI_YUE[yg][0], "天钺": KUI_YUE[yg][1]})
    aux.update(extra_stars(yg, yz, m, h, ming))
    for name, pos in aux.items():
        for b in (pos if isinstance(pos, tuple) else (pos,)):
            stars[b].append(name)

    sihua = dict(zip(load("ziwei_stars")["sihua"][yg], ["化禄", "化权", "化科", "化忌"]))
    yang = GAN.index(yg) % 2 == 0
    forward = (yang and gender == "男") or (not yang and gender != "男")
    daxian = {}
    for i in range(12):
        b = (ming + i) % 12 if forward else (ming - i) % 12
        daxian[b] = (ju + 10 * i, ju + 10 * i + 9)
    return Chart(solar.toYmdHms(), str(lunar), gender, yg + yz, ming, shen, ju,
                 stars, stems, palace_of, sihua, daxian)


MAIN = [s["name"] for s in load("ziwei_stars")["main_stars"]]


def _star_label(c: Chart, s: str) -> str:
    return s + (f"({c.sihua[s][-1]})" if s in c.sihua else "")


def report(c: Chart) -> str:
    info = {s["name"]: s for s in load("ziwei_stars")["main_stars"]}
    lines = [f"## 紫微斗数命盘（{c.gender}）", f"- 公历：{c.solar}　农历：{c.lunar}",
             f"- 命宫在 {c.stems[c.ming]}{ZHI[c.ming]}，身宫在 {ZHI[c.shen]}（{c.palace_of[c.shen]}），"
             f"{JU_NAME[c.ju]}", "", "| 宫位 | 干支 | 主星 | 辅星 | 大限 |", "|---|---|---|---|---|"]
    for i in range(12):
        b = (c.ming - i) % 12
        main = [x for x in c.stars[b] if x in MAIN]
        aux = [x for x in c.stars[b] if x not in MAIN]
        a, e = c.daxian[b]
        tag = "（身）" if b == c.shen else ""
        lines.append(f"| {c.palace_of[b]}{tag} | {c.stems[b]}{ZHI[b]} | "
                     f"{'、'.join(_star_label(c, x) for x in main) or '（空宫）'} | "
                     f"{'、'.join(_star_label(c, x) for x in aux)} | {a}-{e} |")
    lines += ["", "## 解读（💭 传统星曜赋性）"]
    ming_main = [x for x in c.stars[c.ming] if x in MAIN]
    src = c.ming
    if not ming_main:
        src = (c.ming + 6) % 12
        ming_main = [x for x in c.stars[src] if x in MAIN]
        lines.append(f"- 命宫无主星，借对宫（{c.palace_of[src]}）的星来看。")
    for s in ming_main:
        lines.append(f"- 命宫 **{s}**（化气为{info[s]['huaqi']}）：{info[s]['keywords']}。")
    for s, hua in c.sihua.items():
        pos = next((b for b in range(12) if s in c.stars[b]), None)
        if pos is not None:
            lines.append(f"- 生年{hua}：{s} 在 {c.palace_of[pos]}宫。")
    return "\n".join(lines)


# ---------- 小限、流年（全书卷二：安小限诀、安流禄流羊流陀诀、安丧门白虎吊客官府四飞星诀、安斗君诀） ----------
def xiaoxian(c: Chart, xusui: int) -> int:
    """小限所在地支序号。虚岁 1 岁在起宫；「不论阴阳男俱顺数，女俱逆数」。"""
    start = XIAOXIAN_START[_SANHE[c.year_gz[1]]]
    step = xusui - 1
    return (start + step) % 12 if c.gender == "男" else (start - step) % 12


def daxian_at(c: Chart, xusui: int):
    for b, (a, e) in c.daxian.items():
        if a <= xusui <= e:
            return b
    return None


@dataclass
class Liunian:
    year: int
    gz: str
    taisui: int          # 流年命宫（太岁宫）
    xiaoxian: int
    daxian: int
    stars: dict          # 地支序号 -> [流年星]
    sihua: dict          # 星名 -> 流年化X
    palace_of: dict      # 地支序号 -> 流年宫名（以太岁宫为命宫）
    doujun: int


def liunian(c: Chart, year: int, birth_month: int, birth_hour_idx: int) -> Liunian:
    """birth_month：排盘用的农历月（闰月已按全书进一）；birth_hour_idx：时辰序号（子=0）。"""
    from lunar_python import Lunar
    lu = Lunar.fromYmd(year, 6, 1)
    gan, zhi = lu.getYearGan(), lu.getYearZhi()
    ts = ZHI.index(zhi)
    lc = LUCUN[gan]
    st = {b: [] for b in range(12)}
    for name, pos in {"流禄": lc, "流羊": (lc + 1) % 12, "流陀": (lc - 1) % 12,
                      "丧门": (ts + 2) % 12, "吊客": (ts - 2) % 12,
                      "白虎": (ts + 8) % 12, "官府": (ts + 4) % 12}.items():
        st[pos].append(name)
    sihua = dict(zip(load("ziwei_stars")["sihua"][gan], ["流年化禄", "流年化权", "流年化科", "流年化忌"]))
    doujun = ((ts - (birth_month - 1)) + birth_hour_idx) % 12
    xusui = year - int(c.solar[:4]) + 1
    return Liunian(year, gan + zhi, ts, xiaoxian(c, xusui), daxian_at(c, xusui), st, sihua,
                   {(ts - i) % 12: PALACES[i] for i in range(12)}, doujun)
