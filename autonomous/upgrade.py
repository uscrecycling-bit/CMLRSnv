"""自动升级。2026-12-08 用户决定放手：config/autonomous.json 的 auto_release 为 true 时考过封存即自动上线，
之后开发集变差自动回滚；auto_release 为 false 时退回「只开 PR、合并即批准」。

流程（由工作流「申请」作业调用，有写权限）：
0. 回滚检查：自动上线的稳定版，在开发集（随新案例增长）上低于上一版超过 rollback.max_dev_drop → stable 指回上一版；
1. 读当天门禁结果（reports/runs/<日>/gate.json），只处理「待封存考试与人工批准」的候选；
2. 同一个候选（参数 + 基础产物哈希相同）只上封存考试一次；考过的不再考（防止反复刷封存集）；
3. 候选与现任稳定版用同一份封存题：候选 ≥ 稳定版，且 ≥ 多数类基准，才提出申请；否则记「封存未过」；
4. 写好注册表改动（新版本 + 参数文件 + stable 指针改指新版本；旧版本保留，回滚 = 指回去）和申请说明；
5. auto_release 开：工作流跑完全部测试后直接提交到 main = 上线；关：推到 auto-upgrade/<日> 分支开 PR，合并 = 批准。

python -m autonomous.upgrade --day 2026-12-08   → 打印要开的申请（JSON），并在工作区写好改动
"""
import argparse
import hashlib
import json
from pathlib import Path

from clpm.benchmarks import sealed as SL
from clpm.benchmarks import tasks as T
from clpm.core import data as D
from clpm.core import registry as R

ROOT = Path(__file__).resolve().parents[1]
BASE_ARTIFACTS = {task: ["yixue/model/bazi_model.py", "yixue/model/rules_bazi.json", "yixue/bazi.py"]
                  for task in ("bazi_yun", "bazi_yongshen")}


def candidate_entry(exp: dict) -> dict:
    """把实验变成一个（尚未登记的）注册表条目；参数写成文件，算进产物哈希。"""
    task = exp["task"]
    params = exp["metrics"]["params"]
    key = hashlib.sha256(json.dumps(params, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    pfile = f"model_registry/params/{task}-{key}.json"
    p = ROOT / pfile
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"task": task, "params": params}, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                 encoding="utf-8")
    arts = BASE_ARTIFACTS[task] + [pfile]
    stable = R.stable(task)
    day = exp["experiment_id"].split("-")[1:4]
    return {"model_id": f"{stable['model_id'].split('@')[0]}-tuned", "version": f"{stable['version']}-{''.join(day)}-{task}-{key[:10]}",
            "parent": f"{stable['model_id']}@{stable['version']}", "artifact_hash": R.artifact_hash(arts),
            "rule_hash": None, "experiment_id": exp["experiment_id"], "review": "自动升级申请，待人工批准（合并 PR）",
            "release_status": "released", "task": task, "entry": "yixue.model.learn_bazi:with_params",
            "artifacts": arts}


def config() -> dict:
    f = ROOT / "config" / "autonomous.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def dev_acc(task: str, entry: dict):
    rows = D.load(task, ("dev",))
    if not rows:
        return None
    f = T.predictor(task, entry)
    return sum(bool(f(r)) for r in rows) / len(rows)


def rollback_check(cfg: dict) -> list:
    """自动上线的稳定版，开发集成绩低于上一版（parent）超过 max_dev_drop → 自动回滚。人工上线的不动。"""
    drop = cfg.get("rollback", {}).get("max_dev_drop", 0.0)
    reg = R.load()
    byid = {f"{m['model_id']}@{m['version']}": m for m in reg["models"]}
    out, changed = [], False
    for task, mid in list(reg["stable"].items()):
        cur = byid.get(mid)
        if not cur or not cur.get("auto_released") or cur.get("parent") not in byid:
            continue
        try:
            a, b = dev_acc(task, cur), dev_acc(task, byid[cur["parent"]])
        except (KeyError, ValueError, FileNotFoundError):
            continue
        if a is None or b is None or a >= b - drop:
            continue
        reg["stable"][task] = cur["parent"]
        changed = True
        out.append({"experiment_id": cur.get("experiment_id"), "mode": "rollback", "open_pr": False,
                    "why": f"{task}：{mid} 开发集 {a:.0%} 低于上一版 {cur['parent']} {b:.0%}，已自动回滚",
                    "title": f"自动回滚：{task} → {cur['parent']}"})
    if changed:
        R.REG.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return out


def decide(cand_res: dict, stable_res: dict) -> tuple:
    c, s = cand_res["stable_model"]["acc"], stable_res["stable_model"]["acc"]
    base = cand_res["majority"]["acc"]
    if c is None or s is None:
        return False, "封存集无题"
    if c < s:
        return False, f"封存 {c:.0%} 低于现任稳定版 {s:.0%}"
    if c < base:
        return False, f"封存 {c:.0%} 低于多数类基准 {base:.0%}"
    return True, f"封存 {c:.0%}（稳定版 {s:.0%}，基准 {base:.0%}）"


def apply_registry(entry: dict):
    reg = R.load()
    reg["models"] = [m for m in reg["models"]
                     if f"{m['model_id']}@{m['version']}" != f"{entry['model_id']}@{entry['version']}"] + [entry]
    for t in entry["task"].split(","):
        reg["stable"][t] = f"{entry['model_id']}@{entry['version']}"
    R.REG.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def body(exp, entry, cand, stab, why) -> str:
    m = exp["metrics"]
    return "\n".join([
        f"## 自动升级申请：{entry['task']} → {entry['model_id']}@{entry['version']}", "",
        "由 CMLRS 自主运行系统自动提出。**合并本 PR = 批准升级；不合并 = 保持现任稳定版。** 旧版本保留在注册表，回滚只需把 stable 指回去。", "",
        "| | 开发集 | 封存集 |", "|---|---|---|",
        f"| 现任稳定版 {entry['parent']} | {exp['baseline']['dev_acc']:.0%} | {stab['stable_model']['acc']:.0%}（n={stab['n']}） |",
        f"| 候选 | {m['dev_acc']:.0%}（n={m['dev_n']}） | {cand['stable_model']['acc']:.0%}（n={cand['n']}） |",
        f"| 多数类基准 | — | {cand['majority']['acc']:.0%} |", "",
        f"- 开发集配对符号检验：候选独对 {m['candidate_only_right']}、稳定版独对 {m['stable_only_right']}，p = {m['sign_test_p']:.3f}",
        f"- 封存判定：{why}；该候选首次上封存考试（记录见 `benchmarks/sealed-log.jsonl`）",
        f"- 参数（只在 train 上选）：`{json.dumps(m['params'], ensure_ascii=False)}`",
        f"- 实验：`{exp['experiment_id']}`，代码 {exp['git_sha'][:10]}，数据 {exp['dataset_hash'][:12]}", "",
        "**请审查**：题量很小（封存每任务 10–20 题），区间很宽；参数是否有古籍依据；是否只是运气。", "",
        "传统术数，仅供学习研究。"])


def run(day: str) -> list:
    cfg = config()
    auto = bool(cfg.get("auto_release"))
    out = rollback_check(cfg) if auto else []
    gate = ROOT / "reports" / "runs" / day / "gate.json"
    log = ROOT / "experiments" / "log.jsonl"
    if not gate.exists() or not log.exists():
        return out
    exps = {json.loads(x)["experiment_id"]: json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()}
    for v in json.loads(gate.read_text(encoding="utf-8")):
        if not v["决定"].startswith("待") or v["experiment_id"] not in exps:
            continue
        exp = exps[v["experiment_id"]]
        if exp.get("task") not in BASE_ARTIFACTS:
            continue
        if R.load()["stable"].get(exp["task"]) != exp.get("baseline", {}).get("model"):
            out.append({"experiment_id": exp["experiment_id"], "open_pr": False, "why": "基线已变化，重新训练后再考试"})
            continue
        entry = candidate_entry(exp)
        if SL.times_seen(exp["task"], entry["artifact_hash"]) > 0:
            out.append({"experiment_id": exp["experiment_id"], "open_pr": False, "why": "该候选已上过封存考试，不重考"})
            continue
        stable = R.stable(exp["task"])
        stab = SL.latest(exp["task"], stable["artifact_hash"]) or SL.run(exp["task"], "升级申请：现任稳定版对照")
        cand = SL.run(exp["task"], f"升级申请：{exp['experiment_id']}", entry)["result"]
        if stab["result"].get("n") != cand.get("n"):     # 封存集扩充过：稳定版在同一批题上重考，才可比
            stab = SL.run(exp["task"], "封存集扩充后稳定版对照重考")
        ok, why = decide(cand, stab["result"])
        rec = {"experiment_id": exp["experiment_id"], "open_pr": ok, "why": why,
               "branch": f"auto-upgrade/{exp['experiment_id']}",
               "title": f"自动升级申请：{exp['task']} {entry['model_id']}@{entry['version']}（待人工批准）"}
        if ok and auto:
            entry.update(review=f"自动上线：{why}（考过封存，开发集变差会自动回滚）", auto_released=True)
            apply_registry(entry)
            rec.update(mode="auto", open_pr=False, title=f"自动上线：{exp['task']} {entry['model_id']}@{entry['version']}")
        elif ok:
            apply_registry(entry)
            rec["body"] = body(exp, entry, cand, stab["result"], why)
        else:
            if not any(entry["artifacts"][-1] in m["artifacts"] for m in R.load()["models"]):
                (ROOT / entry["artifacts"][-1]).unlink(missing_ok=True) # 不删除历史版本依赖
        out.append(rec)
    (ROOT / "reports" / "runs" / day).mkdir(parents=True, exist_ok=True)
    (ROOT / "reports" / "runs" / day / "upgrade.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                                                  encoding="utf-8")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", required=True)
    a = ap.parse_args()
    print(json.dumps(run(a.day), ensure_ascii=False))
