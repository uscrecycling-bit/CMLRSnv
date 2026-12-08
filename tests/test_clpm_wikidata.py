"""维基数据考试：离线测试（虚构人物、模拟接口，不联网）。"""
import io
import json
import random

from clpm.benchmarks import wikidata as W


def _fake(n=30, seed=3):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        y = rng.randint(1900, 1960)
        out.append({"birth": [y, rng.randint(1, 12), rng.randint(1, 28)], "gender": rng.choice("男女"),
                    "marry": [y + rng.randint(20, 40)], "death": y + rng.randint(50, 80)})
    return out


def test_pct():
    sc = {2000: 1.0, 2001: 3.0, 2002: 2.0}
    assert W.pct(sc, 2001) == 1.0 and W.pct(sc, 2001, -1) == 0.0 and W.pct(sc, 1999) is None


def test_random_people_show_no_signal():
    r = W.evaluate(_fake(), n_perm=200)
    for k in ("结婚年", "去世年"):
        assert r[k]["n"] == 30 and 0 <= r[k]["obs"] <= 1 and 0 < r[k]["p"] <= 1


def test_fetch_parses_sparql(monkeypatch):
    payload = {"results": {"bindings": [
        {"b": {"value": "+1920-05-06T00:00:00Z"}, "sex": {"value": "http://www.wikidata.org/entity/Q6581072"},
         "d": {"value": "+1990-01-01T00:00:00Z"}, "marr": {"value": "1945,1950,1700"}}]}}

    class R(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    monkeypatch.setattr(W.urllib.request, "urlopen", lambda req, timeout=0: R(json.dumps(payload).encode()))
    p = W.fetch(1)[0]
    assert p == {"birth": [1920, 5, 6], "gender": "女", "marry": [1945, 1950], "death": 1990}
