"""独立任务候选实验与覆盖审计；不读取封存集，不调用付费API。"""
from contextlib import contextmanager
from itertools import product

AUTO_TASKS = ("bazi_yun", "bazi_yongshen")
PLANNED = {
    "bazi_wealth": "缺少统一候选预测器及发布适配",
    "liuyao_jixiong": "缺少参数发布适配",
    "marriage_year": "缺少独立考试适配",
    "event_year": "缺少独立考试适配",
    "ziwei": "缺少统一结局标签",
    "eir": "缺少合规独立关系标签",
    "family": "缺少合规独立六亲标签",
    "karma": "传统规则一致性研究，缺少可验证结局",
    "life_script": "缺少明确可验证目标",
    "gpt_research": "候选知识不是事实标签",
    "dre": "仅传统文献与符号研究，禁止发布医学预测",
}

def coverage():
    return {"candidate_enabled": list(AUTO_TASKS), "not_enabled": dict(PLANNED)}

def grid():
    for k,z,c,w in product([-0.5,0.0,0.4,0.8],[1.0,1.2,1.5],
                           [0.65,0.75,1.01],[-0.01,0.2,0.25]):
        yield dict(strong_kewo=k,zhi=z,cong_strong=c,cong_weak=w)

@contextmanager
def parameters(p):
    from yixue.model import learn_bazi as LB
    saved = LB.with_params(p)
    try:
        yield
    finally:
        LB.restore(saved)

def select_candidate(task, train, dev, stable_fn, raw_fn, deadline, clock):
    """训练集选参；开发集只评选定参数；空集或不完整搜索不发布。"""
    if task not in AUTO_TASKS:
        raise ValueError("任务未接入")
    if not train or not dev:
        return None
    best, best_acc = None, -1.0
    for p in grid():
        if clock() >= deadline:
            return None
        with parameters(p):
            acc = sum(bool(raw_fn(r)) for r in train) / len(train)
        if acc > best_acc + 1e-9:
            best, best_acc = p, acc
    if clock() >= deadline:
        return None
    baseline = [bool(stable_fn(r)) for r in dev]
    with parameters(best):
        candidate = [bool(raw_fn(r)) for r in dev]
    if clock() >= deadline:
        return None
    a = sum(c and not b for c,b in zip(candidate,baseline))
    b = sum(b and not c for c,b in zip(candidate,baseline))
    return dict(params=best,train_acc=best_acc,dev_acc=sum(candidate)/len(dev),
                dev_n=len(dev),candidate_only_right=a,stable_only_right=b,
                baseline_acc=sum(baseline)/len(dev))
