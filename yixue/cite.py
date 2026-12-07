"""古籍接入：按命盘特征（日主、月令、时柱、格局、神煞、六亲）自动找出古书原文，附在分析后面。

每条都写明【书名·章节】，原文只截取开头一段（读全文请打开 books/ 里的对应文件）。
"""
import re
from functools import lru_cache
from pathlib import Path

from .common import gan_wuxing

BOOKS = Path(__file__).resolve().parent.parent / "books"
MONTH_NAME = {"寅": "正月", "卯": "二月", "辰": "三月", "巳": "四月", "午": "五月", "未": "六月",
              "申": "七月", "酉": "八月", "戌": "九月", "亥": "十月", "子": "十一月", "丑": "十二月"}
SEASON = {"寅": "三春", "卯": "三春", "辰": "三春", "巳": "三夏", "午": "三夏", "未": "三夏",
          "申": "三秋", "酉": "三秋", "戌": "三秋", "亥": "三冬", "子": "三冬", "丑": "三冬"}
SHENSHA_CHAPTER = {"天乙贵人": "论天乙贵人", "天德贵人": "论天月德", "月德贵人": "论天月德", "驿马": "论驿马",
                   "咸池（桃花）": "论咸池", "将星": "论将星华盖", "华盖": "论将星华盖", "金舆": "论金舆",
                   "羊刃": "论羊刃", "劫煞": "论劫煞亡神", "亡神": "论劫煞亡神", "灾煞": "论灾煞",
                   "孤辰": "论孤辰寡宿", "寡宿": "论孤辰寡宿", "十恶大败": "论十恶大败", "空亡": "论空亡",
                   "禄神": "论十干禄", "魁罡": "魁罡", "太极贵人": "论太极贵"}


@lru_cache(maxsize=None)
def sections(book: str) -> list:
    """[(章节标题, 正文)]"""
    f = BOOKS / f"{book}.md"
    if not f.exists():
        return []
    parts = re.split(r"(?m)^## ", f.read_text(encoding="utf-8"))[1:]
    out = []
    for p in parts:
        head, _, body = p.partition("\n")
        out.append((head.strip(), body.strip()))
    return out


def _clip(text: str, n: int = 160) -> str:
    t = re.sub(r"\s+", "", text)
    return t if len(t) <= n else t[:n] + "……"


def find_section(book: str, pattern: str):
    for head, body in sections(book):
        if re.search(pattern, head):
            return head, body
    return None


def find_line(book: str, start: str):
    for head, body in sections(book):
        for line in body.splitlines():
            if line.startswith(start):
                return head, line
    return None


def for_bazi(pillars, geju: str = "", shensha_names=(), gender: str = "男") -> list:
    """返回 [(出处, 原文片段, 为什么引它)]。pillars: ['丁巳', '壬子', '乙丑', '丙子']"""
    dg, mz, hour = pillars[2][0], pillars[1][1], pillars[3]
    wx = gan_wuxing(dg)
    out = []
    # 1 调候：穷通宝鉴 某月某干
    s = (find_section("穷通宝鉴", f"^{MONTH_NAME[mz]}{dg}{wx}") or
         find_section("穷通宝鉴", f"^{SEASON[mz]}{dg}{wx}"))
    if s:
        out.append((f"穷通宝鉴·{s[0]}", _clip(s[1], 200), f"{dg}{wx}生于{mz}月，看调候取用"))
    # 2 天干性情：滴天髓 天干篇
    s = find_line("滴天髓阐微", f"{dg}{wx}") or find_line("滴天髓", f"{dg}{wx}")
    if s:
        out.append((f"滴天髓·{s[0]}", _clip(s[1], 80), f"日主{dg}{wx}的性质与喜忌"))
    # 3 日时断：三命通会 卷八/九「六X日X时断」
    s = find_section("三命通会", f"六{dg}日{hour}时断")
    if s:
        out.append((f"三命通会·{s[0]}", _clip(s[1], 200), f"{dg}日{hour}时"))
    # 4 格局：子平真诠 论X、论X取运
    core = geju.replace("格", "").replace("七杀", "偏官").replace("正印", "印绶").replace("偏印", "印绶") \
        .replace("偏财", "财").replace("正财", "财").replace("月刃", "阳刃").replace("建禄", "建禄月劫").replace("月劫", "建禄月劫")
    if core:
        for pat, why in ((f"论{core}$", "格局"), (f"论{core}取运$", "行运")):
            s = find_section("子平真诠", pat)
            if s:
                out.append((f"子平真诠·{s[0]}", _clip(s[1], 160), f"{geju}的{why}"))
    # 5 神煞：三命通会专章
    done = set()
    for n in shensha_names:
        ch = SHENSHA_CHAPTER.get(n)
        if ch and ch not in done:
            s = find_section("三命通会", ch + "$") or find_section("三命通会", ch)
            if s:
                out.append((f"三命通会·{s[0]}", _clip(s[1], 120), f"命带{n}"))
                done.add(ch)
    # 6 六亲：渊海子平 论妻妾 / 论子息；滴天髓 夫妻、子女
    for pat in (("论妻妾" if gender == "男" else "论夫"), "论子息"):
        s = find_section("渊海子平", pat)
        if s:
            out.append((f"渊海子平·{s[0]}", _clip(s[1], 160), "婚姻、子女"))
    for pat in ("夫妻", "子女"):
        s = find_section("滴天髓阐微", f"^[一二三四五六七八九十]+、{pat}$")
        if s:
            out.append((f"滴天髓阐微·{s[0]}", _clip(s[1], 120), "婚姻、子女"))
    return out


def report(cites) -> str:
    lines = ["## 古籍依据（自动从数据库摘录，全文见 books/）", ""]
    for src, text, why in cites:
        lines.append(f"- **【{src}】**（{why}）：{text}")
    return "\n".join(lines)
