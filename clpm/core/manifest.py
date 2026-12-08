"""数据清单：每个数据文件的 sha256 与行数，用来冻结数据版本、发现漂移（设计 P0-A）。
python -m clpm.core.manifest          → 写 datasets/manifest.json
python -m clpm.core.manifest --check  → 只报告和清单不一样的文件（不当失败；每周入库本来就会改数据）"""
import glob
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "datasets" / "manifest.json"
PATTERNS = ["cases/*.jsonl", "cases/*.json", "knowledge/*.json", "knowledge/*.jsonl", "yixue/data/*.json",
            "books/index.json", "datasets/splits-v1.json", "yixue/model/*.json"]


def files():
    out = {}
    for pat in PATTERNS:
        for f in sorted(glob.glob(str(ROOT / pat))):
            b = Path(f).read_bytes()
            out[str(Path(f).relative_to(ROOT))] = {"sha256": hashlib.sha256(b).hexdigest(),
                                                   "lines": b.count(b"\n")}
    return out


def dataset_hash(fs=None) -> str:
    fs = fs or files()
    return hashlib.sha256(json.dumps({k: v["sha256"] for k, v in sorted(fs.items())}).encode()).hexdigest()


def drift():
    old = json.loads(OUT.read_text(encoding="utf-8"))["files"]
    new = files()
    return sorted(k for k in set(old) | set(new) if old.get(k, {}).get("sha256") != new.get(k, {}).get("sha256"))


if __name__ == "__main__":
    if "--check" in sys.argv:
        d = drift()
        print("和清单一致" if not d else "有变化：\n" + "\n".join(d))
    else:
        fs = files()
        OUT.write_text(json.dumps({"dataset_hash": dataset_hash(fs), "files": fs}, ensure_ascii=False, indent=1) + "\n",
                       encoding="utf-8")
        print(len(fs), "个文件", dataset_hash(fs)[:12])
