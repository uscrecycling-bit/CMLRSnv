"""封存考试：唯一能读封存集的入口。只在正式发布时运行，只输出汇总，每次运行都记进 benchmarks/sealed-log.jsonl。

同一个模型版本反复上封存考试会被记下次数；设计要求封存测试不得反复用来调参（§7）。
用法：python -m clpm.benchmarks.sealed --task bazi_yun --reason "V0.3 冻结基线"
"""
import argparse
import datetime
import json
import subprocess
from pathlib import Path

from clpm.core import data as D
from clpm.core import registry as R
from . import tasks as T

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "benchmarks" / "sealed-log.jsonl"


def run(task: str, reason: str) -> dict:
    sealed = D.load(task, ("sealed",), _token=D._SEALED_TOKEN)
    train = D.load(task, ("train",))
    res = T.score(task, sealed, train)
    try:
        m = R.stable(task)
        mid, mhash = f"{m['model_id']}@{m['version']}", m["artifact_hash"]
    except KeyError:
        mid, mhash = None, None
    prior = 0
    if LOG.exists():
        prior = sum(1 for x in LOG.read_text(encoding="utf-8").splitlines()
                    if json.loads(x).get("model_hash") == mhash and json.loads(x)["task"] == task)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    entry = {"time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "task": task,
             "model": mid, "model_hash": mhash, "git_sha": sha, "reason": reason,
             "times_this_model_seen_sealed": prior + 1, "result": res}
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--reason", required=True)
    a = ap.parse_args()
    print(json.dumps(run(a.task, a.reason), ensure_ascii=False, indent=1))
