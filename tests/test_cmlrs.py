"""CMLRS 回归测试。命盘例子都手算核对过（见 notes/04）。"""
from yixue import bazi, meihua, search, ziwei
from yixue.common import load, shishen


def test_hexagrams_complete_and_unique():
    hx = load("hexagrams")["items"]
    assert len(hx) == 64
    assert len({(h["upper"], h["lower"]) for h in hx}) == 64
    assert len({tuple(h["lines"]) for h in hx}) == 64
    assert hx[0]["full_name"] == "乾为天" and hx[10]["full_name"] == "地天泰"
    assert all(h["guaci"] for h in hx)


def test_shishen_table():
    assert shishen("甲", "庚") == "七杀"
    assert shishen("甲", "辛") == "正官"
    assert shishen("乙", "丁") == "食神"
    assert shishen("庚", "乙") == "正财"
    assert shishen("壬", "庚") == "偏印"


def test_bazi_known_dates():
    assert bazi.paipan(2000, 1, 1, 12).pillars[2] == ("戊", "午")      # 2000-01-01 戊午日
    b = bazi.paipan(1990, 5, 15, 10, 30, "男")
    assert b.text == "庚午 辛巳 庚辰 辛巳"
    # 立春前出生仍算上一年
    assert bazi.paipan(2024, 2, 3, 12).pillars[0] == ("癸", "卯")
    assert bazi.paipan(2024, 2, 5, 12).pillars[0] == ("甲", "辰")
    rep = bazi.report(b)
    assert "偏强" in rep and "| 神煞 |" in rep


def test_ziwei_hand_checked_chart():
    # 农历庚午年四月廿一巳时。2026-12-10 改正：庚年起戊寅，顺排到子为戊子（霹雳火，火六局）；
    # 原题按旧的宫干倒推写成丙子水二局，与 iztro 独立核对不符（见 docs/考试-紫微排盘.md）
    c = ziwei.paipan(1990, 5, 15, 10, 30, "男")
    z = "子丑寅卯辰巳午未申酉戌亥"
    assert (c.stems[c.ming], z[c.ming]) == ("戊", "子")
    assert z[c.shen] == "戌" and c.ju == 6
    where = {s: z[b] for b, ss in c.stars.items() for s in ss}
    assert where["紫微"] == where["天府"] == "寅"
    assert where["七杀"] == "申"
    assert (where["禄存"], where["擎羊"], where["陀罗"]) == ("申", "酉", "未")
    assert where["左辅"] == where["右弼"] == "未"
    assert (where["文昌"], where["文曲"]) == ("巳", "酉")
    assert c.sihua["太阳"] == "化禄" and c.sihua["天同"] == "化忌"
    assert c.daxian[c.ming] == (6, 15)
    assert sum(len(v) for v in c.stars.values()) == 14 + 9 + 11 + 4   # P1-A 补 11 颗单星，截空、旬空各占两宫


def test_ziwei_star_position_table():
    assert ziwei.ziwei_pos(2, 1) == 1    # 水二局初一 紫微在丑
    assert ziwei.ziwei_pos(3, 1) == 4    # 木三局初一 在辰
    assert ziwei.ziwei_pos(6, 1) == 9    # 火六局初一 在酉
    assert ziwei.ziwei_pos(2, 21) == 11


def test_meihua_time_cast():
    g = meihua.by_time(2026, 12, 7, 11, 30)      # 丙午年十月廿九午时
    assert g.ben["full_name"] == "水风井" and g.moving == 5
    assert g.hu["full_name"] == "火泽睽" and g.bian["full_name"] == "地风升"
    assert g.ti["name"] == "巽" and "用生体" in meihua.report(g)


def test_meihua_numbers():
    g = meihua.by_numbers(3, 8)
    assert (g.upper["name"], g.lower["name"], g.moving) == ("离", "坤", 5)
    assert g.ben["full_name"] == "火地晋"


def test_book_search():
    hits = search.search("七杀", "滴天髓", limit=3)
    assert hits and all(h[0] == "滴天髓" for h in hits)
    assert search.search("潛龍勿用", "周易")


def test_case_library():
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent / "cases"
    bz = [json.loads(x) for x in (root / "bazi_cases.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(bz) >= 400 and all(len(r["bazi"].split()) == 4 for r in bz)
    assert sum(r.get("comment_alignment") == "aligned" for r in bz) >= 400
    b = bazi.from_pillars(bz[0]["bazi"])
    assert b.day_master == bz[0]["bazi"].split()[2][0]
    ly = (root / "liuyao_cases.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(ly) >= 290


def test_meihua_classic_cases():
    # 观梅占：兑上离下，初爻动 → 革之咸
    g = meihua.by_counts(34, 43, 43)
    assert (g.ben["full_name"], g.hu["full_name"], g.bian["full_name"]) == ("泽火革", "天风姤", "泽山咸")
    # 牡丹占：姤之鼎
    g = meihua.by_counts(25, 29, 29)
    assert (g.ben["full_name"], g.bian["full_name"], g.moving) == ("天风姤", "火风鼎", 5)


def test_liuyao_najia_and_palace():
    from yixue import liuyao as L
    assert L.PALACE[tuple(L.find_hexagram("火地晋")["lines"])] == ("乾", 4)      # 乾宫游魂
    assert L.PALACE[tuple(L.find_hexagram("火天大有")["lines"])] == ("乾", 3)    # 乾宫归魂
    assert L.PALACE[tuple(L.find_hexagram("天风姤")["lines"])] == ("乾", 1)
    assert L.xunkong("甲子") == ("戌", "亥") and L.xunkong("丙子") == ("申", "酉")
    # 增删卜易：申月丙子日占出门得明夷之小过，“卯木子孙变辰土（鬼）”
    c = L.paipan("明夷之小过", "申", "丙子")
    y1 = c.yaos[0]
    assert (y1.liuqin, y1.zhi, y1.moving, y1.bian_zhi, y1.bian_liuqin) == ("子孙", "卯", True, "辰", "官鬼")
    assert c.palace == "坎" and c.shi == 4 and c.ying == 1


def test_liuyao_model_traceable():
    from yixue.model import liuyao_model as M
    p = M.predict("泽风大过之火风鼎", "巳", "乙未", "自占病")   # 原书：卒于癸卯日
    assert p.verdict == "凶"
    assert all(M.RULE[r]["source"] for r, _ in p.fired)
    assert M.choose_yongshen("占父病") == "父母" and M.choose_yongshen("占求财") == "妻财"
    assert M.choose_yongshen("占出门") == "世"


def test_learning_layer_runs():
    from yixue.model import learn
    rows = learn.dataset()
    assert len(rows) >= 60
    assert {r["split"] for r in rows} == {"发现", "验证"}


def test_bazi_model_traceable_and_cong():
    from yixue.model import bazi_model as M
    p = M.predict("壬辰 壬寅 甲寅 庚午", "丙午", version="0.2")   # 同邑王姓造：丙午运发财
    assert p.dayun[0][2] == "吉" and "BZ-R01" in p.used and p.geju
    # 从强木局（任注：东南北运皆利，惟忌西方金运）：庚申运不利、丙午运有利
    q = M.predict("甲寅 乙亥 乙卯 癸未", "庚申 丙午")
    assert "BZ-R09" in q.used and q.dayun[0][1] < 0 < q.dayun[1][1]
    assert all(M.R[r]["source"] for r in p.used)


def test_bazi_exam_extracts_questions():
    from yixue.model import learn_bazi
    rows = learn_bazi.extract_labels()
    assert len(rows) >= 100 and {r["label"] for r in rows} == {"吉", "凶"}


def test_zhouyi_lines():
    from yixue.common import load, yaoci
    items = load("zhouyi")["items"]
    assert len(items) == 64
    assert all(len([y for y in x["yao"] if not y["label"].startswith("用")]) == 6 for x in items)
    assert yaoci(1, 1)["text"] == "潜龙勿用。"
    assert yaoci(48, 5)["text"].startswith("井洌寒泉")
    assert "乾乾" in yaoci(1, 3)["text"]


def test_bazi_v03_yongshen():
    from yixue.model import bazi_model as M
    w = M.predict("甲子 丙子 丙午 庚寅", "丁丑")      # 子月生：调候优先取火
    assert w.yongshen == "火" and "BZ-R12" in w.used
    s = M.predict("戊寅 戊午 庚申 庚辰", "")          # 午月生：取水
    assert s.yongshen == "水"
    assert M.yun_score_v3("丙午", "火") > 0 > M.yun_score_v3("壬子", "火")


def test_bazi_yongshen_exam():
    from yixue.model import learn_bazi
    q = learn_bazi.extract_yongshen()
    assert len(q) >= 40 and all(x["yongshen"] in "木火土金水" for x in q)


def test_shensha_tables():
    from yixue import shensha
    hits = {(h["name"], h["pillar"]) for h in shensha.find(["甲子", "丙寅", "甲辰", "丁卯"])}
    assert ("月德贵人", "月柱") in hits                 # 寅月月德在丙（月干丙）
    assert ("天德贵人", "时柱") in hits
    assert ("羊刃", "时柱") in hits                     # 甲刃在卯
    assert ("禄神", "月柱") in hits                     # 甲禄在寅
    names = {h["name"] for h in shensha.find(["庚辰", "戊子", "庚辰", "丙子"])}
    assert "魁罡" in names and "十恶大败" in names
    assert all(h["source"] for h in shensha.find(["丁巳", "壬子", "乙丑", "丙子"]))


def test_liunian_marks_turning_points():
    from yixue import liunian
    assert liunian.year_gz(2026) == "丙午" and liunian.year_gz(1984) == "甲子"
    ys = liunian.analyze(["甲子", "丙寅", "甲辰", "丁卯"], "火", [(5, 2000, "丁卯"), (15, 2010, "戊辰")], [2010, 2016])
    assert any("换大运" in t for t in ys[0].turning)
    y16 = ys[1]                                          # 丙申年：申冲寅（月令）
    assert any("冲月令" in t for t in y16.turning)


def test_siling():
    from yixue import bazi
    b = bazi.paipan(2000, 1, 1, 12)          # 子月，大雪(12-07)后第 26 天 → 癸水司令
    assert b.siling.startswith("癸水") and "大雪后" in b.siling
    b = bazi.paipan(2000, 12, 9, 12)         # 大雪(12-07)后第 3 天 → 壬水司令
    assert b.siling.startswith("壬水")


def test_pro_chart_items():
    from yixue import bazi
    assert bazi.changsheng("甲", "亥") == "长生" and bazi.changsheng("乙", "午") == "长生"
    assert bazi.changsheng("辛", "卯") == "绝" and bazi.changsheng("癸", "亥") == "帝旺"
    t, corr = bazi.true_solar(2000, 6, 1, 12, 0, 120.0)
    assert abs(corr) < 5                                  # 东经 120° 只差均时差
    b = bazi.paipan(1990, 5, 15, 10, 30, "男", lng=116.4)
    ex = b.extra
    assert ex["真太阳时"] and ex["胎元"] and ex["命宫"] and len(ex["星运"]) == 4 and len(ex["空亡"]) == 4
    assert all(len(v) == 10 for v in ex["流年"].values())
    rep = bazi.report(b)
    assert "乾造" in rep and "| 星运 |" in rep and "| 流年 |" in rep


def test_shensha_both_stems_and_new_stars():
    from yixue import shensha
    hits = {(h["name"], h["pillar"]) for h in shensha.find(["癸丑", "甲子", "辛卯", "辛卯"])}
    assert ("禄神", "月柱") in hits and ("学堂", "月柱") in hits and ("天厨贵人", "月柱") in hits
    assert ("福星贵人", "日柱") in hits and ("流霞", "日柱") in hits and ("文昌贵人", "日柱") in hits


def test_qiyun_precise():
    from yixue import bazi
    b = bazi.paipan(1990, 5, 15, 10, 30, "男")
    assert "小时起运" in b.qiyun and b.extra["交运"].endswith("时")


def test_hunyin_stars_and_palace():
    from yixue import hunyin
    rows = hunyin.analyze(["甲子", "丙寅", "庚午", "壬午"], [(5, 2000, "丁卯")], 1995, "男", ages=(20, 30))
    y = {r.year: r for r in rows}
    # 庚日男命：木为妻星；未合日支午；2015 乙未 → 妻星 + 合夫妻宫
    assert y[2015].marriage >= 4 and any("合日支" in w for w in y[2015].why_m)
    # 女命：官杀为夫、食伤为子
    rows_f = hunyin.analyze(["甲子", "丙寅", "庚午", "壬午"], [], 1995, "女", ages=(20, 30))
    assert hunyin._stars("庚", "女")[0] == "火" and hunyin._stars("庚", "女")[2] == "水"
    assert all(r.why_m or r.marriage == 0 for r in rows_f)


def test_cite_pulls_classics():
    from yixue import cite
    c = cite.for_bazi(["甲子", "丙寅", "甲辰", "丁卯"], "食神格", ["天乙贵人", "羊刃"], "男")
    srcs = [x[0] for x in c]
    assert any(s.startswith("穷通宝鉴·正月甲木") for s in srcs)
    assert any(s.startswith("滴天髓") for s in srcs)
    assert any("论食神" in s for s in srcs) and any("论羊刃" in s for s in srcs)
    assert any("六甲日丁卯时" in s for s in srcs)


def test_hunyin_romance_vs_marriage():
    from yixue import hunyin
    pil = ["壬子", "壬寅", "庚午", "庚辰"]                     # 虚构命盘：子年生，卯为红鸾；时干庚为比肩
    rows = hunyin.analyze(pil, [(20, 2010, "庚戌")], 1990, "男", ages=(20, 25))
    y = {r.year: r for r in rows}
    assert y[2011].romance >= 2 and any("红鸾" in w for w in y[2011].why_r)
    assert y[2011].resist >= 3 and any("比劫" in w for w in y[2011].why_x)     # 阻力另列
    assert hunyin.level(4.5) == "强" and hunyin.level(0) == "无"
    assert any("比劫透干" in o for o in hunyin.obstacles(pil))


def test_knowledge_base_topics():
    from yixue import kb
    t = kb.topics()
    assert sum(len(v) for v in t["调候"].values()) == 120          # 十干 × 十二月全覆盖
    assert sum(len(v) for v in t["日时断"].values()) == 120
    assert any("十一月辛金" in r["chapter"] for r in kb.tiaohou("辛", "子"))
    assert kb.rishi("甲", "丙寅") and "六甲日丙寅时" in kb.rishi("甲", "丙寅")[0]["chapter"]
    assert kb.geju("食神格") and kb.ziwei("贪狼") and kb.xiang("印堂")
    assert kb.search("从", category="八字")


def test_wealth_exam():
    from yixue.model import learn_wealth as W
    labels = W.extract_labels()
    ids = {o["id"] for o in labels}
    assert len(labels) >= 80 and not ids & set(W.EXCLUDE)
    assert len({o["bazi"] for o in labels}) == len(labels)          # 同一八字不重复出题
    assert {o["label"] for o in labels} == {"富", "贫"}
    assert W._label("交丙午运发财十余万")[0] == "富" and W._label("富贵双全")[0] is None
    f = W.features("丁巳 壬子 乙丑 丙子")                              # 虚构命盘
    assert set(W.METHODS) <= set(f) and f["调候"] == 1                 # 子月有丙丁火


def test_celebrity_exam_helpers():
    from yixue.model import exam_celebrity as E
    ev = ["2001年：与某人结婚。", "1990年代：交往。", "2005年：订婚。", "2010年：举行婚礼。", "2012年：婚礼取消。"]
    assert E._years(ev, E.MAR) == [2001, 2010]
    sc = {2000: 1.0, 2001: 3.0, 2002: 2.0}
    assert E._pct(sc, 2001) == 1.0 and E._pct(sc, 2000) == 0.0 and E._pct(sc, 1999) is None
    rows = E.marriage_scores((1990, 5, 6, 12, 0), "男")            # 虚构生日
    assert min(rows) == 1990 + E.AGES[0] and max(rows) == 1990 + E.AGES[1]


def test_mingli_exam_helpers():
    from yixue.model import exam_mingli as E
    birth = {"year": 1990, "month": 5, "day": 6, "hour": 8, "minute": 0}          # 虚构
    q1 = {"question": "此命何年结婚？", "options": [{"letter": L, "text": t} for L, t in
          zip("ABCD", ["2012", "2014", "2016", "至今未婚"])], "answer": "A", "birth_info": birth}
    q2 = {"question": "此命2015年发生何事？", "options": [{"letter": L, "text": t} for L, t in
          zip("ABCD", ["结婚", "升职加薪", "车祸受伤", "和朋友创业，被股东诈骗"])], "answer": "A", "birth_info": birth}
    assert E.q_kind(q1) == ("年份", "结婚") and E.q_kind(q2) == ("何事", 2015)
    assert [E.opt_class(o["text"]) for o in q2["options"]] == ["婚恋", "吉", "凶", "凶"]
    for q in (q1, q2):
        a = E.answer(q, E._birth(q), "男")
        assert a and abs(sum(a.values()) - 1) < 1e-9 and "D" not in (a if q is q1 else {})


def test_llm_exam_offline(monkeypatch, tmp_path):
    from yixue.model import exam_llm as L
    birth = {"raw": "男命：1990年5月6日上午8时 出生地点：中国", "year": 1990, "month": 5, "day": 6,
             "hour": 8, "minute": 0, "gender": "男", "location": "中国"}            # 虚构
    qs = [{"id": f"t{i}", "case_id": f"c{i % 2}", "birth_info": {**birth, "day": 6 + i % 2},
           "question": "此命何年结婚？", "category": "婚姻", "answer": "B",
           "options": [{"letter": x, "text": t} for x, t in zip("ABCD", ["2012", "2014", "2016", "2018"])]}
          for i in range(4)]
    monkeypatch.setattr(L.EM, "load_data", lambda: qs)
    monkeypatch.setattr(L, "CACHE", tmp_path / "a.jsonl")
    seen = []
    fake = lambda p: (seen.append(p), "推理……\n答案：B" if "八字命盘" in p else "答案：A")[1]
    q, picks = L.run("anthropic", "fake", asker=fake)
    res = L.summarize(q, picks)
    assert res["acc"] == {"只给生日": 0.0, "给排盘": 1.0, "打乱排盘": 1.0}
    assert len(seen) == 12 and all("答案" not in p.split("题目")[0] for p in seen)
    assert L.parse_answer("……\n答案：c") == "C" and L.parse_answer("无") is None
    L.run("anthropic", "fake", asker=lambda p: 1 / 0)     # 全部命中缓存，不再请求


def test_ziwei_brightness_and_geju():
    import json
    b = json.load(open("yixue/data/ziwei_brightness.json", encoding="utf-8"))["stars"]
    assert len(b) == 20 and "贪狼" in b and "贪狠" not in b
    assert b["紫微"]["宫"]["午"] == "庙" and b["紫微"]["宫"]["子"] == "平" and b["太阳"]["宫"]["子"] == "陷"
    g = json.load(open("knowledge/ziwei_geju.json", encoding="utf-8"))["geju"]
    cats = {x["类"] for x in g}
    assert len(g) == 49 and cats == {"定富局", "定贵局", "定贫贱局", "定杂局"}
    assert sum(x.get("安星可达") is False for x in g) == 2
