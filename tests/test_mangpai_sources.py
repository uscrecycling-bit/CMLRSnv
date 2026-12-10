"""盲派资料登记：结构完整、每条有网址，古籍锚点指向书库里真实存在的行。"""
import json


def test_registry_shape_and_anchors():
    d = json.load(open("knowledge/mangpai_sources.json", encoding="utf-8"))
    assert len(d["sources"]) >= 10 and all(s["url"].startswith("https://") and s["concepts"] for s in d["sources"])
    for a in d["classical_anchors"]:
        book, line = a["出处"].split("（")[0], int(a["出处"].split("第 ")[1].split(" 行")[0])
        lines = open(f"books/{book}.md", encoding="utf-8").read().split("\n")
        assert len(lines) >= line
    doc = open("docs/盲派理论汇编.md", encoding="utf-8").read()
    assert all(s["id"] in doc for s in d["sources"])


def test_no_conflict_markers_in_docs():
    import glob
    for f in glob.glob("docs/*.md"):
        t = open(f, encoding="utf-8").read()
        assert "\n<<<<<<< " not in t and "\n>>>>>>> " not in t, f
