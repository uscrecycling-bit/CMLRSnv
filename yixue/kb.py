"""知识库查询：按主题查古籍原文（knowledge/ 由 scripts/build_kb.py 生成）。

    from yixue import kb
    kb.tiaohou("辛", "子")        # 穷通宝鉴：辛金生于子月
    kb.rishi("辛", "辛卯")        # 三命通会：六辛日辛卯时断
    kb.geju("食神")               # 子平真诠：论食神（+ 取运）
    kb.ziwei("贪狼")              # 紫微斗数全书：贪狼相关章节
    kb.xiang("印堂")              # 相书里讲印堂的章节
    kb.search("从强", category="八字")
"""
import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KB = ROOT / "knowledge"


@lru_cache(maxsize=None)
def topics() -> dict:
    return json.loads((KB / "topics.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def _chapters(book: str) -> list:
    text = (ROOT / "books" / f"{book}.md").read_text(encoding="utf-8")
    out = []
    for p in re.split(r"(?m)^## ", text)[1:]:
        head, _, body = p.partition("\n")
        if body.strip():
            out.append((head.strip(), body.strip()))
    return out


def text(ref: dict) -> dict:
    head, body = _chapters(ref["book"])[ref["n"]]
    return {"book": ref["book"], "chapter": head, "text": body}


def tiaohou(day_gan: str, month_zhi: str) -> list:
    return [text(r) for r in topics()["调候"].get(day_gan, {}).get(month_zhi, [])]


def rishi(day_gan: str, hour_gz: str) -> list:
    r = topics()["日时断"].get(day_gan, {}).get(hour_gz)
    return [text(r)] if r else []


def geju(name: str) -> list:
    name = name.replace("格", "").replace("七杀", "偏官").replace("正印", "印绶").replace("偏印", "印绶") \
        .replace("正财", "财").replace("偏财", "财").replace("月刃", "阳刃").replace("建禄", "建禄月劫")
    return [text(topics()["格局"][k]) for k in (name, name + "·取运") if k in topics()["格局"]]


def ziwei(star: str) -> list:
    return [text(r) for r in topics()["紫微星"].get(star, [])]


def xiang(part: str) -> list:
    return [text(r) for r in topics()["相法部位"].get(part, [])]


def search(word: str, category: str = "", limit: int = 20) -> list:
    out = []
    for line in (KB / "chapters.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if category and r["category"] != category:
            continue
        if word in r["chapter_s"] or word in r["preview"]:
            out.append(r)
            if len(out) >= limit:
                break
    return out
