"""共用资料：读 data/*.json，干支、五行工具。"""
import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent / "data"
GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"


@lru_cache(maxsize=None)
def load(name: str) -> dict:
    with open(DATA / f"{name}.json", encoding="utf-8") as f:
        return json.load(f)


def gan_wuxing(g: str) -> str:
    return load("ganzhi")["tiangan"][GAN.index(g)]["wuxing"]


def zhi_wuxing(z: str) -> str:
    return load("ganzhi")["dizhi"][ZHI.index(z)]["wuxing"]


def is_yang_gan(g: str) -> bool:
    return GAN.index(g) % 2 == 0


def sheng(a: str) -> str:
    return load("wuxing")["sheng"][a]


def ke(a: str) -> str:
    return load("wuxing")["ke"][a]


def relation(me: str, other: str) -> str:
    """五行关系：other 相对 me 是 同 / 生我 / 我生 / 我克 / 克我。"""
    if me == other:
        return "同"
    if sheng(other) == me:
        return "生我"
    if sheng(me) == other:
        return "我生"
    if ke(me) == other:
        return "我克"
    return "克我"


def shishen(day_gan: str, g: str) -> str:
    """十神：以日干为我。"""
    rel = relation(gan_wuxing(day_gan), gan_wuxing(g))
    same = is_yang_gan(day_gan) == is_yang_gan(g)
    table = {"同": ("比肩", "劫财"), "我生": ("食神", "伤官"), "我克": ("偏财", "正财"),
             "克我": ("七杀", "正官"), "生我": ("偏印", "正印")}
    return table[rel][0 if same else 1]


def yaoci(hex_no: int, pos: int) -> dict:
    """第 hex_no 卦（文王卦序）第 pos 爻（1-6，自下而上）的爻辞和小象，简体。"""
    item = load("zhouyi")["items"][hex_no - 1]
    y = [x for x in item["yao"] if not x["label"].startswith("用")][pos - 1]
    return {"label": y["label"], "text": y["text_s"], "xiaoxiang": y["xiaoxiang_s"]}
