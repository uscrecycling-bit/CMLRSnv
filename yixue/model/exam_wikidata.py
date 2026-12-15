"""网上考试二：维基数据（Wikidata，CC0）名人结婚年。2026-12-15 用户批准。

数据：Wikidata 上「人类」的出生日期（精确到日）、性别、配偶条目上的「起始时间」（P26 + 限定 P580 = 结婚年）。
授权 CC0；但仍是真人生辰，所以**不放进本仓库**：运行时下载到 .cache/wikidata/（已 gitignore），
仓库里只留本脚本和汇总成绩（不写人名、不写生辰、不写条目编号）。
本地环境连不上 query.wikidata.org，由 GitHub Actions（.github/workflows/cmlrs-wikidata-exam.yml）每周跑。

考法同 Celebrity 50（exam_celebrity.py）：
- 婚姻模型（yixue/hunyin.py）给 16–80 岁每年打婚动分，看真实结婚年在本人各年里的百分位（50% = 瞎猜）。
- 对照：保留出生年、把月日在人与人之间打乱，同样考 K 次；真实成绩显著高于打乱，才算模型抓到东西。
- 维基数据没有出生时辰，一律用 12:00 占位：时柱不可信；婚姻模型主要看日柱和年支，受影响较小。
用法：python -m yixue.model.exam_wikidata → docs/模型成绩单-维基数据.md
环境变量：WIKIDATA_YEARS（默认 1920-1999）、WIKIDATA_PER_YEAR（默认 40）、WIKIDATA_SHUFFLES（默认 10）、
WIKIDATA_PATH（用本地 JSON 代替下载，测试用）。
"""
from __future__ import annotations

import json
import os
import random
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import exam_celebrity as C

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".cache" / "wikidata"
ENDPOINT = "https://query.wikidata.org/sparql"
UA = "CMLRS-research/0.1 (https://github.com/uscrecycling-bit/CMLRSnv; aggregate statistics only)"
MALE, FEMALE = "http://www.wikidata.org/entity/Q6581097", "http://www.wikidata.org/entity/Q6581072"

QUERY = """SELECT ?p ?dob ?g ?start WHERE {
  ?p wdt:P31 wd:Q5 ; wdt:P21 ?g ; p:P569 ?bs ; p:P26 ?ms .
  VALUES ?g { wd:Q6581097 wd:Q6581072 }
  ?bs psv:P569 [ wikibase:timeValue ?dob ; wikibase:timePrecision 11 ] .
  ?ms pq:P580 ?start .
  FILTER(?dob >= "%d-01-01T00:00:00Z"^^xsd:dateTime && ?dob < "%d-01-01T00:00:00Z"^^xsd:dateTime)
} LIMIT %d"""


def _fetch_year(y: int, limit: int) -> list:
    q = QUERY % (y, y + 1, limit * 3)
    url = ENDPOINT + "?" + urllib.parse.urlencode({"query": q, "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode("utf-8"))["results"]["bindings"]
        except Exception:  # 超时或限流：退避重试，三次都失败就跳过这一年
            time.sleep(5 * (attempt + 1))
    return []


def parse(bindings, limit=None) -> list:
    """把查询结果整理成 people：[{birth, gender, marry}]，同一人多段婚姻合并；去掉条目编号。"""
    by = {}
    for b in bindings:
        try:
            dob = b["dob"]["value"]
            y, m, d = int(dob[0:4]), int(dob[5:7]), int(dob[8:10])
            sy = int(b["start"]["value"][0:4])
        except (KeyError, ValueError):
            continue
        g = {MALE: "男", FEMALE: "女"}.get(b["g"]["value"])
        if not g or not (1 <= m <= 12 and 1 <= d <= 31) or not (y + C.AGES[0] <= sy <= y + C.AGES[1]):
            continue
        p = by.setdefault(b["p"]["value"], {"birth": (y, m, d, 12, 0), "gender": g, "marry": set()})
        if p["birth"] == (y, m, d, 12, 0) and p["gender"] == g:  # 出生日期有多个值的人只取第一个
            p["marry"].add(sy)
    out = [{"birth": v["birth"], "gender": v["gender"], "marry": sorted(v["marry"]), "rich": []} for v in by.values()]
    out.sort(key=lambda p: p["birth"])
    return out[:limit] if limit else out


def load():
    p = os.environ.get("WIKIDATA_PATH")
    if p and Path(p).exists():
        return parse(json.loads(Path(p).read_text(encoding="utf-8")))
    a, b = (int(x) for x in os.environ.get("WIKIDATA_YEARS", "1920-1999").split("-"))
    per = int(os.environ.get("WIKIDATA_PER_YEAR", "40"))
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"marriages_{a}_{b}_{per}.json"
    if f.exists():
        rows = json.loads(f.read_text(encoding="utf-8"))
    else:
        rows = []
        for y in range(a, b + 1):
            got = parse(_fetch_year(y, per), limit=per)
            rows += [{"birth": list(p["birth"]), "gender": p["gender"], "marry": p["marry"]} for p in got]
            time.sleep(1)
        f.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return [{"birth": tuple(p["birth"]), "gender": p["gender"], "marry": p["marry"], "rich": []} for p in rows]


def _sig(w):
    import re
    return re.sub(r"[（(〔].*", "", re.sub(r"[甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥]", "", w))


def _score(key):
    """返回 (key, {年: 婚动分}, {年: 信号集合})；排盘失败当缺考。"""
    birth, gender = key
    try:
        rows = C.marriage_scores(birth, gender)
    except Exception:
        return key, None, None
    return key, {y: r.marriage for y, r in rows.items()}, {y: sorted({_sig(w) for w in r.why_m}) for y, r in rows.items()}


def _valid(birth):
    import calendar
    y, m, d = birth[:3]
    return d <= calendar.monthrange(y, m)[1]


def run(ps=None, n_shuffle=None, seed=7, workers=None):
    ps = ps if ps is not None else load()
    n_shuffle = n_shuffle or int(os.environ.get("WIKIDATA_SHUFFLES", "10"))
    rng = random.Random(seed)
    real = [(p["birth"], p["gender"]) for p in ps]
    sets = []
    for _ in range(n_shuffle):
        sh = real[:]
        rng.shuffle(sh)
        sets.append([((r[0][0],) + s[0][1:], r[1]) for r, s in zip(real, sh)])
    keys = {k for k in real + [k for s in sets for k in s] if _valid(k[0])}
    if workers == 1:
        got = list(map(_score, keys))
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            got = list(ex.map(_score, keys, chunksize=20))
    table = {k: sc for k, sc, _ in got}
    why = {k: w for k, _, w in got if k in set(real)}

    def evaluate(births, only=None):
        vals = []
        for p, k in zip(ps, births):
            if only and p["gender"] != only:
                continue
            sc = table.get(k)
            if not sc:
                continue
            vals += [q for q in (C._pct(sc, y) for y in p["marry"]) if q is not None]
        return (sum(vals) / len(vals) if vals else None), len(vals)

    obs, n = evaluate(real)
    null = [evaluate(s)[0] for s in sets]
    null = [x for x in null if x is not None]
    p = (sum(x >= obs for x in null) + 1) / (len(null) + 1) if obs is not None else None
    by_g = {g: evaluate(real, only=g) for g in ("男", "女")}
    return {"people": len(ps), "obs": obs, "n": n, "null_mean": sum(null) / len(null) if null else None,
            "null_max": max(null) if null else None, "p": p, "shuffles": len(null), "by_gender": by_g,
            "lift": _lift(ps, why)}


def _lift(ps, why):
    """婚动信号：真实结婚年出现率 ÷ 平时出现率（同 Celebrity 50 的算法）。"""
    hit, base = defaultdict(int), defaultdict(int)
    n_ev = n_all = 0
    for p in ps:
        w = why.get((p["birth"], p["gender"]))
        if not w:
            continue
        for y, keys in w.items():
            n_all += 1
            for k in keys:
                base[k] += 1
            if y in p["marry"]:
                n_ev += 1
                for k in keys:
                    hit[k] += 1
    out = []
    for k in base:
        a, b = hit[k] / max(1, n_ev), base[k] / max(1, n_all)
        out.append((k, hit[k], n_ev, a, b, a / b if b else 0))
    return sorted(out, key=lambda x: -x[5])


def write(res):
    f = lambda x: "—" if x is None else f"{x:.1%}"
    pv = "—" if res["p"] is None else f"{res['p']:.2f}"
    L = ["# 模型成绩单 · 网上考试二（维基数据名人结婚年）", "",
         "由 `python -m yixue.model.exam_wikidata` 生成（GitHub Actions 每周跑）。数据：Wikidata（CC0）"
         f"出生日期精确到日、有配偶起始年的 {res['people']} 人；数据不入本仓库，不记人名、生辰。",
         "没有出生时辰，一律 12:00 占位：时柱不可信。", "",
         "**指标**：真实结婚年在本人 16–80 岁各年中的百分位（100% = 模型排第一，50% = 瞎猜）。",
         "**对照**：保留出生年、把月日在人与人之间打乱，同样考，看真实成绩是否高出。", "",
         "| 考什么 | 题数 | 真实生日 | 打乱生日（平均 / 最高） | p 值 |", "|---|---|---|---|---|",
         f"| 结婚年（婚姻模型） | {res['n']} | {f(res['obs'])} | {f(res['null_mean'])} / {f(res['null_max'])} | "
         f"{pv} |"]
    for g, (o, k) in res["by_gender"].items():
        L.append(f"| 其中{g}命 | {k} | {f(o)} |  |  |")
    L += ["", f"p 值 = 打乱后成绩不低于真实成绩的比例（{res['shuffles']} 次，最小可到 {1 / (res['shuffles'] + 1):.2f}）。"
          "p < 0.05 才算抓到东西。", "",
          "## 婚动信号逐条看（结婚年出现率 ÷ 平时出现率，>1 表示结婚年更常出现）", "",
          "| 信号 | 结婚年出现 | 结婚年比例 | 平时比例 | 倍数 |", "|---|---|---|---|---|"]
    for k, h, n, a, b, lift in res["lift"][:25]:
        L.append(f"| {k} | {h}/{n} | {a:.0%} | {b:.0%} | {lift:.2f} |")
    L += ["", "维基数据的「配偶起始时间」偶有缺漏或填的是相识年；只当作大样本的粗考，和 Celebrity 50 对照着看。"]
    (ROOT / "docs/模型成绩单-维基数据.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    r = run()
    write(r)
    print({k: v for k, v in r.items() if k != "lift"})
