"""格局法（《子平真诠》）：取月令定格，再按卷一「论用神成败救应」逐条核对成格、败格、带忌、救应。

不打分、不投票：每条输出「原文 + 本盘证据 + 成立 / 不成立」，由人综合。
条件说明（本盘）：
  透 = 年、月、时干透出（日干不算）；有 = 透出或在地支本气；藏 = 只在藏干里
  身强 / 身弱 用八字模型的强弱判断；刑冲月令 = 其他地支冲月支
原文出处：books/子平真诠.md 第九章（成第 86 行、败与带忌第 87 行、救应第 88–90 行），论正官第 268 行。
合（2026-12-10 修正，论十干合而不合第 53、55 行）：日干本身之合「不为合去」；两干之间隔着克其中一干的字，「合而不敢合」。
带忌、救应按第 87–90 行补全（煞逢食制印来护煞而财去印、刑冲会合以解、伤官生财透煞而煞逢合等）。
传统术数研究，原文是古人经验，不是验证过的结论。
"""
from __future__ import annotations

from ..common import gan_wuxing, load, shishen
from ..liunian import CHONG, GANHE, LIUHE, SANHE
from . import bazi_model as M

SRC = "子平真诠·论用神成败救应"
CAT = {"正官": "官", "七杀": "煞", "正财": "财", "偏财": "财", "正印": "印", "偏印": "枭",
       "食神": "食", "伤官": "伤", "比肩": "比", "劫财": "比"}
NAME = {"官": "正官", "煞": "七杀", "财": "财星", "印": "印星", "食": "食神", "伤": "伤官", "比": "比劫"}
LINE = {"成": 86, "败": 87, "忌": 87, "救": 90, "清": 268}
KE = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}


def _parse(pillars):
    canon = {d["name"]: d["canggan"] for d in load("ganzhi")["dizhi"]}
    day = pillars[2][0]
    tou, ben, cang = [], [], []
    for i, p in enumerate(pillars):
        if i != 2:
            tou.append(CAT[shishen(day, p[0])])
        hs = canon[p[1]]
        ben.append(CAT[shishen(day, hs[0])])
        cang += [CAT[shishen(day, h)] for h in hs]
    return day, tou, ben, cang


class Chart:
    def __init__(self, pillars):
        self.pillars = list(pillars)
        self.day, self.tou_, self.ben, self.cang = _parse(self.pillars)
        p = M.predict(" ".join(self.pillars), "甲子")
        self.qr = p.strength["强弱"]
        self.geju = p.geju
        self.strong = "强" in self.qr

    def tou(self, k):
        return k in self.tou_ or (k == "印" and "枭" in self.tou_)

    def you(self, k):
        ks = ("印", "枭") if k == "印" else (k,)
        return any(x in self.tou_ or x in self.ben for x in ks)

    def n(self, k):
        ks = ("印", "枭") if k == "印" else (k,)
        return sum(self.tou_.count(x) + self.ben.count(x) for x in ks)

    def shi(self, k):                      # 食伤合看
        return self.you("食") or self.you("伤")

    def month_chong(self):
        mz = self.pillars[1][1]
        return [self.pillars[i][1] for i in (0, 2, 3) if CHONG[self.pillars[i][1]] == mz]

    def stem_of(self, k):
        return [p[0] for i, p in enumerate(self.pillars) if i != 2 and CAT[shishen(self.day, p[0])] == k]

    def he(self, k):
        """k 的透干有没有被别的天干合去。
        日干本身之合不算（论十干合而不合第 55 行：「是我之官，是我合之，何为合去」）；
        中间隔着克其中一干的字，合而不敢合（第 53 行）。"""
        pos = [i for i in (0, 1, 3) if CAT[shishen(self.day, self.pillars[i][0])] == k]
        for i in pos:
            g = self.pillars[i][0]
            for j in (0, 1, 3):
                o = self.pillars[j][0]
                if j == i or not GANHE.get(frozenset(g + o)):
                    continue
                mid = [self.pillars[t][0] for t in range(min(i, j) + 1, max(i, j))]
                if any(KE[gan_wuxing(m)] in (gan_wuxing(g), gan_wuxing(o)) for m in mid):
                    continue
                return True
        return False

    def month_huihe(self):
        """月支与其他地支六合，或三合局中的另外两支都在：刑冲而会合以解之（第 88 行）。"""
        mz = self.pillars[1][1]
        zs = [self.pillars[i][1] for i in (0, 2, 3)]
        if any(LIUHE.get(frozenset(mz + z)) for z in zs if z != mz):
            return True
        return any(mz in tri and all(x in zs for x in tri if x != mz) for tri, _ in SANHE)

    def ev(self):
        return {k: ("透" if self.tou(k) else "本气" if self.you(k) else "藏" if k in self.cang else "无")
                for k in ("官", "煞", "财", "印", "枭", "食", "伤", "比")}


def _r(kind, text, ok, why):
    return {"类": kind, "原文": text, "本盘": "成立" if ok else "不成立", "证据": why,
            "出处": f"{SRC}（books/子平真诠.md 第 {LINE[kind]} 行）" if kind != "清" else "子平真诠·论正官（第 268 行）"}


def rules(c: Chart) -> list:
    g = c.geju.replace("格", "")
    e = c.ev()
    s = lambda *ks: "，".join(f"{NAME.get(k, k)}{e[k]}" for k in ks)
    out = []
    if g == "正官":
        ch = c.month_chong()
        out += [_r("成", "官逢财印，又无刑冲破害，官格成也", (c.you("财") or c.you("印")) and not ch,
                   s("财", "印") + (f"；月令被{''.join(ch)}冲" if ch else "；月令无冲")),
                _r("败", "官逢伤克刑冲，官格败也", c.tou("伤") or bool(ch), s("伤") + (f"；月令被冲" if ch else "")),
                _r("忌", "正官逢财而又逢伤", c.you("财") and c.tou("伤"), s("财", "伤")),
                _r("忌", "透官而又逢合", c.tou("官") and c.he("官"), "官星透干" + ("被合" if c.he("官") else "未被合") if c.tou("官") else "官星不透"),
                _r("救", "官逢伤而透印以解之", c.tou("伤") and c.tou("印"), s("伤", "印")),
                _r("救", "刑冲而会合以解之", bool(ch) and c.month_huihe(), ("月令被冲，" + ("有会合" if c.month_huihe() else "无会合")) if ch else "月令无冲"),
                _r("清", "混煞贵乎取清（官煞并见，要合煞或制煞）", c.you("煞") and (c.he("煞") or c.tou("食") or c.tou("伤")),
                   s("煞", "食", "伤") + ("；七杀被合" if c.he("煞") else "") if c.you("煞") else "不见七杀，不混")]
    elif g in ("正财", "偏财"):
        out += [_r("成", "财生官旺，或财逢食生而身强带比，或财格透印而位置妥贴", c.you("官")
                   or (c.shi("食") and c.strong and c.you("比")) or c.tou("印"), s("官", "食", "比", "印") + f"；{c.qr}"),
                _r("败", "财轻比重，财透七煞，财格败也", c.n("比") > c.n("财") or c.tou("煞"), f"比劫 {c.n('比')}、财 {c.n('财')}；" + s("煞")),
                _r("忌", "财旺生官而又逢伤逢合", c.you("官") and (c.tou("伤") or c.he("官")), s("官", "伤") + ("；官被合" if c.he("官") else "")),
                _r("救", "财逢劫而透食以化之，生官以制之", c.you("比") and (c.tou("食") or c.tou("官")), s("比", "食", "官")),
                _r("救", "逢煞而食神制煞以生财，或存财而合煞", c.tou("煞") and (c.shi("食") or c.he("煞")), s("煞", "食", "伤") + ("；七杀被合" if c.he("煞") else ""))]
    elif g in ("正印", "偏印"):
        out += [_r("成", "印轻逢煞，或官印双全，或身印两旺而用食伤泄气，或印多逢财而财透根轻", c.you("煞") or c.you("官")
                   or (c.strong and (c.tou("食") or c.tou("伤"))) or (c.n("印") >= 2 and c.tou("财")), s("煞", "官", "食", "伤", "财") + f"；{c.qr}"),
                _r("败", "印轻逢财，或身强印重而透煞，印格败也", (c.n("印") <= 1 and c.tou("财")) or (c.strong and c.tou("煞")), s("印", "财", "煞") + f"；{c.qr}"),
                _r("忌", "印透食以泄气，而又遇财露；透煞以生印，而又透财", (c.tou("食") or c.tou("煞")) and c.tou("财"), s("食", "煞", "财")),
                _r("救", "印逢财而劫财以解之，或合财而存印", c.tou("财") and (c.tou("比") or c.he("财")), s("财", "比"))]
    elif g == "食神":
        out += [_r("成", "食神生财，或食带煞而无财，弃食就煞而透印", c.you("财") or (c.you("煞") and not c.you("财")), s("财", "煞", "印")),
                _r("败", "食神逢枭，或生财露煞", c.tou("枭") or (c.you("财") and c.tou("煞")), s("枭", "财", "煞")),
                _r("忌", "食神带煞印而又逢财", c.you("煞") and c.you("印") and c.tou("财"), s("煞", "印", "财")),
                _r("救", "食逢枭而就煞以成格，或生财以护食", c.tou("枭") and (c.tou("煞") or c.tou("财")), s("枭", "煞", "财"))]
    elif g == "七杀":
        out += [_r("成", "身强七煞逢制", c.strong and c.shi("食"), f"{c.qr}；" + s("食", "伤")),
                _r("败", "七煞逢财无制", c.you("财") and not c.shi("食"), s("财", "食", "伤")),
                _r("忌", "七煞逢食制而又逢印", c.shi("食") and c.tou("印"), s("食", "伤", "印")),
                _r("救", "煞逢食制，印来护煞，而逢财以去印存食", c.shi("食") and c.tou("印") and c.tou("财"), s("食", "印", "财"))]
    elif g == "伤官":
        jinshui = gan_wuxing(c.day) == "金" and c.pillars[1][1] in "亥子丑"
        out += [_r("成", "伤官生财，或伤官佩印而伤官旺、印有根，或伤官旺身主弱而透煞印，或伤官带煞而无财",
                   c.you("财") or c.you("印") or (not c.strong and c.tou("煞")) or (c.you("煞") and not c.you("财")), s("财", "印", "煞") + f"；{c.qr}"),
                _r("败", "伤官非金水而见官，或生财带煞，或佩印而伤轻身旺", (c.tou("官") and not jinshui)
                   or (c.you("财") and c.tou("煞")) or (c.you("印") and c.strong and c.n("伤") <= 1),
                   s("官", "财", "煞", "印") + ("；金水伤官，见官不忌" if jinshui else "")),
                _r("忌", "伤官生财而财又逢合；佩印而印又遭伤，透财而逢煞", (c.you("财") and c.he("财")) or (c.tou("印") and c.tou("财"))
                   or (c.tou("财") and c.tou("煞")), s("财", "印", "煞") + ("；财被合" if c.he("财") else "")),
                _r("救", "伤官生财透煞而煞逢合", c.you("财") and c.tou("煞") and c.he("煞"), s("财", "煞") + ("；七杀被合" if c.he("煞") else ""))]
    elif g in ("月刃", "建禄", "月劫"):
        out += [_r("成", "透官煞而露财印（阳刃）；建禄月劫透官而逢财印，透财而逢食伤，透煞而遇制伏",
                   (c.tou("官") and (c.you("财") or c.you("印"))) or (c.tou("财") and c.shi("食")) or (c.tou("煞") and c.shi("食"))
                   or (g == "月刃" and (c.tou("官") or c.tou("煞"))), s("官", "煞", "财", "印", "食", "伤")),
                _r("败", "阳刃无官煞；建禄月劫无财官，透煞印", (g == "月刃" and not (c.you("官") or c.you("煞")))
                   or (g != "月刃" and not (c.you("财") or c.you("官"))), s("官", "煞", "财")),
                _r("救", "阳刃用官煞带伤食而重印以护之；建禄月劫用官遇伤而伤被合，用财带煞而煞被合",
                   (g == "月刃" and (c.you("官") or c.you("煞")) and c.shi("食") and c.n("印") >= 2)
                   or (g != "月刃" and ((c.tou("官") and c.he("伤")) or (c.tou("财") and c.he("煞")))), s("官", "煞", "伤", "印"))]
    return out


def analyze(pillars) -> dict:
    pillars = [p if isinstance(p, str) else "".join(p) for p in pillars]
    c = Chart(pillars)
    rs = rules(c)
    return {"方法": "格局（子平真诠）", "格局": c.geju, "强弱": c.qr, "十神分布": c.ev(), "逐条核对": rs,
            "说明": "月令取格；成格、败格、带忌、救应逐条核对，不打分不投票"}


def report(pillars) -> str:
    a = analyze(pillars)
    L = [f"## 格局（子平真诠）：{a['格局']}，{a['强弱']}",
         "- 十神：" + "，".join(f"{NAME.get(k, k)}{v}" for k, v in a["十神分布"].items() if v != "无")]
    for r in a["逐条核对"]:
        L.append(f"- {'✅' if r['本盘'] == '成立' else '✗'}〔{r['类']}〕{r['原文']}  ← {r['证据']}")
    return "\n".join(L)


if __name__ == "__main__":
    import sys
    print(report(sys.argv[1:] or ["丁卯", "己酉", "甲子", "庚午"]))
