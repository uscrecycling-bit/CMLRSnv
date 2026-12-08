"""自动升级申请：只申请、不升级；封存只考一次；按注册表套用参数。离线、临时目录。"""
import json

from autonomous import upgrade as U
from clpm.benchmarks import sealed as SL
from clpm.benchmarks import tasks as T
from clpm.core import registry as R


def _res(acc, base, n=20):
    return {"n": n, "majority": {"acc": base}, "stable_model": {"acc": acc}}


def test_decide_requires_not_worse_than_stable_and_baseline():
    assert U.decide(_res(0.6, 0.5), _res(0.55, 0.5))[0]
    assert U.decide(_res(0.6, 0.5), _res(0.6, 0.5))[0]                 # 打平也可申请（交人工判断）
    ok, why = U.decide(_res(0.5, 0.5), _res(0.55, 0.5))
    assert not ok and "低于现任稳定版" in why
    ok, why = U.decide(_res(0.45, 0.8), _res(0.40, 0.8))
    assert not ok and "基准" in why


def test_predictor_applies_registry_params_and_restores(tmp_path, monkeypatch):
    (tmp_path / "model_registry/params").mkdir(parents=True)
    (tmp_path / "model_registry/params/x.json").write_text(json.dumps({"params": {"a": 1}}))
    monkeypatch.setattr(R, "ROOT", tmp_path)
    calls = []
    from yixue.model import learn_bazi as LB
    monkeypatch.setattr(LB, "with_params", lambda p: calls.append(("set", p)) or "saved")
    monkeypatch.setattr(LB, "restore", lambda s: calls.append(("restore", s)))
    monkeypatch.setitem(T.PREDICT, "bazi_yun", lambda r: True)
    f = T.predictor("bazi_yun", {"artifacts": ["yixue/bazi.py", "model_registry/params/x.json"]})
    assert f({}) is True and calls == [("set", {"a": 1}), ("restore", "saved")]
    assert T.predictor("bazi_yun", {"artifacts": ["yixue/bazi.py"]}) is T.PREDICT["bazi_yun"]   # 无参数 = 原函数


def test_sealed_seen_count_and_latest(tmp_path, monkeypatch):
    log = tmp_path / "sealed-log.jsonl"
    log.write_text("\n".join(json.dumps(x) for x in [
        {"task": "bazi_yun", "model_hash": "h1", "result": {"v": 1}},
        {"task": "bazi_yun", "model_hash": "h1", "result": {"v": 2}},
        {"task": "liuyao_jixiong", "model_hash": "h1", "result": {"v": 3}}]) + "\n")
    monkeypatch.setattr(SL, "LOG", log)
    assert SL.times_seen("bazi_yun", "h1") == 2 and SL.times_seen("bazi_yun", "h2") == 0
    assert SL.latest("bazi_yun", "h1")["result"] == {"v": 2} and SL.latest("bazi_yun", "zz") is None


def test_no_gate_no_request(tmp_path, monkeypatch):
    monkeypatch.setattr(U, "ROOT", tmp_path)
    assert U.run("2026-12-08") == []


def test_rejected_candidate_never_touches_registry(tmp_path, monkeypatch):
    """门禁「不升级」的候选：不考封存、不改注册表。"""
    monkeypatch.setattr(U, "ROOT", tmp_path)
    (tmp_path / "reports/runs/2026-12-08").mkdir(parents=True)
    (tmp_path / "experiments").mkdir()
    (tmp_path / "reports/runs/2026-12-08/gate.json").write_text(json.dumps(
        [{"experiment_id": "EXP-2026-12-08-bazi_yun-grid", "决定": "不升级（未达门槛）"}]))
    (tmp_path / "experiments/log.jsonl").write_text(json.dumps({"experiment_id": "EXP-2026-12-08-bazi_yun-grid",
                                                                "task": "bazi_yun"}) + "\n")
    before = R.REG.read_text(encoding="utf-8")
    monkeypatch.setattr(SL, "run", lambda *a, **k: (_ for _ in ()).throw(AssertionError("不该考封存")))
    assert U.run("2026-12-08") == [] and R.REG.read_text(encoding="utf-8") == before
