"""带真实结局的大样本考试：Wikidata（CC0）已故名人的出生日期、结婚年、去世年。

为什么不用《命谱》《古今名人命鉴》：书出版于 1940 年前后，作者 1949、1960 年代才过世，按美国版权要到 2030 年代
才进入公有领域，网上也没有合法电子本；书中古人八字多为后人推定。Wikidata 是 CC0，事实可自由使用。

隐私与仓库规矩：虽是公开名人且已故，仍按本仓库规矩**不存真人生辰**——每次考试运行时下载到 .cache/，
仓库只留脚本和汇总成绩。

考法（时辰不详，只用年月日三柱；hunyin 只在子女部分用时柱，婚姻年不受影响）：
- 结婚年：婚姻模型给 16–80 岁每年打婚动分，看真实结婚年的百分位（50% = 瞎猜）。
- 去世年：流年模型分数越低越凶，看真实去世年在「凶」方向的百分位。用神要用到时柱，时辰不详时可信度更低。
对照（年龄匹配置换）：把别人的「事件发生年龄」套到这个人身上当假事件年，重复 N 次。
这样能排除「大多数人 20–35 岁结婚」这类年龄效应——只有真实成绩明显高过假事件，才算模型抓到东西。
每人只排一次盘，几千人也跑得动。

用法（需要能连 query.wikidata.org，本地沙箱连不上，在 GitHub Actions 里跑）：
  python -m clpm.benchmarks.wikidata --limit 3000 → docs/模型成绩单-维基数据考试.md
"""
import argparse
import json
import random
import time
import urllib.parse
import urllib.request
from pathlib import Path

from yixue import bazi as B
from yixue import hunyin, liunian
from yixue.model import bazi_model as M

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".cache" / "wikidata_people.json"
AGES = (16, 80)
UA = "CMLRS-research/0.1 (https://github.com/uscrecycling-bit/CMLRSnv; open research, no personal data stored)"

# 只取：人类、公历日期精确到日、生于 1800–1990、已故、Wikipedia 条目 ≥ 15 种语言（较知名、资料较可靠）
QUERY = """
SELECT ?p ?b ?sex ?d (GROUP_CONCAT(DISTINCT STR(YEAR(?ms)); separator=",") AS ?marr) WHERE {
  ?p wdt:P31 wd:Q5; wikibase:sitelinks ?sl .
  FILTER(?sl >= 15)
  ?p p:P569/psv:P569 ?bv . ?bv wikibase:timeValue ?b; wikibase:timePrecision 11; wikibase:timeCalendarModel wd:Q1985727 .
  FILTER(YEAR(?b) >= 1800 && YEAR(?b) <= 1990)
  ?p wdt:P21 ?sex . FILTER(?sex IN (wd:Q6581097, wd:Q6581072))
  OPTIONAL { ?p p:P570/psv:P570 ?dv . ?dv wikibase:timeValue ?d; wikibase:timePrecision ?dp . FILTER(?dp >= 9) }
  OPTIONAL { ?p p:P26 ?st . ?st pq:P580 ?ms . }
}
GROUP BY ?p ?b ?sex ?d
LIMIT %d
"""


def fetch(limit=3000):
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": QUERY % limit})
    req = urllib.request.Request(url, headers={"Accept": "application/sparql-results+json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=300) as r:
        rows = json.loads(r.read())["results"]["bindings"]
    out = []
    for x in rows:
        b = x["b"]["value"].lstrip("+")[:10]
        y, m, d = map(int, b.split("-"))
        marr = sorted({int(v) for v in x.get("marr", {}).get("value", "").split(",") if v.strip().lstrip("-").isdigit()})
        death = int(x["d"]["value"].lstrip("+")[:4]) if "d" in x else None
        out.append({"birth": [y, m, d], "gender": "男" if x["sex"]["value"].endswith("Q6581097") else "女",
                    "marry": [v for v in marr if y + AGES[0] <= v <= y + AGES[1]],
                    "death": death if death and y + AGES[0] <= death <= y + AGES[1] else None})
    return out


def load(limit=3000, path=None):
    p = Path(path) if path else CACHE
    if not p.exists():
        p.parent.mkdir(exist_ok=True)
        p.write_text(json.dumps(fetch(limit)), encoding="utf-8")
    return json.loads(p.read_text(encoding="utf-8"))


def year_scores(person):
    """一次排盘，返回 {年份: (婚动分, 流年分)}。时辰不详统一用 12:00。"""
    y, m, d = person["birth"]
    b = B.paipan(y, m, d, 12, 0, gender=person["gender"])
    mar = {r.year: r.marriage for r in hunyin.analyze(b.pillars, b.dayun, y, person["gender"], ages=AGES)}
    ys, _ = M.yongshen(b, B.strength(b))
    yrs = range(y + AGES[0], y + AGES[1] + 1)
    ln = {r.year: r.score for r in liunian.analyze(b.pillars, ys, b.dayun, yrs, person["gender"])}
    return {yr: (mar.get(yr, 0.0), ln.get(yr, 0.0)) for yr in yrs}


def pct(scores: dict, year: int, sign=1):
    """year 在候选年中的百分位（1 = 最高）；sign=-1 表示分数越低越像（凶事）。同分取中。"""
    if year not in scores:
        return None
    v = sign * scores[year]
    xs = [sign * s for s in scores.values()]
    return (sum(x < v for x in xs) + 0.5 * sum(x == v for x in xs) - 0.5) / max(1, len(xs) - 1)


def evaluate(people, n_perm=1000, seed=5):
    rng = random.Random(seed)
    tables = []
    for p in people:
        if not (p["marry"] or p["death"]):
            continue
        try:
            tables.append((p, year_scores(p)))
        except Exception:
            continue
    res = {"people": len(tables)}
    for kind, idx, sign in (("结婚年", 0, 1), ("去世年", 1, -1)):
        ev = []                                    # (person_index, 事件年龄)
        for i, (p, sc) in enumerate(tables):
            yrs = p["marry"] if kind == "结婚年" else ([p["death"]] if p["death"] else [])
            ev += [(i, yr - p["birth"][0]) for yr in yrs]
        if not ev:
            continue
        # 先把每人每个年龄的百分位算好，置换时只查表
        look = []
        for p, sc in tables:
            col = {k: v[idx] for k, v in sc.items()}
            look.append({yr - p["birth"][0]: pct(col, yr, sign) for yr in col})

        def score(pairs):
            vals = [look[i].get(age) for i, age in pairs]
            vals = [v for v in vals if v is not None]
            return sum(vals) / len(vals) if vals else None
        obs = score(ev)
        ages = [a for _, a in ev]
        null = []
        for _ in range(n_perm):
            rng.shuffle(ages)
            null.append(score([(i, a) for (i, _), a in zip(ev, ages)]))
        res[kind] = {"n": len(ev), "obs": obs, "null_mean": sum(null) / len(null),
                     "p": (sum(x >= obs for x in null) + 1) / (len(null) + 1), "perms": n_perm}
    return res


def write(res):
    L = ["# 模型成绩单 · 维基数据考试（真实结局，大样本）", "",
         "由 `python -m clpm.benchmarks.wikidata` 在 GitHub Actions 生成。数据：Wikidata（CC0）已故名人，",
         f"出生日期精确到日（公历），共 {res['people']} 人；**数据不入仓库**，每次运行时下载。时辰不详，统一按 12:00。", "",
         "**指标**：真实事件年在本人 16–80 岁各年中的百分位（100% = 模型排第一，50% = 瞎猜）。",
         "**对照**：年龄匹配置换——把别人的事件年龄套到本人身上当假事件年；排除年龄效应。", "",
         "| 考什么 | 题数 | 真实事件年 | 假事件年（平均） | p 值 |", "|---|---|---|---|---|"]
    for k in ("结婚年", "去世年"):
        if k in res:
            r = res[k]
            L.append(f"| {k} | {r['n']} | {r['obs']:.1%} | {r['null_mean']:.1%} | {r['p']:.3f} |")
    L += ["", "p 值 = 置换后成绩不低于真实成绩的比例。题量大，p < 0.01 才算抓到东西（新想法门槛）。",
          "局限：只有三柱；Wikidata 婚姻年份有缺漏和错误；名人不代表一般人群；去世年用的流年模型依赖用神（时柱不详时可信度更低）。"]
    (ROOT / "docs" / "模型成绩单-维基数据考试.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=3000)
    ap.add_argument("--path", default=None)
    ap.add_argument("--perms", type=int, default=1000)
    a = ap.parse_args()
    t = time.time()
    r = evaluate(load(a.limit, a.path), a.perms)
    write(r)
    print(json.dumps(r, ensure_ascii=False), f"{time.time() - t:.0f}s")
