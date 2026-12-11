"""贵贱考试：抽题规则与计分。只用虚拟四柱与虚构评语。"""
from yixue.model import exam_guijian as EG


def test_filters():
    assert EG.HI.search("郑丞相命是也") and not EG.LO.search("郑丞相命是也")
    assert EG.LO.search("贫贱女命") and EG.MIX.search("先贫后富") and EG.MIX.search("贵而早寡")


def test_score_and_answers():
    rows = [{"label": "贵富", "m": "贵富"}, {"label": "贫贱", "m": "贫贱"}, {"label": "贵富", "m": "贫贱"},
            {"label": "贵富", "m": "不定"}]
    s = EG.score(rows, "m")
    assert s["作答"] == 3 and s["答对"] == 2 and s["贫贱召回"] == 1.0 and s["判贫贱的精确率"] == 0.5
    for bz in ("乙亥 己丑 辛未 戊子", "癸亥 甲子 辛卯 辛卯"):
        assert EG.geju_answer(bz) in ("贵富", "贫贱", "不定") and EG.bingyao_answer(bz) in ("贵富", "贫贱")


def test_real_labels_have_split_and_no_mix():
    import json
    rows = [json.loads(x) for x in open("cases/bazi_guijian_labels.jsonl", encoding="utf-8")]
    assert len(rows) >= 100 and len({r["bazi"] for r in rows}) == len(rows)
    assert not any(EG.MIX.search(r["evidence"]) for r in rows)


def test_gufa_answers_return_valid_labels():
    from yixue.model import exam_guijian as E
    for bz in ("甲子 丙寅 戊辰 庚申", "壬辰 庚戌 己丑 甲申"):
        for f in (E.lixuzhong_answer, E.yuzhao_answer, E.nayin_answer):
            assert f(bz) in ("贵富", "贫贱", "不定")
