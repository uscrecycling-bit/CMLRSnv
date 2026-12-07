"""紫微斗数排盘：命宫、身宫、十二宫干支、五行局、十四主星、六吉星、禄存羊陀、四化、大限。

安星依《紫微斗数全书》通行安星诀。农历闰月按本月处理（各派有不同，见 notes/04）。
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
    start = GAN.index(YIN_START[year_gan])
    return GAN[(start + (branch - 2)) % 10]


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


def paipan(year, month, day, hour, minute=0, gender="男") -> Chart:
    solar = Solar.fromYmdHms(year, month, day, hour, minute, 0)
    lunar = solar.getLunar()
    m = abs(lunar.getMonth())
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
    for name, pos in aux.items():
        stars[pos].append(name)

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
