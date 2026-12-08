"""知识图谱雏形（设计 §4.1）：从现有资料生成节点和边，存 knowledge_graph/graph.json。

节点：干、支、五行、十神、星曜、格局、规则、来源。
边：生、克（五行）；属（干支→五行，星→五行）；合、冲、害、三合、三会（干支）；
    出处（规则 / 格局→来源）；判定（规则→格局）。
先用 JSON + mathematics.graph，够用了再考虑图数据库。
python -m knowledge_graph.build
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "knowledge_graph" / "graph.json"


def _j(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


def build() -> dict:
    nodes, edges = {}, []

    def node(nid, kind, **a):
        nodes.setdefault(nid, {"id": nid, "kind": kind, **a})

    def edge(a, b, kind, **a2):
        edges.append({"from": a, "to": b, "kind": kind, **a2})

    wx = _j("yixue/data/wuxing.json")
    for w in wx["order"]:
        node(f"五行:{w}", "五行")
    for a, b in wx["sheng"].items():
        edge(f"五行:{a}", f"五行:{b}", "生")
    for a, b in wx["ke"].items():
        edge(f"五行:{a}", f"五行:{b}", "克")

    gz = _j("yixue/data/ganzhi.json")
    for g in gz["tiangan"]:
        node(f"干:{g['name']}", "天干", 阴阳=g["yinyang"])
        edge(f"干:{g['name']}", f"五行:{g['wuxing']}", "属")
    for z in gz["dizhi"]:
        node(f"支:{z['name']}", "地支", 阴阳=z["yinyang"], 生肖=z["shengxiao"])
        edge(f"支:{z['name']}", f"五行:{z['wuxing']}", "属")
        for i, c in enumerate(z["canggan"]):
            edge(f"支:{z['name']}", f"干:{c}", "藏", 层=["本气", "中气", "余气"][i])
    for a, b, h in gz["tiangan_he"]:
        edge(f"干:{a}", f"干:{b}", "合", 化=h)
    for a, b in gz["tiangan_chong"]:
        edge(f"干:{a}", f"干:{b}", "冲")
    for a, b, h in gz["liuhe"]:
        edge(f"支:{a}", f"支:{b}", "六合", 化=h)
    for a, b in gz["liuchong"]:
        edge(f"支:{a}", f"支:{b}", "冲")
    for a, b in gz["liuhai"]:
        edge(f"支:{a}", f"支:{b}", "害")
    for kind, key in (("三合", "sanhe"), ("三会", "sanhui")):
        for *zs, w in gz[key]:
            gid = f"{kind}:{''.join(zs)}"
            node(gid, kind, 化=w)
            for z in zs:
                edge(f"支:{z}", gid, "成员")
            edge(gid, f"五行:{w}", "成局")

    for s in ["比肩", "劫财", "食神", "伤官", "偏财", "正财", "七杀", "正官", "偏印", "正印"]:
        node(f"十神:{s}", "十神")

    for s in _j("yixue/data/ziwei_stars.json")["main_stars"]:
        node(f"星:{s['name']}", "紫微星曜", 化气=s["huaqi"])
        if s.get("wuxing"):
            for w in s["wuxing"]:
                if f"五行:{w}" in nodes:
                    edge(f"星:{s['name']}", f"五行:{w}", "属")

    books = _j("books/index.json")
    books = books.get("books", books)

    def source(name):
        sid = f"来源:{name}"
        node(sid, "来源", 已入库=name in books)
        return sid

    for g in _j("knowledge/ziwei_geju.json")["geju"]:
        gid = f"格局:紫微:{g['名']}"
        node(gid, "格局", 体系="紫微", 类=g["类"])
        edge(gid, source("紫微斗数全书"), "出处", 位置=g["出处"])
    for r in _j("knowledge/rules/ziwei_geju_rules.json")["rules"]:
        rid = f"规则:{r['rule_id']}"
        node(rid, "规则", 体系="紫微", 状态=r["status"])
        edge(rid, source(r["source_id"]), "出处", 位置=r["locator"])
        edge(rid, f"格局:紫微:{r['conclusion']['格']}", "判定")
    for r in _j("yixue/model/rules_bazi.json")["rules"]:
        rid = f"规则:{r['id']}"
        node(rid, "规则", 体系="八字", 名=r["name"])
        for part in r["source"].split("；"):
            part = part.strip()
            if part.startswith("任铁樵"):
                book = "滴天髓阐微"                     # 任铁樵注即《滴天髓阐微》
            elif part.startswith("本库设定"):
                sid = "来源:本库设定"
                node(sid, "来源", 已入库=False, 非古籍=True, 说明="程序设定的参数，待学习层用数据校准")
                edge(rid, sid, "出处", 位置=part)
                continue
            else:
                book = part.split("·")[0].strip()
            if book:
                edge(rid, source(book), "出处", 位置=part)
    return {"nodes": sorted(nodes.values(), key=lambda n: n["id"]), "edges": edges}


def load_graph():
    from mathematics.graph import Graph
    d = json.loads(OUT.read_text(encoding="utf-8"))
    g = Graph()
    for e in d["edges"]:
        g.add_edge(e["from"], e["to"], e["kind"])
    return g, d


if __name__ == "__main__":
    d = build()
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    from collections import Counter
    print(len(d["nodes"]), "节点", len(d["edges"]), "边", dict(Counter(n["kind"] for n in d["nodes"])))
