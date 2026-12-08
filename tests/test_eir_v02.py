"""CMLRS-EIR V0.2：来源可追踪、对称、不重复计数、缺失、非法输入、流派差异、合≠化、边界时辰、输出限制。
全部为虚构干支 / 虚构生日。"""
import json
import os
from pathlib import Path

import pytest

from yixue.model import eir as E

ROOT = Path(__file__).resolve().parents[1]
RULES = json.loads((ROOT / "knowledge/eir_rules.json").read_text(encoding="utf-8"))["rules"]


# ---------- 来源可追踪 ----------
def test_every_rule_quote_is_at_its_cited_line():
    for r in RULES:
        f = ROOT / "books" / "简体检索" / f"{r['书']}.md"
        f = f if f.exists() else ROOT / "books" / f"{r['书']}.md"
        line = f.read_text(encoding="utf-8").split("\n")[r["行"] - 1]
        assert r["原文摘句"] in line, f"{r['rule_id']} 引文不在 {r['书']} 第 {r['行']} 行"


def test_rule_fields_and_review_status():
    need = {"rule_id", "书", "许可", "章节", "行", "原文摘句", "计算符号", "适用条件", "流派或版本", "历史性别偏见", "状态"}
    ids = [r["rule_id"] for r in RULES]
    assert len(ids) == len(set(ids)) and all(need <= set(r) for r in RULES)
    assert all(r["状态"] == "待人工审查" for r in RULES)
    assert any(r["历史性别偏见"] for r in RULES)            # 偏见条目有登记，不是删掉不提


# ---------- 输出限制 ----------
BAD_WORDS = ("私通", "妓", "淫奔", "娼", "妨夫", "克夫")


def _all_outputs():
    a, b = "甲子 丙寅 戊辰 壬子", "己丑 辛卯 癸酉 戊午"
    return [E.single(a, "男"), E.single(b, "女"), E.compare(a, b, "男", "女"), E.annual(a, "癸酉", "男"),
            E.dual_annual(a, b, "甲辰", "男", "女"), E.symbols(a, "癸酉")]


def test_forbidden_fields_always_none_and_no_historical_verdicts():
    for out in _all_outputs():
        for k in E.FORBIDDEN:
            assert out[k] is None
        text = json.dumps(out, ensure_ascii=False)
        assert not any(w in text for w in BAD_WORDS), "输出里不得出现古书的性别偏见断语"
        assert "分数" not in text.replace("和谐分数", "")


# ---------- 非法与缺失 ----------
def test_invalid_input():
    with pytest.raises(ValueError):
        E.single("甲丑 丙寅 戊辰 壬子")
    with pytest.raises(ValueError):
        E.single("甲子 丙寅 戊辰")
    with pytest.raises(ValueError):
        E.single([None, "丙寅", "戊辰", "壬子"])                  # 只有时柱可以缺
    with pytest.raises(ValueError):
        E.annual("甲子 丙寅 戊辰 壬子", "甲丑")


def test_missing_hour_and_gender_are_unknown_not_guessed():
    s = E.single(["甲子", "丙寅", "戊辰", None])
    assert s["时柱"] == "缺" and s["配偶星"] is None and s["配偶星说明"]
    assert all(h["见于"] != "时柱" for h in s["咸池"])
    a = E.annual(["甲子", "丙寅", "戊辰", None], "癸酉")
    assert a["流年干为配偶星"] is None and a["流年支本气为配偶星"] is None
    c = E.compare("甲子 丙寅 戊辰 壬子", ["己丑", "辛卯", "癸酉", None])
    assert c["配偶星互见"]["A配偶星即B日主"] is None and all(r["B位"] != "时" for r in c["跨盘关系"])


# ---------- 对称与不重复计数 ----------
def test_compare_is_symmetric_under_swap():
    a, b = "甲子 丙寅 戊辰 壬子", "己丑 辛卯 癸酉 戊午"
    ab, ba = E.compare(a, b, "男", "女"), E.compare(b, a, "女", "男")
    assert ab["按类计数（位置对）"] == ba["按类计数（位置对）"]
    assert ab["不同关系类型"] == ba["不同关系类型"]
    assert ab["跨盘齐支"] == ba["跨盘齐支"]
    assert sorted((r["A位"], r["B位"], r["关系"]) for r in ab["跨盘关系"]) == \
        sorted((r["B位"], r["A位"], r["关系"]) for r in ba["跨盘关系"])
    x, y = ab["配偶星互见"], ba["配偶星互见"]
    assert (x["A配偶星即B日主"], x["B配偶星即A日主"]) == (y["B配偶星即A日主"], y["A配偶星即B日主"])


def test_no_double_counting():
    a, b = "甲子 丙子 戊子 庚子", "乙丑 丁丑 己丑 辛丑"
    c = E.compare(a, b)
    assert c["按类计数（位置对）"]["地支六合"] == 16            # 4×4 个位置对，各算一次
    assert [t for t in c["不同关系类型"] if t[0] == "地支六合"] == [["地支六合", "丑子"]]   # 类型只算一种
    s = E.single("甲子 丙子 戊子 庚子")
    assert all(r["关系"] != "地支六合" for r in s["本盘支关系"])
    pairs = [(r["a"], r["b"]) for r in E.single("甲子 乙丑 丙子 丁丑")["本盘支关系"] if r["关系"] == "地支六合"]
    assert len(pairs) == len(set(pairs)) == 4 and all(i < j for i, j in pairs)   # 本盘同一对位置只算一次


# ---------- 合≠化、齐支≠成局、本盘 / 跨盘分开 ----------
def test_cross_chart_combination_is_not_transformation():
    c = E.compare("甲子 丙寅 戊辰 壬子", "己丑 辛卯 癸酉 戊午")
    assert c["合化"] == "not_evaluated"
    assert all(r["合化"] == "not_evaluated" for r in c["跨盘关系"] if "合" in r["关系"])
    g = c["跨盘齐支"]
    assert {"类型": "三会", "支": "寅卯辰", "需两盘拼接": True, "成局或合化": "not_evaluated"} in g
    inside = E.compare("甲申 丙子 戊辰 壬子", "乙丑 丁丑 己丑 辛丑")      # 申子辰全在 A 盘
    assert not any(x["支"] == "申子辰" for x in inside["跨盘齐支"])          # 本盘已齐的不算跨盘
    assert any(x["支"] == "申子辰" for x in E.single("甲申 丙子 戊辰 壬子")["本盘齐支"])


# ---------- 流派差异 ----------
def test_hongyan_schools_differ_and_are_all_reported():
    s = E.single("甲子 丙申 乙丑 丁亥")                     # 乙日见申
    hy = s["红艳"]["各派"]
    assert hy["神峰乙"] == ["月支"] and hy["神峰甲"] == [] and hy["三命通会baizi"] == []
    assert s["红艳"]["流派一致"] is False
    s2 = E.single("甲子 丙子 戊寅 丁亥")                    # 戊日见子：只有 baizi 本算红艳
    assert s2["红艳"]["各派"]["三命通会baizi"] == ["年支", "月支"] and s2["红艳"]["各派"]["神峰甲"] == []


def test_xianchi_siku_nayin_school():
    chart = "甲子 乙酉 丙寅 戊子"                           # 年支子 → 咸池酉；乙酉纳音泉中水，与酉金不同类
    common = E.single(chart, xianchi_school="通行")["咸池"]
    siku = E.single(chart, xianchi_school="四库本纳音")["咸池"]
    assert any(h["见于"] == "月柱" for h in common) and not any(h["见于"] == "月柱" for h in siku)
    kept = E.single("甲子 癸酉 丙寅 戊子", xianchi_school="四库本纳音")["咸池"]    # 癸酉剑锋金，同类
    assert any(h["见于"] == "月柱" and h["纳音同类"] for h in kept)


# ---------- 流年 ----------
def test_annual_triggers():
    a = E.annual("甲子 丙寅 戊辰 壬子", "癸酉", "男")
    assert a["引动日支"] == ["地支六合"] and a["引动日干"] == ["天干五合"]
    assert a["流年为咸池"] == ["年支子", "日支辰"] and a["流年干为配偶星"] is True
    d = E.dual_annual("甲子 丙寅 戊辰 壬子", "己丑 辛卯 癸酉 戊午", "甲辰", "男", "女")
    assert "引动日支" in d["两人同年引动"]


# ---------- 边界时辰 ----------
def test_boundary_time_reports_unstable_symbols():
    near = E.single_candidates(1990, 3, 5, 12, 58, "女")          # 午未交界（虚构）
    assert near["候选数"] == 2 and near["随候选变化的符号"]
    far = E.single_candidates(1990, 3, 5, 12, 0, "女")
    assert far["候选数"] == 1 and far["随候选变化的符号"] == []


# ---------- 紫微 ----------
def test_ziwei_missing_stars_flagged_not_assumed():
    from yixue import ziwei as Z
    c = Z.paipan(1990, 5, 15, 10, 0, "男")
    present = {s for ss in c.stars.values() for s in ss}
    r = E.ziwei_symbols(c)
    for s in ("天姚", "红鸾", "天喜", "咸池"):
        assert (s in r["安星缺失"]) == (s not in present)
    assert set(r["宫位"]) == {"命宫", "夫妻", "福德"}
    c.stars[[b for b, n in c.palace_of.items() if n == "夫妻"][0]].append("天姚")     # 模拟已安天姚
    assert "天姚" in E.ziwei_symbols(c)["宫位"]["夫妻"]["相关星"]


# ---------- 自动研究 ----------
def test_eir_research_is_deterministic_and_promotes_nothing(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("eir_research", ROOT / "scripts/eir_research.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    r1, r2 = m.scan(), m.scan()
    assert r1 == r2 and r1["晋升规则数"] == 0 and r1["候选数"] > 100
    assert all(c["状态"] in ("已收录", "待人工审查") for c in r1["candidates"])
    assert len({c["id"] for c in r1["candidates"]}) == r1["候选数"]          # 去重后 id 唯一
    stored = json.loads((ROOT / "knowledge/eir_candidates.json").read_text(encoding="utf-8"))
    assert stored == json.loads(json.dumps(r1, ensure_ascii=False)), "eir_candidates.json 过期，重跑 scripts/eir_research.py"
