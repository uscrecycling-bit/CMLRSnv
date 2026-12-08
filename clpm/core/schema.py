"""数据合同校验（schemas/*.schema.json）。只实现本仓库用到的 JSON Schema 子集，不引入新依赖：
type（含类型列表）、required、properties、enum、items。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_TYPES = {"object": dict, "string": str, "integer": int, "number": (int, float), "boolean": bool,
          "array": list, "null": type(None)}


def load(name: str) -> dict:
    return json.loads((ROOT / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8"))


def _check(x, sch, path, errs):
    t = sch.get("type")
    if t:
        ts = t if isinstance(t, list) else [t]
        ok = any(isinstance(x, _TYPES[k]) and not (k in ("integer", "number") and isinstance(x, bool)) for k in ts)
        if not ok:
            errs.append(f"{path}: 应为 {t}，实际 {type(x).__name__}")
            return
    if "enum" in sch and x not in sch["enum"]:
        errs.append(f"{path}: {x!r} 不在 {sch['enum']}")
    if isinstance(x, dict):
        for k in sch.get("required", []):
            if k not in x:
                errs.append(f"{path}.{k}: 缺少必填字段")
        for k, sub in sch.get("properties", {}).items():
            if k in x:
                _check(x[k], sub, f"{path}.{k}", errs)
    if isinstance(x, list) and "items" in sch:
        for i, v in enumerate(x):
            _check(v, sch["items"], f"{path}[{i}]", errs)


def validate(obj, name: str) -> list:
    """返回错误列表；空表示通过。"""
    errs = []
    _check(obj, load(name), name, errs)
    return errs
