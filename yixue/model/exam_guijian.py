"""贵贱考试 V0.1（MVE）：古书正文夹带命例里写明的「贵富 / 贫贱」，考格局法与病药法能不能分辨。

考题从哪来：cases/bazi_cases_inline.jsonl 的命例（神峰通考、子平真诠、三命通会、穷通宝鉴、渊海子平……），
  只看紧贴八字的人名称号与评语（前面截到上一句号，后面截到第一个句号，最多 45 字）：
  - 写了丞相、尚书、侍郎、状元、进士、知府……或富命、大富、贵命 → 贵富；
  - 写了贫、贱、娼、乞、僧、奴婢、无成、劳碌、破家 → 贫贱；
  - 两类词都有、或有「先…后」「早寡」「夭」「不禄」「死」（贵贱与寿夭混在一起）→ 不出题；
  - 同一个八字只出一题。
答题方法（不调参、不投票，各自给答案）：
  - 格局（子平真诠·论用神成败救应）：有「成」且无「败 / 忌」或有「救」→ 贵富；有「败 / 忌」而无「救」→ 贫贱；其余「不定」；
  - 病药（神峰通考「有病方为贵」）：原局有药 → 贵富，原局无药 → 贫贱；
  - 基准：永远猜「贵富」。
注意：
  - 古书收命例偏重名人，贵富占九成，「永远猜贵富」就有九成：要看贫贱那一类有没有认出来（召回、精确率）；
  - 子平真诠的命例本身是格局规则的例证，格局法在这部分有循环（另列子平真诠以外的成绩）；
  - 研究用，不对任何真实个人判贵贱。
用法：python -m yixue.model.exam_guijian → cases/bazi_guijian_labels.jsonl、docs/模型成绩单-贵贱.md
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
G = "甲乙丙丁戊己庚辛壬癸"
Z = "子丑寅卯辰巳午未申酉戌亥"
SEP = r"[\s　、，,]*"
PAT = re.compile(f"([{G}][{Z}]){SEP}([{G}][{Z}]){SEP}([{G}][{Z}]){SEP}([{G}][{Z}])")
BOOKS = ["神峰通考", "子平真诠", "五行精纪", "穷通宝鉴", "三命通会", "渊海子平", "命理正宗"]
HI = re.compile(r"丞相|宰相|相公|尚书|侍郎|阁老|参政|太师|太傅|太保|枢密|学士|状元|榜眼|探花|进士|御史|都督|总兵|元帅|"
                r"将军|知府|巡抚|布政|按察|翰林|大贵|极贵|贵命|贵格|封侯|王侯|驸马|太仆|中丞|给事|郎中|主事|太守|郡守|"
                r"司马|指挥|总督|巨富|大富|富命|富贵|富翁")
LO = re.compile(r"贫|贱|娼|妓|乞|僧|道士|刑囚|徒流|下狱|奴|婢|盗|无成|一生劳苦|劳碌|伶仃|破家")
# 繁体书的评语先转成简体关键字再判（只转判断用到的字）
T2S = str.maketrans("貴賤貧盜勞碌進狀師書將軍學樞寶婦僧奴婢乞娼妓無後夭寡禄祿財會翁富閣參樞總督揮鎮撫",
                    "贵贱贫盗劳碌进状师书将军学枢宝妇僧奴婢乞娼妓无后夭寡禄禄财会翁富阁参枢总督挥镇抚")


def all_books():
    """固定书目在前，之后自动加入新入库的八字类书（与 scripts/extract_cases_inline.py 一致）。"""
    idx = json.loads((ROOT / "books/index.json").read_text(encoding="utf-8"))
    extra = sorted(Path(v["file"]).stem for v in idx.values()
                   if v.get("category") in ("八字", "星命") and Path(v["file"]).stem not in BOOKS)
    return BOOKS + extra


MIX = re.compile(r"先\S{0,3}后|早寡|夭|寡|不禄|死")


def extract() -> list:
    inline = {}
    for line in (ROOT / "cases/bazi_cases_inline.jsonl").read_text(encoding="utf-8").splitlines():
        c = json.loads(line)
        inline.setdefault((c["book"], c["bazi"]), c["id"])
    out, seen = [], set()
    for book in all_books():
        f = ROOT / "books" / f"{book}.md"
        if not f.exists():
            continue
        t = f.read_text(encoding="utf-8")
        ms = list(PAT.finditer(t))
        for k, m in enumerate(ms):
            bz = " ".join(m.groups())
            cid = inline.get((book, bz))
            if not cid or bz in seen:
                continue
            end = ms[k + 1].start() if k + 1 < len(ms) else len(t)
            lo = m.start() - 16 if k == 0 else max(ms[k - 1].end(), m.start() - 16)
            pre = re.split(r"[。！!？?；;]|\n\s*\n|  ", t[max(0, lo):m.start()])[-1]
            post = re.split(r"[。！!？?；;]", t[m.end():min(end, m.end() + 60)])[0][:45]
            win = (pre + "|" + post).replace("\n", " ").translate(T2S)
            if MIX.search(win):
                continue
            h, l = HI.findall(win), LO.findall(win)
            if h and not l:
                lab = "贵富"
            elif l and not h:
                lab = "贫贱"
            else:
                continue
            seen.add(bz)
            out.append({"id": cid, "book": book, "bazi": bz, "label": lab, "evidence": win.strip()[:50]})
    return out


def geju_answer(bz: str) -> str:
    from . import geju_zp as GZ
    st = Counter(x["类"] for x in GZ.analyze(bz.split())["逐条核对"] if x["本盘"] == "成立")
    cheng, bai, jiu = st.get("成", 0) > 0, st.get("败", 0) + st.get("忌", 0) > 0, st.get("救", 0) > 0
    if cheng and (not bai or jiu):
        return "贵富"
    if bai and not jiu:
        return "贫贱"
    return "不定"


def bingyao_answer(bz: str) -> str:
    from . import bingyao as BY
    return "贵富" if any(y["原局位置"] for y in BY.analyze(bz.split())["药"]) else "贫贱"


def lixuzhong_answer(bz: str) -> str:
    """李虚中命书：年柱原文与注里褒词（贵富荣福显）多于贬词（贱贫夭败凶殃）判贵富，反之判贫贱。"""
    import re
    from . import gufa as GF
    x = GF.lookup(bz.split()[0])
    t = x["text"] + x["note"]
    pos, neg = len(re.findall("[貴富榮福顯]", t)), len(re.findall("[賤貧夭敗凶殃]", t))
    return "贵富" if pos > neg else ("贫贱" if neg > pos else "不定")


def yuzhao_answer(bz: str) -> str:
    """玉照定真经：命中条文里官讼、疾病类多于其他类判贫贱，反之判贵富。"""
    from . import gufa as GF
    h = GF.yuzhao(bz.split())
    n = sum(x["类"] in ("官讼", "疾病", "职业/官讼") for x in h)
    p = len(h) - n
    return "贫贱" if n > p else ("贵富" if p > n else "不定")


def nayin_answer(bz: str) -> str:
    """玉照定真经「上來生下身貧賤，下如生上進前程」（第 447、449 行）与注「不可下尅上」（第 62 行注）：
    年→月→日→时相邻两柱纳音，下生上 +1，上生下 −1，下克上 −1。"""
    from ..bazi import load_nayin
    sh = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
    ke = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}
    e = [load_nayin(g)[-1] for g in bz.split()]
    s = 0
    for a, b in zip(e, e[1:]):
        s += (sh[b] == a) - (sh[a] == b) - (ke[b] == a)
    return "贵富" if s > 0 else ("贫贱" if s < 0 else "不定")


def score(rows, key) -> dict:
    n = len(rows)
    dec = [r for r in rows if r[key] != "不定"]
    right = sum(r[key] == r["label"] for r in dec)
    lo = [r for r in rows if r["label"] == "贫贱"]
    said_lo = [r for r in rows if r[key] == "贫贱"]
    return {"n": n, "作答": len(dec), "答对": right, "准确率": right / len(dec) if dec else float("nan"),
            "贫贱召回": sum(r[key] == "贫贱" for r in lo) / len(lo) if lo else float("nan"),
            "判贫贱的精确率": sum(r["label"] == "贫贱" for r in said_lo) / len(said_lo) if said_lo else float("nan"),
            "贫贱题数": len(lo), "判贫贱数": len(said_lo)}


def run(rows=None) -> dict:
    rows = rows if rows is not None else extract()
    try:
        table = json.loads((ROOT / "datasets/splits-v1.json").read_text(encoding="utf-8"))["cases"]
    except FileNotFoundError:
        table = {}
    for r in rows:
        r["split"] = table.get(r["id"], {}).get("split", "未划分")
        r["格局"] = geju_answer(r["bazi"])
        r["病药"] = bingyao_answer(r["bazi"])
        r["李虚中"] = lixuzhong_answer(r["bazi"])
        r["玉照"] = yuzhao_answer(r["bazi"])
        r["纳音上下"] = nayin_answer(r["bazi"])
        r["基准"] = "贵富"
    groups = {"全部（不含封存）": [r for r in rows if r["split"] != "sealed"],
              "子平真诠以外（不含封存）": [r for r in rows if r["split"] != "sealed" and r["book"] != "子平真诠"]}
    return {"rows": rows, "成绩": {g: {k: score(rs, k) for k in ("格局", "病药", "李虚中", "玉照", "纳音上下", "基准")} for g, rs in groups.items()}}


def _pct(x):
    return "—" if x != x else f"{x:.0%}"


def main():
    res = run()
    rows = res["rows"]
    (ROOT / "cases/bazi_guijian_labels.jsonl").write_text(
        "".join(json.dumps({k: r[k] for k in ("id", "book", "bazi", "label", "evidence")}, ensure_ascii=False) + "\n"
                for r in rows), encoding="utf-8")
    c = Counter(r["label"] for r in rows)
    L = ["# 模型成绩单：贵贱考试 V0.2（格局、病药、古法）", "",
         f"考题 {len(rows)} 道（贵富 {c['贵富']}、贫贱 {c['贫贱']}），来自 "
         + "、".join(f"{b} {n}" for b, n in Counter(r["book"] for r in rows).most_common()) + "。",
         "封存集的题这里不计分（留给正式发布考试）。古书命例偏重名人，「永远猜贵富」就很高，所以重点看贫贱召回与精确率。", ""]
    for g, sc in res["成绩"].items():
        L += [f"## {g}", "", "| 方法 | 题数 | 作答 | 准确率 | 贫贱召回 | 判贫贱的精确率 |", "|---|---|---|---|---|---|"]
        for k, s in sc.items():
            L.append(f"| {k} | {s['n']} | {s['作答']} | {_pct(s['准确率'])} | {_pct(s['贫贱召回'])}（{s['贫贱题数']} 题） "
                     f"| {_pct(s['判贫贱的精确率'])}（判了 {s['判贫贱数']} 个） |")
        L.append("")
    L += ["## 怎么读", "",
          "- 判贫贱的精确率若和贫贱题所占比例差不多，说明这个方法分不出贵贱，只是在随机地说「败格」「无药」。",
          "- 子平真诠的命例本是格局规则的例证，格局法在这部分有循环，所以另列「子平真诠以外」。",
          "- 古法三种（2026-12-11 加）：李虚中按年柱原文褒贬词、玉照按命中条文类别、纳音上下按玉照「上生下贫贱、下生上进前程」。规则是按原文直译的初版，未调参。",
          "- 研究用，不对任何真实个人判贵贱。考题明细见 `cases/bazi_guijian_labels.jsonl`。", ""]
    (ROOT / "docs/模型成绩单-贵贱.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
