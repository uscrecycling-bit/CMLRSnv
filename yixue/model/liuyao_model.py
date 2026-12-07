"""六爻推演模型 V0.1：定用神 → 逐条规则判断 → 打分 → 吉凶。

每条规则来自 rules_liuyao.json（含出处）。predict() 返回分数、吉凶和命中的规则，
所以每个结论都能追溯到古书哪一章。
"""
import json
from dataclasses import dataclass, field
from pathlib import Path

from ..common import relation, zhi_wuxing
from .. import liuyao as L

RULES = json.loads((Path(__file__).parent / "rules_liuyao.json").read_text(encoding="utf-8"))
RULE = {r["id"]: r for r in RULES["rules"]}
ZHI = "子丑寅卯辰巳午未申酉戌亥"


def choose_yongshen(question: str) -> str:
    ys = RULES["yongshen"]
    if any(k in question for k in ys["self_first"]):
        return "世"
    for lq, keys in ys["kin"]:
        if any(k in question for k in keys):
            return lq
    for lq, keys in ys["matter"]:
        if any(k in question for k in keys):
            return lq
    return ys["default"]


def _pick_line(c, lq):
    if lq == "世":
        return c.yaos[c.shi - 1]
    cands = c.by_liuqin(lq)
    if not cands:
        return None
    for test in (lambda y: y.moving, lambda y: y.pos == c.shi, lambda y: y.zhi not in c.kong):
        hit = [y for y in cands if test(y)]
        if hit:
            return hit[0]
    return cands[0]


def _wangxiang(month, wx):
    r = relation(wx, zhi_wuxing(month))
    return r in ("同", "生我")


@dataclass
class Prediction:
    yongshen: str
    line: object
    score: float
    verdict: str
    fired: list = field(default_factory=list)      # [(规则id, 分数)]

    def explain(self) -> str:
        out = [f"用神：{self.yongshen}" + (f"（{self.line.liuqin}{self.line.zhi}{self.line.wuxing}，第{self.line.pos}爻）" if self.line else "（不上卦）")]
        for rid, w in self.fired:
            r = RULE[rid]
            out.append(f"- {'+' if w > 0 else ''}{w}　{r['name']}　〔{r['source']}〕")
        out.append(f"合计 {self.score:+.1f} → **{self.verdict}**")
        return "\n".join(out)


def features(c, question):
    """返回 (用神名, 用神爻, 命中的规则 id 列表)。学习层也用这个。"""
    lq = choose_yongshen(question)
    y = _pick_line(c, lq)
    fired = []
    if y is None:
        return lq, None, ["LY-R15"]
    wx = y.wuxing
    mon, day_z = c.month, c.day[1]
    m_rel = relation(wx, zhi_wuxing(mon))
    d_rel = relation(wx, zhi_wuxing(day_z))
    wang = m_rel in ("同", "生我")
    if wang:
        fired.append("LY-R01")
    if L.CHONG[mon] == y.zhi:
        fired.append("LY-R03")
    elif m_rel == "克我":
        fired.append("LY-R02")
    if d_rel in ("同", "生我"):
        fired.append("LY-R04")
    elif d_rel == "克我":
        fired.append("LY-R05")
    if L.CHONG[day_z] == y.zhi and not y.moving:
        fired.append("LY-R06" if wang else "LY-R07")
    if y.zhi in c.kong and not y.moving:
        fired.append("LY-R08")
    for o in c.yaos:
        if o.moving and o is not y:
            r = relation(wx, o.wuxing)
            if r == "生我":
                fired.append("LY-R09")
                break
    for o in c.yaos:
        if o.moving and o is not y and relation(wx, o.wuxing) == "克我":
            fired.append("LY-R10")
            break
    if y.moving:
        bw = zhi_wuxing(y.bian_zhi)
        br = relation(wx, bw)
        if br == "生我":
            fired.append("LY-R11")
        elif br == "克我":
            fired.append("LY-R12")
        if y.bian_zhi == L.MU.get(wx) or (y.bian_zhi == L.CHONG[L.CHANGSHENG[wx]]):
            fired.append("LY-R13")
        if L.CHONG[mon] == y.bian_zhi or y.bian_zhi in c.kong:
            fired.append("LY-R14")
        if bw == wx:
            step = (ZHI.index(y.bian_zhi) - ZHI.index(y.zhi)) % 12
            if step == 1:
                fired.append("LY-R18")
            elif step == 11:
                fired.append("LY-R19")
    if L.MU.get(wx) == day_z:
        fired.append("LY-R16")
    if L.CHANGSHENG.get(wx) == day_z:
        fired.append("LY-R17")
    return lq, y, fired


def predict(gua_text, month, day, question, weights=None) -> Prediction:
    w = weights or {r["id"]: r["weight"] for r in RULES["rules"]}
    c = L.paipan(gua_text, month, day)
    lq, y, fired = features(c, question)
    pairs = [(rid, w[rid]) for rid in fired]
    score = sum(v for _, v in pairs)
    return Prediction(lq, y, score, "吉" if score >= 0 else "凶", pairs)
