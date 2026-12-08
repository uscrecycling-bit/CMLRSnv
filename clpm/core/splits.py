"""分组与 train / dev / sealed 划分（设计第 7 节、P0-A）。

分组：同一个人的所有记录必须落在同一份里，否则就是泄漏。
- 八字：同一四柱（去空格）视为同一人；任铁樵同一组评语（group 字段）里的几个命例也并为一组
  （评语是共用的，拆开会让考试集看到训练集的评语）。
- 六爻：同一卦 + 同一问事视为同一例（目前无重复）。
- 梅花：每例一组。
划分：sha256(SALT + 组号) 取模 100：<60 train，<80 dev，其余 sealed。SALT 固定，
结果写进 datasets/splits-v1.json 冻结；测试会重算并比对，防止有人悄悄改划分。

旧的「单号发现 / 双号验证」被反复查看过，按设计降为开发参考，不再作为正式考试。
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SALT = "CLPM-split-v1"
SPLIT_FILE = ROOT / "datasets" / "splits-v1.json"
CUTS = (("train", 60), ("dev", 80), ("sealed", 100))


def _rows(path):
    p = ROOT / path
    if path.endswith(".jsonl"):
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    d = json.loads(p.read_text(encoding="utf-8"))
    return d if isinstance(d, list) else d.get("cases", [])


def bazi_key(s: str) -> str:
    return re.sub(r"\s", "", s)


class _DSU:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


def case_groups() -> dict:
    """返回 {case_id: group_id}。"""
    d = _DSU()
    members = {}
    for c in _rows("cases/bazi_cases.jsonl"):
        k = "bz:" + bazi_key(c["bazi"])
        d.union("case:" + c["id"], k)
        d.union(k, "rengroup:" + str(c["group"]))
        members["case:" + c["id"]] = c["id"]
    for c in _rows("cases/bazi_cases_inline.jsonl"):
        d.union("case:" + c["id"], "bz:" + bazi_key(c["bazi"]))
        members["case:" + c["id"]] = c["id"]
    # 只出现在标注文件里的八字（理论上没有，防御）
    for f in ("cases/bazi_wealth_labels.jsonl", "cases/bazi_yongshen_labels.jsonl", "cases/bazi_yun_labels.jsonl"):
        for c in _rows(f):
            d.union("case:" + c["id"], "bz:" + bazi_key(c["bazi"]))
            members.setdefault("case:" + c["id"], c["id"])
    for c in _rows("cases/liuyao_cases.jsonl"):
        d.union("case:" + c["id"], "ly:" + c["gua"] + "|" + c["question"])
        members["case:" + c["id"]] = c["id"]
    for c in _rows("cases/meihua_cases.json"):
        members["case:" + c["id"]] = c["id"]
        d.find("case:" + c["id"])
    # 组号 = 组内最小成员键的哈希（与遍历顺序无关）
    roots = {}
    for node in list(d.p):
        roots.setdefault(d.find(node), []).append(node)
    gid = {r: "G" + hashlib.sha1(min(ns).encode()).hexdigest()[:10] for r, ns in roots.items()}
    return {cid: gid[d.find(node)] for node, cid in members.items()}


def split_of(group_id: str) -> str:
    x = int(hashlib.sha256((SALT + group_id).encode()).hexdigest(), 16) % 100
    return next(name for name, cut in CUTS if x < cut)


def build() -> dict:
    g = case_groups()
    return {"version": "v1", "salt": SALT, "rule": "sha256(salt+group)%100：<60 train，<80 dev，其余 sealed",
            "cases": {cid: {"group": gid, "split": split_of(gid)} for cid, gid in sorted(g.items())}}


def load() -> dict:
    return json.loads(SPLIT_FILE.read_text(encoding="utf-8"))


def extend() -> list:
    """每周入库后调用：已划分的案例一律不动；新案例若和已有案例同组，跟随该组的划分，否则按哈希分。
    返回冲突列表（新链接把两个不同划分的老组连在一起——需要人工处理，不自动改）。"""
    old = load()
    cases = old["cases"]
    g = case_groups()
    by_group = {}
    for cid, gid in g.items():
        if cid in cases:
            by_group.setdefault(gid, set()).add(cases[cid]["split"])
    conflicts = [gid for gid, sp in by_group.items() if len(sp) > 1]
    added = 0
    for cid, gid in sorted(g.items()):
        if cid not in cases:
            sp = sorted(by_group.get(gid, {split_of(gid)}))[0]
            cases[cid] = {"group": gid, "split": sp}
            added += 1
    old["cases"] = dict(sorted(cases.items()))
    SPLIT_FILE.write_text(json.dumps(old, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"新增划分 {added} 例；冲突组 {len(conflicts)} 个")
    return conflicts


def write():
    SPLIT_FILE.parent.mkdir(exist_ok=True)
    SPLIT_FILE.write_text(json.dumps(build(), ensure_ascii=False, indent=0) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import sys
    if "--extend" in sys.argv:
        sys.exit(1 if extend() else 0)
    write()
    from collections import Counter
    s = load()["cases"]
    print(len(s), "例", len({v["group"] for v in s.values()}), "组", Counter(v["split"] for v in s.values()))
