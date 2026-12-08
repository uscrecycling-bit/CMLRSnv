"""模型注册表（model_registry/registry.json）：版本、产物哈希、状态、稳定版指针（设计 §6、§10）。

artifact_hash = 该模型全部产物文件（规则 JSON、代码）的 sha256。文件一改，哈希就对不上，
测试会提示「产物已变、要登记新版本」——这样稳定版不会被悄悄改掉；回滚就是把 stable 指针指回旧版本。
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REG = ROOT / "model_registry" / "registry.json"


def artifact_hash(paths) -> str:
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(p.encode())
        h.update((ROOT / p).read_bytes())
    return h.hexdigest()


def load() -> dict:
    return json.loads(REG.read_text(encoding="utf-8"))


def stable(task: str) -> dict:
    reg = load()
    mid = reg["stable"].get(task)
    if not mid:
        raise KeyError(f"{task} 没有稳定版模型")
    return next(m for m in reg["models"] if f"{m['model_id']}@{m['version']}" == mid)


def verify() -> list:
    """返回问题列表：哈希不符、stable 指向不存在或未发布的版本。"""
    reg, probs = load(), []
    ids = {f"{m['model_id']}@{m['version']}": m for m in reg["models"]}
    for m in reg["models"]:
        h = artifact_hash(m["artifacts"])
        if m["release_status"] == "released" and h != m["artifact_hash"]:
            probs.append(f"{m['model_id']}@{m['version']} 产物已变（{h[:12]} ≠ 登记 {m['artifact_hash'][:12]}），要登记新版本")
    for task, mid in reg["stable"].items():
        if mid not in ids:
            probs.append(f"stable[{task}] 指向不存在的 {mid}")
        elif ids[mid]["release_status"] != "released":
            probs.append(f"stable[{task}] 指向未发布的 {mid}")
    return probs
