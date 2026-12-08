"""规则推理引擎（设计 §4.2）：结构化前提、例外、优先级、出处、三值逻辑、推理路径。

三值：True（成立）/ False（不成立）/ None（不知道——所需事实没算出来，例如排盘里还没有天马、火铃、空亡）。
用 Kleene 三值逻辑：
- 与：有一个 False 就是 False；否则有 None 就是 None；全 True 才 True。
- 或：有一个 True 就是 True；否则有 None 就是 None；全 False 才 False。
例外：任一例外成立 → 规则被挡下（False）；例外「不知道」且前提成立 → 规则结果为 None（不硬判）。
冲突：同一结论项给出不同值的成立规则都保留，按 priority 排序，记进 conflicts，不悄悄丢掉一方。
"""
from dataclasses import dataclass, field

PREDICATES = {}


def predicate(name):
    def deco(fn):
        PREDICATES[name] = fn
        return fn
    return deco


def t_and(vals):
    vals = list(vals)
    if any(v is False for v in vals):
        return False
    return None if any(v is None for v in vals) else True


def t_or(vals):
    vals = list(vals)
    if any(v is True for v in vals):
        return True
    return None if any(v is None for v in vals) else False


def t_not(v):
    return None if v is None else (not v)


def eval_cond(cond, facts):
    """cond 形如 {"pred": 名, "args": [...]}，或 {"all": [...]} / {"any": [...]} / {"not": cond}。
    返回 (真值, 路径列表)。"""
    if "all" in cond or "any" in cond:
        key = "all" if "all" in cond else "any"
        parts = [eval_cond(c, facts) for c in cond[key]]
        v = (t_and if key == "all" else t_or)(p[0] for p in parts)
        return v, [{key: [p[1] for p in parts], "value": v}]
    if "not" in cond:
        v, tr = eval_cond(cond["not"], facts)
        return t_not(v), [{"not": tr, "value": t_not(v)}]
    fn = PREDICATES[cond["pred"]]
    v = fn(facts, *cond.get("args", []))
    return v, [{"pred": cond["pred"], "args": cond.get("args", []), "value": v}]


@dataclass
class Hit:
    rule_id: str
    value: object                 # True / False / None
    conclusion: dict
    source: str
    priority: int = 0
    trace: list = field(default_factory=list)
    blocked_by: list = field(default_factory=list)


def evaluate(rules, facts):
    hits = []
    for r in rules:
        if r.get("status", "active") != "active":
            continue
        v, tr = eval_cond({"all": r["premises"]}, facts)
        blocked, unknown_exc = [], False
        for e in r.get("exceptions", []):
            ev, etr = eval_cond(e, facts)
            if ev is True:
                blocked.append(etr)
            elif ev is None:
                unknown_exc = True
        if blocked:
            v = False
        elif v is True and unknown_exc:
            v = None
        hits.append(Hit(r["rule_id"], v, r.get("conclusion", {}), f"{r['source_id']}·{r.get('locator', '')}",
                        r.get("priority", 0), tr, blocked))
    return hits


def conflicts(hits):
    """同一结论项（conclusion.kind）下，成立规则给出不同值的情况。"""
    by = {}
    for h in hits:
        if h.value is True and "kind" in h.conclusion:
            by.setdefault(h.conclusion["kind"], []).append(h)
    out = []
    for kind, hs in by.items():
        if len({str(h.conclusion.get("value")) for h in hs}) > 1:
            out.append({"kind": kind, "rules": [h.rule_id for h in sorted(hs, key=lambda h: -h.priority)]})
    return out
