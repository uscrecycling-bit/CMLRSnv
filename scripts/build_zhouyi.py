"""从 books/周易.md（Kanseki KR1a0001）拆出 64 卦的卦辞、彖、大象、六爻爻辞与小象、文言，
写入 yixue/data/zhouyi.json（繁体原文 + 简体）。用法：python scripts/build_zhouyi.py（需要 opencc）。"""
import json
import re
from pathlib import Path

import opencc

ROOT = Path(__file__).resolve().parent.parent
_cc = opencc.OpenCC("t2s")


def t2s(x):
    """繁转简，但「乾」保留（易经里是卦名，不是干湿的干）。"""
    return _cc.convert(x.replace("乾", "\uE000")).replace("\uE000", "乾")
text = (ROOT / "books/周易.md").read_text(encoding="utf-8")
secs = re.split(r"(?m)^## ", text)[1:]
LABEL = re.compile(r"^(初九|初六|九二|六二|九三|六三|九四|六四|九五|六五|上九|上六|用九|用六)[、：:，]")
hexes = json.loads((ROOT / "yixue/data/hexagrams.json").read_text(encoding="utf-8"))["items"]
out = []
for i, sec in enumerate(secs[:64]):
    head, _, body = sec.partition("\n")
    paras = [re.sub(r"\s+", "", p) for p in re.split(r"\n\s*\n", body) if p.strip()]
    paras = [p for p in paras if not p.startswith(tuple(chr(0x4DC0 + k) for k in range(64)))]
    item = {"no": i + 1, "title": head.strip(), "guaci": "", "tuan": "", "daxiang": "", "yao": [], "wenyan": ""}
    cur = None
    for p in paras:
        m = LABEL.match(p)
        if m:
            cur = {"label": m.group(1), "text": p[len(m.group(0)):], "xiaoxiang": ""}
            item["yao"].append(cur)
        elif p.startswith("《彖》曰"):
            item["tuan"] = p[5:]
        elif p.startswith("《象》曰"):
            if cur is None:
                item["daxiang"] = p[5:]
            else:
                cur["xiaoxiang"] = p[5:]
        elif p.startswith("《文言》曰") or item["wenyan"]:
            item["wenyan"] += p.replace("《文言》曰：", "") if not item["wenyan"] else p
        elif not item["guaci"] and p.startswith("《"):
            item["guaci"] = re.sub(r"^《[^》]+》", "", p)
        elif cur is not None:
            cur["text"] += p if not cur["xiaoxiang"] else ""
    for k in ("guaci", "tuan", "daxiang", "wenyan"):
        item[k + "_s"] = t2s(item[k])
    for y in item["yao"]:
        y["text_s"], y["xiaoxiang_s"] = t2s(y["text"]), t2s(y["xiaoxiang"])
    item["name"] = hexes[i]["name"]
    out.append(item)
bad = [x["no"] for x in out if len([y for y in x["yao"] if not y["label"].startswith("用")]) != 6 or not x["guaci"]]
(ROOT / "yixue/data/zhouyi.json").write_text(json.dumps(
    {"source": "《周易》经文与彖、象、文言（Kanseki Repository KR1a0001，CC BY-SA 4.0）；_s 为简体",
     "note": "yao 自下而上；用九、用六附在乾、坤", "items": out}, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(out), "问题卦：", bad)
