"""只用虚构的 SPARQL 结果测试（不联网，不含真人）。"""
from yixue.model import exam_wikidata as W

M, F = W.MALE, W.FEMALE


def b(pid, dob, g, start):
    return {"p": {"value": pid}, "dob": {"value": dob + "T00:00:00Z"}, "g": {"value": g},
            "start": {"value": start + "-01-01T00:00:00Z"}}


def test_parse_merges_marriages_and_filters_ages():
    rows = [b("x1", "1950-03-04", M, "1975"), b("x1", "1950-03-04", M, "1990"),
            b("x2", "1960-07-08", F, "1965"),          # 5 岁结婚：不合理，去掉
            b("x3", "1970-13-01", F, "1995"),          # 月份坏：去掉
            b("x4", "1980-01-02", "Q-other", "2005")]  # 性别不是男女：去掉
    ps = W.parse(rows)
    assert len(ps) == 1 and ps[0]["marry"] == [1975, 1990] and ps[0]["gender"] == "男"
    assert ps[0]["birth"] == (1950, 3, 4, 12, 0) and "p" not in ps[0]


def test_run_small_synthetic():
    ps = W.parse([b(f"v{i}", f"{1950 + i}-{1 + i % 12:02d}-{1 + i % 27:02d}", M if i % 2 else F, str(1975 + i))
                  for i in range(6)])
    r = W.run(ps, n_shuffle=3, workers=1)
    assert r["people"] == 6 and r["n"] == 6 and 0 <= r["obs"] <= 1 and r["shuffles"] == 3
    assert set(r["by_gender"]) == {"男", "女"} and r["lift"]
