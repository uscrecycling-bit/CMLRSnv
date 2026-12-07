"""从维基文库本《滴天髓阐微》抽八字命例：四柱 + 大运 + 紧跟的评语（一一对应）。

用法：python scripts/extract_cases_ws.py books/滴天髓阐微.md cases/bazi_cases.jsonl
"""
import json
import re
import sys

G = "甲乙丙丁戊己庚辛壬癸"; Z = "子丑寅卯辰巳午未申酉戌亥"
JZ = [G[i % 10] + Z[i % 12] for i in range(60)]
GZ = f"[{G}][{Z}]"
block = re.compile(f"(?:{GZ}[ 　,，、/]*){{10,}}")
TIGER = {0: 2, 5: 2, 1: 4, 6: 4, 2: 6, 7: 6, 3: 8, 8: 8, 4: 0, 9: 0}
RAT = {0: 0, 5: 0, 1: 2, 6: 2, 2: 4, 7: 4, 3: 6, 8: 6, 4: 8, 9: 8}

def valid_pillars(p):
    y, m, d, h = p
    return (G.index(m[0]) == (TIGER[G.index(y[0])] + Z.index(m[1]) - 2) % 10 and
            G.index(h[0]) == (RAT[G.index(d[0])] + Z.index(h[1])) % 10)

def parse_block(gz):
    out, i = [], 0
    while i + 5 <= len(gz):
        p = gz[i:i + 4]
        if not valid_pillars(p):
            i += 1; continue
        step = (JZ.index(gz[i + 4]) - JZ.index(p[1])) % 60
        if step not in (1, 59):
            i += 1; continue
        yun = [gz[i + 4]]
        j = i + 5
        while j < len(gz) and len(yun) < 8 and (JZ.index(gz[j]) - JZ.index(yun[-1])) % 60 == step:
            yun.append(gz[j]); j += 1
        if len(yun) >= 4:
            out.append((p, yun)); i = j
        else:
            i += 1
    return out


GZ = f"[{G}][{Z}]"
src, dst = sys.argv[1], sys.argv[2]
text = open(src, encoding="utf-8").read()
run = re.compile(f"(?:{GZ}\\s*){{10,}}")
heads = [(m.start(), m.group(1).strip()) for m in re.finditer(r"(?m)^## (.+)$", text)]
ms = list(run.finditer(text))
cases = []
for k, m in enumerate(ms):
    found = parse_block(re.findall(GZ, m.group(0)))
    if not found:
        continue
    end = ms[k + 1].start() if k + 1 < len(ms) else len(text)
    comment = text[m.end():end].strip()
    comment = re.split(r"\n## ", comment)[0].strip()
    if len(comment) > 3000:
        comment = comment[:3000].rsplit("。", 1)[0] + "。……"
    sec = ""
    for pos, h in heads:
        if pos < m.start():
            sec = h
    for n, (p, yun) in enumerate(found, 1):
        aligned = len(found) == 1
        cases.append({"book": "滴天髓阐微", "section": sec, "group": f"W{k:03d}", "order_in_group": n,
                      "group_size": len(found), "bazi": " ".join(p), "dayun": " ".join(yun),
                      "comment": comment if (aligned or n == len(found)) else "",
                      "comment_alignment": "aligned" if aligned else "unverified"})
with open(dst, "w", encoding="utf-8") as f:
    for i, c in enumerate(cases, 1):
        f.write(json.dumps({"id": f"BZ{i:04d}", **c}, ensure_ascii=False) + "\n")
print(len(cases), sum(c["comment_alignment"] == "aligned" for c in cases), sum(bool(c["comment"]) for c in cases))
