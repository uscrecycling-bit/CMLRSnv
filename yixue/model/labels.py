"""从古籍卦例的应验原文里自动标注结果（吉 / 凶 / 无法判断）。

只看「果……」之后的应验句；问时间、方位、晴雨的卦例不标（模型 V0 只判吉凶）。
自动标注会有错，人工改过的写在 label_overrides.json，优先使用。
"""
import json
import re
from pathlib import Path

SKIP_Q = re.compile(r"何日|何时|几时|何处|何方|何罪|多少|男女|何命|阴晴|晴|雨|掣签|形势|再占|又占|二占|三占")
NEG = re.compile(r"没有|卒|死|亡|殁|不起|下狱|重刑|绞|斩|全无|不得|不中|未中|未成|不成|失|革职|降|休妻|恶疮|惊风|被劫|不测|无财")
POS = re.compile(r"起床|愈|痊|安|得|获|中|升|成|归|回|到|来|发|利|无妨|无事|无灾|无恙|平安|释|赦|免|脱|送来|立业|大寿|复任|再任")
OVERRIDES = Path(__file__).parent / "label_overrides.json"


def auto_label(case: dict):
    if SKIP_Q.search(case["question"]):
        return None, "问时间/晴雨/再占，不判吉凶"
    text = case.get("judgement", "")
    i = text.rfind("果")
    if i < 0:
        return None, "原文没有应验句"
    sent = re.split(r"[。！!？?；;]", text[i:])[0]
    keep = []
    for k, cl in enumerate(re.split(r"[，,：:]", sent)):
        if k and re.match(r"\s*(岂|若|此|乃|应|故|以|殊|非|古法|夫|盖)", cl):
            break
        keep.append(cl)
    tail = "，".join(keep)
    if NEG.search(tail):
        return "凶", tail
    if POS.search(tail):
        return "吉", tail
    return None, tail


def labels(cases):
    over = json.loads(OVERRIDES.read_text(encoding="utf-8")) if OVERRIDES.exists() else {}
    out = {}
    for c in cases:
        if c["id"] in over:
            out[c["id"]] = (over[c["id"]]["label"], "人工：" + over[c["id"]].get("why", ""))
        else:
            out[c["id"]] = auto_label(c)
    return out
