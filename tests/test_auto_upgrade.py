"""自动升级：考过封存自动上线 / 关闭时只开 PR；开发集变差自动回滚；封存只考一次。离线、临时目录。"""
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


def _reg(tmp_path, monkeypatch, models, stable):
    f = tmp_path / "registry.json"
    f.write_text(json.dumps({"models": models, "stable": stable}))
    monkeypatch.setattr(R, "REG", f)
    return f


def test_rollback_when_auto_release_gets_worse(tmp_path, monkeypatch):
    old = {"model_id": "m", "version": "1", "release_status": "released"}
    new = {"model_id": "m-tuned", "version": "2", "parent": "m@1", "auto_released": True, "release_status": "released"}
    f = _reg(tmp_path, monkeypatch, [old, new], {"bazi_yun": "m-tuned@2"})
    monkeypatch.setattr(U, "dev_acc", lambda task, e: 0.5 if e["version"] == "2" else 0.6)
    out = U.rollback_check({"rollback": {"max_dev_drop": 0.0}})
    assert out and out[0]["mode"] == "rollback"
    assert json.loads(f.read_text())["stable"]["bazi_yun"] == "m@1"


def test_no_rollback_when_not_worse_or_manual(tmp_path, monkeypatch):
    old = {"model_id": "m", "version": "1", "release_status": "released"}
    new = {"model_id": "m-tuned", "version": "2", "parent": "m@1", "auto_released": True, "release_status": "released"}
    manual = {**new, "version": "3", "auto_released": False}
    f = _reg(tmp_path, monkeypatch, [old, new, manual], {"bazi_yun": "m-tuned@2", "liuyao_jixiong": "m-tuned@3"})
    monkeypatch.setattr(U, "dev_acc", lambda task, e: 0.6 if e["version"] == "2" else 0.6)
    assert U.rollback_check({"rollback": {"max_dev_drop": 0.0}}) == []      # 打平不回滚
    monkeypatch.setattr(U, "dev_acc", lambda task, e: 0.1 if e["version"] == "3" else 0.9)
    assert U.rollback_check({"rollback": {}}) == []                          # 人工上线的版本再差也不自动回滚
    assert json.loads(f.read_text())["stable"]["liuyao_jixiong"] == "m-tuned@3"   # 人工上线的不动


def _candidate_day(tmp_path, monkeypatch, auto):
    monkeypatch.setattr(U, "ROOT", tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config/autonomous.json").write_text(json.dumps({"auto_release": auto, "rollback": {"max_dev_drop": 0}}))
    (tmp_path / "reports/runs/2026-12-09").mkdir(parents=True)
    (tmp_path / "experiments").mkdir()
    eid = "EXP-2026-12-09-bazi_yun-grid"
    (tmp_path / "reports/runs/2026-12-09/gate.json").write_text(json.dumps([{"experiment_id": eid, "决定": "待封存考试"}]))
    (tmp_path / "experiments/log.jsonl").write_text(json.dumps({"experiment_id": eid, "task": "bazi_yun", "baseline": {"model": "bazi-v03@0.3"}}) + "\n")
    stable = {"model_id": "bazi-v03", "version": "0.3", "artifact_hash": "s", "release_status": "released"}
    f = _reg(tmp_path, monkeypatch, [stable], {"bazi_yun": "bazi-v03@0.3"})
    monkeypatch.setattr(U, "candidate_entry", lambda e: {"model_id": "bazi-v03-tuned", "version": "0.3-x",
                        "parent": "bazi-v03@0.3", "artifact_hash": "c", "task": "bazi_yun",
                        "release_status": "released", "artifacts": ["model_registry/params/x.json"]})
    monkeypatch.setattr(SL, "times_seen", lambda t, h: 0)
    monkeypatch.setattr(SL, "latest", lambda t, h: {"result": _res(0.5, 0.4)})
    monkeypatch.setattr(SL, "run", lambda *a, **k: {"result": _res(0.6, 0.4)})
    return f


def test_auto_release_puts_passing_candidate_live(tmp_path, monkeypatch):
    f = _candidate_day(tmp_path, monkeypatch, True)
    out = U.run("2026-12-09")
    assert out[0]["mode"] == "auto" and out[0]["open_pr"] is False
    reg = json.loads(f.read_text())
    assert reg["stable"]["bazi_yun"] == "bazi-v03-tuned@0.3-x"
    assert next(m for m in reg["models"] if m["version"] == "0.3-x")["auto_released"] is True


def test_without_auto_release_only_opens_pr(tmp_path, monkeypatch):
    _candidate_day(tmp_path, monkeypatch, False)
    monkeypatch.setattr(U, "body", lambda *a: "说明")
    out = U.run("2026-12-09")
    assert out[0]["open_pr"] is True and "mode" not in out[0]


def test_stable_reexamined_when_sealed_set_grew(tmp_path, monkeypatch):
    _candidate_day(tmp_path, monkeypatch, True)
    calls = []
    monkeypatch.setattr(SL, "latest", lambda t, h: {"result": {**_res(0.5, 0.4), "n": 20}})
    def run(task, reason, entry=None):
        calls.append(reason)
        return {"result": {**_res(0.6, 0.4), "n": 24}}
    monkeypatch.setattr(SL, "run", run)
    U.run("2026-12-09")
    assert calls[-1] == "封存集扩充后稳定版对照重考"


def test_missing_baseline_blocks_release(tmp_path, monkeypatch):
    f = _candidate_day(tmp_path, monkeypatch, True)
    p = tmp_path / "experiments/log.jsonl"
    e = json.loads(p.read_text())
    del e["baseline"]
    p.write_text(json.dumps(e)+"\n")
    out = U.run("2026-12-09")
    assert not out[0]["open_pr"]
    assert json.loads(f.read_text())["stable"]["bazi_yun"] == "bazi-v03@0.3"


def test_dev_exam_does_not_flag_question_set_change(monkeypatch, tmp_path):
    """题数变了（考题扩充）只记「题目变动」，不报退步；题数相同才比较。"""
    import json as _j
    from autonomous import stages as ST
    from clpm.benchmarks import baseline as BL
    frozen = {"tasks": {"a": {"dev": {"n": 21, "stable_model": {"k": 16, "acc": 0.762}}},
                        "b": {"dev": {"n": 10, "stable_model": {"k": 8, "acc": 0.8}}}}}
    now = {"tasks": {"a": {"dev": {"n": 26, "stable_model": {"k": 19, "acc": 0.731}}},
                     "b": {"dev": {"n": 10, "stable_model": {"k": 7, "acc": 0.7}}}}}
    monkeypatch.setattr(BL, "run", lambda: now)
    (tmp_path / "benchmarks").mkdir()
    (tmp_path / "benchmarks/baseline-v1.json").write_text(_j.dumps(frozen), encoding="utf-8")
    monkeypatch.setattr(ST, "ROOT", tmp_path)
    saved = {}
    monkeypatch.setattr(ST, "save", lambda k, v: saved.update({k: v}))
    msg = ST.dev_exam(None)
    assert saved["dev_exam"]["a"]["题目变动"] and saved["dev_exam"]["a"]["变化"] is None
    assert saved["dev_exam"]["b"]["变化"] == -0.1
    assert msg.startswith("开发集退步：b") and "a（21→26 题" in msg
