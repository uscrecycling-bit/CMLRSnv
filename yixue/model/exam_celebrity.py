"""网上的考试：Celebrity 50（arXiv 2510.23337，github.com/MirrorAI-Lab/BaZi-Persona）。

50 位名人的出生资料和带年份的生平时间线（数据集作者从 astro.com 等整理）。
原数据没有开源授权，而且是真人生辰，所以**不放进本仓库**：运行时下载到 .cache/（已 gitignore），
仓库里只留本脚本和汇总成绩（不写人名、不写生辰）。

能考的：
- 结婚年：时间线里写明「某年…结婚 / 婚礼 / 完婚」的（只订婚不算，没写的不补）。
  婚姻模型（yixue/hunyin.py）给 16–80 岁每年打婚动分，看真实结婚年排第几。
- 发财年：财富时间线里写明净资产、收入大增、继承等的年份，用流年模型（yixue/liunian.py）同样排名。
注意：数据里多数人的出生时刻写 12:00，其实是时辰不详的占位，所以时柱不可信；
婚姻年主要看日柱和年支，受影响小；流年吉凶要用神，受影响较大。

对照（照论文做法）：把生日在人与人之间打乱，同样考 N 次，看真实成绩是否明显高于打乱后——
高不出来，就说明模型没抓到东西。

用法：python -m yixue.model.exam_celebrity → docs/模型成绩单-网上考试.md
"""
import functools
import json
import os
import random
import re
import subprocess
from collections import defaultdict
from pathlib import Path

from .. import bazi as B
from .. import hunyin, liunian
from . import bazi_model as M

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".cache" / "BaZi-Persona"
REPO = "https://github.com/MirrorAI-Lab/BaZi-Persona"
MAR = re.compile(r"结婚|婚礼|完婚|成婚")
UP = re.compile(r"净资产|致富|大赚|收入(大增|激增|丰厚)|签下|签约|版税|身价|首富|富豪|获利|盈利|继承|巨额|高薪|片酬")
DOWN = re.compile(r"破产|负债|债务|亏损|损失|赔偿|欠税|财务(困难|危机|问题)|被骗|资产缩水")
AGES = (16, 80)


def load_data():
    p = os.environ.get("CELEB50_PATH")
    if p and Path(p).exists():
        return json.loads(Path(p).read_text(encoding="utf-8"))
    f = CACHE / "Celebrity50_zh.json"
    if not f.exists():
        CACHE.parent.mkdir(exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--depth", "1", REPO, str(CACHE)], check=True)
    return json.loads(f.read_text(encoding="utf-8"))


def _years(events, pat, bad=None):
    out = set()
    for e in events:
        m = re.match(r"(\d{4})年(?!代)", e)
        if m and pat.search(e) and not (bad and bad.search(e)) and "取消" not in e:
            out.add(int(m.group(1)))
    return sorted(out)


def people(data):
    out = []
    for p in data:
        b, g = p["profile"]["birth"], ("男" if p["profile"]["gender"] == "male" else "女")
        cat = p["categories"]
        out.append(dict(birth=(b["year"], b["month"], b["day"], b.get("hour") or 12, b.get("minute") or 0), gender=g,
                        marry=_years(cat.get("感情", []), MAR, re.compile(r"订婚(?!.*结婚)")),
                        rich=_years(cat.get("财富", []), UP, DOWN)))
    return out


def _chart(birth, gender):
    b = B.paipan(*birth, gender=gender)
    return b


@functools.lru_cache(maxsize=None)
def marriage_scores(birth, gender):
    b = _chart(birth, gender)
    rows = hunyin.analyze(b.pillars, b.dayun, birth[0], gender, ages=AGES)
    return {r.year: r for r in rows}


@functools.lru_cache(maxsize=None)
def rich_scores(birth, gender):
    b = _chart(birth, gender)
    ys, _ = M.yongshen(b, B.strength(b))
    yrs = range(birth[0] + AGES[0], birth[0] + AGES[1] + 1)
    return {y.year: y.score for y in liunian.analyze(b.pillars, ys, b.dayun, yrs, gender)}


def _pct(score_by_year, year):
    """真实年份的分数在候选年中的百分位（1 = 最高，0.5 = 随机）；同分取中间。"""
    if year not in score_by_year:
        return None
    v = score_by_year[year]
    xs = list(score_by_year.values())
    return (sum(x < v for x in xs) + 0.5 * sum(x == v for x in xs) - 0.5) / max(1, len(xs) - 1)


def evaluate(ps, births, kind):
    vals = []
    for p, (birth, gender) in zip(ps, births):
        ev = p["marry"] if kind == "marry" else p["rich"]
        if not ev:
            continue
        sc = ({y: r.marriage for y, r in marriage_scores(birth, gender).items()} if kind == "marry"
              else rich_scores(birth, gender))
        for y in ev:
            q = _pct(sc, y)
            if q is not None:
                vals.append(q)
    return sum(vals) / len(vals) if vals else None, len(vals)


def signal_lift(ps):
    """每种婚动信号：在真实结婚年出现的比例 ÷ 在所有候选年出现的比例。"""
    hit, base = defaultdict(int), defaultdict(int)
    n_ev = n_all = 0
    for p in ps:
        if not p["marry"]:
            continue
        rows = marriage_scores(p["birth"], p["gender"])
        for y, r in rows.items():
            keys = {re.sub(r"[（(〔].*", "", re.sub(r"[甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥]", "", w))
                    for w in r.why_m}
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


def run(n_shuffle=100, seed=7):
    ps = people(load_data())
    real = [(p["birth"], p["gender"]) for p in ps]
    res = {}
    rng = random.Random(seed)
    for kind in ("marry", "rich"):
        obs, n = evaluate(ps, real, kind)
        null = []
        for _ in range(n_shuffle):
            sh = real[:]
            rng.shuffle(sh)
            # 打乱后出生年要和事件年份对得上：只换月日时，保留本人出生年
            sh = [((r[0][0],) + s[0][1:], r[1]) for r, s in zip(real, sh)]
            null.append(evaluate(ps, sh, kind)[0])
        p = (sum(x >= obs for x in null) + 1) / (len(null) + 1)
        res[kind] = dict(obs=obs, n=n, null_mean=sum(null) / len(null), p=p, shuffles=n_shuffle)
    res["lift"] = signal_lift(ps)
    res["people"] = len(ps)
    return res


def write(res):
    name = {"marry": "结婚年（婚姻模型）", "rich": "发财年（流年模型）"}
    L = ["# 模型成绩单 · 网上考试（Celebrity 50）", "",
         "由 `python -m yixue.model.exam_celebrity` 生成。考题来源：arXiv 2510.23337 的 Celebrity 50 数据集"
         f"（{res['people']} 位名人，数据不入本仓库，运行时下载）。",
         "多数人出生时刻是 12:00 占位（时辰不详），时柱不可信。", "",
         "**指标**：真实事件年在本人 16–80 岁各年中的百分位（100% = 模型排第一，50% = 等于瞎猜）。",
         "**对照**：保留出生年、把月日时在人与人之间打乱，同样考，看真实成绩是否高出。", "",
         "| 考什么 | 题数 | 真实生日 | 打乱生日（平均） | p 值 |", "|---|---|---|---|---|"]
    for k in ("marry", "rich"):
        r = res[k]
        L.append(f"| {name[k]} | {r['n']} | {r['obs']:.1%} | {r['null_mean']:.1%} | {r['p']:.2f} |")
    L += ["", f"p 值 = 打乱生日后成绩不低于真实成绩的比例（{res['marry']['shuffles']} 次）。p < 0.05 才算抓到东西。", "",
          "## 婚动信号逐条看（结婚年出现率 ÷ 平时出现率，>1 表示结婚年更常出现）", "",
          "| 信号 | 结婚年出现 | 结婚年比例 | 平时比例 | 倍数 |", "|---|---|---|---|---|"]
    for k, h, n, a, b, lift in res["lift"]:
        L.append(f"| {k} | {h}/{n} | {a:.0%} | {b:.0%} | {lift:.2f} |")
    L += ["", "样本只有几十题，单个信号的倍数波动很大；只有方向一致、样本更大后仍成立的才值得改模型。"]
    (ROOT / "docs/模型成绩单-网上考试.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    r = run()
    write(r)
    print({k: v for k, v in r.items() if k != "lift"})
