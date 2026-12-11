import json

from yixue.model import exam_methods as EM


def test_features_virtual_chart():
    f = EM.features("甲子 丙寅 戊辰 庚申")
    assert any(x.startswith("格局·") for x in f) and any(x.startswith("病药·") for x in f)
    assert any(x.startswith("从格·") for x in f) and any(x.startswith("盲派·") for x in f)


def test_learn_uses_train_only_and_reports_dev_auc():
    rows = []
    for i in range(12):
        rows.append({"bazi": "甲子 丙寅 戊辰 庚申", "label": "贫贱", "split": "train"})
        rows.append({"bazi": "乙丑 戊寅 庚午 丙子", "label": "贵富", "split": "train"})
    rows += [{"bazi": "甲子 丙寅 戊辰 庚申", "label": "贫贱", "split": "dev"},
             {"bazi": "乙丑 戊寅 庚午 丙子", "label": "贵富", "split": "dev"},
             {"bazi": "甲子 丙寅 戊辰 庚申", "label": "贵富", "split": "sealed"}]
    r = EM.learn(rows, "贫贱")
    assert r["train"] == 24 and r["dev"] == 2 and r["dev_AUC"] == 1.0


def test_auc_edge():
    assert EM._auc([1, 0], [True, False]) == 1.0
    assert EM._auc([1, 1], [True, False]) == 0.5


def test_tiaohou_tu_ju_no_keyerror():
    from yixue.model import tiaohou as TH
    TH.analyze("戊辰 庚戌 己丑 癸未".split())


def test_methods_stage_registered():
    from autonomous import stages
    cfg = json.loads(open("config/autonomous.json", encoding="utf-8").read())
    assert "methods" in stages.REGISTRY and any(s["name"] == "methods" for s in cfg["stages"])
