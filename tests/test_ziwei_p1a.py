"""P1-A 紫微补星、闰月、小限、流年：每条对照《紫微斗数全书》卷二安星诀原文。虚构生日。"""
from yixue import ziwei as Z
from yixue.common import ZHI


def _where(c, star):
    return sorted(ZHI[b] for b, ss in c.stars.items() if star in ss)


def test_extra_stars_follow_verses():
    c = Z.paipan(1990, 5, 15, 10, 30, "男")        # 庚午年、农历四月、巳时（虚构）
    assert _where(c, "天马") == ["申"]               # 寅午戌人马居申
    assert _where(c, "火星") == ["午"] and _where(c, "铃星") == ["申"]   # 寅午戌人丑卯方，子时起顺数到巳
    assert _where(c, "地劫") == ["辰"] and _where(c, "天空") == ["午"]   # 亥上起子顺安劫，逆向天空
    assert _where(c, "天刑") == ["子"] and _where(c, "天姚") == ["辰"]   # 刑酉起正月、姚丑起正月，顺至四月
    assert _where(c, "红鸾") == ["酉"] and _where(c, "天喜") == ["卯"]   # 卯上起子逆数到午，对宫天喜
    assert _where(c, "截空") == ["午", "未"]          # 乙庚午未宫
    assert _where(c, "旬空") == ["亥", "戌"] or _where(c, "旬空") == ["戌", "亥"]   # 庚午在甲子旬，空戌亥
    p = {v: k for k, v in c.palace_of.items()}
    assert ZHI[p["交友"]] == _where(c, "天伤")[0] and ZHI[p["疾厄"]] == _where(c, "天使")[0]


def test_xunkong_table():
    assert Z.xunkong("甲", "子") == (10, 11) and Z.xunkong("癸", "亥") == (0, 1) and Z.xunkong("甲", "午") == (4, 5)


def test_leap_month_uses_next_month():
    # 2023 年闰二月（虚构日期 2023-04-10 为闰二月二十）：按全书作三月起安身命
    leap = Z.paipan(2023, 4, 10, 12, 0, "男")
    normal_m3 = Z.paipan(2023, 4, 25, 12, 0, "男")    # 三月初六
    assert "闰" in leap.lunar and leap.ming == normal_m3.ming and leap.shen == normal_m3.shen


def test_xiaoxian_direction_and_start():
    c = Z.paipan(1990, 5, 15, 10, 30, "男")          # 午年 → 寅午戌人起辰
    assert ZHI[Z.xiaoxian(c, 1)] == "辰" and ZHI[Z.xiaoxian(c, 2)] == "巳"     # 男顺
    f = Z.paipan(1990, 5, 15, 10, 30, "女")
    assert ZHI[Z.xiaoxian(f, 2)] == "卯"                                       # 女逆


def test_liunian():
    c = Z.paipan(1990, 5, 15, 10, 30, "男")
    l = Z.liunian(c, 2027, 4, 5)                                               # 丁未年
    where = {s: ZHI[b] for b, ss in l.stars.items() for s in ss}
    assert l.gz == "丁未" and ZHI[l.taisui] == "未"
    assert (where["流禄"], where["流羊"], where["流陀"]) == ("午", "未", "巳")      # 丁禄在午
    assert (where["丧门"], where["吊客"], where["白虎"], where["官府"]) == ("酉", "巳", "卯", "亥")
    assert l.sihua == {"太阴": "流年化禄", "天同": "流年化权", "天机": "流年化科", "巨门": "流年化忌"}
    assert ZHI[l.xiaoxian] == "巳" and l.palace_of[l.taisui] == "命宫"          # 虚岁 38 小限在巳
    assert ZHI[l.doujun] == "酉"          # 太岁未起正月逆至四月（辰），再从辰起子顺至巳时 → 酉


def test_palace_stems_run_from_yin_to_chou():
    """全书〈起五行寅例〉：甲己之岁起丙寅，顺排到丑：丙寅……乙亥、丙子、丁丑。"""
    from yixue.ziwei import palace_stem
    assert [palace_stem("甲", b) for b in (2, 11, 0, 1)] == ["丙", "乙", "丙", "丁"]
    assert [palace_stem("丙", b) for b in (2, 0, 1)] == ["庚", "庚", "辛"]
