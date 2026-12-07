"""把 books/ 里的古籍拆成可查询的知识库 knowledge/。

产出：
- knowledge/chapters.jsonl   全部书的章节索引：书、门类、章节、字数、开头 120 字（简体），正文仍在 books/
- knowledge/topics.json      重点主题对照表：
    调候[日干][月支]        → 穷通宝鉴章节
    日时断[日干][时干支]    → 三命通会「六X日X时断」
    格局[格名]              → 子平真诠「论X」「论X取运」
    紫微星[星名]            → 紫微斗数全书相关问答 / 赋
    相法部位[部位]          → 神相全编章节
    六爻[章名]              → 增删卜易各章
用法：python scripts/build_kb.py（需要 opencc 做繁简转换，可选）
"""
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOKS = ROOT / "books"
OUT = ROOT / "knowledge"
GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
WX = dict(zip(GAN, "木木火火土土金金水水"))
MONTH = {"正月": "寅", "二月": "卯", "三月": "辰", "四月": "巳", "五月": "午", "六月": "未",
         "七月": "申", "八月": "酉", "九月": "戌", "十月": "亥", "十一月": "子", "十二月": "丑"}
SEASON = {"三春": "寅卯辰", "三夏": "巳午未", "三秋": "申酉戌", "三冬": "亥子丑"}
STARS = ["紫微", "天机", "太阳", "武曲", "天同", "廉贞", "天府", "太阴", "贪狼", "巨门", "天相", "天梁", "七杀", "破军",
         "文昌", "文曲", "左辅", "右弼", "天魁", "天钺", "禄存", "擎羊", "陀罗", "火星", "铃星", "地劫", "天空", "化禄", "化权", "化科", "化忌"]
PARTS = ["天庭", "司空", "中正", "印堂", "山根", "年上", "寿上", "准头", "人中", "水星", "承浆", "地阁", "眉", "眼", "目", "鼻",
         "口", "唇", "齿", "舌", "耳", "额", "颧", "颐", "发", "须", "声", "气色", "神", "骨", "手", "掌", "足", "腰", "背", "腹",
         "乳", "脐", "痣", "纹"]

try:
    import opencc
    _cc = opencc.OpenCC("t2s")
    t2s = lambda s: _cc.convert(s.replace("乾", "")).replace("", "乾")
except Exception:  # 没装 opencc 也能跑，只是繁体书不转简体
    t2s = lambda s: s


def chapters(path: Path):
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"(?m)^## ", text)
    for p in parts[1:]:
        head, _, body = p.partition("\n")
        body = body.strip()
        if body:
            yield head.strip(), body


def main():
    OUT.mkdir(exist_ok=True)
    index = json.loads((BOOKS / "index.json").read_text(encoding="utf-8"))
    cat_of = {Path(v["file"]).stem: v["category"] for v in index.values()}
    rows = []
    topics = {"调候": defaultdict(dict), "日时断": defaultdict(dict), "格局": {}, "紫微星": defaultdict(list),
              "相法部位": defaultdict(list), "六爻": {}}
    for f in sorted(BOOKS.glob("*.md")):
        if f.name == "README.md":
            continue
        book = f.stem
        for i, (head, body) in enumerate(chapters(f)):
            hs, bs = t2s(head), t2s(re.sub(r"\s+", "", body))
            ref = {"book": book, "chapter": head, "n": i}
            rows.append({**ref, "category": cat_of.get(book, ""), "chapter_s": hs, "chars": len(bs), "preview": bs[:120]})
            if book in ("穷通宝鉴", "穷通宝鉴-维基文库本"):
                m = re.match(r"^(正月|二月|三月|四月|五月|六月|七月|八月|九月|十月|十一月|十二月|三春|三夏|三秋|三冬)([甲乙丙丁戊己庚辛壬癸])", hs)
                if m:
                    months = MONTH.get(m.group(1)) or SEASON[m.group(1)]
                    for z in months:
                        topics["调候"][m.group(2)].setdefault(z, []).append(ref)
            if book == "三命通会":
                m = re.search(r"六([甲乙丙丁戊己庚辛壬癸])日([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])时", hs)
                if m:
                    topics["日时断"][m.group(1)][m.group(2)] = ref
            if book == "子平真诠":
                m = re.search(r"论(正官|财|印绶|食神|偏官|伤官|阳刃|建禄月劫|杂格)(取运)?$", hs)
                if m:
                    topics["格局"][m.group(1) + ("·取运" if m.group(2) else "")] = ref
            if book in ("紫微斗数全书", "紫微斗数"):
                for s in STARS:
                    if s in hs:
                        topics["紫微星"][s].append(ref)
            if book in ("神相全编", "太清神鉴", "人伦大统赋", "玉管照神局", "月波洞中记", "冰鉴"):
                for p in PARTS:
                    if p in hs:
                        topics["相法部位"][p].append(ref)
            if book == "增删卜易" and re.search(r"章", hs):
                topics["六爻"][re.sub(r"第[一二三四五六七八九十百]+$", "", hs)] = ref
    with open(OUT / "chapters.jsonl", "w", encoding="utf-8") as fo:
        for r in rows:
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")
    (OUT / "topics.json").write_text(json.dumps(topics, ensure_ascii=False, indent=1), encoding="utf-8")
    stat = {k: (sum(len(v) for v in d.values()) if isinstance(d, dict) and d and isinstance(next(iter(d.values())), (dict, list)) else len(d))
            for k, d in topics.items()}
    print(len(rows), "章", stat)


if __name__ == "__main__":
    main()
