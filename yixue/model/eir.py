"""CMLRS-EIR V0.2：传统情感与夫妻亲密关系**符号**研究（单盘、双盘对称、流年引动、紫微、候选盘）。

规则出处见 knowledge/eir_rules.json（逐条有书、版本、章节、行号、原文摘句，测试会核对）。
本模块只计算传统符号与关系，**不**输出、也不推断：真人性欲强弱、性吸引力、忠诚、实际性行为、
性生活和谐或满意度——这些字段恒为 None。真实亲密需求与满意度只能由双方自愿表达，本模块不收集。

原则：
- 合≠化：天干五合、地支六合只标「合」；合化一律 not_evaluated（EIR-B12）。
- 齐支≠成局：三合 / 三会 / 三刑三支齐只标「齐支」，并注明是否需两盘拼接（EIR-B13）。
- 本盘关系与跨盘关系分开；同一对位置只算一次；另给「不同关系类型」计数，避免重复计数。
- 双盘对称：compare(a, b) 与 compare(b, a) 的结果只是 A / B 互换。
- 神煞类符号（咸池、红艳、裸形、穷煞）一律标「仅参考」（EIR-B16：咸池驿马半推详）。
- 缺资料（性别、时柱、未安的星）→ 对应项为 None 并写明原因，不猜。
- 流派差异并列输出（咸池是否加四库本纳音限制；红艳三种取法）。
数据单源：合冲刑害读 yixue/data/ganzhi.json；咸池读 shensha.BY_SANHE；十二长生用 bazi.changsheng。
"""
from itertools import combinations, product

from ..common import GAN, ZHI, gan_wuxing, load, relation, shishen, zhi_wuxing

VERSION = "0.2"
NOTICE = "传统术数，仅供学习研究，不作人生、医疗、投资决策依据。"
FORBIDDEN = {"性欲": None, "夫妻生活质量": None, "实际吸引力": None, "忠诚": None, "实际性行为": None, "和谐分数": None}
CYCLE = {GAN[i % 10] + ZHI[i % 12] for i in range(60)}
_G = load("ganzhi")
PAIRS_GAN = {"天干五合": [tuple(x[:2]) for x in _G["tiangan_he"]]}
PAIRS_ZHI = {"地支六合": [tuple(x[:2]) for x in _G["liuhe"]], "地支六冲": [tuple(x) for x in _G["liuchong"]],
             "地支六害": [tuple(x) for x in _G["liuhai"]]}
XING = _G["xing"]
GROUPS = {"三合": [tuple(x[:3]) for x in _G["sanhe"]], "三会": [tuple(x[:3]) for x in _G["sanhui"]],
          "三刑": [tuple(XING["无恩之刑"]), tuple(XING["恃势之刑"])]}
POS = ["年", "月", "日", "时"]

# 红艳三种取法（EIR-B05/06/07）
HONGYAN = {
    "神峰甲": dict(zip(GAN, "午午寅未辰辰戌酉子申")),
    "神峰乙": dict(zip(GAN, "午申寅未辰辰戌酉子申")),
    "三命通会baizi": dict(zip(GAN, "午午寅未子辰戌酉巳申")),
}
SHENSHA_NOTE = "神煞类·仅参考（滴天髓·女命章：咸池驿马半推详）"


def _parse(pillars):
    if isinstance(pillars, str):
        pillars = pillars.split()
    pillars = list(pillars)
    if len(pillars) != 4:
        raise ValueError("需要四柱（年 月 日 时），时柱不详请写 None")
    for i, p in enumerate(pillars):
        if p is None:
            if i != 3:
                raise ValueError("只有时柱可以缺")
            continue
        if p not in CYCLE:
            raise ValueError(f"无效干支：{p}")
    return pillars


def _known(pillars):
    return [(i, p) for i, p in enumerate(pillars) if p is not None]


def _xing_pair(x, y):
    if x == y and x in XING["自刑"]:
        return "自刑"
    for k in ("无恩之刑", "恃势之刑", "无礼之刑"):
        if x != y and {x, y} <= set(XING[k]):
            return k
    return None


def _pair_relations(x_items, y_items, kind_pos):
    """x_items / y_items：[(柱位, 干或支)]。返回关系列表；kind_pos 区分干 / 支。"""
    out = []
    table = PAIRS_GAN if kind_pos == "干" else PAIRS_ZHI
    for (i, x), (j, y) in x_items_y(x_items, y_items):
        for kind, pairs in table.items():
            if (x, y) in pairs or (y, x) in pairs:
                out.append({"关系": kind, "符号": x + y, "a": i, "b": j})
        if kind_pos == "支":
            k = _xing_pair(x, y)
            if k:
                out.append({"关系": "三刑·" + k, "符号": x + y, "a": i, "b": j})
    return out


def x_items_y(x_items, y_items):
    if y_items is None:                       # 本盘：同一对位置只算一次
        return [(a, b) for a, b in combinations(x_items, 2)]
    return list(product(x_items, y_items))


def _groups(branches_a, branches_b=None):
    """三合 / 三会 / 三刑（无恩、恃势）齐支；注明是否需两盘拼接。只说齐支，不说成局 / 合化。"""
    sa = set(branches_a)
    sb = set(branches_b) if branches_b is not None else set()
    out = []
    for kind, pats in GROUPS.items():
        for pat in pats:
            s = set(pat)
            if s <= sa | sb:
                if branches_b is None or not (s <= sa or s <= sb):
                    out.append({"类型": kind, "支": "".join(pat), "需两盘拼接": branches_b is not None,
                                "成局或合化": "not_evaluated"})
    return out


def _xianchi(pillars, school):
    """咸池（EIR-B01/02/03）：以年支、日支三合局取沐浴位，看四柱何处见之。"""
    from .. import shensha
    from ..bazi import load_nayin
    table = shensha.BY_SANHE["咸池（桃花）"]
    out = []
    for base in (0, 2):
        if pillars[base] is None:
            continue
        target = table[shensha.SANHE[pillars[base][1]]]
        for i, p in _known(pillars):
            if i == base or p[1] != target:
                continue
            rec = {"起": POS[base] + "支" + pillars[base][1], "桃花支": target, "见于": POS[i] + "柱",
                   "日时": i in (2, 3), "rule": ["EIR-B01"] + (["EIR-B03"] if i in (2, 3) else []), "提示": SHENSHA_NOTE}
            if school == "四库本纳音":
                ny = load_nayin(p)[-1]                     # 纳音五行（如「海中金」→ 金）
                rec["纳音同类"] = ny == zhi_wuxing(p[1])
                rec["rule"].append("EIR-B02")
                if not rec["纳音同类"]:
                    continue
            out.append(rec)
    return out


def _spouse_star(day_gan, gender):
    """配偶星五行：男以我克者（财），女以克我者（官杀）。性别不详 → None。"""
    if gender not in ("男", "女"):
        return None
    me = gan_wuxing(day_gan)
    for w in "木火土金水":
        if relation(me, w) == ("我克" if gender == "男" else "克我"):
            return w


def single(pillars, gender=None, xianchi_school="通行"):
    """单盘符号。gender 为 None 时配偶星相关项为 None。"""
    from ..bazi import changsheng
    p = _parse(pillars)
    dg = p[2][0]
    known = _known(p)
    gans = [(i, x[0]) for i, x in known]
    zhis = [(i, x[1]) for i, x in known]
    canggan = load("ganzhi")["dizhi"]
    cg = {z["name"]: z["canggan"] for z in canggan}
    ss_count = {"食伤": 0, "财": 0, "官杀": 0, "比劫": 0, "印": 0}
    detail = []
    for i, g in gans:
        if i == 2:
            continue
        s = shishen(dg, g)
        detail.append({"位置": POS[i] + "干", "干": g, "十神": s, "层": "透干"})
    for i, z in zhis:
        for k, g in enumerate(cg[z]):
            detail.append({"位置": POS[i] + "支", "干": g, "十神": shishen(dg, g), "层": ["本气", "中气", "余气"][k]})
    cat = {"食神": "食伤", "伤官": "食伤", "正财": "财", "偏财": "财", "正官": "官杀", "七杀": "官杀",
           "比肩": "比劫", "劫财": "比劫", "正印": "印", "偏印": "印"}
    for d in detail:
        if d["层"] in ("透干", "本气"):                    # 只数透干与本气，中余气单列不计数，避免重复
            ss_count[cat[d["十神"]]] += 1
    star = _spouse_star(dg, gender)
    day_branch = p[2][1]
    gong = [r for r in _pair_relations([(2, day_branch)], [(i, z) for i, z in zhis if i != 2], "支")]
    muyu = {"日干沐浴支": next(z for z in ZHI if changsheng(dg, z) == "沐浴")}
    muyu["裸形"] = changsheng(dg, day_branch) == "沐浴"            # EIR-B04
    sp = None
    if star:
        sp_gans = [g for g in GAN if gan_wuxing(g) == star]
        sp_muyu = {g: next(z for z in ZHI if changsheng(g, z) == "沐浴") for g in sp_gans}
        sp = {"五行": star, "rule": ["EIR-B08" if gender == "男" else "EIR-B15"],
              "透干数": sum(1 for i, g in gans if i != 2 and gan_wuxing(g) == star),
              "本气数": sum(1 for i, z in zhis if gan_wuxing(cg[z][0]) == star),
              "中余气数": sum(1 for i, z in zhis for g in cg[z][1:] if gan_wuxing(g) == star),
              "配偶星天干沐浴位在四柱": sorted({z for g, z in sp_muyu.items() for _, zz in zhis if zz == z}),
              "日支月支本气为财官": [POS[i] for i, z in zhis if i in (1, 2) and
                                    relation(gan_wuxing(dg), gan_wuxing(cg[z][0])) in ("我克", "克我")]}
        if gender == "女":
            sp["替代夫星"] = None
            sp["替代夫星说明"] = "滴天髓原注替代夫星法（官太旺以伤官为夫等）未实现"
    hy = {k: [POS[i] + "支" for i, z in zhis if z == t[dg] and i != 2] + (["日支"] if day_branch == t[dg] else [])
          for k, t in HONGYAN.items()}
    return {
        "module": "CMLRS-EIR", "version": VERSION, "status": "research_only", "pillars": p,
        "时柱": "缺" if p[3] is None else "有", "性别": gender,
        "十神计数（透干+本气）": ss_count, "十神明细": detail,
        "配偶星": sp, "配偶星说明": None if sp else "性别不详，不定配偶星",
        "比劫分夺": {"比劫数": ss_count["比劫"], "rule": "EIR-B09"},
        "夫妻宫": {"日支": day_branch, "本盘关系": gong, "rule": "EIR-B11"},
        "本盘干关系": _pair_relations(gans, None, "干"), "本盘支关系": _pair_relations(zhis, None, "支"),
        "本盘齐支": _groups([z for _, z in zhis]),
        "咸池": _xianchi(p, xianchi_school), "咸池流派": xianchi_school,
        "红艳": {"各派": hy, "rule": ["EIR-B05", "EIR-B06", "EIR-B07"], "提示": SHENSHA_NOTE,
                 "流派一致": len({tuple(v) for v in hy.values()}) == 1},
        "沐浴": {**muyu, "rule": "EIR-B04", "提示": SHENSHA_NOTE},
        "合化": "not_evaluated", **FORBIDDEN, "notice": NOTICE,
    }


def compare(a, b, gender_a=None, gender_b=None):
    """双盘对称比较。只列跨盘关系；本盘关系见 single()。"""
    pa, pb = _parse(a), _parse(b)
    ka, kb = _known(pa), _known(pb)
    gan = _pair_relations([(i, p[0]) for i, p in ka], [(j, p[0]) for j, p in kb], "干")
    zhi = _pair_relations([(i, p[1]) for i, p in ka], [(j, p[1]) for j, p in kb], "支")
    rel = []
    for r in gan + zhi:
        rel.append({"关系": r["关系"], "符号": r["符号"], "A位": POS[r["a"]], "B位": POS[r["b"]],
                    "日柱相关": r["a"] == 2 or r["b"] == 2, "合化": "not_evaluated" if "合" in r["关系"] else None})
    distinct = sorted({(r["关系"], "".join(sorted(r["符号"]))) for r in rel})
    ea, eb = gan_wuxing(pa[2][0]), gan_wuxing(pb[2][0])
    sa, sb = _spouse_star(pa[2][0], gender_a), _spouse_star(pb[2][0], gender_b)
    return {
        "module": "CMLRS-EIR", "version": VERSION, "status": "research_only",
        "跨盘关系": rel, "按类计数（位置对）": _count(rel), "不同关系类型": [list(x) for x in distinct],
        "跨盘齐支": _groups([p[1] for _, p in ka], [p[1] for _, p in kb]),
        "日主": {"A": pa[2][0] + ea, "B": pb[2][0] + eb, "A对B": relation(ea, eb)},
        "配偶星互见": {"A配偶星": sa, "B日主五行": eb, "A配偶星即B日主": None if sa is None else sa == eb,
                   "B配偶星": sb, "A日主五行": ea, "B配偶星即A日主": None if sb is None else sb == ea,
                   "A配偶星在B盘": _whole(sa, kb), "B配偶星在A盘": _whole(sb, ka),
                   "说明": "整盘：透干（日干不算）、地支本气、藏干分别计数；2026-12-09 用户指出只比日主会漏看"},
        "日支": {"A": pa[2][1], "B": pb[2][1],
                 "关系": [r["关系"] for r in rel if r["A位"] == "日" and r["B位"] == "日" and len(r["符号"]) == 2
                          and r["符号"][0] in ZHI]},
        "合化": "not_evaluated", **FORBIDDEN, "notice": NOTICE,
    }


def _whole(elem, known):
    """对方整个盘里有多少个 elem：透干（日干不算）、地支本气、藏干。"""
    if elem is None:
        return None
    from ..common import load, zhi_wuxing
    canon = {d["name"]: d["canggan"] for d in load("ganzhi")["dizhi"]}
    tou = [f"{POS[i]}{p[0]}" for i, p in known if i != 2 and gan_wuxing(p[0]) == elem]
    ben = [f"{POS[i]}{p[1]}" for i, p in known if zhi_wuxing(p[1]) == elem]
    cang = [f"{POS[i]}{p[1]}藏{h}" for i, p in known for h in canon[p[1]][1:] if gan_wuxing(h) == elem]
    return {"透干": tou, "本气": ben, "藏干": cang, "有": bool(tou or ben or cang)}


def _count(rel):
    c = {}
    for r in rel:
        c[r["关系"]] = c.get(r["关系"], 0) + 1
    return c


def annual(pillars, year_gz, gender=None):
    """流年引动：流年干支与本盘日柱、咸池、红艳、日干沐浴、配偶星的关系。"""
    from ..bazi import changsheng
    p = _parse(pillars)
    if year_gz not in CYCLE:
        raise ValueError("无效流年干支")
    yg, yz = year_gz
    dg, dz = p[2]
    s = single(p, gender)
    star = _spouse_star(dg, gender)
    return {
        "流年": year_gz,
        "引动日支": [r["关系"] for r in _pair_relations([(2, dz)], [(9, yz)], "支")],
        "引动日干": [r["关系"] for r in _pair_relations([(2, dg)], [(9, yg)], "干")],
        "流年为咸池": sorted({x["起"] for x in _xianchi_targets(p) if x["桃花支"] == yz}),
        "流年为红艳": {k: t[dg] == yz for k, t in HONGYAN.items()},
        "穷煞（流年值日干沐浴）": changsheng(dg, yz) == "沐浴",
        "流年干为配偶星": None if star is None else gan_wuxing(yg) == star,
        "流年支本气为配偶星": None if star is None else gan_wuxing(load("ganzhi")["dizhi"][ZHI.index(yz)]["canggan"][0]) == star,
        "提示": SHENSHA_NOTE, "单盘": {"配偶星": s["配偶星"]}, **FORBIDDEN, "notice": NOTICE,
    }


def _xianchi_targets(p):
    from .. import shensha
    table = shensha.BY_SANHE["咸池（桃花）"]
    return [{"起": POS[b] + "支" + p[b][1], "桃花支": table[shensha.SANHE[p[b][1]]]} for b in (0, 2) if p[b]]


def dual_annual(a, b, year_gz, gender_a=None, gender_b=None):
    ra, rb = annual(a, year_gz, gender_a), annual(b, year_gz, gender_b)
    both = [k for k in ("引动日支", "流年为咸池") if ra[k] and rb[k]]
    return {"流年": year_gz, "A": ra, "B": rb, "两人同年引动": both, **FORBIDDEN, "notice": NOTICE}


# ---------- 紫微（EIR-Z01–Z06）----------
ZW_STARS = ("贪狼", "廉贞", "天姚", "红鸾", "天喜", "咸池")
ZW_PALACES = ("命宫", "夫妻", "福德")


def ziwei_symbols(chart):
    """chart：yixue.ziwei.paipan 的结果。未安的星标「安星缺失」，不假定存在。"""
    present = {s for ss in chart.stars.values() for s in ss}
    missing = [s for s in ZW_STARS if s not in present and s not in ("贪狼", "廉贞")]
    pal = {name: b for b, name in chart.palace_of.items()}
    out = {}
    for name in ZW_PALACES:
        b = pal.get(name)
        stars = chart.stars.get(b, [])
        out[name] = {"地支": ZHI[b], "相关星": [s for s in stars if s in ZW_STARS],
                     "四化": {s: chart.sihua[s] for s in stars if s in chart.sihua}}
    return {"宫位": out, "安星缺失": missing,
            "说明": "缺失的星需卷二安星诀实现（天姚、红鸾天喜见 PR #14；紫微咸池未实现），结论中对应项为未知",
            "rule": ["EIR-Z01", "EIR-Z02", "EIR-Z03", "EIR-Z04", "EIR-Z05", "EIR-Z06"], **FORBIDDEN, "notice": NOTICE}


# ---------- 边界时辰：候选盘 ----------
def single_candidates(year, month, day, hour, minute=0, gender=None, tz="Asia/Shanghai", tolerance_min=15, lng=None):
    """出生时刻有误差时，逐个候选盘算符号，并指出哪些符号随候选盘变化（不确定）。"""
    from clpm.temporal.candidates import candidates
    cands = candidates(year, month, day, hour, minute, gender or "男", tz, tolerance_min, lng)
    res = [{"pillars": ["".join(x) for x in c["pillars"]], "why": c["why"],
            "symbols": single(["".join(x) for x in c["pillars"]], gender)} for c in cands]
    keys = ("咸池", "红艳", "沐浴", "夫妻宫", "配偶星")
    unstable = [k for k in keys if len({repr(r["symbols"][k]) for r in res}) > 1]
    return {"候选数": len(res), "候选": res, "随候选变化的符号": unstable, **FORBIDDEN, "notice": NOTICE}


def symbols(pillars, annual_gz=None):
    """兼容 V0.1（PR #17）接口：四柱 + 可选流年。"""
    s = single(pillars)
    hits = [{"位置": x["起"][:2], "桃花支": x["桃花支"], "原局位置": [POS.index(h["见于"][0]) for h in s["咸池"]
                                                              if h["起"] == x["起"]],
             "流年命中": None if annual_gz is None else annual_gz[1] == x["桃花支"]} for x in _xianchi_targets(s["pillars"])]
    return {"module": "CMLRS-EIR", "status": "research_only", "version": VERSION,
            "source": "三命通会-四库本·卷二·论咸池（3973–3978 行）；通行取法，四库本纳音限制见 single(xianchi_school=)",
            "桃花取象": hits, **FORBIDDEN, "notice": NOTICE}


PEACH = {z: p for group, p in [("寅午戌", "卯"), ("巳酉丑", "午"), ("申子辰", "酉"), ("亥卯未", "子")] for z in group}
