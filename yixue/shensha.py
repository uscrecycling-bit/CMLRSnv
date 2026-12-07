"""八字神煞：按日干、年干、月支、年支 / 日支、日柱查四柱上的神煞，每个注明古书出处。

查法以《三命通会》为主；各派有出入的在 note 里写明。
用法：shensha.find(["癸亥", "甲子", "辛卯", "辛卯"]) → [{"name", "pillar", "basis", "source", "meaning"}]
"""
from .common import GAN, ZHI

P = ["年柱", "月柱", "日柱", "时柱"]
SANHE = {**dict.fromkeys("申子辰", "申子辰"), **dict.fromkeys("寅午戌", "寅午戌"),
         **dict.fromkeys("巳酉丑", "巳酉丑"), **dict.fromkeys("亥卯未", "亥卯未")}
# 三合局 → 驿马、咸池（桃花）、华盖、将星、劫煞、亡神、灾煞 所在地支
BY_SANHE = {
    "驿马": {"申子辰": "寅", "寅午戌": "申", "巳酉丑": "亥", "亥卯未": "巳"},
    "咸池（桃花）": {"申子辰": "酉", "寅午戌": "卯", "巳酉丑": "午", "亥卯未": "子"},
    "华盖": {"申子辰": "辰", "寅午戌": "戌", "巳酉丑": "丑", "亥卯未": "未"},
    "将星": {"申子辰": "子", "寅午戌": "午", "巳酉丑": "酉", "亥卯未": "卯"},
    "劫煞": {"申子辰": "巳", "寅午戌": "亥", "巳酉丑": "寅", "亥卯未": "申"},
    "亡神": {"申子辰": "亥", "寅午戌": "巳", "巳酉丑": "申", "亥卯未": "寅"},
    "灾煞": {"申子辰": "午", "寅午戌": "子", "巳酉丑": "卯", "亥卯未": "酉"},
}
SANHE_SRC = {"驿马": "三命通会·卷三·论驿马", "咸池（桃花）": "三命通会·卷二·论咸池",
             "华盖": "三命通会·卷二·论将星华盖", "将星": "三命通会·卷二·论将星华盖",
             "劫煞": "三命通会·卷三·论劫煞亡神", "亡神": "三命通会·卷三·论劫煞亡神", "灾煞": "三命通会·卷三·论灾煞"}
MEANING = {
    "天乙贵人": "最吉之神，逢凶化吉，得人扶助", "太极贵人": "聪明好学，喜玄学哲理", "文昌贵人": "聪明，利读书考试",
    "天德贵人": "仁慈，逢凶化吉", "月德贵人": "温厚，少灾", "禄神": "衣食俸禄", "羊刃": "刚强果决，也主是非伤灾",
    "金舆": "多得配偶家财或有车马之福", "驿马": "奔波、迁动、出行", "咸池（桃花）": "人缘、感情、风流",
    "华盖": "孤高、艺术宗教之缘", "将星": "领导、掌权", "劫煞": "外来的劫夺、意外", "亡神": "内耗、心计、是非",
    "灾煞": "血光、灾险", "红鸾": "婚恋喜事", "天喜": "喜庆", "孤辰": "孤独（男忌）", "寡宿": "孤寡（女忌）",
    "魁罡": "刚烈聪明，主大起大落", "阴差阳错": "婚姻、亲缘易有波折", "十恶大败": "禄入空亡，财来财去",
    "天医": "利医药、健康", "空亡": "落空、力量减弱",
    "学堂": "聪明好学，利学业", "天厨贵人": "衣食丰足、口福", "福星贵人": "一生多福、少灾", "流霞": "防血光、酒色",
}

TIANYI = {"甲": "丑未", "戊": "丑未", "庚": "丑未", "乙": "子申", "己": "子申", "丙": "亥酉", "丁": "亥酉",
          "壬": "卯巳", "癸": "卯巳", "辛": "午寅"}
TAIJI = {"甲": "子午", "乙": "子午", "丙": "卯酉", "丁": "卯酉", "戊": "辰戌丑未", "己": "辰戌丑未",
         "庚": "寅亥", "辛": "寅亥", "壬": "巳申", "癸": "巳申"}
WENCHANG = {"甲": "巳", "乙": "午", "丙": "申", "丁": "酉", "戊": "申", "己": "酉", "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯"}
LU = {"甲": "寅", "乙": "卯", "丙": "巳", "丁": "午", "戊": "巳", "己": "午", "庚": "申", "辛": "酉", "壬": "亥", "癸": "子"}
YANGREN = {"甲": "卯", "丙": "午", "戊": "午", "庚": "酉", "壬": "子",
           "乙": "寅", "丁": "巳", "己": "巳", "辛": "申", "癸": "亥"}   # 阴干取禄后一位（元亨利贞等通行排盘同此），另有辰未戌丑之说
XUETANG = {"甲": "亥", "乙": "午", "丙": "寅", "丁": "酉", "戊": "寅", "己": "酉", "庚": "巳", "辛": "子", "壬": "申", "癸": "卯"}
TIANCHU = {"甲": "巳", "乙": "午", "丙": "巳", "丁": "午", "戊": "申", "己": "酉", "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯"}
FUXING = {"甲": "寅子", "丙": "寅子", "乙": "卯丑", "癸": "卯丑", "戊": "申", "己": "未", "丁": "亥", "庚": "午", "辛": "巳", "壬": "辰"}
LIUXIA = {"甲": "酉", "乙": "戌", "丙": "未", "丁": "申", "戊": "巳", "己": "午", "庚": "辰", "辛": "卯", "壬": "亥", "癸": "寅"}
JINYU = {"甲": "辰", "乙": "巳", "丙": "未", "丁": "申", "戊": "未", "己": "申", "庚": "戌", "辛": "亥", "壬": "丑", "癸": "寅"}
TIANDE = {"寅": "丁", "卯": "申", "辰": "壬", "巳": "辛", "午": "亥", "未": "甲", "申": "癸", "酉": "寅",
          "戌": "丙", "亥": "乙", "子": "巳", "丑": "庚"}
YUEDE = {"寅午戌": "丙", "申子辰": "壬", "亥卯未": "甲", "巳酉丑": "庚"}
GUCHEN = {"亥子丑": ("寅", "戌"), "寅卯辰": ("巳", "丑"), "巳午未": ("申", "辰"), "申酉戌": ("亥", "未")}
KUIGANG = {"庚辰", "庚戌", "壬辰", "戊戌"}
YINCHA = {"丙子", "丁丑", "戊寅", "辛卯", "壬辰", "癸巳", "丙午", "丁未", "戊申", "辛酉", "壬戌", "癸亥"}
SHIE = {"甲辰", "乙巳", "丙申", "丁亥", "戊戌", "己丑", "庚辰", "辛巳", "壬申", "癸亥"}


def _hit(out, name, idx, basis, source, note=""):
    key = (name, idx)
    if key in {(o["name"], P.index(o["pillar"])) for o in out}:
        return
    out.append({"name": name, "pillar": P[idx], "basis": basis, "source": source,
                "meaning": MEANING.get(name, ""), "note": note})


def find(pillars) -> list:
    """pillars: ['癸亥', '甲子', '辛卯', '辛卯']（年月日时）。"""
    gans = [p[0] for p in pillars]
    zhis = [p[1] for p in pillars]
    dg, yg, mz, yz, dz = gans[2], gans[0], zhis[1], zhis[0], zhis[2]
    out = []
    for base_name, g in (("日干", dg), ("年干", yg)):
        for i, z in enumerate(zhis):
            if z in TIANYI[g]:
                _hit(out, "天乙贵人", i, f"{base_name}{g}见{z}", "三命通会·卷三·论天乙贵人",
                     "壬癸、辛的贵人各家有异，此取「壬癸兔蛇藏，六辛逢马虎」")
            if z in TAIJI[g]:
                _hit(out, "太极贵人", i, f"{base_name}{g}见{z}", "通行说法（库中古籍未见原文，出处待找）")
    for base_name, g in (("日干", dg), ("年干", yg)):
        for i, z in enumerate(zhis):
            if z == WENCHANG[g]:
                _hit(out, "文昌贵人", i, f"{base_name}{g}见{z}", "星学大成；协纪辨方书（文昌）")
            if z == LU[g]:
                _hit(out, "禄神", i, f"{base_name}{g}禄在{z}", "三命通会·卷三·论十干禄")
            if YANGREN.get(g) == z:
                _hit(out, "羊刃", i, f"{base_name}{g}刃在{z}", "三命通会·卷三·论羊刃", "阴干之刃各派不一，此取禄后一位")
            if z == XUETANG[g]:
                _hit(out, "学堂", i, f"{base_name}{g}长生在{z}", "三命通会（四库本）·学堂；星学大成")
            if z == TIANCHU[g]:
                _hit(out, "天厨贵人", i, f"{base_name}{g}见{z}", "通行排盘口诀（库中古籍未见，出处待找）")
            if z in FUXING[g]:
                _hit(out, "福星贵人", i, f"{base_name}{g}见{z}", "星学大成、三命通会四库本（福星）；查法取通行排盘口诀")
    for i, z in enumerate(zhis):
        if z == JINYU[dg]:
            _hit(out, "金舆", i, f"日干{dg}见{z}", "三命通会·卷三·论金舆")
        if z == LIUXIA[dg]:
            _hit(out, "流霞", i, f"日干{dg}见{z}", "星学大成（流霞）；查法取通行排盘口诀")
    td, yd = TIANDE[mz], YUEDE[SANHE[mz]]
    for i in range(4):
        if td in (gans[i], zhis[i]):
            _hit(out, "天德贵人", i, f"{mz}月见{td}", "三命通会·卷三·论天月德")
        if gans[i] == yd:
            _hit(out, "月德贵人", i, f"{mz}月见{yd}", "三命通会·卷三·论天月德")
    for base_name, z0 in (("年支", yz), ("日支", dz)):
        for name, table in BY_SANHE.items():
            t = table[SANHE[z0]]
            for i, z in enumerate(zhis):
                if z == t and not (base_name == "日支" and i == 2) and not (base_name == "年支" and i == 0):
                    _hit(out, name, i, f"{base_name}{z0}（{SANHE[z0]}局）见{z}", SANHE_SRC[name])
    hong = ZHI[(3 - ZHI.index(yz)) % 12]
    xi = ZHI[(ZHI.index(hong) + 6) % 12]
    fang = next(k for k in GUCHEN if yz in k)
    gu, gua = GUCHEN[fang]
    for i, z in enumerate(zhis):
        if i == 0:
            continue
        if z == hong:
            _hit(out, "红鸾", i, f"年支{yz}见{z}", "三命通会·卷六·红鸾天印；星学大成")
        if z == xi:
            _hit(out, "天喜", i, f"年支{yz}见{z}", "星学大成；协纪辨方书（天喜）")
        if z == gu:
            _hit(out, "孤辰", i, f"年支{yz}（{fang}）见{z}", "三命通会·卷三·论孤辰寡宿")
        if z == gua:
            _hit(out, "寡宿", i, f"年支{yz}（{fang}）见{z}", "三命通会·卷三·论孤辰寡宿")
    yi = ZHI[(ZHI.index(mz) - 1) % 12]
    for i, z in enumerate(zhis):
        if z == yi and i != 1:
            _hit(out, "天医", i, f"{mz}月见{z}", "三命通会（四库本）、协纪辨方书（天医）")
    day = pillars[2]
    if day in KUIGANG:
        _hit(out, "魁罡", 2, f"日柱{day}", "三命通会·卷六·魁罡；渊海子平·论魁罡")
    if day in YINCHA:
        _hit(out, "阴差阳错", 2, f"日柱{day}", "通行说法（库中古籍未见原文，出处待找）")
    if day in SHIE:
        _hit(out, "十恶大败", 2, f"日柱{day}", "三命通会·卷三·论十恶大败")
    g, z = GAN.index(day[0]), ZHI.index(day[1])
    start = (z - g) % 12
    kong = (ZHI[(start + 10) % 12], ZHI[(start + 11) % 12])
    for i, zz in enumerate(zhis):
        if zz in kong and i != 2:
            _hit(out, "空亡", i, f"日柱{day}旬空{''.join(kong)}", "三命通会·卷三·论空亡")
    return sorted(out, key=lambda o: P.index(o["pillar"]))


def report(pillars) -> str:
    rows = find(pillars)
    lines = ["## 神煞（💭 传统说法，各派查法有出入）", "", "| 柱 | 神煞 | 怎么查到的 | 含义 | 出处 |", "|---|---|---|---|---|"]
    for o in rows:
        lines.append(f"| {o['pillar']} | {o['name']} | {o['basis']} | {o['meaning']} | {o['source']} |")
    if not rows:
        lines.append("| — | 无 | | | |")
    return "\n".join(lines)
