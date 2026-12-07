import json, re, sys, collections
rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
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

cases, groups = [], 0
for r in rows:
    pass
for b in ("滴天髓", "三命通会", "子平真诠", "穷通宝鉴", "渊海子平", "命理正宗"):
    for r in [x for x in rows if x["book"] == b]:
        t = r["text"]
        ms = list(block.finditer(t))
        for k, m in enumerate(ms):
            gz = re.findall(GZ, m.group(0))
            found = parse_block(gz)
            if not found: continue
            groups += 1
            end = ms[k + 1].start() if k + 1 < len(ms) else len(t)
            comment = t[m.end():end].strip()
            if len(comment) > 4000:
                comment = comment[:4000].rsplit("。", 1)[0] + "。……"
            for n, (p, yun) in enumerate(found, 1):
                cases.append({"book": b, "section": r["men"], "group": f"G{groups:03d}",
                              "order_in_group": n, "group_size": len(found),
                              "bazi": " ".join(p), "dayun": " ".join(yun), "comment": comment})
with open(sys.argv[2], "w", encoding="utf-8") as f:
    for i, c in enumerate(cases, 1):
        f.write(json.dumps({"id": f"BZ{i:04d}", **c}, ensure_ascii=False) + "\n")
print(len(cases), groups, collections.Counter(c["book"] for c in cases))
