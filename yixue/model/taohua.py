"""桃花、情欲、婚变的古书理论模型：书中条件成立，就输出书中的结论原文和出处。

用户 2026-12-09 定：这是分析模型，不是 Claude 的判断；「书中有理论支持就成立」。
因此本模块：
  - 逐条核对古书给出的成立条件（只用书里写明的定义）；
  - 成立时输出「古书结论」：**书中原文**，附书名和行号，归属于该书；
  - 不添加书里没有的推断，不换算成个人概率（EPM 需先用命例考试校准）。
传统术数研究；古书结论是古人说法，没有经过验证。
"""
from __future__ import annotations

from ..common import load

SANHE_TAOHUA = {**dict.fromkeys("申子辰", "酉"), **dict.fromkeys("寅午戌", "卯"),
                **dict.fromkeys("巳酉丑", "午"), **dict.fromkeys("亥卯未", "子")}
# 《三命通会》第 828 行：甲乙逢午、丙寅、丁未、戊子、己辰、庚戌、辛酉、壬巳、癸申
HONGYAN = {"甲": "午", "乙": "午", "丙": "寅", "丁": "未", "戊": "子", "己": "辰", "庚": "戌", "辛": "酉", "壬": "巳", "癸": "申"}
GANHE = {frozenset("甲己"): "中正之合", frozenset("乙庚"): "仁义之合", frozenset("丙辛"): "威制之合",
         frozenset("丁壬"): "淫慝之合", frozenset("戊癸"): "无情之合"}
POS = "年月日时"
SQ = "三命通会-四库本"


def _src(book, line):
    return f"{book}·第{line}行"


def rules(pillars: list, gender: str | None = None) -> list:
    gans = [p[0] for p in pillars]
    zhis = [p[1] for p in pillars]
    day = gans[2]
    out = []

    def add(name, ok, evidence, conclusion, src, note=""):
        out.append({"理论": name, "本盘": "成立" if ok else "不成立", "证据": evidence,
                    "古书结论": conclusion if ok else "", "出处": src, **({"注": note} if note else {})})

    # 1 桃花（咸池）：以年支、日支三合起，见于其他地支
    hit = []
    for base in (0, 2):
        th = SANHE_TAOHUA[zhis[base]]
        hit += [f"{POS[base]}支{zhis[base]}见{POS[i]}支{th}" for i in range(4) if i != base and zhis[i] == th]
    add("桃花煞（咸池）", bool(hit), "；".join(hit) or "四柱不见桃花",
        "亥卯未在子，巳酉丑在午，寅午戌在卯，申子辰在酉，为桃花煞。", _src("三命通会", 828))
    # 2 倒插桃花：年支正是月、日、时三合的桃花（卯人见寅午戌、酉人见申子辰…）
    rev = [f"{POS[i]}支{zhis[i]}" for i in (1, 2, 3) if SANHE_TAOHUA[zhis[i]] == zhis[0]]
    add("倒插桃花", bool(rev), f"年支{zhis[0]}是{'、'.join(rev)}的桃花" if rev else f"年支{zhis[0]}不是月日时的桃花",
        "倒插桃花色更鲜，日时月里反朝年，风流倜傥人奸妒；主人性巧聪明，性急不能容。",
        _src(SQ, 5937) + "、" + _src(SQ, 5939), "原文另有「倒插桃花乱闺阁」（三命通会第 1669 行，女命总歌）")
    # 3 遍野桃花：子午卯酉全
    full = set("子午卯酉") <= set(zhis)
    add("遍野桃花", full, f"地支{''.join(zhis)}，子午卯酉{'全' if full else '不全'}",
        "遍野桃花，一世风流多酒色。", _src("渊海子平", 2118) + "；" + _src(SQ, 20940))
    # 4 红艳煞：按日干
    hy = HONGYAN[day]
    where = [POS[i] for i in range(4) if zhis[i] == hy]
    add("红艳煞", bool(where), f"日干{day}以{hy}为红艳，见于{'、'.join(where)}支" if where else f"日干{day}的红艳{hy}不见",
        "为红艳煞，女命最忌之。", _src("三命通会", 828), "原文专指女命；男命书中未给结论")
    # 5 天干五合的情性（三命通会论五合）
    pairs = [(i, j, GANHE[frozenset(gans[i] + gans[j])]) for i in range(4) for j in range(i + 1, 4)
             if gans[i] != gans[j] and frozenset(gans[i] + gans[j]) in GANHE]
    for name in ("中正之合", "淫慝之合"):
        ps = [f"{POS[i]}{gans[i]}{POS[j]}{gans[j]}" for i, j, n in pairs if n == name]
        concl = {"中正之合": "故甲己为中正之合。带此合主人尊崇重大，宽厚……",
                 "淫慝之合": "故丁壬为淫慝之合。主人眼明神娇，多情易动，不事高洁……"}[name]
        add(f"{name}", bool(ps), "、".join(ps) or "不见", concl,
            _src("三命通会", 458 if name == "中正之合" else 463),
            "古书道德评语，非事实" if name == "淫慝之合" else "")
    # 6 多合（日干被两干以上合）：多官多合
    dh = [f"{POS[i]}{gans[i]}" for i in (0, 1, 3) if frozenset(day + gans[i]) in GANHE and gans[i] != day]
    add("多合（日干争合 / 妒合）", len(dh) >= 2, f"与日干相合：{'、'.join(dh) or '无'}",
        "多官多合。", _src("渊海子平", 800), "渊海子平列为女命忌格之一")
    # 7 妻宫逢冲（日支被冲）
    chong = dict(zip("子丑寅卯辰巳午未申酉戌亥", "午未申酉戌亥子丑寅卯辰巳"))
    hits = [f"{POS[i]}支{zhis[i]}" for i in (0, 1, 3) if chong[zhis[2]] == zhis[i]]
    add("日支（夫妻宫）逢冲", bool(hits), f"日支{zhis[2]}被{'、'.join(hits)}冲" if hits else f"日支{zhis[2]}无冲",
        "（原局夫妻宫逢冲，传统主夫妻不睦或分离；本条待补逐字出处）", "待核", "出处未逐字核对，暂不作古书结论")
    if out[-1]["出处"] == "待核":
        out[-1]["古书结论"] = ""
    return out


def ziwei_rules(chart) -> list:
    """紫微：桃花犯主（紫微、贪狼同宫于卯酉）。chart 为 yixue.ziwei.paipan 结果。"""
    stars = chart.stars if isinstance(chart.stars, dict) else dict(enumerate(chart.stars))
    zhi = "子丑寅卯辰巳午未申酉戌亥"
    hit = [zhi[int(i)] for i, ss in stars.items()
           if {"紫微", "贪狼"} <= {s if isinstance(s, str) else s[0] for s in ss} and zhi[int(i)] in "卯酉"]
    ming = zhi[int(chart.ming)] if getattr(chart, "ming", None) is not None else None
    ok = bool(hit) and (ming is None or ming in hit)
    return [{"理论": "桃花犯主", "本盘": "成立" if ok else "不成立",
             "证据": f"紫微贪狼同宫于{'、'.join(hit)}" + (f"，命宫在{ming}" if ming else "") if hit else "紫微贪狼不同宫于卯酉",
             "古书结论": "桃花犯主为至淫。（同句：辅弼夹帝为上品）" if ok else "",
             "出处": "紫微斗数全书·骨髓赋（第 237 行）", "注": "古书道德评语，非事实"}]


def analyze(pillars, gender=None, ziwei_chart=None) -> dict:
    pillars = [p if isinstance(p, str) else "".join(p) for p in pillars]
    rs = rules(pillars, gender) + (ziwei_rules(ziwei_chart) if ziwei_chart is not None else [])
    return {"方法": "桃花与婚变古书理论", "四柱": pillars, "逐条核对": rs,
            "成立": [r["理论"] for r in rs if r["本盘"] == "成立"],
            "个人概率": None,
            "说明": "书中条件成立即列出书中结论原文并注明出处；不添加书外推断，不换算成个人概率（需命例考试校准）。"}


def report(pillars, gender=None, ziwei_chart=None) -> str:
    a = analyze(pillars, gender, ziwei_chart)
    L = [f"## 桃花与婚变古书理论：{' '.join(a['四柱'])}"]
    for r in a["逐条核对"]:
        mark = "✅" if r["本盘"] == "成立" else "✗"
        line = f"- {mark} {r['理论']}：{r['证据']}"
        if r["古书结论"]:
            line += f"\n  - 古书结论：「{r['古书结论']}」〔{r['出处']}〕" + (f"（{r['注']}）" if r.get("注") else "")
        L.append(line)
    L.append("\n_书中条件成立即列出书中原文结论；古人说法，未经验证，不换算成个人概率。_")
    return "\n".join(L)


if __name__ == "__main__":
    import sys
    print(report(sys.argv[1:] or ["丁卯", "己酉", "甲子", "庚午"]))
