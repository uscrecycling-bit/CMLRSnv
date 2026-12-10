"""P0-C 编排器：用假阶段与临时状态目录测试调度规则（不联网、不跑真实阶段）。"""
import datetime as dt
import json

import pytest

from autonomous import report as RP
from autonomous import scheduler as SCH
from autonomous import stages as STG


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(SCH, "STATE_DIR", tmp_path / "state")
    calls = []

    def ok(name):
        def f(deadline):
            calls.append(name)
            return "ok"
        return f

    def boom(deadline):
        calls.append("b")
        raise RuntimeError("坏了")

    def slow(deadline):
        calls.append("slow")
        raise STG.StageTimeout("超时")

    reg = {"a": (ok("a"), None), "b": (boom, None), "c": (ok("c"), None), "d": (ok("d"), ["config/autonomous.json"]),
           "s": (slow, None), "llm_exam": (ok("llm_exam"), None)}
    monkeypatch.setattr(STG, "REGISTRY", reg)
    cfg = {"timezone": "America/New_York", "api_budget_usd": 0, "auto_release": False, "max_retries": 2,
           "paid_stages": ["llm_exam"],
           "stages": [{"name": "a", "hour": 0, "deps": [], "timeout_min": 1},
                      {"name": "b", "hour": 2, "deps": ["a"], "timeout_min": 1},
                      {"name": "c", "hour": 4, "deps": ["b"], "timeout_min": 1},
                      {"name": "d", "hour": 6, "deps": ["a"], "timeout_min": 1, "expensive": True},
                      {"name": "s", "hour": 8, "deps": [], "timeout_min": 1},
                      {"name": "llm_exam", "hour": 9, "deps": [], "timeout_min": 1}]}
    monkeypatch.setattr(SCH, "load_config", lambda: cfg)
    return cfg, calls


def test_local_time_handles_dst(env):
    cfg, _ = env
    w = SCH.now_local(cfg, dt.datetime(2026, 1, 10, 12, tzinfo=dt.timezone.utc))
    s = SCH.now_local(cfg, dt.datetime(2026, 7, 10, 12, tzinfo=dt.timezone.utc))
    assert (w.hour, s.hour) == (7, 8)


def test_due_run_blocks_dependents_retries_and_refuses(env):
    cfg, calls = env
    rc = SCH.main(["--due", "--now", "2026-12-08T15:30:00"])      # 美东 10:30，a–llm_exam 全部到点
    st = SCH.load_state("2026-12-08")["stages"]
    assert st["a"]["status"] == "ok" and st["b"]["status"] == "failed" and st["b"]["attempts"] == 3   # 1 次 + 2 次重试
    assert st["c"]["status"] == "blocked" and "c" not in calls                                     # 依赖失败不跑
    assert st["d"]["status"] == "ok" and st["s"]["status"] == "timeout" and calls.count("slow") == 1  # 超时不重试
    assert st["llm_exam"]["status"] == "refused" and "llm_exam" not in calls                       # 预算 0 熔断
    assert rc == 3


def test_idempotent_and_skip_unchanged_inputs(env):
    cfg, calls = env
    SCH.main(["--due", "--now", "2026-12-08T15:30:00"])
    n = len(calls)
    SCH.main(["--due", "--now", "2026-12-08T17:30:00"])                # 同一天再触发
    assert len(calls) == n            # 已完成的不重跑；已失败且重试用完的当天也不再自动重跑
    SCH.main(["--due", "--now", "2026-12-09T15:30:00"])                # 第二天：d 输入没变 → 跳过
    st = SCH.load_state("2026-12-09")["stages"]
    assert st["d"]["status"] == "skipped" and calls.count("d") == 1


def test_auto_release_requires_rollback(env, monkeypatch):
    cfg, _ = env
    monkeypatch.setattr(SCH, "load_config", lambda: {**cfg, "auto_release": True})
    assert SCH.main(["--dry-run"]) == 3                                  # 自动上线必须配自动回滚
    monkeypatch.setattr(SCH, "load_config", lambda: {**cfg, "auto_release": True, "rollback": {"max_dev_drop": 0}})
    assert SCH.main(["--dry-run"]) != 3


def test_skip_exception_is_not_failure(env, monkeypatch):
    cfg, calls = env

    def skipper(deadline):
        raise STG.Skip("每周入库刚跑过")
    STG.REGISTRY["a"] = (skipper, None)
    SCH.main(["--stage", "a", "--now", "2026-12-08T15:30:00"])
    assert SCH.load_state("2026-12-08")["stages"]["a"]["status"] == "skipped"


def test_real_config_is_safe():
    cfg = json.loads(open("config/autonomous.json", encoding="utf-8").read())
    assert cfg["api_budget_usd"] == 0
    assert cfg["auto_release"] is True and "max_dev_drop" in cfg["rollback"]     # 2026-12-08 用户决定放手自动升级
    names = [s["name"] for s in cfg["stages"]]
    assert set(names) <= set(STG.REGISTRY) and [s["hour"] for s in cfg["stages"]] == sorted(s["hour"] for s in cfg["stages"])
    for s in cfg["stages"]:
        assert all(names.index(d) < names.index(s["name"]) for d in s["deps"])     # 依赖排在前面


def test_gate_lists_candidates_without_touching_registry(tmp_path, monkeypatch):
    monkeypatch.setattr(STG, "ROOT", tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config/autonomous.json").write_text(json.dumps(
        {"timezone": "America/New_York", "gate": {"min_dev_gain": 0.05, "max_sign_test_p": 0.05, "min_dev_n": 15}}))
    (tmp_path / "experiments").mkdir()
    day = STG.today()
    exps = [{"experiment_id": f"EXP-{day}-x", "baseline": {"dev_acc": 0.5},
             "metrics": {"dev_acc": 0.7, "sign_test_p": 0.01, "dev_n": 30}},
            {"experiment_id": f"EXP-{day}-y", "baseline": {"dev_acc": 0.5},
             "metrics": {"dev_acc": 0.7, "sign_test_p": 0.30, "dev_n": 30}}]
    (tmp_path / "experiments/log.jsonl").write_text("\n".join(json.dumps(e) for e in exps) + "\n")
    STG.gate(deadline=1e18)
    v = json.loads((tmp_path / "reports/runs" / day / "gate.json").read_text(encoding="utf-8"))
    assert [x["决定"] for x in v] == ["待封存考试与人工批准", "不升级（未达门槛）"]


def test_catchup_finishes_yesterday_first(env):
    """定时器漏掉下午：第二天第一次触发先把前一天没走完的阶段补完，产物记在前一天。"""
    cfg, calls = env
    seen = []
    STG.REGISTRY["c"] = (lambda deadline: seen.append(STG.today()) or "ok", None)
    STG.REGISTRY["b"] = STG.REGISTRY["a"]
    SCH.main(["--due", "--now", "2026-12-08T08:30:00"])          # 美东 03:30：只跑到 a、b
    assert set(SCH.load_state("2026-12-08")["stages"]) == {"a", "b"}
    SCH.main(["--due", "--now", "2026-12-09T06:30:00"])          # 第二天 01:30 才再触发
    y = SCH.load_state("2026-12-08")["stages"]
    assert y["c"]["status"] == "ok" and y["d"]["status"] == "ok" and y["s"]["status"] == "timeout"
    assert seen == ["2026-12-08"]                                 # 补跑时阶段产物记在前一天
    t = SCH.load_state("2026-12-09")["stages"]
    assert set(t) == {"a"}                                        # 今天只跑到点的


def test_no_catchup_without_yesterday_state(env):
    cfg, calls = env
    SCH.main(["--due", "--now", "2026-12-09T06:30:00"])
    assert not SCH.state_path("2026-12-08").exists() and calls == ["a"]
