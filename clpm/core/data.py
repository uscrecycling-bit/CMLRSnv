"""按任务读取带标签的考题，自动附上 train / dev / sealed，并**挡住封存集**。

训练、调参、研究脚本只能拿 train / dev。封存集只能由 clpm.benchmarks.sealed 在正式发布考试时读取，
而且只输出汇总成绩（设计第 4.5、7 节）。

注意：本仓库是公开的，封存答案在 cases/ 里本来就看得到；这里的保护是「程序上不许读」，
防止训练或调参代码无意中用到，不是保密。古籍公开已久，大模型也可能见过，所以古籍考试不算真正盲测。
"""
import json
from pathlib import Path

from . import splits as S

ROOT = Path(__file__).resolve().parents[2]


class SealedAccessError(PermissionError):
    pass


_SEALED_TOKEN = object()        # 只有 clpm.benchmarks.sealed 拿得到


def _jsonl(path):
    return [json.loads(x) for x in (ROOT / path).read_text(encoding="utf-8").splitlines() if x.strip()]


def _liuyao_rows():
    from yixue.model import learn as LL
    return [{"id": r["id"], "label": r["label"], "fired": r["fired"], "case": r["case"]} for r in LL.dataset()]


TASKS = {
    # 任务名: (读取函数, 说明)
    "bazi_yongshen": (lambda: _jsonl("cases/bazi_yongshen_labels.jsonl"), "定用神：任铁樵明说的用神五行"),
    "bazi_yun": (lambda: _jsonl("cases/bazi_yun_labels.jsonl"), "大运吉凶：任铁樵评某步运吉 / 凶"),
    "bazi_wealth": (lambda: _jsonl("cases/bazi_wealth_labels.jsonl"), "财富：古书明写的富 / 贫"),
    "liuyao_jixiong": (_liuyao_rows, "六爻吉凶：增删卜易等「果……」句"),
}


def load(task: str, splits=("train", "dev"), _token=None) -> list:
    if task not in TASKS:
        raise KeyError(f"未知任务 {task}；可用：{', '.join(TASKS)}")
    splits = tuple(splits)
    if "sealed" in splits and _token is not _SEALED_TOKEN:
        raise SealedAccessError("封存集只能由 clpm.benchmarks.sealed 读取（正式发布考试），训练和调参不许读")
    table = S.load()["cases"]
    out = []
    for r in TASKS[task][0]():
        sp = table.get(r["id"], {}).get("split")
        if sp is None:
            raise ValueError(f"{task} 的 {r['id']} 没有划分，先运行 python -m clpm.core.splits")
        if sp in splits:
            out.append({**r, "clpm_split": sp, "clpm_group": table[r["id"]]["group"]})
    return out
