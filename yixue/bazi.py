"""八字排盘 + 简化解读（扶抑法）。

历法（节气、农历）用 lunar_python；月柱以节气为界，年柱以立春为界。
"""
from dataclasses import dataclass, field
from lunar_python import Solar

from .common import (GAN, ZHI, gan_wuxing, load, relation, shishen, zhi_wuxing)  # noqa: F401

HIDDEN_W = {1: [1.0], 2: [0.7, 0.3], 3: [0.6, 0.3, 0.1]}
PILLARS = ["年", "月", "日", "时"]


@dataclass
class Bazi:
    solar: str
    lunar: str
    gender: str
    pillars: list          # [(干, 支)] 年月日时
    nayin: list
    day_master: str
    shishen_gan: list
    canggan: list          # 每柱 [(藏干, 十神)]
    wuxing_score: dict
    dayun: list = field(default_factory=list)   # [(起始年龄, 起始年份, 干支)]
    qiyun: str = ""
    siling: str = ""        # 月令人元司令，如「癸水（大雪后第 21 天）」
    extra: dict = field(default_factory=dict)   # 专业盘：胎元、命宫、星运、自坐、空亡、交运、流年、真太阳时

    @property
    def text(self) -> str:
        return " ".join(g + z for g, z in self.pillars)


def wuxing_score(pillars) -> dict:
    canon = {d["name"]: d["canggan"] for d in load("ganzhi")["dizhi"]}
    score = {w: 0.0 for w in "木火土金水"}
    for i, (g, z) in enumerate(pillars):
        score[gan_wuxing(g)] += 1.0
        hs = canon[z]
        mult = 2.0 if i == 1 else 1.0          # 月令加倍（得令）
        for h, w in zip(hs, HIDDEN_W[len(hs)]):
            score[gan_wuxing(h)] += w * mult
    return {k: round(v, 2) for k, v in score.items()}


def from_pillars(text: str, gender: str = "男") -> "Bazi":
    """只有四柱（古籍命例没有生日）时用：'癸卯 乙丑 庚申 丁丑'。"""
    ps = text.split()
    assert len(ps) == 4 and all(len(x) == 2 for x in ps), text
    pillars = [(x[0], x[1]) for x in ps]
    dm = pillars[2][0]
    canon = {d["name"]: d["canggan"] for d in load("ganzhi")["dizhi"]}
    return Bazi(solar="", lunar="", gender=gender, pillars=pillars, nayin=[],
                day_master=dm,
                shishen_gan=[shishen(dm, g) if i != 2 else "日主" for i, (g, _) in enumerate(pillars)],
                canggan=[[(h, shishen(dm, h)) for h in canon[z]] for _, z in pillars],
                wuxing_score=wuxing_score(pillars))


CS_ORDER = ["长生", "沐浴", "冠带", "临官", "帝旺", "衰", "病", "死", "墓", "绝", "胎", "养"]
CS_START = {"甲": "亥", "丙": "寅", "戊": "寅", "庚": "巳", "壬": "申",
            "乙": "午", "丁": "酉", "己": "酉", "辛": "子", "癸": "卯"}


def load_nayin(gz: str) -> str:
    from lunar_python.util import LunarUtil
    return LunarUtil.NAYIN[gz]


def changsheng(gan: str, zhi: str) -> str:
    """十二长生：阳干顺行、阴干逆行（三命通会·论五行旺相休囚死并寄生十二宫）。"""
    k = ZHI.index(zhi) - ZHI.index(CS_START[gan])
    return CS_ORDER[(k if GAN.index(gan) % 2 == 0 else -k) % 12]


def true_solar(year, month, day, hour, minute, lng: float):
    """北京时间 → 出生地真太阳时：经度差每度 4 分钟 + 均时差（NOAA 近似公式）。"""
    import datetime as _dt
    import math
    t = _dt.datetime(year, month, day, hour, minute)
    n = t.timetuple().tm_yday
    b = 2 * math.pi * (n - 81) / 364
    eot = 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)
    corr = 4 * (lng - 120) + eot
    return t + _dt.timedelta(minutes=corr), round(corr, 1)


def paipan(year, month, day, hour, minute=0, gender="男", lng: float = None) -> Bazi:
    note = ""
    if lng is not None:
        t, corr = true_solar(year, month, day, hour, minute, lng)
        note = (f"北京时间 {year}-{month:02d}-{day:02d} {hour:02d}:{minute:02d} → 东经 {lng}° 真太阳时 "
                f"{t:%Y-%m-%d %H:%M}（{corr:+.0f} 分钟）")
        year, month, day, hour, minute = t.year, t.month, t.day, t.hour, t.minute
    solar = Solar.fromYmdHms(year, month, day, hour, minute, 0)
    lunar = solar.getLunar()
    ec = lunar.getEightChar()
    gz = [ec.getYear(), ec.getMonth(), ec.getDay(), ec.getTime()]
    pillars = [(s[0], s[1]) for s in gz]
    dm = pillars[2][0]
    canon = {d["name"]: d["canggan"] for d in load("ganzhi")["dizhi"]}
    shishen_gan = [shishen(dm, g) if i != 2 else "日主" for i, (g, _) in enumerate(pillars)]
    canggan = [[(h, shishen(dm, h)) for h in canon[z]] for _, z in pillars]
    nayin = [ec.getYearNaYin(), ec.getMonthNaYin(), ec.getDayNaYin(), ec.getTimeNaYin()]

    score = wuxing_score(pillars)

    yun = ec.getYun(1 if gender == "男" else 0, 2)          # 2 = 按分钟精确计算起运（三天折一年）
    dayun = [(d.getStartAge(), d.getStartYear(), d.getGanZhi()) for d in yun.getDaYun()[1:9]]
    qiyun = (f"出生后 {yun.getStartYear()} 年 {yun.getStartMonth()} 个月 {yun.getStartDay()} 天"
             f" {yun.getStartHour()} 小时起运")
    extra = {
        "真太阳时": note,
        "胎元": ec.getTaiYuan(), "胎息": ec.getTaiXi(), "命宫": ec.getMingGong(), "身宫": ec.getShenGong(),
        "星运": [changsheng(dm, z) for _, z in pillars],
        "自坐": [changsheng(g, z) for g, z in pillars],
        "空亡": [ec.getYearXunKong(), ec.getMonthXunKong(), ec.getDayXunKong(), ec.getTimeXunKong()],
        "交运": yun.getStartSolar().toYmdHms()[:13] + " 时",
        "流年": {d.getGanZhi(): [(ln.getYear(), ln.getGanZhi(), ln.getAge()) for ln in d.getLiuNian()]
                 for d in yun.getDaYun()[1:9]},
    }
    return Bazi(solar=solar.toYmdHms(), lunar=str(lunar), gender=gender, pillars=pillars,
                nayin=nayin, day_master=dm, shishen_gan=shishen_gan, canggan=canggan,
                wuxing_score=score, dayun=dayun, qiyun=qiyun, siling=siling(solar, pillars[1][1]), extra=extra)


def siling(solar, month_zhi: str) -> str:
    """人元司令：交节后第几天，查《三命通会·论人元司事》。"""
    jie = solar.getLunar().getPrevJie()
    js = jie.getSolar()
    days = int(solar.subtract(js)) + 1
    acc = 0
    for g, n in load("renyuan")["siling"][month_zhi]:
        acc += n
        if days <= acc:
            return f"{g}{gan_wuxing(g)}（{jie.getName()}后第 {days} 天，依三命通会·论人元司事）"
    g = load("renyuan")["siling"][month_zhi][-1][0]
    return f"{g}{gan_wuxing(g)}（{jie.getName()}后第 {days} 天，依三命通会·论人元司事）"


def strength(b: Bazi) -> dict:
    """日主强弱（简化扶抑法）：同我 + 生我 的分数占比。"""
    me = gan_wuxing(b.day_master)
    help_ = sum(v for k, v in b.wuxing_score.items() if relation(me, k) in ("同", "生我"))
    total = sum(b.wuxing_score.values())
    ratio = help_ / total
    month_zhi = b.pillars[1][1]
    de_ling = relation(me, zhi_wuxing(month_zhi)) in ("同", "生我")
    if ratio >= 0.55:
        level = "偏强"
    elif ratio <= 0.40:
        level = "偏弱"
    else:
        level = "中和"
    order = ["同", "生我", "我生", "我克", "克我"]
    by_rel = {r: next(k for k in "木火土金水" if relation(me, k) == r) for r in order}
    if level == "偏强":
        xi = [by_rel["我生"], by_rel["我克"], by_rel["克我"]]
        ji = [by_rel["同"], by_rel["生我"]]
    elif level == "偏弱":
        xi = [by_rel["生我"], by_rel["同"]]
        ji = [by_rel["克我"], by_rel["我克"], by_rel["我生"]]
    else:
        xi, ji = [], []
    return {"日主五行": me, "得令": de_ling, "帮扶占比": round(ratio, 2), "强弱": level,
            "喜用(参考)": xi, "忌(参考)": ji}


def _shensha_cells(b: Bazi) -> list:
    """每柱的神煞，放进命盘表格（出处见 shensha.report）。"""
    from . import shensha
    hits = shensha.find([g + z for g, z in b.pillars])
    cols = {p: [] for p in shensha.P}
    for h in hits:
        cols[h["pillar"]].append(h["name"])
    return ["、".join(cols[p]) or "—" for p in shensha.P]


def report(b: Bazi) -> str:
    st = strength(b)
    ex = b.extra or {}
    lines = [f"## 八字命盘（{'乾造' if b.gender == '男' else '坤造'}）", f"- 公历：{b.solar}", f"- 农历：{b.lunar}"]
    if ex.get("真太阳时"):
        lines.append(f"- 真太阳时：{ex['真太阳时']}")
    lines += ["",
             "| | 年柱 | 月柱 | 日柱 | 时柱 |", "|---|---|---|---|---|",
             "| 十神 | " + " | ".join(b.shishen_gan) + " |",
             "| 天干 | " + " | ".join(g for g, _ in b.pillars) + " |",
             "| 地支 | " + " | ".join(z for _, z in b.pillars) + " |",
             "| 藏干 | " + " | ".join("、".join(f"{h}{s}" for h, s in c) for c in b.canggan) + " |",
             "| 纳音 | " + " | ".join(b.nayin) + " |",
             ("| 星运 | " + " | ".join(ex["星运"]) + " |") if ex else "",
             ("| 自坐 | " + " | ".join(ex["自坐"]) + " |") if ex else "",
             ("| 空亡 | " + " | ".join(ex["空亡"]) + " |") if ex else "",
             "| 神煞 | " + " | ".join(_shensha_cells(b)) + " |",
             "| 人元（三命通会） | " + " | ".join("、".join(g for g, _ in load("renyuan")["siling"][z]) for _, z in b.pillars) + " |", "",
             f"月令司令：**{b.siling}**" if b.siling else "",
             (f"胎元 {ex['胎元']}　胎息 {ex['胎息']}　命宫 {ex['命宫']}　身宫 {ex['身宫']}") if ex else "", "",
             "五行力量（天干 1，藏干按本中余气，月令加倍）：" +
             "  ".join(f"{k}{v}" for k, v in b.wuxing_score.items()), "",
             f"大运：{b.qiyun}" + (f"，{ex['交运']} 交运" if ex else ""),
             "  ".join(f"{a}岁({y}) {g}" for a, y, g in b.dayun), "",
             *(["| 大运 | " + " | ".join(f"{g}" for a, _, g in b.dayun) + " |",
                "|---" * (len(b.dayun) + 1) + "|",
                "| 十神 | " + " | ".join(shishen(b.day_master, g[0]) for _, _, g in b.dayun) + " |",
                "| 旺衰 | " + " | ".join(changsheng(b.day_master, g[1]) for _, _, g in b.dayun) + " |",
                "| 纳音 | " + " | ".join(load_nayin(g) for _, _, g in b.dayun) + " |",
                "| 起运 | " + " | ".join(f"{y}年 {y - int(b.solar[:4])}岁（虚{a}）" for a, y, _ in b.dayun) + " |",
                *["| " + ("流年" if k == 0 else "") + " | " + " | ".join(
                    f"{ex['流年'][g][k][0]} {ex['流年'][g][k][1]}" if k < len(ex["流年"].get(g, [])) else ""
                    for _, _, g in b.dayun) + " |" for k in range(10)], ""] if ex else []),
             "## 解读（📐 规则计算 + 💭 传统说法）",
             f"- 日主 **{b.day_master}{st['日主五行']}**，{'得' if st['得令'] else '不得'}月令，"
             f"帮扶占比 {st['帮扶占比']} → **{st['强弱']}**。"]
    if st["强弱"] != "中和":
        lines.append(f"- 扶抑法参考：喜 {'、'.join(st['喜用(参考)'])}，忌 {'、'.join(st['忌(参考)'])}。"
                     "（正式取用神还要看格局、调候，见 notes/03）")
    else:
        lines.append("- 五行较平衡，取用神需看格局与调候（穷通宝鉴），程序不硬判。")
    ss = load("shishen")["items"]
    counts = {}
    for s in b.shishen_gan:
        if s != "日主":
            counts[s] = counts.get(s, 0) + 1
    for c in b.canggan:
        if c:
            counts[c[0][1]] = counts.get(c[0][1], 0) + 1
    top = sorted(counts.items(), key=lambda x: -x[1])[:3]
    for name, n in top:
        kw = next(x["keywords"] for x in ss if x["name"] == name)
        lines.append(f"- 十神 {name} ×{n}：{kw}")
    weak = min(b.wuxing_score, key=b.wuxing_score.get)
    lines.append(f"- 五行最弱：{weak}（{b.wuxing_score[weak]}）；最旺："
                 f"{max(b.wuxing_score, key=b.wuxing_score.get)}。")
    return "\n".join(lines)
