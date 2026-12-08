"""自动入库：离线测试清洗、检查、投稿箱解析（不联网）。"""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("ingest", Path(__file__).resolve().parent.parent / "scripts/ingest.py")
ingest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ingest)


def test_html_to_text_strips_markup():
    h = '<h2>卷一<span class="mw-editsection">[编辑]</span></h2><p>乾為天<sup>[1]</sup></p><p>元亨利貞。</p>'
    t = ingest.html_to_text(h)
    assert "乾為天" in t and "元亨利貞" in t and "[1]" not in t and "编辑" not in t


def test_check_rejects_spam_short_and_duplicates():
    good = "天地之道" * 100
    ok, sha = ingest.check(good, "测试", {})
    assert ok
    assert not ingest.check("太短", "x", {})[0]
    assert not ingest.check(good + "请访问 www.example.com", "x", {})[0]
    assert not ingest.check(good, "x", {"旧书": {"sha1": sha}})[0]


def test_inbox_header(tmp_path):
    p = tmp_path / "a.txt"
    p.write_text("书名：柳庄相法\n门类：相法\n来源：维基文库\n正文第一行\n第二行", encoding="utf-8")
    meta, body = ingest.parse_inbox_file(p)
    assert meta == {"书名": "柳庄相法", "门类": "相法", "来源": "维基文库"}
    assert body.startswith("正文第一行")


def test_registry_valid():
    import json
    reg = json.loads((Path(__file__).resolve().parent.parent / "sources/sources.json").read_text(encoding="utf-8"))
    ids = [s["id"] for s in reg["sources"]]
    assert len(ids) == len(set(ids))
    for s in reg["sources"]:
        assert s["type"] in ingest.FETCH and s["license"] in reg["allowed_licenses"]


def test_safe_name_keeps_edition():
    assert ingest.safe_name("三命通会（四库本）") == "三命通会-四库本"
    assert ingest.safe_name("三命通会") == "三命通会"


def test_discover_filters_and_guesses():
    spec2 = importlib.util.spec_from_file_location("discover", Path(__file__).resolve().parent.parent / "scripts/discover.py")
    d = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(d)
    assert d.relevant("柳莊相法") and d.relevant("六壬大全") and not d.relevant("紅樓夢")
    assert d.guess_category("柳莊相法") == "相法" and d.guess_category("遁甲演義") == "奇门遁甲"
    assert d.guess_category("命理約言") == "八字"


def test_no_book_is_duplicated_and_dup_check():
    import glob
    from scripts.ingest import check, dup_ratio
    for f in glob.glob("books/*.md"):
        assert dup_ratio(open(f, encoding="utf-8").read()) <= 0.4, f
    text = "\n".join(f"第{i}句：这是一段足够长的古籍原文用来测试重复检查是否有效" for i in range(60))
    ok, why = check(text + "\n" + text, "测试", {})
    assert not ok and "重复" in why
