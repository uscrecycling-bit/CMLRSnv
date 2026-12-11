"""多方法分析报告：扶抑、调候、格局、神煞各走各的推理，大运也按每种方法各给一个看法。

原则（用户 2026-12-08 定）：不投票、不打分合成；每种方法讲清楚依据（原文出处）和本盘证据，
方法之间的一致与冲突直接列出来，综合判断留给人。
用法：python -m yixue.model.multi 丁卯 己酉 甲子 庚午 [--yun 戊申,丁未,...]
传统术数研究，各方法都是古人经验，没有一种经过验证。
"""
from __future__ import annotations

from ..common import gan_wuxing, shishen, zhi_wuxing
from .. import shensha as SS
from . import bazi_model as M
from . import geju_zp as GZ
from . import tiaohou as TH
from . import bingyao as BY
from . import congge as CG
from . import mangpai as MP
from . import gufa as GF

BENQI = dict(zip("子丑寅卯辰巳午未申酉戌亥", "癸己甲乙戊丙丁己庚辛戊壬"))
CAT = GZ.CAT
# 《子平真诠》各格「取运」章的大意：喜 / 忌的十神（只作该方法的看法）
YUN_XIJI = {
    "正官": ({"财", "印", "枭"}, {"伤", "煞"}, "论正官取运（第 274 行起）"),
    "正财": ({"官", "食", "伤"}, {"比", "煞"}, "论财取运（第 297 行起）"),
    "偏财": ({"官", "食", "伤"}, {"比", "煞"}, "论财取运（第 297 行起）"),
    "正印": ({"官", "煞", "比"}, {"财"}, "论印绶取运（第 313 行起）"),
    "偏印": ({"官", "煞", "比"}, {"财"}, "论印绶取运（第 313 行起）"),
    "食神": ({"财", "比"}, {"枭", "官"}, "论食神取运（第 332 行起）"),
    "七杀": ({"食", "伤", "印", "枭"}, {"财"}, "论偏官取运（第 352 行起）"),
    "伤官": ({"财", "印", "枭"}, {"官"}, "论伤官取运（第 372 行起）"),
    "月刃": ({"官", "煞", "财"}, {"比", "伤"}, "论阳刃取运（第 389 行起）"),
    "建禄": ({"官", "煞", "财", "食", "伤"}, {"比", "印", "枭"}, "论建禄月劫取运（第 409 行起）"),
    "月劫": ({"官", "煞", "财", "食", "伤"}, {"比", "印", "枭"}, "论建禄月劫取运（第 409 行起）"),
}
WORD = {"官": "正官", "煞": "七杀", "财": "财", "印": "印", "枭": "偏印", "食": "食神", "伤": "伤官", "比": "比劫"}


SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}


def wushen(yong):
    """传统五神：用神、喜神（生用神）、忌神（克用神）、仇神（生忌神）、闲神（其余）。"""
    xi = next(e for e, t in SHENG.items() if t == yong)
    ji = next(e for e, t in KE.items() if t == yong)
    chou = next(e for e, t in SHENG.items() if t == ji)
    xian = [e for e in SHENG if e not in (yong, xi, ji, chou)]
    return {"用神": yong, "喜神": xi, "忌神": ji, "仇神": chou, "闲神": xian[0] if xian else None}


def fuyi(pillars):
    p = M.predict(" ".join(pillars), "甲子")
    xj = {e: round(w, 2) for e, w in p.xiji.items()}
    ws = wushen(p.yongshen) if p.yongshen in SHENG else None
    note = []
    if ws and xj.get(ws["用神"], 0) < 0:
        note.append(f"模型用神{ws['用神']}，但喜忌分里{ws['用神']}为负（{xj[ws['用神']]:+.2f}）：两项不一致，列出待查")
    return {"五神": ws, "五神备注": note, "方法": "扶抑（强弱定用神）", "强弱": p.strength["强弱"], "帮扶占比": p.strength.get("帮扶占比"),
            "喜": [e for e, w in sorted(xj.items(), key=lambda t: -t[1]) if w > 0.2],
            "忌": [e for e, w in sorted(xj.items(), key=lambda t: t[1]) if w < -0.2],
            "用神": p.yongshen, "喜忌分": xj, "依据": "八字模型 BZ 规则（强弱 → 喜忌）"}


def yun_views(pillars, yun: str, fy, th, gz) -> dict:
    day = pillars[2][0]
    p = M.predict(" ".join(pillars), yun)
    es = {gan_wuxing(yun[0]), zhi_wuxing(yun[1])}
    # 扶抑：模型本身对这步运的判断
    v1 = f"{p.dayun[0][2]}（{p.dayun[0][1]:+.2f}）"
    if fy.get("五神"):
        hit = [k for k in ("用神", "喜神", "忌神", "仇神") if fy["五神"][k] in es]
        if hit:
            v1 += "，见" + "、".join(f"{k}{fy['五神'][k]}" for k in hit)
    # 调候：运里有没有取用次序里的字（同五行算得）
    order = th["取用次序"]
    got = [g for g in order if gan_wuxing(g) in es or g in yun]
    v2 = ("得调候用神" + "、".join(got[:2])) if got else ("不见调候用神" + "、".join(order[:2]) if order else "原文未说取用")
    if order and gan_wuxing(order[0]) in es:
        v2 = "得首要调候用神" + order[0]
    # 格局：运干、运支的十神在本格取运里是喜是忌
    g = gz["格局"].replace("格", "")
    xi, ji, _ = YUN_XIJI.get(g, (set(), set(), ""))
    if g in ("正印", "偏印") and "强" in fy["强弱"]:
        # 印重身强：子平真诠「印多逢财而财透根轻」——喜财、食伤，忌印、比劫与生印的官杀（2026-12-09 修正）
        xi, ji = {"财", "食", "伤"}, {"印", "枭", "比", "官", "煞"}
    cats = [CAT[shishen(day, yun[0])], CAT[shishen(day, BENQI[yun[1]])]]
    tags = [("喜" if c in xi else "忌" if c in ji else "平") + WORD[c] for c in cats]
    v3 = "干" + tags[0] + "、支" + tags[1]
    v4 = "、".join(BY.analyze(pillars, [yun])["大运"][0]["看法"])
    v5 = "、".join(CG.mark(pillars, yun))
    v6 = "、".join(MP.yun_view(pillars, yun))
    return {"运": yun, "扶抑": v1, "调候": v2, "格局": v3, "病药": v4, "从格通关": v5, "盲派": v6}


def conflicts(fy, th) -> list:
    out = []
    for g in th["取用次序"][:2]:
        e = gan_wuxing(g)
        if e in fy["忌"]:
            out.append(f"调候以{g}（{e}）为用，扶抑却把{e}列为忌")
    return out


def analyze(pillars, yuns=None) -> dict:
    pillars = [p if isinstance(p, str) else "".join(p) for p in pillars]
    fy, th, gz = fuyi(pillars), TH.analyze(pillars), GZ.analyze(pillars)
    ss = SS.find([(p[0], p[1]) for p in pillars])
    return {"四柱": pillars, "扶抑": fy, "调候": th, "格局": gz,
            "神煞": [{"神煞": x["name"], "位置": x["pillar"], "含义": x["meaning"], "出处": x["source"]} for x in ss],
            "大运": [yun_views(pillars, y, fy, th, gz) for y in (yuns or [])],
            "病药": BY.analyze(pillars),
            "从格": CG.cong(pillars), "通关": CG.tongguan(pillars), "盲派": MP.analyze(pillars), "古法": GF.analyze(pillars),
            "方法冲突": conflicts(fy, th) + BY.analyze(pillars)["与调候"],
            "说明": "各方法分开推理，不投票、不打分；综合判断留给人"}


def report(pillars, yuns=None) -> str:
    a = analyze(pillars, yuns)
    fy = a["扶抑"]
    L = [f"# 多方法分析：{' '.join(a['四柱'])}", "",
         f"## 一、扶抑：{fy['强弱']}（帮扶占比 {fy['帮扶占比']}）",
         f"- 喜：{'、'.join(fy['喜']) or '无'}；忌：{'、'.join(fy['忌']) or '无'}；用神：{fy['用神']}",
         ("- 五神：" + "、".join(f"{k}{v}" for k, v in fy["五神"].items() if v)) if fy["五神"] else "- 五神：用神不明",
         *[f"- 备注：{n}" for n in fy["五神备注"]], "",
         TH.report(a["四柱"]).replace("## 调候", "## 二、调候"), "",
         GZ.report(a["四柱"]).replace("## 格局", "## 三、格局"), "",
         BY.report(a["四柱"]).replace("## 病药", "## 四、病药"), "",
         CG.report(a["四柱"]).replace("## 从格", "## 五、从格").replace("## 通关", "## 六、通关"), "",
         MP.report(a["四柱"]).replace("## 盲派思路", "## 七、盲派思路"), "",
         GF.report(a["四柱"]).replace("## 古法", "## 八、古法"), "",
         "## 九、神煞"]
    L += [f"- {x['神煞']}（{x['位置']}）：{x['含义']}〔{x['出处']}〕" for x in a["神煞"]]
    if a["大运"]:
        L += ["", "## 十、大运（每种方法各自的看法）", "| 运 | 扶抑 | 调候 | 格局 | 病药 | 从格通关 | 盲派 |", "|---|---|---|---|---|---|---|"]
        L += [f"| {v['运']} | {v['扶抑']} | {v['调候']} | {v['格局']} | {v['病药']} | {v['从格通关']} | {v['盲派']} |" for v in a["大运"]]
    from .exam_methods import evidence_for
    ev = evidence_for(" ".join(a["四柱"]))
    if ev:
        L += ["", "## 本盘命中规则的考试证据（古书命例，train 集统计；题少，只作参考）"] + [f"- {x}" for x in ev]
    L += ["", "## 方法之间的冲突"] + ([f"- {c}" for c in a["方法冲突"]] or ["- 未发现直接冲突"])
    L += ["", "_各方法分开推理，不投票、不打分；原文是古人经验，没有一种经过验证。_"]
    return "\n".join(L)


def main(argv=None):
    import sys
    args = list(argv if argv is not None else sys.argv[1:])
    yuns = None
    if "--yun" in args:
        i = args.index("--yun")
        yuns = args[i + 1].split(",")
        del args[i:i + 2]
    print(report(args or ["丁卯", "己酉", "甲子", "庚午"], yuns))


if __name__ == "__main__":
    main()
