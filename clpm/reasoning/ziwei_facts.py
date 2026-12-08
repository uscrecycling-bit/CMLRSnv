"""紫微斗数事实与谓词：把 yixue.ziwei 的盘变成规则引擎能问的事实。

排盘目前**没有**天马、火星、铃星、地空、地劫、天刑、空亡（旬空 / 截空）——问到这些一律回答 None（不知道），
不当作「没有」。庙旺用《全书》卷三（yixue/data/ziwei_brightness.json），书中未论的宫位也回答 None。
"""
import json
from pathlib import Path

from yixue import ziwei as Z
from yixue.common import ZHI

from .engine import predicate

ROOT = Path(__file__).resolve().parents[2]
BRIGHT = json.loads((ROOT / "yixue/data/ziwei_brightness.json").read_text(encoding="utf-8"))["stars"]
NOT_COMPUTED = {"天马", "火星", "铃星", "地空", "地劫", "天刑", "天空", "空亡"}
SHA = ("擎羊", "陀罗", "火星", "铃星")


def facts_from_chart(c: "Z.Chart") -> dict:
    star_at = {s: b for b, ss in c.stars.items() for s in ss}
    pal = {name: b for b, name in c.palace_of.items()}
    return {"star_at": star_at, "palace": pal, "shen": c.shen, "sihua": c.sihua, "ming": c.ming}


def _palace(f, name):
    return f["shen"] if name == "身宫" else f["palace"][name]


def _where(f, star):
    """星所在宫位序号；未计算的星返回 None（不知道）；已计算但盘上没有返回 -1。"""
    if star in NOT_COMPUTED:
        return None
    return f["star_at"].get(star, -1)


@predicate("星在宫")
def star_in(f, star, palace):
    w = _where(f, star)
    return None if w is None else w == _palace(f, palace)


@predicate("星在地支")
def star_in_branch(f, star, zhi):
    w = _where(f, star)
    return None if w is None else (w >= 0 and ZHI[w] == zhi)


@predicate("宫在地支")
def palace_in_branch(f, palace, zhi):
    return ZHI[_palace(f, palace)] == zhi


@predicate("夹宫")
def flanked(f, palace, a, b):
    """a、b 两星分居该宫前后相邻两宫（「夹」= ±1）。"""
    p = _palace(f, palace)
    wa, wb = _where(f, a), _where(f, b)
    if wa is None or wb is None:
        return None
    return {wa, wb} == {(p + 1) % 12, (p - 1) % 12}


@predicate("三方四正有星")
def in_sanfang(f, palace, star):
    """本宫、对宫、两个三合宫中有该星。"""
    p = _palace(f, palace)
    w = _where(f, star)
    return None if w is None else w in {p, (p + 6) % 12, (p + 4) % 12, (p + 8) % 12}


@predicate("宫内主星只有")
def only_major(f, palace, star):
    p = _palace(f, palace)
    majors = [s for s, b in f["star_at"].items() if b == p and s in Z.MAIN]
    return majors == [star]


@predicate("星化")
def star_hua(f, star, hua):
    return f["sihua"].get(star) == hua


@predicate("星庙旺")
def star_bright(f, star):
    """庙、旺、地（得地）算庙旺；陷、平、利算否；书中未论 → None。"""
    w = _where(f, star)
    if w is None or w < 0 or star not in BRIGHT:
        return None
    lv = BRIGHT[star]["宫"].get(ZHI[w])
    return None if lv is None else lv in ("庙", "旺", "地")


@predicate("星落陷")
def star_xian(f, star):
    w = _where(f, star)
    if w is None or w < 0 or star not in BRIGHT:
        return None
    lv = BRIGHT[star]["宫"].get(ZHI[w])
    if lv is None:
        return False if BRIGHT[star].get("无陷") else None
    return lv == "陷"


@predicate("宫有煞星")
def palace_has_sha(f, palace):
    """擎羊、陀罗、火星、铃星任一在该宫。羊陀已算，火铃未算：羊陀在则 True；否则 None。"""
    p = _palace(f, palace)
    if any(f["star_at"].get(s) == p for s in ("擎羊", "陀罗")):
        return True
    return None
