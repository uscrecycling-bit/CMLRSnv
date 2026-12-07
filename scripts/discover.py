"""自动发现新书：扫描维基文库的术数相关分类、汉籍リポジトリ（Kanseki Repository）的书目，
把库里还没有的书登记进 sources/sources.json（status=待抓取），下一步由 ingest.py 自动入库。

规则：
- 只收公有领域古籍（维基文库）或 CC BY-SA 4.0（汉籍リポジトリ）。
- 书名要命中术数关键词，避免把无关的书收进来；可疑的标 check 待人工看。
- 每次最多登记 MAX_NEW 本，并写进 docs/入库记录.md。
用法：python scripts/discover.py（需要网络，GitHub Actions 上运行）
"""
import datetime as dt
import hashlib
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources/sources.json"
LOG = ROOT / "docs/入库记录.md"
UA = {"User-Agent": "CMLRS-discover/1.0 (https://github.com/uscrecycling-bit/CMLRSnv)"}
WS_API = "https://zh.wikisource.org/w/api.php"
MAX_NEW = 20
# 维基文库分类（名称不确定的也列上，查不到就跳过并记录）
WS_CATEGORIES = ["術數", "子部術數類", "四庫全書子部術數類", "相書", "命書", "命理", "堪輿", "風水", "占卜", "易類", "周易",
                 "數術", "相術", "星命", "擇日", "六壬", "奇門遁甲"]
# 汉籍リポジトリ要扫的部类前缀：术数、易类、道藏术数
KR_PREFIXES = ["KR3g", "KR1a", "KR5h", "KR5a"]
KEYWORDS = ["命", "相", "卜", "筮", "易", "卦", "占", "數", "数", "星", "宅", "葬", "龍", "龙", "風水", "风水", "堪輿", "堪舆",
            "遁甲", "六壬", "太乙", "斗數", "斗数", "子平", "三命", "神煞", "擇", "择", "曆", "历", "河洛", "皇極", "皇极",
            "陰陽", "阴阳", "五行", "八字", "神相", "麻衣", "柳莊", "柳庄", "梅花", "玉匣", "通書", "通书"]
CATEGORY_GUESS = [("八字", ["命", "子平", "三命", "八字", "五行"]), ("相法", ["相"]), ("风水", ["宅", "葬", "龍", "龙", "風水", "风水", "堪"]),
                  ("六爻", ["卜", "筮", "火珠"]), ("奇门遁甲", ["遁甲"]), ("大六壬", ["六壬"]), ("紫微", ["斗數", "斗数"]),
                  ("择日神煞", ["擇", "择", "曆", "历", "玉匣", "通書", "通书", "神煞"]), ("梅花", ["梅花", "皇極", "皇极"]),
                  ("易经", ["易", "卦", "河洛"])]


def _get(url, params=None):
    import os
    if params:
        url += "?" + urllib.parse.urlencode(params)
    headers = dict(UA)
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def relevant(title: str) -> bool:
    return any(k in title for k in KEYWORDS)


def guess_category(title: str) -> str:
    for cat, keys in CATEGORY_GUESS:
        if any(k in title for k in keys):
            return cat
    return "未分类"


def wikisource_candidates(log):
    out = []
    for cat in WS_CATEGORIES:
        try:
            d = _get(WS_API, {"action": "query", "list": "categorymembers", "cmtitle": f"Category:{cat}",
                              "cmnamespace": 0, "cmlimit": 500, "format": "json"})
            members = [m["title"] for m in d.get("query", {}).get("categorymembers", [])]
        except Exception as e:  # 网络问题：记下来
            log.append(f"- ⚠️ 维基文库分类「{cat}」读取失败：{str(e)[:80]}")
            continue
        if not members:
            continue
        log.append(f"- 维基文库分类「{cat}」：{len(members)} 条")
        for t in members:
            if "/" not in t and relevant(t):
                out.append(("wikisource", t))
    return out


def kanripo_candidates(log):
    out = []
    for pre in KR_PREFIXES:
        page = 1
        while page <= 5:
            try:
                d = _get("https://api.github.com/search/repositories",
                         {"q": f"{pre} in:name org:kanripo", "per_page": 100, "page": page})
            except Exception as e:
                log.append(f"- ⚠️ 汉籍リポジトリ {pre} 读取失败：{str(e)[:80]}")
                break
            items = d.get("items", [])
            for r in items:
                title = (r.get("description") or "").split("-")[0].strip()
                if title and relevant(title):
                    out.append(("kanripo", r["name"], title))
            if len(items) < 100:
                break
            page += 1
    return out


def main():
    reg = json.loads(SOURCES.read_text(encoding="utf-8"))
    have_titles = {s["title"] for s in reg["sources"]}
    have_repos = {s.get("repo") for s in reg["sources"]}
    have_search = {(s.get("pages") or {}).get("search") for s in reg["sources"]} | \
                  {(s.get("pages") or {}).get("prefix", "").rstrip("/") for s in reg["sources"]}
    # 书目里已有的书（含早期脚本直接导入、没登记在来源表的）：按来源编号和简体书名去重
    import re as _re
    idx = json.loads((ROOT / "books/index.json").read_text(encoding="utf-8"))
    for k, v in idx.items():
        have_repos.update(_re.findall(r"KR\d[a-z]\d{4}", v.get("source", "")))
        have_titles.add(k.split("（")[0])
    try:
        import opencc
        to_s = opencc.OpenCC("t2s").convert
    except Exception:
        to_s = lambda x: x
    log, new = [], []
    for kind, *rest in wikisource_candidates(log) + kanripo_candidates(log):
        if len(new) >= MAX_NEW:
            break
        if kind == "wikisource":
            t = rest[0]
            if t in have_titles or t in have_search or to_s(t) in have_titles:
                continue
            new.append({"id": "ws_" + hashlib.sha1(t.encode()).hexdigest()[:8], "title": t, "category": guess_category(t), "author": "",
                        "type": "wikisource", "pages": {"search": t}, "license": "公有领域", "status": "待抓取",
                        "found_by": "discover", "check": "自动发现，入库后核对内容与门类"})
            have_search.add(t)
        else:
            rid, t = rest
            if rid in have_repos or to_s(t) in have_titles:
                continue
            new.append({"id": rid.lower(), "title": t, "category": guess_category(t), "author": "", "type": "kanripo",
                        "repo": rid, "license": "CC BY-SA 4.0", "status": "待抓取", "found_by": "discover",
                        "check": "自动发现，入库后核对内容与门类"})
            have_repos.add(rid)
    reg["sources"] += new
    SOURCES.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lines = [f"- 🔎 新发现 {len(new)} 本：" + "、".join(f"《{s['title']}》（{s['category']}）" for s in new)] if new else ["- 🔎 没有发现新书"]
    old = LOG.read_text(encoding="utf-8") if LOG.exists() else "# 入库记录（新的在上）\n"
    head, _, rest = old.partition("\n")
    LOG.write_text(head + "\n\n" + f"## {dt.datetime.now():%Y-%m-%d %H:%M} 自动发现\n" + "\n".join(lines + log) + "\n" + rest,
                   encoding="utf-8")
    print("\n".join(lines + log))
    return 0


if __name__ == "__main__":
    sys.exit(main())
