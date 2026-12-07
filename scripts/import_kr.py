import re, sys, glob, os
src, out = sys.argv[1], sys.argv[2]
BOOKS = [("KR1a0001","周易（经文）","易经"),("KR3g0030","京氏易传","易经"),
 ("KR5h0055","紫微斗数（正统道藏本）","紫微斗数"),
 ("KR3g0033","李虚中命书","八字"),("KR3g0034","玉照定真经","八字"),
 ("KR3g0036","珞琭子赋注","八字"),("KR3g0038","三命指迷赋","八字"),
 ("KR3g0043","月波洞中记","相法"),("KR3g0044","玉管照神局","相法"),
 ("KR3g0045","太清神鉴","相法"),("KR3g0046","人伦大统赋","相法")]
os.makedirs(out, exist_ok=True)
for rid, name, cat in BOOKS:
    parts = []
    title = ""
    for f in sorted(glob.glob(f"{src}/{rid}/{rid}_*.txt")):
        t = open(f, encoding="utf-8").read()
        m = re.search(r"#\+TITLE:\s*(.+)", t)
        title = title or (m.group(1).strip() if m else "")
        t = re.sub(r"(?m)^#.*\n?", "", t)
        t = re.sub(r"<pb:[^>]*>", "", t)
        t = t.replace("¶", "")
        t = re.sub(r"(?m)^\*+\s*", "## ", t)
        t = re.sub(r"[ \t]+\n", "\n", t)
        t = re.sub(r"\n{3,}", "\n\n", t).strip()
        parts.append(t)
    body = "\n\n".join(parts)
    hdr = (f"# {name}\n\n> 原书题名：{title}　门类：{cat}　古籍原文（公有领域），繁体。\n"
           f"> 电子文本来自汉籍リポジトリ Kanseki Repository（github.com/kanripo/{rid}），按 CC BY-SA 4.0 署名转载；"
           "已去掉页码标记。异体字、缺字照原样保留。\n\n")
    fn = f"{out}/{name.split('（')[0]}.md"
    open(fn, "w", encoding="utf-8").write(hdr + body + "\n")
    print(name, len(body))
