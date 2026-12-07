"""古籍检索：在 books/*.md 里按关键词找原文段落。繁简都试一下。"""
from pathlib import Path

BOOKS = Path(__file__).resolve().parent.parent / "books"
T2S = str.maketrans("殺財傷劫梟祿運歲時陰陽門紀術數鑑闡詮會窮寶淵貴賤夫婦壽學與為無東過見龍際體貪門巨陽機輔弼權廉軍歷亂當戰馬論", "杀财伤劫枭禄运岁时阴阳门纪术数鉴阐诠会穷宝渊贵贱夫妇寿学与为无东过见龙际体贪门巨阳机辅弼权廉军历乱当战马论")
S2T = {v: k for k, v in zip("殺財傷劫梟祿運歲時陰陽門紀術數鑑闡詮會窮寶淵貴賤夫婦壽學與為無東過見龍際體貪門巨陽機輔弼權廉軍歷亂當戰馬論", "杀财伤劫枭禄运岁时阴阳门纪术数鉴阐诠会穷宝渊贵贱夫妇寿学与为无东过见龙际体贪门巨阳机辅弼权廉军历乱当战马论")}


def variants(word: str) -> set:
    return {word, word.translate(T2S), "".join(S2T.get(c, c) for c in word)}


def search(word: str, book: str = "", limit: int = 20):
    keys = variants(word)
    hits = []
    simp = {f.stem: f for f in (BOOKS / "简体检索").glob("*.md")} if (BOOKS / "简体检索").exists() else {}
    files = [simp.get(f.stem, f) for f in sorted(BOOKS.glob("*.md"))]
    for f in files:
        if f.name == "README.md" or (book and book not in f.stem):
            continue
        head = ""
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                head = line[3:]
            elif line.startswith(("#", ">")):
                continue
            elif any(k in line for k in keys):
                hits.append((f.stem, head, line.strip()))
                if len(hits) >= limit:
                    return hits
    return hits
