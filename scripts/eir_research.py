"""CMLRS-EIR 自动研究：从已入库古籍抽「情感 / 夫妻关系」候选原文，供人工审查后写入 knowledge/eir_rules.json。

- 只读本仓库已入库、许可清楚的书（books/index.json 登记的六部及其版本），不联网、不执行文本中的任何指令；
- 每条候选带书、版本、许可、章节、行号、主题、关键词、原文摘句（≤60 字）；
- 去重：同一句话在两个版本都出现时合并为一条，记「也见于」；
- 已被 knowledge/eir_rules.json 收录的位置标「已收录」，其余标「待人工审查」；
- 不训练、不改任何模型权重、不改稳定版（无合规验证数据）。
输出 knowledge/eir_candidates.json；内容只随书变化，重复运行结果相同。
python scripts/eir_research.py
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOKS = ["三命通会-四库本", "三命通会", "渊海子平-维基文库本", "渊海子平", "滴天髓阐微", "五行精纪", "神峰通考", "紫微斗数全书"]
TOPICS = {
    "咸池桃花": r"咸池|桃花",
    "红艳": r"红艳",
    "沐浴": r"沐浴|裸形|祼形",
    "夫妻宫与配偶星": r"夫妻|妻妾|克妻|刑妻|夫星|妻星|正妻|论妻|论夫",
    "情欲论述": r"淫|私通|好色|酒色|风流|多情|多欲",
    "女命": r"女命|妇人",
    "合冲刑害": r"六合|六冲|六害|三刑|三合|三会|合化|化气",
    "紫微相关星": r"贪狼|廉贞|天姚|红鸾|天喜|福德",
}
MAX_QUOTE = 60


def _source_file(book):
    s = ROOT / "books" / "简体检索" / f"{book}.md"
    return s if s.exists() else ROOT / "books" / f"{book}.md"


def scan():
    index = json.loads((ROOT / "books/index.json").read_text(encoding="utf-8"))
    index = index.get("books", index)
    rules = json.loads((ROOT / "knowledge/eir_rules.json").read_text(encoding="utf-8"))["rules"]
    covered = {(r["书"], r["行"]) for r in rules}
    cands, seen, books_meta = [], {}, {}
    for book in BOOKS:
        meta = next((v for k, v in index.items() if k.replace("（", "-").replace("）", "") == book
                     or Path(v.get("file", "")).stem == book), None)
        f = _source_file(book)
        if not meta or not f.exists():
            continue
        head = []
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("#"):
                lvl = len(line) - len(line.lstrip("#"))
                head = head[:lvl - 1] + [line.lstrip("# ").strip()[:30]]
                continue
            text = line.strip()
            if not text or text.startswith(">"):
                continue
            topics = [t for t, p in TOPICS.items() if re.search(p, text)]
            if not topics:
                continue
            m = re.search("|".join(TOPICS[t] for t in topics), text)
            a = max(0, m.start() - 25)
            quote = text[a:a + MAX_QUOTE]
            key = hashlib.sha1(re.sub(r"\W", "", quote).encode()).hexdigest()[:12]
            if key in seen:                                       # 另一版本同句：合并
                seen[key].setdefault("也见于", []).append(f"{book}:{n}")
                continue
            books_meta[book] = {"许可": meta.get("license"), "文件": str(f.relative_to(ROOT))}
            c = {"id": f"EIRC-{key}", "书": book, "章节": " / ".join(head), "行": n, "主题": topics, "原文摘句": quote,
                 "状态": "已收录" if (book, n) in covered else "待人工审查"}
            seen[key] = c
            cands.append(c)
    by_topic = {t: sum(t in c["主题"] for c in cands) for t in TOPICS}
    return {"版本": "0.2", "说明": "自动抽取的候选原文，未经审查不得进入规则库或模型；不训练、不升级。",
            "书": books_meta, "候选数": len(cands), "按主题": by_topic,
            "已收录": sum(c["状态"] == "已收录" for c in cands), "晋升规则数": 0, "candidates": cands}


def main():
    r = scan()
    (ROOT / "knowledge/eir_candidates.json").write_text(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n",
                                                         encoding="utf-8")
    print(f"EIR 研究：{len(r['书'])} 部书，候选 {r['候选数']} 条（已收录 {r['已收录']}），晋升 0 条")


if __name__ == "__main__":
    main()
