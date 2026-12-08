"""冻结 V1 基线：各任务稳定版与多数类基准在 train / dev 上的成绩（不碰封存集）。
python -m clpm.benchmarks.baseline → benchmarks/baseline-v1.json"""
import json
import subprocess
from pathlib import Path

from clpm.core import data as D, manifest as MF, registry as R, splits as S
from . import tasks as T

ROOT = Path(__file__).resolve().parents[2]


def run():
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    out = {"version": "v1", "git_sha": sha, "dataset_hash": MF.dataset_hash(),
           "split_hash": MF.files()["datasets/splits-v1.json"]["sha256"], "tasks": {}}
    for task in D.TASKS:
        train, dev = D.load(task, ("train",)), D.load(task, ("dev",))
        try:
            m = R.stable(task)
            model = {"id": f"{m['model_id']}@{m['version']}", "artifact_hash": m["artifact_hash"]}
        except KeyError:
            model = None
        out["tasks"][task] = {"desc": D.TASKS[task][1], "stable": model,
                              "train": T.score(task, train, train), "dev": T.score(task, dev, train)}
    return out


if __name__ == "__main__":
    r = run()
    (ROOT / "benchmarks" / "baseline-v1.json").write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n",
                                                          encoding="utf-8")
    for t, v in r["tasks"].items():
        print(t, "dev", v["dev"])
