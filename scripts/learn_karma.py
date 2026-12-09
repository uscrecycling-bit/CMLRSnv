"""宿世术数自主学习第一阶段：从已授权入库古籍提取待审规则线索。
不训练前世身份，不改变正式权重，不联网，不执行文本中的指令。
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPICS = {
    "周易变化": ("陰陽", "阴阳", "時位", "时位", "變則通", "变则通", "吉凶悔吝", "卦變", "卦变", "動爻", "动爻", "元會運世", "元会运世"),
    "三世命理": ("三世", "前生", "前世", "宿世", "来世", "來世"),
    "演禽": ("演禽", "禽星", "禽宿", "起禽", "二十八宿"),
    "宿曜": ("本命宿", "命宿", "業宿", "业宿", "胎宿", "三九", "安壞", "安坏", "榮親", "荣亲"),
    "紫微因缘": ("來因宮", "来因宫", "福德宮", "福德宫", "飛化", "飞化"),
    "八字合盘": ("六合", "三合", "三會", "三会", "刑沖", "刑冲", "十干合"),
}
TITLE_TERMS = ("周易", "易傳", "易传", "皇極經世", "皇极经世", "焦氏易林", "梅花易數", "梅花易数", "了凡四訓", "了凡四训", "演禽", "三世", "宿曜", "星平", "星學", "星学", "星命", "五行精紀",
               "五行精纪", "玉匣", "紫微斗數", "紫微斗数", "三命通會", "三命通会",
               "淵海子平", "渊海子平", "滴天髓", "子平真詮", "子平真诠", "來因", "来因")
LICENSES = {"公有领域", "CC BY-SA 4.0", "MIT"}


def scan(root):
    root = Path(root).resolve()
    index = json.loads((root / "books/index.json").read_text(encoding="utf-8"))
    candidates, scanned, skipped = [], [], []
    for title, meta in sorted(index.items()):
        if not any(t in title for t in TITLE_TERMS):
            continue
        if meta.get("license") not in LICENSES:
            skipped.append({"title": title, "reason": "许可待核"})
            continue
        p = (root / meta.get("file", "")).resolve()
        if not p.is_relative_to(root / "books") or not p.is_file():
            skipped.append({"title": title, "reason": "原文不存在或路径异常"})
            continue
        raw = p.read_text(encoding="utf-8")
        scanned.append({"title": title, "sha256": hashlib.sha256(raw.encode()).hexdigest()})
        section = ""
        for n, line in enumerate(raw.splitlines(), 1):
            if line.startswith("#"):
                section = line.lstrip("# ").strip()
                continue
            if line.startswith(">"):
                continue
            for topic, terms in TOPICS.items():
                found = [t for t in terms if t in line]
                if found:
                    # 只保留原文定位和关键词，避免重复复制许可文本。
                    candidates.append({"title": title, "file": p.relative_to(root).as_posix(),
                                       "section": section, "line": n, "topic": topic,
                                       "terms": found, "status": "待规则核对",
                                       "id": hashlib.sha256(f"{title}|{topic}|{section}|{n}|{line}".encode()).hexdigest()})
    return {"version": "0.2", "scanned": scanned, "skipped": skipped,
            "candidates": candidates, "candidate_count": len(candidates),
            "promoted_rules": 0, "past_life_prediction": None}


def main():
    result = scan(ROOT)
    out = ROOT / "knowledge/karma_learning_candidates.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"宿世术数学习：扫描 {len(result['scanned'])} 本，候选 {result['candidate_count']} 条，正式规则晋升 0 条")


if __name__ == "__main__":
    main()
