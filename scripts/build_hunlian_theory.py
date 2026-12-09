"""婚恋、情感古籍理论汇编：按主题 × 流派抽出原句，附书名和行号，供研究查阅。

用户 2026-12-09：安排更多理论。只汇编古籍原文，不做个人推断：
不从生辰、相貌推断任何真实个人的性欲、忠诚或性行为（EIR / EPM / #43 约束）。
古书「淫」「至淫」之类多为道德评判用语，原样保留并标注，不作事实。
用法：python scripts/build_hunlian_theory.py  → knowledge/hunlian_theory.json、docs/婚恋理论汇编.md
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEMES = {
    "桃花咸池": ("桃花、咸池、红艳、沐浴：异性缘与情欲之象", ["咸池", "桃花", "紅艷", "红艳", "紅豔"]),
    "桃花变格": ("倒插、遍野、裸体、滚浪等桃花变格", ["倒插桃花", "遍野桃花", "裸體桃花", "裸体桃花", "滾浪桃花", "滚浪桃花"]),
    "妻星妻宫": ("男命妻星（财）、妻宫（日支）与妻缘", ["妻星", "妻宮", "妻宫", "論妻", "论妻", "妻妾", "剋妻", "克妻", "妨妻"]),
    "夫星夫宫": ("女命夫星（官杀）、夫宫与夫缘", ["夫星", "夫宮", "夫宫", "論夫", "论夫", "剋夫", "克夫", "妨夫"]),
    "婚期婚缘": ("婚期、婚缘、红鸾天喜", ["婚期", "婚姻", "成婚", "紅鸞", "红鸾", "天喜"]),
    "孤寡": ("孤辰、寡宿、孤鸾、阴差阳错", ["孤辰", "寡宿", "孤鸞", "孤鸾", "陰差陽錯", "阴差阳错"]),
    "干支之合": ("天干五合、争合妒合与情性（含古书道德评语）", ["中正之合", "淫慝之合", "淫昵之合", "妬合", "妒合", "爭合", "争合", "合多"]),
    "紫微夫妻": ("紫微斗数夫妻宫、贪狼廉贞天姚等桃花星", ["夫妻宮", "夫妻宫", "天姚", "桃花犯主", "化氣為桃花", "化气为桃花"]),
}
SCHOOL = {
    "八字": ["三命通会", "渊海子平", "五行精纪", "神峰通考", "滴天髓", "子平真诠", "穷通宝鉴", "命理约言", "星命溯源", "李虚中命书", "玉照定真经"],
    "星命": ["星学大成", "张果星宗"],
    "紫微": ["紫微斗数"],
    "相学": ["神相全编", "麻衣", "柳庄", "相法", "人伦大统赋", "太清神鉴", "玉管照神局", "月波洞中记"],
}
NOISE = re.compile(r"[()（）/]{3,}|〇|○|舞咸池|奏|樂|乐")
PER_BOOK = 30
MAXLEN = 90


def school_of(stem: str):
    for s, keys in SCHOOL.items():
        if any(k in stem for k in keys):
            return s
    return None


def sentences(line: str, keys):
    """有标点的书按句切；没有标点的（四库本）取关键词前后各 18 字。"""
    if NOISE.search(line):
        return
    if re.search(r"[。，；]", line):
        for s in re.split(r"(?<=[。；！？])", line):
            s = s.strip(" #>*-　")
            if 4 <= len(s) <= MAXLEN:
                yield s
    else:
        for k in keys:
            i = line.find(k)
            if i >= 0:
                yield line[max(0, i - 18): i + len(k) + 18].strip()


def build():
    out = {t: {"说明": d, "条目": []} for t, (d, _) in THEMES.items()}
    seen = set()
    counts = defaultdict(Counter)
    for book in sorted((ROOT / "books").glob("*.md")):
        sch = school_of(book.stem)
        if not sch:
            continue
        per = Counter()
        for i, line in enumerate(book.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            for th, (_, keys) in THEMES.items():
                if per[th] >= PER_BOOK or not any(k in line for k in keys):
                    continue
                for s in sentences(line, keys):
                    if not any(k in s for k in keys):
                        continue
                    key = re.sub(r"\W", "", s)[:16]
                    if key in seen:
                        continue
                    seen.add(key)
                    per[th] += 1
                    counts[th][sch] += 1
                    out[th]["条目"].append({"原文": s, "书": book.stem, "行": i, "流派": sch,
                                            **({"注": "古书道德评语，非事实"} if "淫" in s else {})})
                    break
    meta = {"说明": "婚恋、情感古籍理论汇编：只收原文与出处，不做个人推断；不从生辰、相貌推断真实个人的性欲、忠诚或性行为。",
            "生成": "scripts/build_hunlian_theory.py", "每书每主题上限": PER_BOOK,
            "统计": {t: dict(c) for t, c in counts.items()}}
    return {"meta": meta, "主题": out}


def write(data):
    (ROOT / "knowledge" / "hunlian_theory.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    L = ["# 婚恋理论汇编（古籍原文）", "", data["meta"]["说明"], "",
         f"由 `{data['meta']['生成']}` 自动生成；每本书每个主题最多收 {PER_BOOK} 句，完整内容见 `knowledge/hunlian_theory.json`。", ""]
    for t, v in data["主题"].items():
        st = data["meta"]["统计"].get(t, {})
        L += [f"## {t}（{len(v['条目'])} 句；" + "，".join(f"{k} {n}" for k, n in sorted(st.items(), key=lambda x: -x[1])) + "）",
              v["说明"], ""]
        by = defaultdict(list)
        for e in v["条目"]:
            by[e["流派"]].append(e)
        for sch, es in by.items():
            L.append(f"**{sch}**")
            L += [f"- {e['原文']}　〔{e['书']}·第{e['行']}行{'·' + e['注'] if '注' in e else ''}〕" for e in es[:6]]
            L.append("")
    (ROOT / "docs" / "婚恋理论汇编.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    d = build()
    write(d)
    print({t: len(v["条目"]) for t, v in d["主题"].items()})
