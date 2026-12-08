"""自主运行的 12 个阶段。每个阶段尽量调用现有入口（scripts/、yixue.model.*、clpm.*），不复制第二套逻辑。

产出：
- 数据改动（books/、cases/、knowledge/ 等）由提交作业在测试通过后提交；
- 每阶段的结果写 reports/runs/<美东日期>/<阶段>.json（作为 Actions 产物保存，不提交）；
- 日报写 reports/daily/<美东日期>.md（提交）。
封存集一律不碰；候选实验只在 train 上调参、dev 上评，且不改注册表、不发布。
"""
import datetime as dt
import itertools
import json
import random
import subprocess
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]


class StageTimeout(Exception):
    pass


def today():
    cfg = json.loads((ROOT / "config/autonomous.json").read_text(encoding="utf-8"))
    return dt.datetime.now(ZoneInfo(cfg["timezone"])).date().isoformat()


def out_dir():
    d = ROOT / "reports" / "runs" / today()
    d.mkdir(parents=True, exist_ok=True)
    return d


def save(name, obj):
    (out_dir() / f"{name}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=str) + "\n",
                                            encoding="utf-8")


def sh(cmd, deadline, ok_codes=(0,)):
    left = deadline - time.time()
    if left <= 0:
        raise StageTimeout("阶段时间用完")
    try:
        r = subprocess.run([sys.executable] + cmd, cwd=ROOT, capture_output=True, text=True, timeout=left)
    except subprocess.TimeoutExpired:
        raise StageTimeout(f"{' '.join(cmd)} 超时") from None
    if r.returncode not in ok_codes:
        raise RuntimeError(f"{' '.join(cmd)} 退出码 {r.returncode}：{(r.stderr or r.stdout)[-300:]}")
    return r.stdout[-2000:]


# ---------- 各阶段 ----------
def days_since_weekly_ingest():
    """每周入库工作流（「自动入库」提交）距今几天；找不到返回 None。"""
    r = subprocess.run(["git", "log", "-1", "--format=%ct", "--grep=自动入库"], cwd=ROOT, capture_output=True, text=True)
    return (time.time() - int(r.stdout.strip())) / 86400 if r.stdout.strip() else None


class Skip(Exception):
    """阶段决定跳过（不是失败）。"""


def discover(deadline):
    d = days_since_weekly_ingest()
    if d is not None and d < 7:
        raise Skip(f"每周入库 {d:.1f} 天前已运行，避免重复抓取（设计 §8）")
    return sh(["scripts/discover.py"], deadline)


def clean(deadline):
    d = days_since_weekly_ingest()
    if d is not None and d < 7:
        raise Skip(f"每周入库 {d:.1f} 天前已运行，避免重复抓取")
    return sh(["scripts/ingest.py", "--limit", "30"], deadline)


def kb(deadline):
    out = [sh(["scripts/build_kb.py"], deadline), sh(["scripts/build_cases.py"], deadline),
           sh(["-m", "knowledge_graph.build"], deadline), sh(["-m", "clpm.core.splits", "--extend"], deadline),
           sh(["-m", "clpm.core.manifest", "--check"], deadline)]
    return "\n".join(x.strip().splitlines()[-1] if x.strip() else "" for x in out)


def math(deadline):
    from clpm.benchmarks import tasks as T
    from clpm.core import data as D
    from mathematics import bayes
    res = {}
    for task in D.TASKS:
        train, dev = D.load(task, ("train",)), D.load(task, ("dev",))
        s = T.score(task, dev, train)
        if "stable_model" in s and s["n"]:
            k = s["stable_model"]["k"]
            s["P(稳定版真实命中率>基准)"] = round(bayes.prob_better_than(k, s["n"], s["majority"]["acc"]), 3)
        res[task] = s
    save("math", res)
    return "; ".join(f"{t} dev n={v['n']}" for t, v in res.items())


def rules(deadline):
    from clpm.reasoning import engine as E
    from clpm.reasoning import ziwei_facts as F
    from yixue import ziwei as Z
    rs = json.loads((ROOT / "knowledge/rules/ziwei_geju_rules.json").read_text(encoding="utf-8"))["rules"]
    rng, cnt = random.Random(20261207), {r["rule_id"]: {"true": 0, "false": 0, "unknown": 0} for r in rs}
    n = 0
    while n < 1000 and time.time() < deadline - 5:
        c = Z.paipan(rng.randint(1930, 2010), rng.randint(1, 12), rng.randint(1, 28), rng.randint(0, 23), 0, rng.choice("男女"))
        for h in E.evaluate(rs, F.facts_from_chart(c)):
            cnt[h.rule_id][{True: "true", False: "false", None: "unknown"}[h.value]] += 1
        n += 1
    never = [k for k, v in cnt.items() if v["true"] == 0]
    unreachable = [k for k in never if cnt[k]["unknown"] == 0]      # 没有「不知道」也从未成立：疑似排不出来
    waiting = [k for k in never if cnt[k]["unknown"] > 0]           # 因缺星只能答「不知道」：补星后可能成立
    eir = sh(["scripts/eir_research.py"], deadline).strip().splitlines()[-1]     # EIR 候选原文（只抽取、待审）
    karma = sh(["scripts/learn_karma.py"], deadline).strip().splitlines()[-1]
    save("rules", {"charts": n, "counts": cnt, "never_true": never, "疑似排不出来": unreachable, "缺星待补": waiting,
                   "EIR": eir, "Karma": karma})
    return f"{n} 盘；疑似排不出来 {len(unreachable)} 条，缺星待补 {len(waiting)} 条；{eir}；{karma}"


TRAIN_INPUTS = ["cases/*.jsonl", "cases/*.json", "yixue/model/*.py", "yixue/model/rules_*.json"]


def train(deadline):
    return "\n".join(sh(["-m", m], deadline)[-200:] for m in
                     ("yixue.model.learn", "yixue.model.learn_bazi", "yixue.model.learn_wealth"))


def dev_exam(deadline):
    from clpm.benchmarks import baseline as BL
    now = BL.run()
    frozen = json.loads((ROOT / "benchmarks/baseline-v1.json").read_text(encoding="utf-8"))
    cmp = {}
    for t, v in now["tasks"].items():
        a = v["dev"].get("stable_model", {}).get("acc")
        b = frozen["tasks"].get(t, {}).get("dev", {}).get("stable_model", {}).get("acc")
        cmp[t] = {"dev_now": a, "dev_frozen": b, "n": v["dev"]["n"],
                  "变化": None if a is None or b is None else round(a - b, 3)}
    save("dev_exam", cmp)
    worse = [t for t, c in cmp.items() if c["变化"] is not None and c["变化"] < 0]
    return "开发集退步：" + "、".join(worse) if worse else "开发集无退步"


def errors(deadline):
    from clpm.benchmarks import tasks as T
    from clpm.core import data as D
    wrong = {t: [r["id"] for r in D.load(t, ("dev",)) if not T.predictor(t)(r)] for t in T.PREDICT}
    save("errors", wrong)
    return "; ".join(f"{t} 错 {len(v)}" for t, v in wrong.items())


def candidates(deadline):
    """白名单实验：八字大运参数网格，只在 train 上选，dev 上评；登记到 experiments/log.jsonl。"""
    from clpm.core import data as D, manifest as MF
    from mathematics.statistics import sign_test
    from yixue.model import bazi_model as M
    from yixue.model import learn_bazi as LB
    train, dev = D.load("bazi_yun", ("train",)), D.load("bazi_yun", ("dev",))

    from clpm.benchmarks import tasks as T
    from clpm.core import registry as R

    def correct(rows):
        return [(("吉" if M.predict(r["bazi"], r["yun"]).dayun[0][1] >= 0 else "凶") == r["label"]) for r in rows]
    stable_fn = T.predictor("bazi_yun")                    # 现任稳定版（可能已带参数）
    base_dev = [stable_fn(r) for r in dev]
    best, best_acc = None, -1.0
    grid = [dict(strong_kewo=k, zhi=z, cong_strong=c, cong_weak=w) for k, z, c, w in itertools.product(
        [-0.5, 0.0, 0.4, 0.8], [1.0, 1.2, 1.5], [0.65, 0.75, 1.01], [-0.01, 0.2, 0.25])]
    for p in grid:
        if time.time() > deadline - 30:
            break
        saved = LB.with_params(p)
        try:
            acc = sum(correct(train)) / len(train)
        finally:
            LB.restore(saved)
        if acc > best_acc + 1e-9:
            best, best_acc = p, acc
    saved = LB.with_params(best)
    try:
        cand_dev = correct(dev)
    finally:
        LB.restore(saved)
    a_only = sum(c and not b for c, b in zip(cand_dev, base_dev))
    b_only = sum(b and not c for c, b in zip(cand_dev, base_dev))
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    exp = {"experiment_id": f"EXP-{today()}-bazi_yun-grid", "hypothesis": "八字大运参数网格（train 选参）能在 dev 上胜过稳定版",
           "git_sha": sha, "dataset_hash": MF.dataset_hash(),
           "split_hash": MF.files()["datasets/splits-v1.json"]["sha256"], "seed": 0,
           "baseline": {"model": R.load()["stable"]["bazi_yun"], "dev_acc": sum(base_dev) / len(dev)},
           "metrics": {"params": best, "train_acc": best_acc, "dev_acc": sum(cand_dev) / len(dev), "dev_n": len(dev),
                       "candidate_only_right": a_only, "stable_only_right": b_only, "sign_test_p": sign_test(a_only, b_only)},
           "cost": 0, "status": "done", "task": "bazi_yun"}
    log = ROOT / "experiments" / "log.jsonl"
    log.parent.mkdir(exist_ok=True)
    lines = [x for x in (log.read_text(encoding="utf-8").splitlines() if log.exists() else [])
             if json.loads(x)["experiment_id"] != exp["experiment_id"]]       # 同日重跑覆盖，幂等
    log.write_text("\n".join(lines + [json.dumps(exp, ensure_ascii=False)]) + "\n", encoding="utf-8")
    save("candidates", exp)
    return f"候选 dev {exp['metrics']['dev_acc']:.0%} 对稳定版 {exp['baseline']['dev_acc']:.0%}"


def review(deadline):
    from clpm.core import registry as R, schema as SC
    out = sh(["-m", "pytest", "-q", "-p", "no:cacheprovider"], deadline)
    probs = R.verify()
    log = ROOT / "experiments" / "log.jsonl"
    bad = []
    if log.exists():
        for x in log.read_text(encoding="utf-8").splitlines():
            bad += SC.validate(json.loads(x), "experiment")
    if probs or bad:
        raise RuntimeError(f"注册表：{probs}；实验登记：{bad[:3]}")
    return out.strip().splitlines()[-1]


def gate(deadline):
    """把达标候选列为「待封存考试…」；本阶段不改注册表（上线 / 回滚由 autonomous.upgrade 在有写权限的作业里做）。"""
    full = json.loads((ROOT / "config/autonomous.json").read_text(encoding="utf-8"))
    cfg = full["gate"]
    wait = "待封存考试（考过自动上线）" if full.get("auto_release") else "待封存考试与人工批准"
    log = ROOT / "experiments" / "log.jsonl"
    todays = [json.loads(x) for x in (log.read_text(encoding="utf-8").splitlines() if log.exists() else [])
              if json.loads(x)["experiment_id"].startswith(f"EXP-{today()}")]
    verdicts = []
    for e in todays:
        m = e["metrics"]
        gain = m["dev_acc"] - e["baseline"]["dev_acc"]
        ok = gain >= cfg["min_dev_gain"] and m["sign_test_p"] <= cfg["max_sign_test_p"] and m["dev_n"] >= cfg["min_dev_n"]
        verdicts.append({"experiment_id": e["experiment_id"], "dev_gain": round(gain, 3), "sign_test_p": m["sign_test_p"],
                         "dev_n": m["dev_n"], "决定": wait if ok else "不升级（未达门槛）"})
    save("gate", verdicts)
    return "; ".join(f"{v['experiment_id']}：{v['决定']}" for v in verdicts) or "今天没有候选"


def report(deadline):
    from . import report as RP
    p = RP.write(today())
    return str(p.relative_to(ROOT))


REGISTRY = {
    "discover": (discover, None), "clean": (clean, None), "kb": (kb, ["books/index.json", "cases/*.jsonl"]),
    "math": (math, None), "rules": (rules, None), "train": (train, TRAIN_INPUTS), "dev_exam": (dev_exam, None),
    "errors": (errors, None), "candidates": (candidates, TRAIN_INPUTS + ["datasets/splits-v1.json"]),
    "review": (review, None), "gate": (gate, None), "report": (report, None),
}
