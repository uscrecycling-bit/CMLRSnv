"""流年推断：每一年看 ① 流年干支对用神是帮是损 ② 与原局四柱、大运的冲合刑 ③ 流年带来的神煞 ④ 是否换大运。

输出每年的分数、好事、要防的事、转折标记。规则出处：
- 三命通会·卷二·论太岁、总论岁运；渊海子平·论太岁吉凶；滴天髓·岁运；子平真诠·论行运
传统术数，仅供学习研究。
"""
from dataclasses import dataclass, field

from .common import GAN, ZHI, gan_wuxing, load, relation, shishen, zhi_wuxing
from . import shensha as S

CHONG = {"子": "午", "丑": "未", "寅": "申", "卯": "酉", "辰": "戌", "巳": "亥"}
CHONG.update({v: k for k, v in list(CHONG.items())})
LIUHE = {frozenset(p): e for p, e in [("子丑", "土"), ("寅亥", "木"), ("卯戌", "火"), ("辰酉", "金"), ("巳申", "水"), ("午未", "土")]}
GANHE = {frozenset(p): e for p, e in [("甲己", "土"), ("乙庚", "金"), ("丙辛", "水"), ("丁壬", "木"), ("戊癸", "火")]}
GANKE = lambda a, b: relation(gan_wuxing(b), gan_wuxing(a)) == "克我"      # a 克 b
SANXING = [set("寅巳申"), set("丑戌未")]
ZIXING = set("辰午酉亥")
HAI = {frozenset(p) for p in ["子未", "丑午", "寅巳", "卯辰", "申亥", "酉戌"]}
SANHE = [("申子辰", "水"), ("亥卯未", "木"), ("寅午戌", "火"), ("巳酉丑", "金")]

PILLAR_AREA = {0: "祖辈、长辈、远方（离乡、出远门）", 1: "父母、工作环境、家宅（迁居、换工作、出国）",
               2: "配偶、自己身体", 3: "子女、下属、晚辈"}
SHISHEN_AREA = {
    "正官": "事业、名声、上司", "七杀": "压力、竞争、官非、魄力", "正财": "正当收入、稳定的钱", "偏财": "外财、投资、父亲",
    "正印": "学业、证书、房屋、母亲、贵人", "偏印": "偏门学问、灵感、孤独", "食神": "才艺、口福、子女、轻松",
    "伤官": "表达、创新、口舌是非", "比肩": "朋友、合伙、竞争", "劫财": "破财、争夺、冲动",
}
GOOD_SS = {"天乙贵人", "文昌贵人", "天德贵人", "月德贵人", "禄神", "红鸾", "天喜", "将星", "天医"}
BAD_SS = {"劫煞", "亡神", "灾煞", "羊刃", "孤辰", "寡宿"}


def year_gz(year: int) -> str:
    return GAN[(year - 4) % 10] + ZHI[(year - 4) % 12]


@dataclass
class Year:
    year: int
    gz: str
    dayun: str
    score: float
    ss: tuple                 # (流年干十神, 流年支本气十神)
    good: list = field(default_factory=list)
    bad: list = field(default_factory=list)
    turning: list = field(default_factory=list)

    @property
    def verdict(self):
        return "吉" if self.score > 0.5 else ("凶" if self.score < -0.5 else "平")


def _ys_val(x, ys):
    if x == ys:
        return 1.0
    return {"生我": 0.5, "克我": -1.0, "我克": -0.3}.get(relation(ys, x), 0.0)


def analyze(pillars, yongshen, dayun, years, gender="男"):
    """pillars: ['丁巳', '壬子', '乙丑', '丙子']；dayun: [(起始年龄, 起始年份, 干支)]；years: 可迭代年份。"""
    dm = pillars[2][0]
    gans = [p[0] for p in pillars]
    zhis = [p[1] for p in pillars]
    canon = {d["name"]: d["canggan"] for d in load("ganzhi")["dizhi"]}
    starts = {y: g for _, y, g in dayun}
    out = []
    for yr in years:
        gz = year_gz(yr)
        g, z = gz
        cur = [d for d in dayun if d[1] <= yr]
        yun = cur[-1][2] if cur else "（未起运）"
        ssg, ssz = shishen(dm, g), shishen(dm, canon[z][0])
        score = _ys_val(gan_wuxing(g), yongshen) * 1.0 + _ys_val(zhi_wuxing(z), yongshen) * 1.2
        Y = Year(yr, gz, yun, 0.0, (ssg, ssz))
        # 十神主事
        for ss, part in ((ssg, "天干"), (ssz, "地支")):
            area = SHISHEN_AREA[ss]
            wx = gan_wuxing(g) if part == "天干" else zhi_wuxing(z)
            (Y.good if _ys_val(wx, yongshen) > 0 else Y.bad if _ys_val(wx, yongshen) < 0 else Y.good).append(
                f"{ss}（{area}）{'得力' if _ys_val(wx, yongshen) > 0 else '受压' if _ys_val(wx, yongshen) < 0 else '平稳'}")
        # 与原局的冲合刑害
        for i, (pg, pz) in enumerate(zip(gans, zhis)):
            if CHONG[z] == pz:
                score -= 0.6 if i in (1, 2) else 0.3
                Y.bad.append(f"流年{z}冲{['年', '月', '日', '时'][i]}支{pz}：{PILLAR_AREA[i]}有变动")
                if i in (1, 2):
                    Y.turning.append(f"冲{'月令（工作、住处、家里有大变化：迁居、换工作、出国）' if i == 1 else '日支（感情、身体、自身处境转变）'}")
            if frozenset((z, pz)) in LIUHE and z != pz:
                Y.good.append(f"流年{z}合{['年', '月', '日', '时'][i]}支{pz}：{PILLAR_AREA[i]}有牵连、合作或喜事")
            if frozenset((z, pz)) in HAI:
                Y.bad.append(f"{z}{pz}相害：{PILLAR_AREA[i]}有暗中不顺")
            if frozenset((g, pg)) in GANHE and g != pg:
                if i == 2:
                    Y.turning.append(f"流年天干{g}合日主{dm}：{'婚恋、合作' if ssg in ('正官', '七杀', '正财', '偏财') else '人事牵绊'}有动向")
                else:
                    Y.good.append(f"流年{g}合{['年', '月', '日', '时'][i]}干{pg}")
        day = pillars[2]
        if gz == day:
            Y.turning.append("伏吟日柱：同类事重复出现，宜守")
            score -= 0.3
        if CHONG[z] == day[1] and GANKE(g, day[0]):
            Y.turning.append("天克地冲日柱：变动最大的一类年份，宜谨慎")
            Y.bad.append("天克地冲日柱：防意外、健康、感情变故")
            score -= 0.6
        for tri, e in SANHE:
            if z in tri and all(c in zhis + [z] for c in tri):
                Y.good.append(f"流年{z}与原局成{tri}{e}局：{e}的力量大增")
                score += 0.8 * _ys_val(e, yongshen)
        all_z = zhis + [z]
        for grp in SANXING:
            if z in grp and grp <= set(all_z):
                Y.bad.append(f"{''.join(sorted(grp))}三刑：防官非、手术、人事纠纷")
                score -= 0.5
        if z in ZIXING and z in zhis:
            Y.bad.append(f"{z}{z}自刑：自寻烦恼、情绪起伏")
        if gz == yun:
            Y.turning.append("岁运并临（流年与大运同干支）：吉凶都加倍")
        if yr in starts:
            Y.turning.append(f"换大运：进入{starts[yr]}运，人生阶段转换")
        # 流年神煞（以流年地支、天干代入日干 / 年支查）
        hits = S.find([pillars[0], pillars[1], pillars[2], gz])
        for h in hits:
            if h["pillar"] != "时柱":
                continue
            n = h["name"]
            if n in GOOD_SS:
                Y.good.append(f"流年逢{n}（{h['meaning']}）")
                score += 0.3
            elif n in BAD_SS:
                Y.bad.append(f"流年逢{n}（{h['meaning']}）")
                score -= 0.3
            elif n in ("驿马", "咸池（桃花）", "华盖", "金舆", "太极贵人"):
                Y.good.append(f"流年逢{n}（{h['meaning']}）")
        Y.score = round(score, 2)
        out.append(Y)
    return out


def report(years_out, title="流年") -> str:
    lines = [f"## {title}（💭 传统断法；出处：三命通会·论太岁、总论岁运；滴天髓·岁运）", ""]
    for Y in years_out:
        lines.append(f"### {Y.year} {Y.gz}年（大运 {Y.dayun}）　{Y.verdict}（{Y.score:+.1f}）")
        lines.append(f"- 流年十神：天干{Y.ss[0]}、地支{Y.ss[1]}")
        if Y.turning:
            lines.append("- **转折**：" + "；".join(Y.turning))
        if Y.good:
            lines.append("- 好的方面：" + "；".join(Y.good))
        if Y.bad:
            lines.append("- 要防的事：" + "；".join(Y.bad))
        lines.append("")
    return "\n".join(lines)
