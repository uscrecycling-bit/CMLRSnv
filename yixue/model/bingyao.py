"""病药法（《神峰通考·病药说》）：找出八字的「病」（为害之神）与「药」（去病之字），列出助病之物。

原文（books/神峰通考.md 第 81 行）：
  何以为之病？原八字中原所害之神也；何以为之药？如八字原有所害之字，而得一字以去之。
  故书云：「有病方为贵，无伤不是奇；格中如去病，财禄两相随。」
做法（不打分、不投票）：
  1. 按透干、地支本气、藏干给各十神类计力量，日主强弱取八字模型；
  2. 身强：帮身之物（印、比劫）里最重的是病；身弱：克泄耗之物（官杀、财、食伤）里最重的是病；
     枭神（偏印）≥2 且有食神，另记「枭神夺食」；
  3. 药按病的十神类取：印病用财克；比劫病用官杀克、食伤泄；官杀病用食伤制、印化；财病用比劫；食伤病用印；
  4. 助病 = 生病之五行（如土病时的火），提醒「不可太多」；
     喜神 = 生药之五行（如木药时的水）；伤药 = 克药之五行（如木药时的金）。
     喜神与病、助病同一五行时（泄药、化药常见）不另立喜神，明列出来；
  5. 列出大运、流年里带药或带助病之物的；与调候用神冲突时明列，不替人裁决。
传统术数研究，没有经过验证。
"""
from __future__ import annotations

from ..common import gan_wuxing, load, shishen, zhi_wuxing
from . import bazi_model as M

SRC = "神峰通考·病药说（books/神峰通考.md 第 81 行）"
CAT = {"比肩": "比劫", "劫财": "比劫", "食神": "食伤", "伤官": "食伤", "正财": "财", "偏财": "财",
       "正官": "官杀", "七杀": "官杀", "正印": "印", "偏印": "印"}
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}
REMEDY = {  # 病的十神类 → [(药的十神类, 方式)]
    "印": [("财", "克")],
    "比劫": [("官杀", "克"), ("食伤", "泄")],
    "官杀": [("食伤", "制"), ("印", "化")],
    "财": [("比劫", "克")],
    "食伤": [("印", "克")],
}


def _elem_of_cat(day, cat):
    de = gan_wuxing(day)
    return {"比劫": de, "食伤": SHENG[de], "财": KE[de], "官杀": next(e for e, k in KE.items() if k == de),
            "印": next(e for e, s in SHENG.items() if s == de)}[cat]


def strengths(pillars):
    canon = {d["name"]: d["canggan"] for d in load("ganzhi")["dizhi"]}
    day = pillars[2][0]
    w = {c: 0.0 for c in REMEDY}
    xiao = 0
    for i, p in enumerate(pillars):
        if i != 2:
            c = CAT[shishen(day, p[0])]
            w[c] += 1.0
            xiao += shishen(day, p[0]) == "偏印"
        hs = canon[p[1]]
        for k, h in enumerate(hs):
            c = CAT[shishen(day, h)]
            w[c] += 1.0 if k == 0 else 0.3
            xiao += k == 0 and shishen(day, h) == "偏印"
    return w, xiao


def analyze(pillars, yuns=None, years=None) -> dict:
    pillars = [p if isinstance(p, str) else "".join(p) for p in pillars]
    day = pillars[2][0]
    p = M.predict(" ".join(pillars), "甲子")
    strong = "强" in p.strength["强弱"]
    w, xiao = strengths(pillars)
    pool = ("印", "比劫") if strong else ("官杀", "财", "食伤")
    bing = max(pool, key=lambda c: w[c])
    shi = any(CAT[shishen(day, x[0])] == "食伤" and shishen(day, x[0]) == "食神" for i, x in enumerate(pillars) if i != 2) \
        or w["食伤"] >= 1
    notes = []
    if xiao >= 2 and shi:
        notes.append(f"枭神（偏印）{xiao} 处，又有食神：枭神夺食")
    be = _elem_of_cat(day, bing)
    yao = [{"十神": c, "五行": _elem_of_cat(day, c), "方式": how} for c, how in REMEDY[bing]]
    zhu = next(e for e, s in SHENG.items() if s == be)
    present = lambda e: [f"{'年月日时'[i]}{'干' if j == 0 else '支'}{ch}" for i, x in enumerate(pillars)
                         for j, ch in enumerate(x) if (gan_wuxing(ch) if j == 0 else zhi_wuxing(ch)) == e and not (i == 2 and j == 0)]
    th = None
    try:
        from . import tiaohou as TH
        th = TH.analyze(pillars)["取用次序"]
    except Exception:
        pass
    conflict = []
    if th:
        e0 = gan_wuxing(th[0])
        if e0 == zhu:
            conflict.append(f"调候首选{th[0]}（{e0}），但{e0}生{be}，在病药法里是助病之物：两法分歧，调候用一点即可")
    XI, SHANG, xnote = [], [], []
    for y in yao:
        g = next(e for e, t in SHENG.items() if t == y["五行"])
        k = next(e for e, t in KE.items() if t == y["五行"])
        if g in (be, zhu):
            xnote.append(f"生{y['五行']}药的是{g}，但{g}是{'病' if g == be else '助病'}：此药不另立喜神")
        elif g not in XI:
            XI.append(g)
        if k not in SHANG:
            SHANG.append(k)

    def mark(gz):
        es = [gan_wuxing(gz[0]), zhi_wuxing(gz[1])]
        tags = []
        for y in yao:
            if y["五行"] in es:
                tags.append(f"带药{y['五行']}（{y['方式']}{bing}）")
        for g in XI:
            if g in es:
                tags.append(f"喜神{g}（生药）")
        for k in SHANG:
            if k in es:
                tags.append(f"伤药{k}")
        if be in es:
            tags.append(f"添病{be}")
        if zhu in es:
            tags.append(f"助病{zhu}")
        return tags or ["无关"]
    return {"方法": "病药（神峰通考）", "出处": SRC, "强弱": p.strength["强弱"],
            "力量": {k: round(v, 1) for k, v in w.items()},
            "病": {"十神": bing, "五行": be, "原局位置": present(be)}, "备注": notes,
            "药": [{**y, "原局位置": present(y["五行"])} for y in yao],
            "助病": {"五行": zhu, "原局位置": present(zhu),
                     "提示": f"{zhu}生{be}，不可太多" + (f"；{zhu}又克日主{gan_wuxing(day)}，太多则一害两重"
                                                    if KE[zhu] == gan_wuxing(day) else "")},
            "喜神": {"五行": XI, "原局位置": {g: present(g) for g in XI}, "备注": xnote,
                     "提示": "生药之神，药得生则力足"},
            "伤药": {"五行": SHANG, "原局位置": {k: present(k) for k in SHANG}, "提示": "克药之神，药被伤则病不去"},
            "与调候": conflict,
            "大运": [{"运": y, "看法": mark(y)} for y in (yuns or [])],
            "流年": [{"年": y, "看法": mark(y)} for y in (years or [])],
            "说明": "有病方为贵，无伤不是奇；格中如去病，财禄两相随。病药是古法之一，未经验证。"}


def report(pillars, yuns=None) -> str:
    a = analyze(pillars, yuns)
    L = [f"## 病药（神峰通考）：{a['强弱']}",
         f"- 病：{a['病']['十神']}（{a['病']['五行']}），在 {'、'.join(a['病']['原局位置']) or '藏干'}" + ("；" + "；".join(a["备注"]) if a["备注"] else ""),
         "- 药：" + "；".join(f"{y['十神']}（{y['五行']}）{y['方式']}病，原局{'、'.join(y['原局位置']) or '没有'}" for y in a["药"]),
         f"- 助病：{a['助病']['五行']}（{a['助病']['提示']}）",
         "- 喜神：" + ("、".join(f"{g}（原局{'、'.join(a['喜神']['原局位置'][g]) or '没有'}）" for g in a["喜神"]["五行"]) or "不另立")
         + "，生药之神" + ("；" + "；".join(a["喜神"]["备注"]) if a["喜神"]["备注"] else ""),
         "- 伤药：" + "、".join(f"{k}（原局{'、'.join(a['伤药']['原局位置'][k]) or '没有'}）" for k in a["伤药"]["五行"]) + "，克药之神"]
    L += [f"- 分歧：{c}" for c in a["与调候"]]
    if a["大运"]:
        L.append("- 大运：" + "；".join(f"{v['运']} {'、'.join(v['看法'])}" for v in a["大运"]))
    L.append(f"_出处：{a['出处']}_")
    return "\n".join(L)


if __name__ == "__main__":
    import sys
    print(report(sys.argv[1:] or ["乙亥", "己丑", "辛未", "戊子"], ["庚寅", "辛卯", "壬辰", "癸巳", "甲午", "乙未"]))
