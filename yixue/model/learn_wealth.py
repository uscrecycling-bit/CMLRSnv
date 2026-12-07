"""财富考题：用古书命例里明写的「富 / 贫」结论，考几种判财富的方法哪个准。

考题从哪来（cases/bazi_wealth_labels.jsonl）：
- 《滴天髓阐微》任铁樵评语（409 例）；
- 书本命例（bazi_cases_inline.jsonl：神峰通考、三命通会、子平真诠、渊海子平等），
  只看紧跟该四柱、到下一个四柱之前的那段评语，避免把泛论安到命例上。
「富贵」不算富（多指做官）；「孤苦、刑丧」不算贫（是不幸，不一定穷）。
人工剔除的题写在 EXCLUDE 里，附理由。

方法（每种给出 +1 富 / -1 贫 / 0 说不准）：
- 五行生克：滴天髓·何知章「何知其人富，财气通门户」——财星有气、有食伤生、身能任财。
- 格局：子平真诠——财格、食神（生财）、伤官生财为富局。
- 调候：穷通宝鉴——冬月得火、夏月得水为调候得宜。
- 神煞：三命通会——吉神多于凶煞。
- 用神：V0.3 模型取的用神是财星或食伤。
学习：单号为发现集、双号为验证集；组合权重只在发现集上搜，再到验证集考。

用法：python -m yixue.model.learn_wealth → docs/模型成绩单-财富.md、cases/bazi_wealth_labels.jsonl
"""
import itertools
import json
import re
from collections import Counter
from pathlib import Path

from .. import bazi as B
from .. import shensha
from ..common import gan_wuxing, relation, shishen, zhi_wuxing
from . import bazi_model as M

ROOT = Path(__file__).resolve().parents[2]
GZ, ZZ = "甲乙丙丁戊己庚辛壬癸", "子丑寅卯辰巳午未申酉戌亥"
PIL = re.compile(rf"[{GZ}][{ZZ}][\s，、,]*[{GZ}][{ZZ}][\s，、,]*[{GZ}][{ZZ}][\s，、,]*[{GZ}][{ZZ}]")
RICH = re.compile(r"巨富|大富|富有|豪富|富厚|富足|富翁|富室|家资[^，。]{0,4}(万|丰|巨)|饶裕|致富|富甲|发财|财发"
                  r"|丰隆|殷富|富而|主富|富命|极富|起家|拥资|家业(丰|兴|增)")
POOR = re.compile(r"贫乏|贫寒|贫苦|贫困|一贫|赤贫|贫贱|贫夭|贫穷|乞丐|乞食|为乞|寒儒|破家|家破"
                  r"|家业(破|荡|萧条|消磨)|破耗[^，。]{0,4}(尽|殆)|衣食(不|难)|饥寒|穷困|穷命|主贫|贫命|贫而")
EXCLUDE = {
    "BZI0001": "「一贫」说的是假设的另一个命",
    "BZI0155": "泛论四柱相同的一类命，不是这一例",
    "BZI0183": "同一八字两个妇人一极贵一极贫，书中自己说要看夫",
    "BZI0237": "「小富而已」含糊",
    "BZI0249": "「贫贱之局」说的是假设的印轻财重，不是汪侍郎命",
    "BZI0337": "是格言（合禄主富足），不是实际结果",
}
JI_SHEN = {"天乙贵人", "天德贵人", "月德贵人", "天德", "月德", "太极贵人", "文昌贵人", "禄神", "金舆",
           "天厨贵人", "福星贵人", "将星", "学堂", "天医", "红鸾", "天喜"}
XIONG_SHA = {"羊刃", "劫煞", "亡神", "灾煞", "孤辰", "寡宿", "十恶大败", "阴差阳错", "流霞", "空亡"}


def _label(text):
    r, p = RICH.search(text), POOR.search(text)
    if r and not p:
        return "富", r.group(0)
    if p and not r:
        return "贫", p.group(0)
    return None, None


def _window(ctx, bazi):
    s, b = ctx.replace(" ", ""), bazi.replace(" ", "")
    m = next((x for x in PIL.finditer(s) if re.sub(r"[\s，、,]", "", x.group(0)) == b), None)
    if not m:
        return ""
    rest = s[m.end():]
    n = PIL.search(rest)
    rest = rest[:n.start()] if n else rest
    return "".join(re.split(r"(?<=[。；])", rest)[:3])[:80]


def extract_labels():
    out = []
    for c in map(json.loads, (ROOT / "cases/bazi_cases.jsonl").read_text(encoding="utf-8").splitlines()):
        y, k = _label(c["comment"])
        if y:
            i = c["comment"].find(k)
            out.append(dict(id=c["id"], book="滴天髓阐微", bazi=c["bazi"], label=y, key=k,
                            evidence=c["comment"][max(0, i - 30):i + 10]))
    for c in map(json.loads, (ROOT / "cases/bazi_cases_inline.jsonl").read_text(encoding="utf-8").splitlines()):
        if c["id"] in EXCLUDE:
            continue
        w = _window(c["context"], c["bazi"])
        y, k = _label(w)
        if y:
            out.append(dict(id=c["id"], book=c["book"], bazi=c["bazi"], label=y, key=k, evidence=w))
    # 同一八字多处出现：结论一致留第一条，矛盾则全删
    by = {}
    for o in out:
        by.setdefault(o["bazi"], []).append(o)
    keep = []
    for b, lst in by.items():
        if len({o["label"] for o in lst}) == 1:
            keep.append(lst[0])
    return sorted(keep, key=lambda o: o["id"])


# ---------- 五种方法 ----------
def features(bazi_text):
    b = B.from_pillars(bazi_text)
    st = B.strength(b)
    me, r = st["日主五行"], st["帮扶占比"]
    s = b.wuxing_score
    tot = sum(s.values()) or 1
    share = {rel: s[M._by_rel(me, rel)] / tot for rel in ("同", "生我", "我生", "我克", "克我")}
    f = {}
    # 1 五行生克：财气通门户——财有气、食伤生财、身能任财
    cai, shi, bi = share["我克"], share["我生"], share["同"]
    if cai >= 0.15 and r >= 0.35 and (shi >= 0.1 or cai >= 0.25) and bi < 0.4:
        f["五行生克"] = 1
    elif cai < 0.08 or r < 0.25 or bi >= 0.45:
        f["五行生克"] = -1
    else:
        f["五行生克"] = 0
    # 2 格局
    g = M.geju(b)
    f["格局"] = 1 if g in ("正财格", "偏财格", "食神格", "伤官格") else (-1 if g in ("月劫格", "月刃格") else 0)
    # 3 调候
    mz = b.pillars[1][1]
    els = [gan_wuxing(p[0]) for p in b.pillars] + [zhi_wuxing(p[1]) for p in b.pillars]
    if mz in M.WINTER:
        f["调候"] = 1 if "火" in els else -1
    elif mz in M.SUMMER:
        f["调候"] = 1 if "水" in els else -1
    else:
        f["调候"] = 0
    # 4 神煞
    names = [h["name"] for h in shensha.find(b.pillars)]
    d = sum(n in JI_SHEN for n in names) - sum(n in XIONG_SHA for n in names)
    f["神煞"] = 1 if d > 0 else (-1 if d < 0 else 0)
    f["_神煞差"] = d
    # 5 用神
    ys, _ = M.yongshen(b, st)
    rel = relation(me, ys)
    f["用神"] = 1 if rel in ("我克", "我生") else -1
    return f


METHODS = ["五行生克", "格局", "调候", "神煞", "用神"]


def _acc(rows, pred):
    ok = sum(pred(r) == r["label"] for r in rows)
    return ok, len(rows)


def run():
    labels = extract_labels()
    rows = []
    for o in labels:
        try:
            rows.append({**o, "f": features(o["bazi"])})
        except Exception:
            continue
    odd = lambda r: int(re.sub(r"\D", "", r["id"])) % 2 == 1
    dev = [r for r in rows if odd(r)]
    val = [r for r in rows if not odd(r)]
    major = Counter(r["label"] for r in dev).most_common(1)[0][0]
    res = {"n": len(rows), "dev": len(dev), "val": len(val), "major": major,
           "count": dict(Counter(r["label"] for r in rows)), "methods": {}}
    res["methods"]["基准（永远猜" + major + "）"] = (_acc(dev, lambda r: major), _acc(val, lambda r: major), None,
                                                _acc(rows, lambda r: major))
    for m in METHODS:
        # 单法：+1 判富，-1 判贫，0 跟多数；同时报告「只算有表态的题」的命中率
        p = lambda r, m=m: "富" if r["f"][m] > 0 else ("贫" if r["f"][m] < 0 else major)
        said = [r for r in val if r["f"][m] != 0]
        res["methods"][m] = (_acc(dev, p), _acc(val, p), _acc(said, p),
                             _acc([r for r in rows if r["f"][m] != 0], p))
    # 组合：权重 {-1,0,1,2}，在发现集上搜，平分时取更简单的
    best = None
    for ws in itertools.product((-1, 0, 1, 2), repeat=len(METHODS)):
        for th in (-1, 0, 1):
            p = lambda r: "富" if sum(w * r["f"][m] for w, m in zip(ws, METHODS)) > th else "贫"
            ok, _ = _acc(dev, p)
            key = (ok, -sum(abs(w) for w in ws))
            if best is None or key > best[0]:
                best = (key, ws, th)
    _, ws, th = best
    p = lambda r: "富" if sum(w * r["f"][m] for w, m in zip(ws, METHODS)) > th else "贫"
    res["combo"] = {"weights": dict(zip(METHODS, ws)), "threshold": th, "dev": _acc(dev, p), "val": _acc(val, p)}
    return labels, rows, res


def _pct(x):
    return f"{x[0]}/{x[1]} = {x[0] / x[1]:.0%}" if x and x[1] else "—"


def write(labels, res):
    (ROOT / "cases/bazi_wealth_labels.jsonl").write_text(
        "".join(json.dumps(o, ensure_ascii=False) + "\n" for o in labels), encoding="utf-8")
    base_val = list(res["methods"].values())[0][1]
    lines = ["# 模型成绩单 · 财富（富 / 贫）", "",
             "由 `python -m yixue.model.learn_wealth` 生成。考题来自古书命例里明写的富贫结论，",
             f"共 {res['n']} 题（{'、'.join(f'{k} {v}' for k, v in res['count'].items())}）；"
             f"发现集 {res['dev']}（单号）、验证集 {res['val']}（双号）。", "",
             "| 方法 | 发现集 | 验证集 | 验证集·只算有表态 | 全部·只算有表态 |", "|---|---|---|---|---|"]
    for m, (d, v, s, a) in res["methods"].items():
        lines.append(f"| {m} | {_pct(d)} | {_pct(v)} | {_pct(s)} | {_pct(a)} |")
    c = res["combo"]
    lines += [f"| **组合（发现集学权重）** | {_pct(c['dev'])} | {_pct(c['val'])} | — | — |", "",
              "组合权重：" + "，".join(f"{k} {v:+d}" for k, v in c["weights"].items()) + f"；阈值 > {c['threshold']}", "",
              "判读：验证集要赢过基准才算有用；赢不过就只是参考，不能拿来下结论。",
              "看评语可知原因：任铁樵写「富」多半落在某步运上（「至丙午运…发财十余万」），",
              "富贫更多由大运定，光看原局四柱判不出来。下一步应把财富考题改成「哪步运发财 / 破财」。",
              "考题明细见 `cases/bazi_wealth_labels.jsonl`（每题附原文证据）；剔除的题和理由见本脚本 EXCLUDE。"]
    verdict = "**组合赢过基准**" if c["val"][0] / c["val"][1] > base_val[0] / base_val[1] else "**组合没赢过基准**"
    lines += ["", f"结论：{verdict}（验证集 {_pct(c['val'])}，基准 {_pct(base_val)}）。"]
    (ROOT / "docs/模型成绩单-财富.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    labels, rows, res = run()
    write(labels, res)
    print(json.dumps({k: v for k, v in res.items()}, ensure_ascii=False, indent=1))
