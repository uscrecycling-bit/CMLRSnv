import json, re, sys
src, books, cases_out = sys.argv[1:4]
order = re.findall(r"\]\((chapter\d/[^)#]+\.md)", open(f"{src}/SUMMARY.md", encoding="utf-8").read())
seen, files = set(), []
for f in order:
    if f not in seen and "glossary" not in f:
        seen.add(f); files.append(f)
PAI = re.compile(r"\$排卦：[【{]([^】}]*)[】}]\s*[【{]([^】}]*)[】}]\s*[【{]([^】}]*)[】}]\$")
md = ["# 增删卜易", "",
      "> 作者：清·野鹤老人著，李文辉（觉子）增删。古籍原文，公有领域。六爻纳甲占法的经典。",
      "> 电子文本取自 github.com/maiernte/gitbook_zengshan（整理者：鎏金天涯）；已去掉网页标记，卦例行改成「【卦例】月日 · 卦 · 所占」。", ""]
cases = []
for f in files:
    t = open(f"{src}/{f}", encoding="utf-8").read()
    t = re.sub(r"<a [^>]*></a>", "", t)
    t = re.sub(r"<[^>]+>", "", t)
    paras = [p.strip() for p in re.split(r"\n\s*\n", t) if p.strip()]
    paras = [p for p in paras if not p.startswith(">")]
    sec = ""
    for i, p in enumerate(paras):
        if p.startswith("#"):
            sec = p.lstrip("# ").strip().splitlines()[0]
        m = PAI.search(p)
        if m:
            when, gua, what = (x.strip() for x in m.groups())
            p2 = f"【卦例】{when} · {gua} · {what}"
            prev = paras[i - 1] if i and not paras[i - 1].startswith(("#", "$")) else ""
            dz = []
            for q in paras[i + 1:i + 4]:
                if PAI.search(q) or q.startswith("#") or q.startswith(("又如", "如", "例")) and "得" in q and len(q) < 80:
                    break
                if not dz or q.startswith(("【断曰】", "果", "后", "又")):
                    dz.append(q)
                else:
                    break
            cases.append({"section": sec, "when": when, "gua": gua, "question": what,
                          "intro": prev if len(prev) < 120 else "", "judgement": "\n".join(dz)})
            md.append(p2)
        else:
            md.append(p)
        md.append("")
open(f"{books}/增删卜易.md", "w", encoding="utf-8").write("\n".join(md))
with open(cases_out, "w", encoding="utf-8") as fo:
    for i, c in enumerate(cases, 1):
        fo.write(json.dumps({"id": f"LY{i:04d}", "book": "增删卜易", **c}, ensure_ascii=False) + "\n")
print(len(files), len(cases), sum(1 for c in cases if c["judgement"]))
