"""CLPM P0-A：划分无泄漏、封存保护、注册表、数据合同、基线文件、系统独立性。"""
import json
import re
from collections import defaultdict
from pathlib import Path

import pytest

from clpm.core import data as D
from clpm.core import registry as R
from clpm.core import schema as SC
from clpm.core import splits as S

ROOT = Path(__file__).resolve().parents[1]


def test_existing_split_assignments_never_change():
    stored = S.load()["cases"]
    # 每个已登记组内的案例划分一致（extend 只给新案例分配，老案例不动）
    by_group = defaultdict(set)
    for v in stored.values():
        by_group[v["group"]].add(v["split"])
    assert all(len(s) == 1 for s in by_group.values())


def test_no_same_chart_across_splits():
    stored = S.load()["cases"]
    where = defaultdict(set)
    for f in ("cases/bazi_cases.jsonl", "cases/bazi_cases_inline.jsonl"):
        for line in (ROOT / f).read_text(encoding="utf-8").splitlines():
            c = json.loads(line)
            if c["id"] in stored:
                where[S.bazi_key(c["bazi"])].add(stored[c["id"]]["split"])
    leaks = [k for k, v in where.items() if len(v) > 1]
    assert not leaks, f"同一八字跨了划分：{leaks[:3]}"


def test_every_labeled_case_has_split_and_split_sizes():
    for task in D.TASKS:
        assert D.load(task, ("train", "dev"))
    sp = [v["split"] for v in S.load()["cases"].values()]
    n = len(sp)
    assert 0.5 < sp.count("train") / n < 0.7 and 0.12 < sp.count("sealed") / n < 0.28


def test_sealed_is_blocked_for_training_code():
    with pytest.raises(D.SealedAccessError):
        D.load("bazi_yun", ("train", "sealed"))
    assert all(r["clpm_split"] != "sealed" for r in D.load("bazi_yun", ("train", "dev")))


def test_registry_hashes_and_stable_pointers():
    assert R.verify() == [], R.verify()
    for m in R.load()["models"]:
        assert SC.validate(m, "model") == []


def test_schemas_accept_good_and_reject_bad():
    good = {"model_version": "bazi-v03@0.3", "issued_at": "2026-12-07T00:00:00Z", "input_hash": "x",
            "event_type": "marriage", "horizon": "2027", "score": None, "abstain_reason": "置信不足",
            "evidence_refs": ["滴天髓·岁运"]}
    assert SC.validate(good, "prediction") == []
    bad = dict(good, score="高")
    del bad["horizon"]
    errs = SC.validate(bad, "prediction")
    assert any("horizon" in e for e in errs) and any("score" in e for e in errs)
    case = {"case_id": "BZ0001", "pseudonymous_group_id": "G1", "source_group": "滴天髓阐微", "event_type": "大运吉凶",
            "evidence_grade": "古籍记载", "consent": "公有领域古籍", "split": "train"}
    assert SC.validate(case, "case") == [] and SC.validate(dict(case, split="test"), "case")


def test_baseline_frozen_without_sealed():
    b = json.loads((ROOT / "benchmarks/baseline-v1.json").read_text(encoding="utf-8"))
    assert {"git_sha", "dataset_hash", "split_hash", "tasks"} <= set(b)
    for t in b["tasks"].values():
        assert set(t) >= {"train", "dev"} and "sealed" not in t


def test_independent_of_other_systems():
    bad = re.compile(r"SQRC|quant_lab|alpaca|APCA_|FINNHUB|TCM|中医|股票", re.I)
    files = [f for d in ("clpm", "mathematics", "knowledge_graph") for f in (ROOT / d).rglob("*.py")]
    for f in files + list((ROOT / "schemas").glob("*.json")):
        text = f.read_text(encoding="utf-8")
        hits = [m.group(0) for m in bad.finditer(text)]
        assert not hits or f.name == "__init__.py", (f, hits)   # __init__ 只写了「无交叉」声明
