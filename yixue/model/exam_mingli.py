"""网上的考试：MingLi-Bench（github.com/DestinyLinker/MingLi-Bench，MIT 授权）。

题目来自 2022–2025 年「全球算命师大赛」：32 个命例、160 道四选一，出生时刻精确到分钟。
虽是 MIT 授权，但内容是真人（匿名）的生辰和经历，按本仓库规矩**不放进仓库**：
运行时下载到 .cache/（已 gitignore），仓库只留本脚本和汇总成绩。

规则模型只答两类题（其余如性格、学历、外貌是文字描述，规则模型答不了，跳过）：
- 年份题：选项是年份，问「何年结婚 / 生子 / 离婚 / 亲人过世 / 破产 / 事业突破…」。
  结婚、离婚 → 婚姻模型婚动分最高的年份；生子 → 子女分最高；
  凶事 → 流年模型分数最低；吉事 → 分数最高。没有年份的选项（如「至今未婚」）模型不选。
- 何事题：「某年发生何事」，选项按词分婚恋 / 吉 / 凶三类；
  该年婚动分达「强」（≥4）且有婚恋项 → 选婚恋；否则流年分 >0 选吉、<0 选凶。
  同类选项不止一个时按均分计（如两个凶项各得 1/2 分），所以随机基准 = 25%。
对照：保留出生年，月日时在命例之间打乱，同样考，看真实成绩是否明显更高。

用法：python -m yixue.model.exam_mingli → docs/模型成绩单-算命师大赛.md
"""
import functools
import json
import os
import random
import re
import subprocess
from pathlib import Path

from .. import bazi as B
from .. import hunyin, liunian
from . import bazi_model as M

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".cache" / "MingLi-Bench"
REPO = "https://github.com/DestinyLinker/MingLi-Bench"
YEAR = re.compile(r"(1[89]\d\d|20\d\d)")
# 年份题：问的是什么事
Q_TYPE = [("离婚", re.compile(r"离婚|结束.*婚姻")), ("结婚", re.compile(r"结婚|結婚")),
          ("生子", re.compile(r"孩子|女儿|男孩|生子|出生")),
          ("凶", re.compile(r"仙逝|离世|去世|亡|破产|牢狱|骗|骨折|癌|抑郁|凶劫|灾")),
          ("吉", re.compile(r"突破|出名|大旺|赚|创业|开店|升职|发财"))]
SKIP_Q = re.compile(r"学历|情况|状况|如何|经历|领域|两名|两個|兩個|分别")
OPT = [("婚恋", re.compile(r"结婚|妻子|怀孕|得子|拍拖|恋爱|堕胎|签字结婚")),
       # 凶先于吉判：「创业被股东诈骗」算凶
       ("凶", re.compile(r"病|意外|车祸|逝|亡|去世|骗|输|打劫|伤|癌|破产|欠债|追杀|霸凌|抑郁|被举报|刑事|住院|健康出问题|困难|不佳")),
       ("吉", re.compile(r"得财|赚|升职|加薪|获奖|得奖|成立公司|开公司|开办|买产业|绿卡|机遇|贵人|蒸蒸日上|融资|提拔|横财|偏财|中彩|中六合|创业|投资获利|寻.*宝藏|做生意"))]


def load_data():
    p = os.environ.get("MINGLI_PATH")
    f = Path(p) if p else CACHE / "data" / "data.json"
    if not f.exists():
        CACHE.parent.mkdir(exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--depth", "1", REPO, str(CACHE)], check=True)
    return json.loads(f.read_text(encoding="utf-8"))["questions"]


def q_kind(q):
    """返回 ('年份', 事件类型) / ('何事', 年份) / None。"""
    opts = [o["text"] for o in q["options"]]
    text = q["question"]
    with_year = [t for t in opts if YEAR.search(t)]
    if len(with_year) >= 3 and not SKIP_Q.search(text) and all(len(YEAR.findall(t)) <= 2 for t in with_year):
        for name, pat in Q_TYPE:
            if pat.search(text):
                return "年份", name
        return None
    m = YEAR.search(text)
    if m and re.search(r"何事|什么", text):
        return "何事", int(m.group(1))
    return None


def opt_class(t):
    for name, pat in OPT:
        if pat.search(t):
            return name
    return "其他"


@functools.lru_cache(maxsize=None)
def year_signals(birth, gender):
    b = B.paipan(*birth, gender=gender)
    rows = {r.year: r for r in hunyin.analyze(b.pillars, b.dayun, birth[0], gender, ages=(0, 90))}
    ys, _ = M.yongshen(b, B.strength(b))
    ln = {y.year: y.score for y in liunian.analyze(b.pillars, ys, b.dayun,
                                                     range(birth[0], birth[0] + 91), gender)}
    return {y: (rows[y].marriage, rows[y].child, ln.get(y, 0.0)) for y in rows}


def answer(q, birth, gender):
    """返回 {选项字母: 得分权重}，权重和为 1（并列时均分）；不答返回 None。"""
    k = q_kind(q)
    if not k:
        return None
    sig = year_signals(birth, gender)
    if k[0] == "年份":
        idx = {"结婚": 0, "离婚": 0, "生子": 1, "吉": 2, "凶": 2}[k[1]]
        sign = -1 if k[1] == "凶" else 1
        cand = {}
        for o in q["options"]:
            ys = [int(y) for y in YEAR.findall(o["text"])]
            ys = [y for y in ys if y in sig]
            if ys:
                cand[o["letter"]] = sum(sign * sig[y][idx] for y in ys) / len(ys)
        if not cand:
            return None
    else:
        y = k[1]
        if y not in sig:
            return None
        m, _, s = sig[y]
        cls = {o["letter"]: opt_class(o["text"]) for o in q["options"]}
        want = "婚恋" if m >= 4 and "婚恋" in cls.values() else ("吉" if s > 0 else "凶")
        cand = {L: 1.0 if c == want else 0.0 for L, c in cls.items()}
        if not any(cand.values()):
            cand = {L: 0.0 for L in cls}          # 没有对应类：等于瞎猜
    top = max(cand.values())
    win = [L for L, v in cand.items() if v == top]
    return {L: 1 / len(win) for L in win}


def _birth(q):
    b = q["birth_info"]
    return (b["year"], b["month"], b["day"], b.get("hour") if b.get("hour") is not None else 12,
            b.get("minute") or 0)


def score(qs, births):
    got = {"年份": [0.0, 0], "何事": [0.0, 0]}
    for q in qs:
        birth, g = births[q["case_id"]]
        a = answer(q, birth, g)
        if a is None:
            continue
        k = q_kind(q)[0]
        got[k][0] += a.get(q["answer"], 0.0)
        got[k][1] += 1
    return got


def run(n_shuffle=200, seed=11):
    qs = load_data()
    real = {}
    for q in qs:
        real.setdefault(q["case_id"], (_birth(q), q["birth_info"]["gender"]))
    obs = score(qs, real)
    rng = random.Random(seed)
    ids = list(real)
    null = []
    for _ in range(n_shuffle):
        perm = ids[:]
        rng.shuffle(perm)
        sh = {i: ((real[i][0][0],) + real[j][0][1:], real[i][1]) for i, j in zip(ids, perm)}
        null.append(score(qs, sh))
    res = {"total": len(qs), "cases": len(real), "obs": obs, "shuffles": n_shuffle}
    for k in ("年份", "何事"):
        tot = lambda g: g[k][0] / g[k][1] if g[k][1] else 0
        o = tot(obs)
        ns = [tot(g) for g in null]
        res[k] = dict(n=obs[k][1], acc=o, null=sum(ns) / len(ns), p=(sum(x >= o for x in ns) + 1) / (len(ns) + 1))
    all_o = (obs["年份"][0] + obs["何事"][0]) / max(1, obs["年份"][1] + obs["何事"][1])
    all_n = [(g["年份"][0] + g["何事"][0]) / max(1, g["年份"][1] + g["何事"][1]) for g in null]
    res["合计"] = dict(n=obs["年份"][1] + obs["何事"][1], acc=all_o, null=sum(all_n) / len(all_n),
                     p=(sum(x >= all_o for x in all_n) + 1) / (len(all_n) + 1))
    return res


def write(res):
    L = ["# 模型成绩单 · 全球算命师大赛题（MingLi-Bench）", "",
         "由 `python -m yixue.model.exam_mingli` 生成。题目：MingLi-Bench（MIT 授权，2022–2025 全球算命师大赛），"
         f"{res['cases']} 个命例 {res['total']} 题；数据不入本仓库，运行时下载。", "",
         "规则模型只答年份题和「某年发生何事」题，四选一，瞎猜 = 25%。",
         "对照：保留出生年、把月日时在命例之间打乱，同样考；p = 打乱后成绩不低于真实成绩的比例。", "",
         "| 题型 | 题数 | 真实生日 | 打乱生日（平均） | p 值 |", "|---|---|---|---|---|"]
    for k in ("年份", "何事", "合计"):
        r = res[k]
        L.append(f"| {k} | {r['n']} | {r['acc']:.1%} | {r['null']:.1%} | {r['p']:.2f} |")
    L += ["", f"打乱 {res['shuffles']} 次。p < 0.05 才算模型抓到了东西；题数少，单次结果波动大。",
          "其余题（性格、学历、外貌、职业等文字描述）规则模型不答。"]
    (ROOT / "docs/模型成绩单-算命师大赛.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    r = run()
    write(r)
    print(r)
