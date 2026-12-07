import json, re, sys, collections
src, out = sys.argv[1], sys.argv[2]
rows = [json.loads(l) for l in open(src, encoding="utf-8")]
cut = "本书是命理爱好者的初级读物。"
clean = []
for r in rows:
    t = r["text"]
    if "Z-Library" in t:
        t = t.split("【佛光剑】校正", 1)[0].rstrip()
    elif "ireadweek" in t or "一定要读" in t:
        assert cut in t, r["men"]
        t = t.split(cut, 1)[1].lstrip()
    t = re.sub(r"-{4,}", "", t).strip()
    # 去掉混入的现代按语（若思按、新增段），只留古籍原文
    t = re.sub(r"(?m)^(若思按|又以任铁樵氏的学力).*\n?", "", t)
    t = re.sub(r"(?m)^[^\n]*（新增）", "", t)
    if len(t) < 5:
        continue
    clean.append({"book": r["book"], "juan": r["juan"].strip(), "men": r["men"].strip(),
                  "topics": r.get("topics", []), "text": t})
bad = [c for c in clean if re.search(r"http|www\.|微信|qq|下载|Library|Telegram|一定要读", c["text"], re.I)]
assert not bad, bad[:1]
import os
os.makedirs(out, exist_ok=True)
with open(f"{out}/corpus.jsonl", "w", encoding="utf-8") as f:
    for c in clean:
        f.write(json.dumps(c, ensure_ascii=False) + "\n")
by = collections.defaultdict(list)
for c in clean:
    by[c["book"]].append(c)
meta = {"三命通会": "明·万民英", "滴天髓": "旧题宋·京图撰、明·刘基注；清·任铁樵增注（阐微）",
        "穷通宝鉴": "清·余春台编（原名栏江网）", "渊海子平": "宋·徐升编，明·杨淙增校",
        "子平真诠": "清·沈孝瞻", "命理正宗": "明·张楠（神峰）"}
for b, cs in by.items():
    lines = [f"# {b}", "", f"> 作者：{meta.get(b, '')}　古籍原文，公有领域。",
             "> 电子文本取自 github.com/wwmmtt/baizi-happy（MIT 许可）切块，已去掉混入的网站广告；简体字，可能有录入错字，引用前请对照维基文库或 ctext 原书。", ""]
    last = None
    for c in cs:
        head = " · ".join(x for x in (c["juan"], c["men"]) if x)
        if head != last:
            lines += [f"## {head}", ""]
            last = head
        lines += [c["text"], ""]
    open(f"{out}/{b}.md", "w", encoding="utf-8").write("\n".join(lines))
    print(b, len(cs), sum(len(c["text"]) for c in cs))
