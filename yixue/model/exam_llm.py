"""大模型答算命师大赛题（MingLi-Bench 全部 160 题）：看我们的排盘到底有没有帮助。

同一道题问三次（同一个大模型，温度 0）：
- 只给生日：题目原文的出生资料，不给排盘；
- 给排盘：出生资料 + 本系统排盘（四柱、神煞、大运、流年表）+ 模型判断（强弱、格局、用神）；
- 打乱排盘（对照）：出生年不变，月日时换成另一个命例的，再排盘给它。
「给排盘」明显好过「打乱排盘」，才说明排盘里的信息真有用；只好过「只给生日」，可能只是多给了字。

数据：运行时下载 MingLi-Bench（见 exam_mingli.py），不入仓库。
密钥：只从环境变量读（GitHub Secrets：ANTHROPIC_API_KEY / DEEPSEEK_API_KEY / OPENAI_API_KEY），不打印、不写文件。
答案缓存在 .cache/llm_answers.jsonl（已 gitignore），断了可以续跑。

用法：python -m yixue.model.exam_llm --provider anthropic --model claude-sonnet-5-5 [--limit 160]
      → docs/模型成绩单-大模型答题.md
"""
import argparse
import json
import math
import os
import random
import re
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

from .. import bazi as B
from . import bazi_model as M
from . import exam_mingli as EM

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".cache" / "llm_answers.jsonl"
CONDS = ["只给生日", "给排盘", "打乱排盘"]
SYSTEM = ("你是精通子平八字的命理师。根据所给资料回答一道四选一题。"
          "可以先简短推理（不超过 200 字），最后一行只写「答案：X」，X 是 A、B、C、D 之一。")


def chart_text(birth, gender):
    b = B.paipan(*birth, gender=gender)
    pred = M.predict_birth(*birth, gender=gender)
    return B.report(b) + "\n\n## 本系统模型判断\n" + pred.explain()


def build_prompt(q, cond, birth, gender):
    bi = q["birth_info"]
    if cond == "只给生日":
        head = f"出生资料：{bi['raw']}"
    else:
        y, m, d, h, mi = birth
        head = (f"出生资料：{gender}命，公历 {y}年{m}月{d}日 {h}:{mi:02d}，出生地 {bi.get('location', '')}\n\n"
                + chart_text(birth, gender))
    opts = "\n".join(f"{o['letter']}. {o['text']}" for o in q["options"])
    return f"{head}\n\n题目：{q['question']}\n{opts}"


def parse_answer(text):
    m = re.findall(r"答案[:：]\s*([A-Da-d])", text or "")
    if m:
        return m[-1].upper()
    m = re.findall(r"\b([A-D])\b", text or "")
    return m[-1] if m else None


def _post(url, headers, body, tries=4):
    data = json.dumps(body).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"content-type": "application/json", **headers})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read())
        except Exception as e:                       # 不打印请求头（含密钥）
            if i == tries - 1:
                raise RuntimeError(f"请求失败：{type(e).__name__}") from None
            time.sleep(5 * (i + 1))


def ask(provider, model, prompt):
    if provider == "anthropic":
        r = _post("https://api.anthropic.com/v1/messages",
                  {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
                  {"model": model, "max_tokens": 600, "temperature": 0, "system": SYSTEM,
                   "messages": [{"role": "user", "content": prompt}]})
        return "".join(c.get("text", "") for c in r.get("content", []))
    url, key = {"deepseek": ("https://api.deepseek.com/chat/completions", "DEEPSEEK_API_KEY"),
                "openai": ("https://api.openai.com/v1/chat/completions", "OPENAI_API_KEY")}[provider]
    body = {"model": model, "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]}
    if provider == "openai":
        # 新一代 GPT（推理模型）不接受 temperature，且用 max_completion_tokens（含推理用量，要留足）
        body["max_completion_tokens"] = 8000
    else:
        body.update(temperature=0, max_tokens=600)
    r = _post(url, {"authorization": "Bearer " + os.environ[key]}, body)
    return r["choices"][0]["message"]["content"]


def shuffled_births(qs, seed=13):
    real = {}
    for q in qs:
        real.setdefault(q["case_id"], (EM._birth(q), q["birth_info"]["gender"]))
    ids = list(real)
    perm = ids[:]
    rng = random.Random(seed)
    while any(a == b for a, b in zip(ids, perm)):    # 不许换到自己
        rng.shuffle(perm)
    return real, {i: ((real[i][0][0],) + real[j][0][1:], real[i][1]) for i, j in zip(ids, perm)}


def load_cache():
    out = {}
    if CACHE.exists():
        for line in CACHE.read_text(encoding="utf-8").splitlines():
            o = json.loads(line)
            out[(o["model"], o["cond"], o["id"])] = o["pick"]
    return out


def run(provider, model, limit=None, asker=None):
    asker = asker or (lambda p: ask(provider, model, p))
    qs = EM.load_data()[:limit] if limit else EM.load_data()
    real, shuf = shuffled_births(qs)
    cache = load_cache()
    CACHE.parent.mkdir(exist_ok=True)
    picks = defaultdict(dict)
    with CACHE.open("a", encoding="utf-8") as f:
        for q in qs:
            for cond in CONDS:
                key = (model, cond, q["id"])
                if key not in cache:
                    birth, g = (shuf if cond == "打乱排盘" else real)[q["case_id"]]
                    pick = parse_answer(asker(build_prompt(q, cond, birth, g)))
                    cache[key] = pick
                    f.write(json.dumps({"model": model, "cond": cond, "id": q["id"], "pick": pick},
                                       ensure_ascii=False) + "\n")
                    f.flush()
                picks[cond][q["id"]] = cache[key]
    return qs, picks


def sign_test(a, b):
    """配对比较：a 对 b 错的题数 vs a 错 b 对的题数，单边精确二项检验 p。"""
    n, k = a + b, a
    if n == 0:
        return 1.0
    return sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n


def summarize(qs, picks):
    ok = {c: {q["id"]: picks[c].get(q["id"]) == q["answer"] for q in qs} for c in CONDS}
    res = {"n": len(qs), "acc": {c: sum(ok[c].values()) / len(qs) for c in CONDS}, "cat": {}}
    cats = defaultdict(list)
    for q in qs:
        cats[q["category"]].append(q["id"])
    for cat, ids in sorted(cats.items(), key=lambda x: -len(x[1])):
        res["cat"][cat] = (len(ids), {c: sum(ok[c][i] for i in ids) for c in CONDS})
    for x, y in (("给排盘", "打乱排盘"), ("给排盘", "只给生日")):
        a = sum(ok[x][i] and not ok[y][i] for i in ok[x])
        b = sum(ok[y][i] and not ok[x][i] for i in ok[x])
        res[f"{x}对{y}"] = (a, b, sign_test(a, b))
    return res


def write(res, provider, model):
    L = ["# 模型成绩单 · 大模型答算命师大赛题", "",
         f"由 `python -m yixue.model.exam_llm` 生成。大模型：{provider} / {model}（能设温度的设为 0）。"
         f"题目：MingLi-Bench {res['n']} 题，四选一，瞎猜 = 25%。", "",
         "| 条件 | 正确率 |", "|---|---|"]
    for c in CONDS:
        L.append(f"| {c} | {res['acc'][c]:.1%} |")
    L += ["", "| 配对比较 | 前者对后者错 | 前者错后者对 | 单边 p |", "|---|---|---|---|"]
    for k in ("给排盘对打乱排盘", "给排盘对只给生日"):
        a, b, p = res[k]
        L.append(f"| {k} | {a} | {b} | {p:.3f} |")
    L += ["", "## 分类", "", "| 类别 | 题数 | " + " | ".join(CONDS) + " |", "|---" * (len(CONDS) + 2) + "|"]
    for cat, (n, d) in res["cat"].items():
        L.append(f"| {cat} | {n} | " + " | ".join(str(d[c]) for c in CONDS) + " |")
    L += ["", "判读：「给排盘」要明显好过「打乱排盘」（p < 0.05）才说明排盘信息有用。",
          "比赛题已公开在网上，大模型可能见过；但三个条件题目相同，见过的影响三者一样，配对比较仍然有效。"]
    (ROOT / "docs/模型成绩单-大模型答题.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="anthropic", choices=["anthropic", "deepseek", "openai"])
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()
    qs, picks = run(a.provider, a.model, a.limit)
    res = summarize(qs, picks)
    write(res, a.provider, a.model)
    print(json.dumps({k: v for k, v in res.items() if k != "cat"}, ensure_ascii=False))
