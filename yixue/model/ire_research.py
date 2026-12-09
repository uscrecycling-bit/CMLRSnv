"""合并GPT与六亲古籍研究观点；不提供事实标签、不训练临床预测。"""
import json
from pathlib import Path
from .ire_judgment import fuse

ROOT = Path(__file__).resolve().parents[2]

def research(root=ROOT):
    gpt = json.loads((root/"knowledge/gpt_research/methods_v01.json").read_text(encoding="utf-8"))["records"]
    family = json.loads((root/"knowledge/family_classical_candidates.json").read_text(encoding="utf-8"))["rules"]
    rows = []
    for r in gpt:
        if r["status"] != "unverified_research" or r["training_label"] is not None:
            raise ValueError("GPT研究语料不能作为事实标签")
        rows.append(dict(topic=r["topic"], value=r["method"], source=r["origin"], kind="hypothesis",rule_id=r["id"],limit=r["limit"]))
    for r in family:
        if r["status"] != "research_candidate":
            raise ValueError("六亲规则状态不合规")
        rows.append(dict(topic=r["topic"],value=r["claim"],source=r["path"]+":"+str(r["lines"]),kind="interpretation",rule_id=r["id"]))
    return {"gpt_count":len(gpt),"family_count":len(family),"promoted_rules":0,"fusion":fuse(rows)}

if __name__ == "__main__":
    out=research()
    p=ROOT/"knowledge/ire_research_summary.json"
    p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"IRE: GPT {out['gpt_count']}、六亲 {out['family_count']}；晋升0")
