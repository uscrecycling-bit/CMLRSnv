import json
from scripts.learn_karma import scan


def test_scan(tmp_path):
    books = tmp_path / "books"
    books.mkdir()
    (books / "a.md").write_text("# 演禽通纂\n## 起例\n演禽禽星起例\n", encoding="utf-8")
    (books / "index.json").write_text(json.dumps({
        "演禽通纂": {"file": "books/a.md", "license": "公有领域"},
        "三世书": {"file": "books/a.md", "license": "未知"},
        "地藏经": {"file": "books/a.md", "license": "公有领域"},
        "星学大成": {"file": "../private.md", "license": "公有领域"},
    }), encoding="utf-8")
    result = scan(tmp_path)
    assert len(result["scanned"]) == 1
    assert len(result["skipped"]) == 2
    assert result["candidate_count"] == 1
    assert result["candidates"][0]["topic"] == "演禽"
    assert result["candidates"][0]["line"] == 3
    assert result["promoted_rules"] == 0
    assert result["past_life_prediction"] is None
    assert result == scan(tmp_path)
