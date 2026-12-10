"""从格（真从 / 假从）与通关法（《滴天髓》）。各自推理，不打分、不投票。

原文：
  从象（books/滴天髓.md 第 1099–1100 行）：「日主孤立无气，无地人元，绝无一毫生扶之意，财官强甚，乃为真从也。
    既从矣，当论所从之神。」任氏：「从象不一，非专论财官而已也……满局官星，谓之从官，满局财星，谓之从财。」
  假从（第 1145–1146 行）：「日主弱矣，财官强矣，不能不从；中有比劫暗生，从之不真。至于岁运财官得地，
    虽是假从，亦可取富贵。」任氏：从财行食伤财旺之地，从官行财官之乡；有印绶暗生要行财运以破印。
  通关（第 533–534 行）：「木土而要火，火金而要土，土水而要金，金木而要水，皆是牛郎织女之有情也……
    必得引用……乃为通关也。」任氏：「通关者，引通克制之神也……倘原局无印，必须岁运逢印，向而通之。」
做法：
  - 力量：透干 1，地支本气 1，其余藏干 0.3（与病药法同一口径）；日干本身不计。
  - 关键看地支有没有根（任氏：BZ0183「虽天干三透甲乙，而地支不载……格成从杀」；
    BZ0291「虽天干三透辛金，而地支临绝，格取从儿」）：天干透比劫、印而地支无根，照样可从。
  - 根：地支本气是比劫或印；或辰戌丑未库中藏比劫（库根：BZ0117「通根身库」、BZ0171「坐下库根」）。
    根所在的地支被紧贴的地支冲，根拔不算（BZ0281「紧贴相冲，运根拔尽」、BZ0228 寅申冲「金反被伤」）；
    根所在的地支会成方局或三合局（局全），而局的五行不是比劫、印，根随局化，不算（BZ0287「支全寅卯辰，
    东方一气，格成水木从儿」、BZ0282「坐下辰土，蓄水养木」）。
  - 真从：比劫、印在干支（含藏干）全无，克泄耗（财、官杀、食伤）合计占 ≥ 0.65；
    假从：没有（未被冲拔的）根，只是藏干暗生或天干虚透，克泄耗合计占 ≥ 0.65；
    其余：不从（交给扶抑法）。从神取克泄耗里最重的一类。
  - 从神：财 → 从财；官杀 → 从杀；食伤 → 从儿（第 1173 行，从儿另论「我生者」）。
    从后喜忌：从财 喜食伤、财、官杀，忌比劫、印；从杀 喜财、官杀，忌食伤、比劫、印；从儿 喜比劫、食伤、财，忌官杀、印。
  - 通关：力量最大的两种五行若一克一，且各占 ≥ 0.25，取「生于克者、生被克者」的中间五行为通关之神；
    原局有 → 「已通」，没有 → 「待岁运」。
传统术数研究，未经验证。
"""
from __future__ import annotations

from ..common import gan_wuxing, load, shishen, zhi_wuxing

SRC_CONG = "滴天髓·从象（第 1099 行）、假从（第 1145 行）"
SRC_TONG = "滴天髓·通关（第 533–534 行）"
CAT = {"比肩": "比劫", "劫财": "比劫", "食神": "食伤", "伤官": "食伤", "正财": "财", "偏财": "财",
       "正官": "官杀", "七杀": "官杀", "正印": "印", "偏印": "印"}
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}
XIJI = {  # 从神 → (喜, 忌)，按任氏注
    "从财": ({"食伤", "财", "官杀"}, {"比劫", "印"}),
    "从杀": ({"财", "官杀"}, {"食伤", "比劫", "印"}),
    "从儿": ({"比劫", "食伤", "财"}, {"官杀", "印"}),
}
NAME = {"财": "从财", "官杀": "从杀", "食伤": "从儿"}


def _elem(day, cat):
    de = gan_wuxing(day)
    return {"比劫": de, "食伤": SHENG[de], "财": KE[de],
            "官杀": next(e for e, k in KE.items() if k == de),
            "印": next(e for e, s in SHENG.items() if s == de)}[cat]


def _forces(pillars):
    canon = {d["name"]: d["canggan"] for d in load("ganzhi")["dizhi"]}
    day = pillars[2][0]
    cat = {c: 0.0 for c in ("比劫", "印", "财", "官杀", "食伤")}
    elem = {e: 0.0 for e in SHENG}
    where = {c: {"透": 0, "本气": 0, "藏": 0} for c in cat}
    for i, p in enumerate(pillars):
        if i != 2:
            c = CAT[shishen(day, p[0])]
            cat[c] += 1
            elem[gan_wuxing(p[0])] += 1
            where[c]["透"] += 1
        for k, h in enumerate(canon[p[1]]):
            c = CAT[shishen(day, h)]
            w = 1.0 if k == 0 else 0.3
            cat[c] += w
            elem[gan_wuxing(h)] += w
            where[c]["本气" if k == 0 else "藏"] += 1
    return cat, elem, where


JU = [("寅卯辰", "木"), ("巳午未", "火"), ("申酉戌", "金"), ("亥子丑", "水"),
      ("亥卯未", "木"), ("寅午戌", "火"), ("巳酉丑", "金"), ("申子辰", "水")]
CHONG = dict(zip("子丑寅卯辰巳午未申酉戌亥", "午未申酉戌亥子丑寅卯辰巳"))


def roots(pillars) -> list:
    """日主未被冲拔的根：[(柱位, 地支, 类型)]。"""
    canon = {d["name"]: d["canggan"] for d in load("ganzhi")["dizhi"]}
    day = pillars[2][0]
    out = []
    for i, p in enumerate(pillars):
        hs = canon[p[1]]
        kind = None
        if CAT[shishen(day, hs[0])] in ("比劫", "印"):
            kind = "本气"
        elif p[1] in "辰戌丑未" and any(CAT[shishen(day, h)] == "比劫" for h in hs[1:]):
            kind = "库根"
        if not kind:
            continue
        zs = [q[1] for q in pillars]
        de = gan_wuxing(day)
        helpful = {de, next(e for e, t in SHENG.items() if t == de)}
        if any(p[1] in grp and all(x in zs for x in grp) and e not in helpful for grp, e in JU):
            continue                       # 根随局化
        near = [pillars[j][1] for j in (i - 1, i + 1) if 0 <= j < 4]
        if any(CHONG[p[1]] == z for z in near):
            continue                       # 紧贴相冲，根拔
        out.append(("年月日时"[i], p[1], kind))
    return out


def cong(pillars) -> dict:
    pillars = [p if isinstance(p, str) else "".join(p) for p in pillars]
    day = pillars[2][0]
    cat, elem, where = _forces(pillars)
    total = sum(cat.values()) or 1
    rs = roots(pillars)
    help_ben = len(rs)
    help_any = sum(where[c]["透"] + where[c]["本气"] + where[c]["藏"] for c in ("比劫", "印"))
    drain = max(("财", "官杀", "食伤"), key=lambda c: cat[c])
    share = sum(cat[c] for c in ("财", "官杀", "食伤")) / total
    if help_any == 0 and share >= 0.65:
        kind = "真从"
    elif help_ben == 0 and share >= 0.65:
        kind = "假从"
    else:
        kind = "不从"
    out = {"方法": "从格（滴天髓）", "出处": SRC_CONG, "判断": kind,
           "证据": f"日主之根：{'、'.join(f'{a}支{b}（{k}）' for a, b, k in rs) or '无（或被冲拔）'}；比劫、印干支合计 {help_any} 处；克泄耗合占 {share:.0%}，最重的是{drain}"}
    if kind != "不从":
        name = NAME[drain]
        xi, ji = XIJI[name]
        out.update({"从神": name, "喜": sorted(_elem(day, c) for c in xi), "忌": sorted(_elem(day, c) for c in ji),
                    "喜十神": sorted(xi), "忌十神": sorted(ji)})
        if kind == "假从":
            out["提示"] = "假从：岁运财官得地亦可发，比劫、印运最忌（原注：其人不能免祸）"
    return out


def tongguan(pillars) -> dict:
    pillars = [p if isinstance(p, str) else "".join(p) for p in pillars]
    _, elem, _ = _forces(pillars)
    elem[gan_wuxing(pillars[2][0])] += 1          # 日干本身也是一股力量（相战看全局）
    total = sum(elem.values()) or 1
    a, b = sorted(elem, key=lambda e: -elem[e])[:2]
    out = {"方法": "通关（滴天髓）", "出处": SRC_TONG, "相战": None}
    if elem[b] / total < 0.25:
        out["证据"] = f"最强两行 {a} {elem[a]:.1f}、{b} {elem[b]:.1f}，次强不足四分之一，不成相战"
        return out
    if KE[a] == b:
        kz, bk = a, b
    elif KE[b] == a:
        kz, bk = b, a
    else:
        out["证据"] = f"最强两行 {a}、{b} 相生或同气，不成相战"
        return out
    mid = SHENG[kz]
    have = [f"{'年月日时'[i]}{'干' if j == 0 else '支'}{ch}" for i, p in enumerate(pillars) for j, ch in enumerate(p)
            if (gan_wuxing(ch) if j == 0 else zhi_wuxing(ch)) == mid and not (i == 2 and j == 0)]
    out.update({"相战": f"{kz}克{bk}", "通关神": mid, "原局": have, "状态": "已通" if have else "待岁运",
                "证据": f"{kz} {elem[kz]:.1f}、{bk} {elem[bk]:.1f}，各占四分之一以上；{kz}生{mid}、{mid}生{bk}"})
    return out


def mark(pillars, gz: str) -> list:
    """一步大运 / 流年在从格、通关两法里的看法。"""
    es = [gan_wuxing(gz[0]), zhi_wuxing(gz[1])]
    tags = []
    c = cong(pillars)
    if c["判断"] != "不从":
        good = [e for e in es if e in c["喜"]]
        bad = [e for e in es if e in c["忌"]]
        v = ("喜" + "".join(good) if good else "") + ("忌" + "".join(bad) if bad else "")
        tags.append(f"{c['从神']}：{v or '平'}")
    t = tongguan(pillars)
    if t.get("通关神") and t["通关神"] in es:
        tags.append(f"通关{t['通关神']}（{t['相战']}）")
    return tags or ["无关"]


def report(pillars, yuns=None) -> str:
    c, t = cong(pillars), tongguan(pillars)
    L = [f"## 从格（滴天髓）：{c['判断']}" + (f"，{c['从神']}" if c.get("从神") else ""), f"- {c['证据']}"]
    if c.get("从神"):
        L.append(f"- 喜：{'、'.join(c['喜'])}；忌：{'、'.join(c['忌'])}" + (f"；{c['提示']}" if c.get("提示") else ""))
    L.append(f"## 通关（滴天髓）：{t['相战'] or '无相战'}")
    L.append(f"- {t['证据']}" + (f"；通关神{t['通关神']}，原局{'、'.join(t['原局']) or '没有'}（{t['状态']}）" if t.get("通关神") else ""))
    if yuns:
        L.append("- 大运：" + "；".join(f"{y} {'、'.join(mark(pillars, y))}" for y in yuns))
    L.append(f"_出处：{SRC_CONG}；{SRC_TONG}_")
    return "\n".join(L)


if __name__ == "__main__":
    import sys
    print(report(sys.argv[1:5] or ["庚寅", "戊寅", "庚午", "丙戌"]))
