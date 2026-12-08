"""CMLRS 自动入库。

两条通道：
1. sources/sources.json 里 status=待抓取 的来源（维基文库、Kanseki Repository）→ 下载、清洗、入库；
2. inbox/ 里用户上传的 .txt / .md → 检查、入库。

入库后更新 books/index.json，记录写进 docs/入库记录.md。
用法：python scripts/ingest.py [--only-inbox] [--limit N]
需要网络（GitHub Actions 上运行）；opencc 可选，用来生成简体检索文本。
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOKS = ROOT / "books"
INBOX = ROOT / "inbox"
SOURCES = ROOT / "sources/sources.json"
LOG = ROOT / "docs/入库记录.md"
UA = {"User-Agent": "CMLRS-ingest/1.0 (https://github.com/uscrecycling-bit/CMLRSnv)"}
WS_API = "https://zh.wikisource.org/w/api.php"
SPAM = re.compile(r"https?://|www\.|微信|公众号|QQ群|Z-Library|Telegram|下载地址|加群|扫码", re.I)
MIN_CHARS = 300


# ---------- 清洗与检查 ----------
class _Text(HTMLParser):
    SKIP = {"script", "style", "sup", "table", "noscript"}

    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class") or ""
        if tag in self.SKIP or "mw-editsection" in cls or "noprint" in cls or "ws-noexport" in cls:
            self.skip += 1
        elif tag in ("p", "br", "div", "li", "dd", "dt"):
            self.out.append("\n")
        elif tag in ("h2", "h3", "h4"):
            self.out.append("\n\n## ")

    def handle_endtag(self, tag):
        if self.skip and (tag in self.SKIP or tag in ("span", "div")):
            self.skip -= 1
        elif tag in ("h2", "h3", "h4", "p"):
            self.out.append("\n")

    def handle_data(self, d):
        if not self.skip:
            self.out.append(d)


def html_to_text(s: str) -> str:
    p = _Text()
    p.feed(s)
    t = html.unescape("".join(p.out))
    t = re.sub(r"\[编辑\]|\[編輯\]", "", t)
    t = re.sub(r"[ \t　]+\n", "\n", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


_GZ = "(?:[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])"
MODERN = re.compile(
    r"(?m)^(?:若思按|又以任铁樵氏的学力|又以任鐵樵氏的學力).*\n?"          # 现代按语
    r"|(?:^" + _GZ + r"+[ \t]*\n\s*)*^[^\n]*（新增）[ \t]*\n?")          # 现代新增的命例（连同它的四柱大运）


def strip_modern(text: str) -> str:
    """去掉混进古籍的现代按语（若思按、新增段），只留原文。"""
    return MODERN.sub("", text)


def dup_ratio(text: str) -> float:
    """长句（>20 字）里重复出现的比例。整本抓两遍时约 50%。"""
    from collections import Counter
    lines = [x.strip() for x in text.splitlines() if len(x.strip()) > 20]
    if len(lines) < 50:
        return 0.0
    c = Counter(lines)
    return sum(v - 1 for v in c.values() if v > 1) / len(lines)


def check(text: str, title: str, index: dict):
    """返回 (是否通过, 原因)。"""
    body = re.sub(r"\s", "", text)
    if len(body) < MIN_CHARS:
        return False, f"太短（{len(body)} 字）"
    if SPAM.search(text):
        return False, f"有广告或网址：{SPAM.search(text).group(0)}"
    dup = dup_ratio(text)
    if dup > 0.4:
        return False, f"内容重复（{dup:.0%} 的长句出现不止一次，可能抓了两遍）"
    h = hashlib.sha1(body.encode()).hexdigest()
    for k, v in index.items():
        if v.get("sha1") == h:
            return False, f"和已收录的《{k}》重复"
    return True, h


def simplify(text: str) -> str:
    try:
        import opencc
        return opencc.OpenCC("t2s").convert(text)
    except Exception:
        return text


# ---------- 下载 ----------
def _get(url, params=None):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    headers = dict(UA)
    import os
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"   # 提高 GitHub 接口次数上限（令牌只在 Actions 里）
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        return r.read().decode("utf-8")


def ws_pages(spec) -> list:
    if "list" in spec:
        return spec["list"]
    if "prefix" in spec:
        out, cont = [], {}
        while True:
            q = {"action": "query", "list": "allpages", "apprefix": spec["prefix"], "apnamespace": 0,
                 "aplimit": 500, "format": "json", **cont}
            d = json.loads(_get(WS_API, q))
            out += [p["title"] for p in d["query"]["allpages"]]
            if "continue" not in d:
                break
            cont = d["continue"]
        base = spec["prefix"].rstrip("/")
        return [base] + out if not out else out
    if "search" in spec:
        q = {"action": "query", "list": "search", "srsearch": f'intitle:"{spec["search"]}"', "srlimit": 20, "format": "json"}
        hits = [h["title"] for h in json.loads(_get(WS_API, q))["query"]["search"]]
        exact = [h for h in hits if h == spec["search"] or h.startswith(spec["search"] + "/")]
        if not exact:
            return []
        return ws_pages({"prefix": spec["search"] + "/"}) if any("/" in h for h in exact) else [exact[0]]
    return []


def ws_fetch(title: str) -> str:
    d = json.loads(_get(WS_API, {"action": "parse", "page": title, "prop": "text", "format": "json",
                                 "redirects": 1, "disableeditsection": 1}))
    if "error" in d:
        raise RuntimeError(d["error"].get("info", "error"))
    return html_to_text(d["parse"]["text"]["*"])


def fetch_wikisource(src) -> str:
    pages = ws_pages(src["pages"])
    if not pages:
        raise RuntimeError("维基文库找不到这本书")
    parts = []
    for t in pages[:200]:
        txt = ws_fetch(t)
        if txt:
            parts.append(f"## {t.split('/')[-1]}\n\n{txt}")
    return "\n\n".join(parts)


def fetch_kanripo(src) -> str:
    rid = src["repo"]
    api = f"https://api.github.com/repos/kanripo/{rid}/contents"
    files = sorted(f["name"] for f in json.loads(_get(api)) if f["name"].endswith(".txt"))
    parts = []
    for name in files:
        t = _get(f"https://raw.githubusercontent.com/kanripo/{rid}/master/{name}")
        juan = re.search(r"(?m)^#\+PROPERTY: JUAN\s+(\S+)", t)
        has_heads = re.search(r"(?m)^\*+\s", t)
        t = re.sub(r"(?m)^#.*\n?", "", t)
        if juan and not has_heads:          # 四库本多半没有 * 标题：用卷次当章节
            j = juan.group(1)
            t = f"* {j if j.startswith('卷') else '卷' + j}\n" + t
        t = re.sub(r"<pb:[^>]*>", "", t).replace("¶", "")
        t = re.sub(r"(?m)^\*+\s*", "## ", t)
        parts.append(re.sub(r"\n{3,}", "\n\n", t).strip())
    return "\n\n".join(parts)


FETCH = {"wikisource": fetch_wikisource, "kanripo": fetch_kanripo}


# ---------- 写入 ----------
def safe_name(title: str) -> str:
    """《三命通会（四库本）》→ 三命通会-四库本：括号里的版本名保留，避免覆盖同名的另一个版本。"""
    t = re.sub(r"[（(]([^）)]*)[）)]", r"-\1", title)
    return re.sub(r"[^\w一-鿿-]+", "", t).strip("-") or "untitled"


def write_book(title, category, author, origin, license_, text, index, sha1):
    name = safe_name(title)
    hdr = (f"# {title}\n\n> 门类：{category}　作者：{author or '不详'}　许可：{license_}\n"
           f"> 来源：{origin}\n> 入库：{dt.date.today()} 自动入库（scripts/ingest.py），可能有录入错字，引用前对照原书。\n\n")
    (BOOKS / f"{name}.md").write_text(hdr + text + "\n", encoding="utf-8")
    simp = simplify(text)
    if simp != text:
        (BOOKS / "简体检索").mkdir(exist_ok=True)
        (BOOKS / "简体检索" / f"{name}.md").write_text(hdr + simp + "\n", encoding="utf-8")
    index[title] = {"file": f"books/{name}.md", "category": category, "author": author, "license": license_,
                    "source": origin, "chars": len(re.sub(r"\s", "", text)), "sha1": sha1,
                    "added": str(dt.date.today())}


def log(lines):
    LOG.parent.mkdir(exist_ok=True)
    old = LOG.read_text(encoding="utf-8") if LOG.exists() else "# 入库记录（新的在上）\n"
    head, _, rest = old.partition("\n")
    LOG.write_text(head + "\n\n" + f"## {dt.datetime.now():%Y-%m-%d %H:%M} 自动入库\n" + "\n".join(lines) + "\n" + rest,
                   encoding="utf-8")


def parse_inbox_file(p: Path):
    raw = p.read_text(encoding="utf-8", errors="replace")
    meta = {}
    lines = raw.splitlines()
    body_start = 0
    for i, l in enumerate(lines[:6]):
        m = re.match(r"\s*(书名|門類|门类|来源|來源|作者|许可)\s*[：:]\s*(.+)", l)
        if m:
            meta[m.group(1).replace("門類", "门类").replace("來源", "来源")] = m.group(2).strip()
            body_start = i + 1
    return meta, "\n".join(lines[body_start:]).strip()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--only-inbox", action="store_true")
    ap.add_argument("--limit", type=int, default=30, help="每次最多抓几本（别给维基文库太大压力）")
    a = ap.parse_args(argv)
    idx_path = BOOKS / "index.json"
    index = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {}
    report, changed = [], False

    # 通道一：投稿箱
    for p in sorted(INBOX.glob("*")):
        if p.suffix.lower() not in (".txt", ".md") or p.name == "README.md":
            continue
        meta, text = parse_inbox_file(p)
        text = strip_modern(text)
        title = meta.get("书名") or p.stem
        ok, why = check(text, title, index)
        if ok:
            write_book(title, meta.get("门类", "未分类"), meta.get("作者", ""), meta.get("来源", "用户上传"),
                       meta.get("许可", "用户声明"), text, index, why)
            p.unlink()
            report.append(f"- ✅ 投稿箱《{title}》入库")
        else:
            (INBOX / "rejected").mkdir(exist_ok=True)
            p.rename(INBOX / "rejected" / p.name)
            report.append(f"- ❌ 投稿箱《{title}》未入库：{why}")
        changed = True

    # 通道二：来源登记表
    if not a.only_inbox:
        reg = json.loads(SOURCES.read_text(encoding="utf-8"))
        todo = [s for s in reg["sources"] if s["status"] == "待抓取"][: a.limit]
        for s in todo:
            if s["license"] not in reg["allowed_licenses"]:
                s["status"] = "许可不符"
                report.append(f"- ⛔ 《{s['title']}》许可不符，跳过")
                continue
            try:
                text = strip_modern(FETCH[s["type"]](s))
                ok, why = check(text, s["title"], index)
            except Exception as e:  # 网络或页面问题：记下来，下次再试；失败两次转「待找来源」
                s["last_error"] = str(e)[:200]
                s["attempts"] = s.get("attempts", 0) + 1
                if s["attempts"] >= 2:
                    s["status"] = "待找来源"
                report.append(f"- ⚠️ 《{s['title']}》抓取失败（第 {s['attempts']} 次）：{str(e)[:120]}")
                changed = True
                continue
            origin = (f"维基文库（zh.wikisource.org）" if s["type"] == "wikisource"
                      else f"Kanseki Repository github.com/kanripo/{s.get('repo')}")
            if ok:
                write_book(s["title"], s["category"], s.get("author", ""), origin, s["license"], text, index, why)
                s["status"] = "已入库"
                s["added"] = str(dt.date.today())
                report.append(f"- ✅ 《{s['title']}》入库，{index[s['title']]['chars']} 字"
                              + (f"（待人工核对：{s['check']}）" if s.get("check") else ""))
            else:
                s["status"] = "未通过检查"
                s["last_error"] = why
                report.append(f"- ❌ 《{s['title']}》未入库：{why}")
            changed = True
        SOURCES.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    if changed:
        idx_path.write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        log(report)
    print("\n".join(report) or "没有新资料")
    return 0


if __name__ == "__main__":
    sys.exit(main())
