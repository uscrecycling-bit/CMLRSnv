"""盲派思路 V0.1：宾主、墓库开库、党势、主位做功、岁运引动。各自推理，不打分合成、不投票。

理论来源分级（见 docs/盲派理论汇编.md、knowledge/mangpai_sources.json）：
  A 古籍可证：墓库为轻根（子平真诠第 66 行）；库地宜刑冲（三命通会第 323 行）；
     财官印逢库旺为贵（三命通会第 1091 行）；财官藏库冲开则富（三命通会第 1670 行）。
  B 现代盲派讲述（待验证假设）：宾主位（年月为宾、日时为主）、主位做功、外财入主位、
     湿燥两党对抗、地支须刑冲合害引动、岁运引动原局。
做法：
  - 宾位 = 年柱、月柱；主位 = 日柱、时柱（MP-S01、S02）。
  - 墓库：辰为水库、戌为火库、丑为金库、未为木库；按日主看库里是哪一类十神；
    逢冲（辰戌、丑未）或三刑（丑戌未）记「开库」（A）。
  - 外财入主位（B）：宾位有财，且与主位有合、冲、刑或同入主位之库，记「从宾拿财」。
  - 主位做功（B）：日干合 / 克宾位财官，或日支、时支与宾位地支有冲合刑而其中一方是财官 → 有功；都没有 → 主位不做功。
  - 党势（B）：湿党（金、水、丑、辰）对燥党（木、火、未、戌），力量各占 40–60% 为两党对抗。
不对真实个人下结论；未经验证。
"""
from __future__ import annotations

from ..common import gan_wuxing, shishen, zhi_wuxing

BENQI = dict(zip("子丑寅卯辰巳午未申酉戌亥", "癸己甲乙戊丙丁己庚辛戊壬"))
KU = {"辰": "水", "戌": "火", "丑": "金", "未": "木"}
CHONG = dict(zip("子丑寅卯辰巳午未申酉戌亥", "午未申酉戌亥子丑寅卯辰巳"))
LIUHE = {frozenset(p) for p in ("子丑", "寅亥", "卯戌", "辰酉", "巳申", "午未")}
XING = {frozenset(p) for p in ("丑戌", "戌未", "未丑", "寅巳", "巳申", "申寅", "子卯")}
GANHE = {frozenset(p) for p in ("甲己", "乙庚", "丙辛", "丁壬", "戊癸")}
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}
CAT = {"比肩": "比劫", "劫财": "比劫", "食神": "食伤", "伤官": "食伤", "正财": "财", "偏财": "财",
       "正官": "官杀", "七杀": "官杀", "正印": "印", "偏印": "印"}
POS = "年月日时"


def _cat_of_elem(day, e):
    de = gan_wuxing(day)
    if e == de:
        return "比劫"
    if SHENG[de] == e:
        return "食伤"
    if KE[de] == e:
        return "财"
    if KE[e] == de:
        return "官杀"
    return "印"


def _rel(a, b):
    s = frozenset(a + b)
    if CHONG[a] == b:
        return "冲"
    if s in LIUHE:
        return "合"
    if s in XING:
        return "刑"
    return None


def analyze(pillars) -> dict:
    P = [p if isinstance(p, str) else "".join(p) for p in pillars]
    day = P[2][0]
    zs = [p[1] for p in P]
    cat_gan = {i: CAT[shishen(day, P[i][0])] for i in (0, 1, 3)}
    cat_zhi = {i: CAT[shishen(day, BENQI[zs[i]])] for i in range(4)}
    out = {"方法": "盲派思路（宾主、墓库、党势、做功）", "四柱": P, "发现": []}

    def add(grade, what, src):
        out["发现"].append({"等级": grade, "内容": what, "来源": src})

    # 墓库与开库
    kus = []
    for i, z in enumerate(zs):
        if z in KU:
            c = _cat_of_elem(day, KU[z])
            opener = [f"{POS[j]}{zs[j]}{_rel(z, zs[j])}" for j in range(4) if j != i and _rel(z, zs[j]) in ("冲", "刑")]
            kus.append({"位": POS[i], "支": z, "库": f"{c}库", "宾主": "主" if i >= 2 else "宾", "开": opener})
            add("A" if opener else "B", f"{POS[i]}支{z}为{KU[z]}库（{c}库），在{'主' if i >= 2 else '宾'}位"
                + (f"，被{'、'.join(opener)}开库" if opener else "，未被刑冲（闭库）"),
                "三命通会第 323、1091、1670 行；MP-S07、S08")
    out["墓库"] = kus

    # 外财入主位
    take = []
    for i in (0, 1):
        if cat_gan[i] == "财" or cat_zhi[i] == "财":
            for j in (2, 3):
                r = _rel(zs[i], zs[j])
                gh = frozenset(P[i][0] + P[j][0]) in GANHE
                into = zs[j] in KU and KU[zs[j]] == (gan_wuxing(P[i][0]) if cat_gan[i] == "财" else zhi_wuxing(zs[i]))
                if r or gh or into:
                    take.append(f"{POS[i]}柱财 → {POS[j]}柱（{'干合' if gh else r or '入库'}）")
    out["从宾拿财"] = take
    if take:
        add("B", "宾位之财与主位相连：" + "；".join(take), "MP-S01、S02")

    # 主位做功
    gong = []
    for i in (0, 1):
        g = frozenset(day + P[i][0])
        if g in GANHE and cat_gan[i] in ("财", "官杀"):
            gong.append(f"日干合{POS[i]}干{P[i][0]}（{cat_gan[i]}）")
        if KE[gan_wuxing(day)] == gan_wuxing(P[i][0]):
            gong.append(f"日干克{POS[i]}干{P[i][0]}（财）")
    for j in (2, 3):
        for i in (0, 1):
            r = _rel(zs[j], zs[i])
            if r and ("财" in (cat_zhi[i], cat_zhi[j]) or "官杀" in (cat_zhi[i], cat_zhi[j])):
                gong.append(f"{POS[j]}支{zs[j]}{r}{POS[i]}支{zs[i]}")
    out["主位做功"] = gong
    add("B", ("主位做功：" + "；".join(gong)) if gong else "主位（日干、日支、时支）不参与做功", "MP-S01")

    # 党势
    wet = sum(1 for ch in [p[0] for p in P] if gan_wuxing(ch) in "金水") + sum(1 for z in zs if z in "申酉亥子丑辰")
    dry = sum(1 for ch in [p[0] for p in P] if gan_wuxing(ch) in "木火") + sum(1 for z in zs if z in "寅卯巳午未戌")
    tot = wet + dry or 1
    side = "两党对抗" if 0.4 <= wet / tot <= 0.6 else ("湿党成势" if wet > dry else "燥党成势")
    out["党势"] = {"湿": wet, "燥": dry, "判断": side}
    add("B", f"湿党 {wet}、燥党 {dry}：{side}", "MP-S01")
    out["说明"] = "盲派规则 A 级有古籍出处，B 级是现代流派说法，均未经验证。"
    return out


def yun_view(pillars, gz: str) -> list:
    """一步大运 / 流年在盲派思路里的看法：开主位库、冲伤主位、拿财。"""
    P = [p if isinstance(p, str) else "".join(p) for p in pillars]
    day = P[2][0]
    z = gz[1]
    tags = []
    for j in (2, 3):
        r = _rel(z, P[j][1])
        if not r:
            continue
        if P[j][1] in KU and r in ("冲", "刑"):
            tags.append(f"开{POS[j]}支{P[j][1]}{_cat_of_elem(day, KU[P[j][1]])}库")
        elif r == "冲":
            tags.append(f"冲{POS[j]}支{P[j][1]}（主位受冲）")
        elif r == "合" and CAT[shishen(day, BENQI[z])] in ("财", "官杀"):
            tags.append(f"{CAT[shishen(day, BENQI[z])]}合入{POS[j]}支")
    if frozenset(day + gz[0]) in GANHE:
        tags.append(f"日干合运干{gz[0]}（{CAT[shishen(day, gz[0])]}）")
    return tags or ["无引动"]


def report(pillars, yuns=None) -> str:
    a = analyze(pillars)
    L = [f"## 盲派思路：{a['党势']['判断']}"]
    L += [f"- [{f['等级']}] {f['内容']}（{f['来源']}）" for f in a["发现"]]
    if yuns:
        L.append("- 大运：" + "；".join(f"{y} {'、'.join(yun_view(pillars, y))}" for y in yuns))
    L.append("_A 级有古籍出处，B 级是现代盲派说法；均未经验证。_")
    return "\n".join(L)


if __name__ == "__main__":
    import sys
    print(report(sys.argv[1:5] or ["乙亥", "己丑", "辛未", "戊子"], ["庚寅", "辛卯", "壬辰", "癸巳", "甲午"]))
