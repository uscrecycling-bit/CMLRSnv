"""八字推演模型 V0.1：强弱 → 格局 → 喜忌（扶抑 + 调候）→ 大运吉凶。

每一步都对应 rules_bazi.json 里一条有出处的规则；predict 的输出列出用到了哪些规则。
"""
import json
from dataclasses import dataclass, field
from pathlib import Path

from .. import bazi as B
from ..common import ZHI, gan_wuxing, load, relation, shishen, zhi_wuxing

RULES = json.loads((Path(__file__).parent / "rules_bazi.json").read_text(encoding="utf-8"))
R = {r["id"]: r for r in RULES["rules"]}
CHONG = {"子": "午", "丑": "未", "寅": "申", "卯": "酉", "辰": "戌", "巳": "亥"}
CHONG.update({v: k for k, v in list(CHONG.items())})
LU = {"甲": "寅", "乙": "卯", "丙": "巳", "丁": "午", "戊": "巳", "己": "午", "庚": "申", "辛": "酉", "壬": "亥", "癸": "子"}
REN = {"甲": "卯", "丙": "午", "戊": "午", "庚": "酉", "壬": "子"}     # 阳刃（阳干）
WINTER, SUMMER = "亥子丑", "巳午未"


def _by_rel(me, rel):
    return next(w for w in "木火土金水" if relation(me, w) == rel)


def yongshen(b, st) -> tuple:
    """V0.3 定用神：调候优先（冬夏），其余按病药取用。返回 (用神五行, 依据规则 id)。"""
    me, r, s = st["日主五行"], st["帮扶占比"], b.wuxing_score
    mz = b.pillars[1][1]
    if mz in WINTER:
        return "火", "BZ-R12"
    if mz in SUMMER:
        return "水", "BZ-R12"
    grp = {rel: s[_by_rel(me, rel)] for rel in ("同", "生我", "我生", "我克", "克我")}
    if r >= R["BZ-R09"]["params"]["threshold"]:
        return (_by_rel(me, "我生") if grp["我生"] > 0.5 else _by_rel(me, "生我")), "BZ-R11"
    if r <= R["BZ-R10"]["params"]["threshold"]:
        return _by_rel(me, max(("我生", "我克", "克我"), key=lambda k: grp[k])), "BZ-R11"
    if r < 0.5:
        sick = max(("我生", "我克", "克我"), key=lambda k: grp[k])
        return _by_rel(me, {"克我": "生我", "我克": "同", "我生": "生我"}[sick]), "BZ-R11"
    if grp["生我"] > grp["同"]:
        return _by_rel(me, "我克"), "BZ-R11"
    return (_by_rel(me, "克我") if grp["克我"] >= 1.0 else _by_rel(me, "我生")), "BZ-R11"


def yun_score_v3(gz: str, ys: str) -> float:
    w = R["BZ-R13"]["weights"]

    def f(x):
        if x == ys:
            return w["用"]
        rel = relation(ys, x)
        return {"生我": w["生用"], "克我": w["克用"], "我克": w["耗用"]}.get(rel, 0.0)
    zw = R["BZ-R06"]["weights"]
    return round(f(gan_wuxing(gz[0])) * zw["gan"] + f(zhi_wuxing(gz[1])) * zw["zhi"], 2)


@dataclass
class BaziPrediction:
    bazi: str
    strength: dict
    geju: str
    xiji: dict                       # 五行 -> 分（正为喜）
    yongshen: str = ""
    dayun: list = field(default_factory=list)   # [(干支, 分, 吉/平/凶)]
    used: list = field(default_factory=list)    # 用到的规则 id

    def explain(self) -> str:
        s = self.strength
        xi = [k for k, v in sorted(self.xiji.items(), key=lambda x: -x[1]) if v > 0]
        ji = [k for k, v in sorted(self.xiji.items(), key=lambda x: x[1]) if v < 0]
        out = [f"命盘：{self.bazi}",
               f"- 日主 {s['日主五行']}，帮扶占比 {s['帮扶占比']} → **{s['强弱']}**〔{R['BZ-R01']['source']}〕",
               f"- 格局：**{self.geju}**〔{R['BZ-R05']['source']}〕",
               f"- 用神：**{self.yongshen}**〔{R[self.used[-1] if self.used[-1] in ('BZ-R11', 'BZ-R12') else 'BZ-R11']['source']}〕",
               f"- 喜：{'、'.join(xi) or '—'}；忌：{'、'.join(ji) or '—'}",
               "  " + "，".join(f"{k}{v:+.1f}" for k, v in self.xiji.items())]
        for rid in self.used:
            if rid in ("BZ-R02", "BZ-R03", "BZ-R04", "BZ-R09", "BZ-R10"):
                out.append(f"  · {R[rid]['name']}〔{R[rid]['source']}〕")
        if self.dayun:
            out.append("- 大运：" + "　".join(f"{g}{v}({x:+.1f})" for g, x, v in self.dayun))
            src = [R[r]["source"] for r in self.used if r in ("BZ-R06", "BZ-R07", "BZ-R13")]
            out.append(f"  〔{'；'.join(dict.fromkeys(src))}〕")
        return "\n".join(out)


def geju(b) -> str:
    dm = b.day_master
    mz = b.pillars[1][1]
    if LU[dm] == mz:
        return "建禄格"
    if REN.get(dm) == mz:
        return "月刃格"
    hidden = [d["canggan"] for d in load("ganzhi")["dizhi"] if d["name"] == mz][0]
    shown = [g for i, (g, _) in enumerate(b.pillars) if i != 2]
    # 本气优先，透出者定格；比劫不作格（子平真诠：月劫不论格，另寻财官）
    for h in hidden:
        if h in shown and shishen(dm, h) not in ("比肩", "劫财"):
            return shishen(dm, h) + "格"
    for h in hidden:
        if shishen(dm, h) not in ("比肩", "劫财"):
            return shishen(dm, h) + "格"
    return "月劫格"


def xiji(b, st) -> tuple:
    me = st["日主五行"]
    used = ["BZ-R01", "BZ-R05"]
    score = {w: 0.0 for w in "木火土金水"}
    ratio = st["帮扶占比"]
    if ratio >= R["BZ-R09"]["params"]["threshold"]:                 # 从强 / 专旺
        tb = R["BZ-R09"]["weights"]
        for w in score:
            score[w] += tb.get(relation(me, w), 0.0)
        used.append("BZ-R09")
        table = {}
    elif ratio <= R["BZ-R10"]["params"]["threshold"]:               # 从弱
        others = {w: v for w, v in b.wuxing_score.items() if relation(me, w) in ("我生", "我克", "克我")}
        top = max(others, key=others.get)
        tb = R["BZ-R10"]["weights"]
        score[top] += tb["最旺异党"]
        for w in score:
            if w != top and relation(w, top) == "我生":
                score[w] += tb["生最旺"]
            if relation(me, w) in ("同", "生我"):
                score[w] += tb[relation(me, w)]
        used.append("BZ-R10")
        table = {}
    elif st["强弱"] == "偏强":
        table, used = R["BZ-R02"]["weights"], used + ["BZ-R02"]
    elif st["强弱"] == "偏弱":
        table, used = R["BZ-R03"]["weights"], used + ["BZ-R03"]
    else:
        table = {}
    for w in score:
        score[w] += table.get(relation(me, w), 0.0)
    mz = b.pillars[1][1]
    if mz in WINTER:
        score["火"] += R["BZ-R04"]["weight"]
        used.append("BZ-R04")
    elif mz in SUMMER:
        score["水"] += R["BZ-R04"]["weight"]
        used.append("BZ-R04")
    return {k: round(v, 2) for k, v in score.items()}, used


def yun_score(gz: str, fav: dict, month_zhi: str) -> float:
    w = R["BZ-R06"]["weights"]
    s = fav[gan_wuxing(gz[0])] * w["gan"] + fav[zhi_wuxing(gz[1])] * w["zhi"]
    if CHONG[gz[1]] == month_zhi:
        s += R["BZ-R07"]["weight"]
    return round(s, 2)


def verdict(x: float) -> str:
    p = R["BZ-R08"]["params"]
    return "吉" if x > p["good"] else ("凶" if x < p["bad"] else "平")


def predict(bazi_text: str, dayun_text: str = "", version: str = "0.3") -> BaziPrediction:
    """version="0.3"：用神法（调候优先 + 病药）判大运；"0.2"：旧的五行喜忌打分（留作对照）。"""
    b = B.from_pillars(bazi_text)
    st = B.strength(b)
    fav, used = xiji(b, st)
    ys, ys_rule = yongshen(b, st)
    yun = []
    for g in dayun_text.split():
        x = yun_score_v3(g, ys) if version == "0.3" else yun_score(g, fav, b.pillars[1][1])
        yun.append((g, x, verdict(x)))
    if yun:
        used += ["BZ-R06", "BZ-R13", "BZ-R08"] if version == "0.3" else ["BZ-R06", "BZ-R07", "BZ-R08"]
    used.append(ys_rule)
    p = BaziPrediction(bazi_text, st, geju(b), fav, ys, yun, used)
    return p


def predict_birth(year, month, day, hour, minute=0, gender="男") -> BaziPrediction:
    b = B.paipan(year, month, day, hour, minute, gender)
    return predict(b.text, " ".join(g for _, _, g in b.dayun))
