"""CLPM P0-B：数学库、规则推理（三值逻辑）、紫微格局规则、知识图谱、时间推演。全部离线、固定 seed。"""
import json
import math
import random
from datetime import datetime
from pathlib import Path

from clpm.core import schema as SC
from clpm.reasoning import engine as E
from clpm.reasoning import ziwei_facts as F
from clpm.temporal import candidates as T
from mathematics import bayes, event_time, fuzzy, information, optimization, simulation
from mathematics import statistics as S
from mathematics.graph import Graph

ROOT = Path(__file__).resolve().parents[1]


# ---------- 统计 ----------
def test_binomial_and_sign_tests_match_known_values():
    assert abs(S.binom_test(7, 10) - 176 / 1024) < 1e-12          # P(X≥7 | n=10, p=.5)
    assert S.binom_test(5, 10, alternative="two-sided") == 1.0
    assert abs(S.sign_test(9, 1) - 11 / 1024) < 1e-12
    lo, hi = S.wilson(0, 10)
    assert lo == 0 and 0.27 < hi < 0.29                           # Wilson 上限约 0.278


def test_bh_fdr_and_metrics():
    assert S.benjamini_hochberg([0.001, 0.008, 0.039, 0.041, 0.6], q=0.05) == [True, True, False, False, False]
    y, p = ["吉", "吉", "吉", "凶"], ["吉", "吉", "吉", "吉"]
    assert S.accuracy(y, p) == 0.75 and S.balanced_accuracy(y, p) == 0.5   # 永远猜多数类：平衡准确率只有 1/2
    assert abs(S.brier([0.5] * 4, [1, 0, 1, 0]) - 0.25) < 1e-12
    assert S.ece([0.9, 0.9, 0.1, 0.1], [1, 1, 0, 0]) < 0.11


def test_permutation_and_group_bootstrap_are_seeded():
    x, y = [1, 1, 1, 0, 1, 1], [0, 0, 1, 0, 0, 0]
    assert S.permutation_test(x, y, seed=1) == S.permutation_test(x, y, seed=1) < 0.05
    vals, groups = [1, 1, 0, 0, 1, 0], ["a", "a", "b", "b", "c", "c"]
    lo, hi = S.group_bootstrap_ci(vals, groups, seed=2)
    assert 0 <= lo <= 0.5 <= hi <= 1


# ---------- 贝叶斯、信息论、优化、事件时间、模拟、模糊 ----------
def test_bayes_beta():
    a, b = bayes.beta_posterior(7, 10)
    assert (a, b) == (8, 4) and abs(bayes.beta_mean(a, b) - 2 / 3) < 1e-12
    lo, hi = bayes.beta_interval(a, b)
    assert 0.38 < lo < 0.40 and 0.88 < hi < 0.90
    assert abs(bayes.beta_cdf(0.5, 1, 1) - 0.5) < 1e-9
    assert abs(bayes.prob_better_than(7, 10, 0.5) - 0.88671875) < 1e-6


def test_information():
    assert information.entropy(["a", "b"]) == 1.0
    assert abs(information.mutual_information([0, 0, 1, 1], [0, 0, 1, 1]) - 1.0) < 1e-12
    assert abs(information.mutual_information([0, 1, 0, 1], [0, 0, 1, 1])) < 1e-12
    assert information.kl_divergence({"a": 0.5, "b": 0.5}, {"a": 0.5, "b": 0.5}) == 0


def test_optimization_fits_train_only_and_is_deterministic():
    X = [[0.0], [0.2], [0.4], [1.6], [1.8], [2.0]]
    y = [0, 0, 0, 1, 1, 1]
    w1 = optimization.fit_logistic(X, y, l2=0.1, steps=500)
    assert w1 == optimization.fit_logistic(X, y, l2=0.1, steps=500) and w1[0][0] > 0
    p = optimization.predict_proba(*w1, [[0.1], [1.9]])
    assert p[0] < 0.5 < p[1]
    a = optimization.simplex_weights([[0.9, 0.5], [0.1, 0.5], [0.8, 0.5], [0.2, 0.5]], [1, 0, 1, 0], steps=500)
    assert abs(sum(a) - 1) < 1e-9 and min(a) >= 0 and a[0] > a[1]


def test_kaplan_meier_handles_censoring():
    km = event_time.kaplan_meier([20, 25, 25, 30, 40], [1, 1, 0, 1, 0])
    assert km[0] == (20, 0.8) and abs(km[1][1] - 0.6) < 1e-12 and abs(km[2][1] - 0.3) < 1e-12
    assert event_time.in_window(28, 25, 30) and not event_time.in_window(None, 25, 30)


def test_simulation_and_fuzzy():
    m, lo, hi = simulation.random_guess_accuracy([4] * 50, n_sims=2000, seed=3)
    assert abs(m - 0.25) < 0.01 and lo < 0.25 < hi
    mu = fuzzy.strength_membership(0.55)
    assert math.isclose(mu["身强"], 0.5) and math.isclose(mu["中和"], 0.5) and mu["身弱"] == 0
    assert math.isclose(fuzzy.strength_membership(0.40)["身弱"], 0.5)


def test_graph_utils():
    g = Graph()
    for a, b in [("木", "火"), ("火", "土"), ("土", "金"), ("金", "水"), ("水", "木")]:
        g.add_edge(a, b, "生")
    assert len(g.find_cycle("生")) == 6 and g.shortest_path("木", "金", "生") == ["木", "火", "土", "金"]


# ---------- 规则引擎 ----------
def test_three_valued_logic():
    assert E.t_and([True, None]) is None and E.t_and([False, None]) is False and E.t_and([True, True]) is True
    assert E.t_or([False, None]) is None and E.t_or([True, None]) is True and E.t_not(None) is None


def test_engine_exceptions_unknown_and_conflicts():
    @E.predicate("测试事实")
    def _f(facts, k):
        return facts.get(k)
    rules = [
        {"rule_id": "T1", "premises": [{"pred": "测试事实", "args": ["a"]}], "source_id": "书", "conclusion": {"kind": "层次", "value": "富"}},
        {"rule_id": "T2", "premises": [{"pred": "测试事实", "args": ["a"]}], "exceptions": [{"pred": "测试事实", "args": ["x"]}],
         "source_id": "书", "conclusion": {"kind": "层次", "value": "贫"}, "priority": 1},
        {"rule_id": "T3", "premises": [{"pred": "测试事实", "args": ["b"]}], "source_id": "书", "conclusion": {}},
    ]
    hits = {h.rule_id: h for h in E.evaluate(rules, {"a": True, "x": None})}
    assert hits["T1"].value is True and hits["T2"].value is None and hits["T3"].value is None   # b 未知
    hits2 = E.evaluate(rules, {"a": True, "x": False, "b": False})
    assert E.conflicts(hits2) == [{"kind": "层次", "rules": ["T2", "T1"]}]
    assert {h.rule_id: h.value for h in E.evaluate(rules, {"a": True, "x": True})}["T2"] is False


def test_ziwei_rules_valid_and_three_valued_on_real_charts():
    from yixue import ziwei as Z
    rules = json.loads((ROOT / "knowledge/rules/ziwei_geju_rules.json").read_text(encoding="utf-8"))["rules"]
    assert len(rules) == 20 and all(SC.validate(r, "rule") == [] for r in rules)
    seen = {True: set(), False: set(), None: set()}
    rng = random.Random(0)
    for _ in range(400):
        c = Z.paipan(rng.randint(1950, 2000), rng.randint(1, 12), rng.randint(1, 28), rng.randint(0, 23), 0, rng.choice("男女"))
        for h in E.evaluate(rules, F.facts_from_chart(c)):
            seen[h.value].add(h.rule_id)
    assert "ZW-FU-01" not in seen[True]                 # 财荫夹印：安星法下排不出来
    assert "ZW-PIN-01" in seen[True]                    # P1-A 补了截空 / 旬空后，空亡可判
    assert "ZW-PIN-06" in seen[None]                    # 破军落在全书未论庙旺的宫 → 仍为「不知道」
    assert "ZW-GUI-09" in seen[True]


# ---------- 知识图谱 ----------
def test_knowledge_graph_sources_complete():
    from knowledge_graph.build import build
    d = build()
    nodes = {n["id"]: n for n in d["nodes"]}
    has_src = {e["from"] for e in d["edges"] if e["kind"] == "出处"}
    rules = [n for n in nodes if n.startswith("规则:")]
    assert rules and all(r in has_src for r in rules)
    for n in nodes.values():
        if n["kind"] == "来源":
            assert n["已入库"] or n.get("非古籍"), n
    assert d == json.loads((ROOT / "knowledge_graph/graph.json").read_text(encoding="utf-8")), "graph.json 过期，重跑 build"


# ---------- 时间推演 ----------
def test_dst_and_fold():
    (std, note), = T.to_beijing_standard(datetime(1988, 7, 1, 10, 30))
    assert std == datetime(1988, 7, 1, 9, 30) and "夏令时" in note
    assert len(T.to_beijing_standard(datetime(1991, 9, 15, 1, 30))) == 2      # 结束时重复的钟点
    (std2, _), = T.to_beijing_standard(datetime(1983, 12, 29, 5, 30))
    assert std2 == datetime(1983, 12, 29, 5, 30)


def test_boundary_candidates():
    assert len(T.candidates(1990, 3, 5, 12, 0)) == 1
    many = T.candidates(1990, 3, 5, 12, 58)                                    # 午未交界
    assert len(many) == 2 and "时柱" in many[0]["why"][-1]
