from autonomous import evolution as E
from contextlib import nullcontext

def test_coverage():
    c = E.coverage()
    assert set(c["candidate_enabled"]) == {"bazi_yun","bazi_yongshen"}
    assert "dre" in c["not_enabled"]
    assert not set(c["candidate_enabled"]) & set(c["not_enabled"])

def test_empty_and_timeout(monkeypatch):
    monkeypatch.setattr(E,"parameters",lambda p: nullcontext())
    assert E.select_candidate("bazi_yun",[],[1],bool,bool,10,lambda:0) is None
    assert E.select_candidate("bazi_yun",[1],[1],bool,bool,10,lambda:10) is None

def test_train_select_dev_evaluate(monkeypatch):
    state = {}
    from contextlib import contextmanager
    @contextmanager
    def param(p):
        state.update(p)
        try: yield
        finally: state.clear()
    monkeypatch.setattr(E,"parameters",param)
    monkeypatch.setattr(E,"grid",lambda: iter([{"v":0},{"v":1}]))
    calls=[]
    def raw(r):
        calls.append(r)
        return state["v"] == r[1]
    result=E.select_candidate("bazi_yongshen",[("train",1)],[("dev",0)],
                              lambda r: True,raw,10,lambda:0)
    assert result["params"] == {"v":1}
    assert result["train_acc"] == 1 and result["dev_acc"] == 0
    assert calls == [("train",1),("train",1),("dev",0)]
