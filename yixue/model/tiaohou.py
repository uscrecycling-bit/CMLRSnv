"""调候法（《穷通宝鉴》）：按日干 × 月令找原文，再逐句核对原文里的条件在本盘成不成立。

不打分、不投票：输出「原文 + 本盘证据 + 成立 / 不成立 / 部分成立」，由人综合。
能自动核对的条件（逐句抽取）：
  一丁一庚 / 丙庚两透 / 壬庚高透 / 癸丁与庚齐透 / 癸水一透 / 干露庚金 → 天干透出（日干本身不算）
  无癸 / 丙丁全无 / 不见丙甲癸 → 透干和藏干里都没有
  有癸 → 透或藏
  支成火局 → 地支三合或三会成局（只成半个算「部分成立」）
  庚金太多 / 金多 → 天干 + 地支本气计数 ≥ 2（五行 ≥ 3）
抽不出条件的句子原样列出，供人读。
传统术数研究，原文是古人经验，不是验证过的结论。
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from ..common import gan_wuxing, load, zhi_wuxing

ROOT = Path(__file__).resolve().parents[2]
BOOK = ROOT / "books" / "穷通宝鉴.md"
S = "甲乙丙丁戊己庚辛壬癸"
E = "木火土金水"
NUM = {"正": 1, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10,
       "十一": 11, "十二": 12, "冬": 11, "腊": 12}
SEASON = {"春": (1, 2, 3), "夏": (4, 5, 6), "秋": (7, 8, 9), "冬": (10, 11, 12)}
MONTH_OF_BRANCH = dict(zip("寅卯辰巳午未申酉戌亥子丑", range(1, 13)))
SANHE = {"水": "申子辰", "木": "亥卯未", "火": "寅午戌", "金": "巳酉丑"}
SANHUI = {"木": "寅卯辰", "火": "巳午未", "金": "申酉戌", "水": "亥子丑"}
SUB = re.compile(r"^(十一二|[正一二三四五六七八九十]{1,2})月[：:]")
HEAD = re.compile(rf"^(?:##\s*)?(三([春夏秋冬])|([正一二三四五六七八九十冬腊]{{1,2}})月)([{S}])[{E}]")
STEMS_ELEM = {g: gan_wuxing(g) for g in S}


def _months(m) -> tuple:
    if m.group(2):
        return SEASON[m.group(2)]
    s = m.group(3)
    if s in NUM:
        return (NUM[s],)
    if s == "十一二":
        return (11, 12)
    if len(s) == 2 and all(c in NUM for c in s):          # 正二月、八九月
        return (NUM[s[0]], NUM[s[1]])
    return ()


@lru_cache(maxsize=1)
def sections() -> dict:
    """{(月, 日干): [(范围, 原文行), ...]}；范围 = 「三夏」这类合论 或 「四月」这类专论。"""
    out: dict = {}
    keys, scope = (), ""
    for raw in BOOK.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("# "):
            continue
        sm = SUB.match(line) if keys else None
        if sm and not HEAD.match(line):
            s = sm.group(1)
            ms = (11, 12) if s == "十一二" else (NUM[s],) if s in NUM else tuple(NUM[c] for c in s)
            stem = keys[0][1]
            keys = tuple((mo, stem) for mo in ms)
            scope = s + "月" + stem
            line = line[sm.end():].strip()
            if not line:
                continue
        m = HEAD.match(line)
        if m:
            ms = _months(m)
            if ms:
                keys = tuple((mo, m.group(4)) for mo in ms)
                scope = m.group(1) + m.group(4)
            if line.startswith("##"):
                rest = HEAD.sub("", line.lstrip("# ")).lstrip("：: ")
                if not rest:
                    continue
                line = rest
        elif line.startswith("##"):
            keys = ()                                        # 「论木」之类总论，不归到某月
            continue
        for k in keys:
            out.setdefault(k, []).append((scope, line))
    return out


def _chart(pillars: list) -> dict:
    canon = {d["name"]: d["canggan"] for d in load("ganzhi")["dizhi"]}
    gans = [p[0] for i, p in enumerate(pillars) if i != 2]   # 日干不算「透」
    zhis = [p[1] for p in pillars]
    cang = [h for z in zhis for h in canon[z]]
    benqi = [canon[z][0] for z in zhis]
    return {"day": pillars[2][0], "gans": gans, "zhis": zhis, "cang": cang, "benqi": benqi}


def _count_stem(c, g):
    return c["gans"].count(g) + c["benqi"].count(g)


def _count_elem(c, e):
    return sum(gan_wuxing(g) == e for g in c["gans"]) + sum(zhi_wuxing(z) == e for z in c["zhis"])


def _ju(c, e):
    zs = set(c["zhis"])
    full = any(set(t) <= zs for t in (SANHE[e], SANHUI[e]))
    half = any(len(set(t) & zs) >= 2 for t in (SANHE[e], SANHUI[e]))
    return "成立" if full else ("部分" if half else "不成立")


def conditions(sentence: str, day: str):
    """从一句原文里抽出可核对的条件：[(类型, 参数, 原文片段)]。"""
    conds, used = [], []

    def add(kind, arg, span):
        conds.append((kind, arg, sentence[span[0]:span[1]]))
        used.append(span)

    for m in re.finditer(rf"一([{S}])[{E}]?一([{S}])", sentence):
        add("透", (m.group(1), m.group(2)), m.span())
    for m in re.finditer(rf"((?:[{S}][{E}]?)+)(?:与([{S}]))?(?:两|并|齐|俱|高|一)?透", sentence):
        if any(a <= m.start() < b for a, b in used):
            continue
        gs = tuple(ch for ch in m.group(1) if ch in S) + ((m.group(2),) if m.group(2) else ())
        one = m.group(0).endswith("一透") and len(gs) > 1
        add("透任一" if one else "透", gs, m.span())
    for m in re.finditer(rf"干[露透]([{S}])", sentence):
        add("透", (m.group(1),), m.span())
    for m in re.finditer(rf"干透比劫", sentence):
        add("比劫透", (day,), m.span())
    for m in re.finditer(rf"((?:[{S}][{E}]?)+)全无", sentence):
        add("无", tuple(ch for ch in m.group(1) if ch in S), m.span())
    for m in re.finditer(rf"不见((?:[{S}])+)", sentence):
        add("无", tuple(m.group(1)), m.span())
    for m in re.finditer(rf"(?<![不全])无([{S}])", sentence):
        add("无", (m.group(1),), m.span())
    for m in re.finditer(rf"有([{S}])[{E}]?制([{S}])", sentence):
        add("有制", (m.group(1), m.group(2)), m.span())
    for m in re.finditer(rf"有([{S}])", sentence):
        if not any(a <= m.start() < b for a, b in used):
            add("有", (m.group(1),), m.span())
    for m in re.finditer(rf"([{S}])[{E}]?藏", sentence):
        add("藏", (m.group(1),), m.span())
    for m in re.finditer(rf"支成([{E}])局", sentence):
        add("局", m.group(1), m.span())
    for m in re.finditer(rf"([{S}])[{E}]?太?多", sentence):
        add("多干", m.group(1), m.span())
    for m in re.finditer(rf"(?<![{S}])([{E}])多", sentence):
        add("多行", m.group(1), m.span())
    return conds


def check(c: dict, cond) -> tuple:
    kind, arg, text = cond
    if kind == "透":
        miss = [g for g in arg if g not in c["gans"]]
        return ("成立" if not miss else "不成立"), f"天干{'、'.join(c['gans'])}" + (f"，缺{''.join(miss)}" if miss else "")
    if kind == "透任一":
        hit = [g for g in arg if g in c["gans"]]
        return ("成立" if hit else "不成立"), f"{''.join(arg)}中透出：{''.join(hit) or '无'}"
    if kind == "藏":
        return ("成立" if arg[0] in c["cang"] and arg[0] not in c["gans"] else "不成立"), \
               ("藏干有" if arg[0] in c["cang"] else "藏干没有") + arg[0] + ("，但已透出" if arg[0] in c["gans"] else "")
    if kind == "有制":
        a, b = arg
        ok = (a in c["gans"] or a in c["cang"]) and (b in c["gans"] or b in c["cang"])
        return ("成立" if ok else "不成立"), f"{a}{'有' if a in c['gans'] or a in c['cang'] else '无'}、{b}{'有' if b in c['gans'] or b in c['cang'] else '无'}"
    if kind == "比劫透":
        e = gan_wuxing(arg[0])
        hit = [g for g in c["gans"] if gan_wuxing(g) == e]
        return ("成立" if hit else "不成立"), f"比劫透干：{''.join(hit) or '无'}"
    if kind == "无":
        have = [g for g in arg if g in c["gans"] or g in c["cang"]]
        tou = [g for g in have if g in c["gans"]]
        if not have:
            return "成立", f"透干、藏干都没有{''.join(arg)}"
        if not tou:
            return "部分", f"不透，但藏在地支：{''.join(have)}"
        return "不成立", f"天干透出{''.join(tou)}"
    if kind == "有":
        return ("成立" if arg[0] in c["gans"] or arg[0] in c["cang"] else "不成立"), \
               ("透干" if arg[0] in c["gans"] else "藏干" if arg[0] in c["cang"] else "没有") + arg[0]
    if kind == "局":
        r = _ju(c, arg)
        return r, f"地支{''.join(c['zhis'])}，{arg}局{ {'成立': '成', '部分': '半成', '不成立': '不成'}[r]}"
    if kind == "多干":
        n = _count_stem(c, arg)
        return ("成立" if n >= 2 else "不成立"), f"{arg}（透干 + 地支本气）{n} 个"
    if kind == "多行":
        n = _count_elem(c, arg)
        return ("成立" if n >= 3 else "不成立"), f"{arg}（干支）{n} 个"
    return "不知道", ""


def order(lines, day="") -> list:
    """开头几句里的取用次序：「丁火为先，次用丙火，庚金再次」→ [丁, 丙, 庚]。"""
    for _, ln in lines[:3]:
        # 《穷通宝鉴·十二月辛金》「先丙後壬」：仅提取明确的先后短语，
        # 不将后续命例、条件句里的干误列为首选用神。
        explicit = re.search(rf"先([{S}])[{E}]?\s*[，、]?\s*(?:後|后)(?:用)?([{S}])[{E}]?", ln)
        if explicit:
            return [g for g in dict.fromkeys(explicit.groups()) if g != day]
        if re.search("先|为尊|为用|次用|次之|再次", ln):
            return [g for g in dict.fromkeys(re.sub(rf"[^{S}]", "", ln)) if g != day]
    return []


def analyze(pillars) -> dict:
    """pillars：['丁卯', '己酉', '甲子', '庚午'] 这样四柱。"""
    pillars = [p if isinstance(p, str) else "".join(p) for p in pillars]
    c = _chart(pillars)
    month = MONTH_OF_BRANCH[pillars[1][1]]
    sec = sections()
    lines, note = sec.get((month, c["day"]), []), ""
    if not lines:
        for alt in (month - 1, month + 1, month - 2):
            alt = (alt - 1) % 12 + 1
            if (alt, c["day"]) in sec and (alt - 1) // 3 == (month - 1) // 3:
                lines, note = sec[(alt, c["day"])], f"本书{month}月{c['day']}原文缺，借用同季{alt}月原文"
                break
    special = [x for x in lines if "月" in x[0] and not x[0].startswith("三")] or lines
    hits = []
    for scope, ln in lines:
        for sent in re.split(r"[。；！]", ln):
            sent = sent.strip()
            conds = conditions(sent, c["day"])
            if not sent or not conds:
                continue
            res = [(cd[2], *check(c, cd)) for cd in conds]
            states = {r[1] for r in res}
            overall = "成立" if states == {"成立"} else "不成立" if "不成立" in states else "部分"
            hits.append({"原文": sent, "范围": scope, "结论": overall,
                         "条件": [{"条件": t, "本盘": s, "证据": ev} for t, s, ev in res]})
    return {"方法": "调候（穷通宝鉴）", "日干": c["day"], "月": month, "取用次序": order(special, c["day"]),
            "原局": {"透干": c["gans"], "地支": c["zhis"], "藏干": c["cang"]},
            "原文": [ln for _, ln in lines], "逐句核对": hits,
            "出处": f"{BOOK.relative_to(ROOT)}", "缺文": note, "说明": "原文是古人经验，不是验证过的结论；不投票、不打分"}


def report(pillars) -> str:
    a = analyze(pillars)
    L = [f"## 调候（穷通宝鉴）：{a['月']}月{a['日干']}", f"- 取用次序：{'、'.join(a['取用次序']) or '原文未直说'}"]
    for h in a["逐句核对"]:
        mark = {"成立": "✅", "部分": "◐", "不成立": "✗"}[h["结论"]]
        L.append(f"- {mark} {h['原文']}  ← " + "；".join(f"{x['条件']}：{x['证据']}" for x in h["条件"]))
    return "\n".join(L)


if __name__ == "__main__":
    import sys
    print(report(sys.argv[1:] or ["丁卯", "己酉", "甲子", "庚午"]))
