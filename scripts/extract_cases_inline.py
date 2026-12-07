"""从正文里夹着的八字（无大运）抽命例：《神峰通考》《子平真诠》《五行精纪》《穷通宝鉴》《三命通会》等。

只留月柱合五虎遁、时柱合五鼠遁的；保存八字前后的原文，作为古人对这个命的评语。
用法：python scripts/extract_cases_inline.py → cases/bazi_cases_inline.jsonl
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
G = "甲乙丙丁戊己庚辛壬癸"
Z = "子丑寅卯辰巳午未申酉戌亥"
TIGER = {0: 2, 5: 2, 1: 4, 6: 4, 2: 6, 7: 6, 3: 8, 8: 8, 4: 0, 9: 0}
RAT = {0: 0, 5: 0, 1: 2, 6: 2, 2: 4, 7: 4, 3: 6, 8: 6, 4: 8, 9: 8}
SEP = r"[\s　、，,]*"
PAT = re.compile(f"([{G}][{Z}]){SEP}([{G}][{Z}]){SEP}([{G}][{Z}]){SEP}([{G}][{Z}])")
BOOKS = ["神峰通考", "子平真诠", "五行精纪", "穷通宝鉴", "三命通会", "渊海子平", "命理正宗"]
FAN = str.maketrans("貴賤壽夭貧財運", "贵贱寿夭贫财运")


def valid(p):
    y, m, d, h = p
    return (G.index(m[0]) == (TIGER[G.index(y[0])] + Z.index(m[1]) - 2) % 10 and
            G.index(h[0]) == (RAT[G.index(d[0])] + Z.index(h[1])) % 10)


def main():
    out, seen = [], set()
    for b in BOOKS:
        f = ROOT / "books" / f"{b}.md"
        if not f.exists():
            continue
        t = f.read_text(encoding="utf-8")
        for m in PAT.finditer(t):
            p = [m.group(i) for i in range(1, 5)]
            if not valid(p):
                continue
            key = (b, " ".join(p))
            if key in seen:
                continue
            seen.add(key)
            start = max(t.rfind("\n", 0, m.start()), m.start() - 120)
            end = t.find("\n", m.end())
            end = min(end if end > 0 else len(t), m.end() + 200)
            ctx = t[start:end].strip()
            out.append({"book": b, "bazi": " ".join(p), "context": ctx})
    with open(ROOT / "cases/bazi_cases_inline.jsonl", "w", encoding="utf-8") as fo:
        for i, c in enumerate(out, 1):
            fo.write(json.dumps({"id": f"BZI{i:04d}", **c}, ensure_ascii=False) + "\n")
    from collections import Counter
    print(len(out), Counter(c["book"] for c in out))


if __name__ == "__main__":
    main()
