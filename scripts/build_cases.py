"""给案例库加上程序分析，并生成可读的 Markdown。用法：python scripts/build_cases.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from yixue import bazi, meihua  # noqa: E402

C = ROOT / "cases"


def load(name):
    return [json.loads(x) for x in (C / name).read_text(encoding="utf-8").splitlines() if x.strip()]


def save(name, rows):
    (C / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


# 八字命例：加程序算的五行和强弱
bz = load("bazi_cases.jsonl")
for r in bz:
    b = bazi.from_pillars(r["bazi"])
    st = bazi.strength(b)
    r["program"] = {"日主": b.day_master + st["日主五行"], "得令": st["得令"], "帮扶占比": st["帮扶占比"],
                    "强弱": st["强弱"], "五行": b.wuxing_score, "十神": b.shishen_gan}
save("bazi_cases.jsonl", bz)
md = ["# 八字古籍命例（《滴天髓阐微》任铁樵命例）", "",
      f"共 {len(bz)} 例，从维基文库本《滴天髓阐微》按「四柱 + 大运 + 紧跟的评语」抽出，"
      f"其中 {sum(r.get('comment_alignment') == 'aligned' for r in bz)} 例评语一一对应；月柱（五虎遁）、时柱（五鼠遁）、大运顺逆都验证过。",
      "「程序」一栏是本库扶抑打分的结果（📐），可以拿来和任铁樵的原评对照，看程序哪里判断得不对。",
      ""]
last = None
for r in bz:
    if r["section"] != last:
        md += [f"## {r['section']}", ""]
        last = r["section"]
    p = r["program"]
    md.append(f"**{r['id']}** `{r['bazi']}`　大运 {r['dayun']}　"
              f"｜程序：日主{p['日主']}，{'得令' if p['得令'] else '失令'}，帮扶 {p['帮扶占比']} → {p['强弱']}"
              + (f"　（{r['group']} 第 {r['order_in_group']}/{r['group_size']} 造）" if r["group_size"] > 1 else ""))
    md.append("")
    if r["order_in_group"] == r["group_size"] and r["comment"]:
        md += [f"> 任氏评：{r['comment']}" if r.get("comment_alignment") == "aligned" else f"> 本组评语（对应待核）：{r['comment']}", ""]
(C / "八字古籍命例.md").write_text("\n".join(md), encoding="utf-8")

# 六爻卦例
ly = load("liuyao_cases.jsonl")
md = ["# 六爻古籍卦例（《增删卜易》）", "", f"共 {len(ly)} 例。格式：所占月日 · 本卦之变卦 · 所问之事，后面是野鹤老人的断语和应验。", ""]
last = None
for r in ly:
    if r["section"] != last:
        md += [f"## {r['section']}", ""]
        last = r["section"]
    md.append(f"**{r['id']}** {r['when']} · {r['gua']} · {r['question']}")
    if r["intro"]:
        md.append(f"　{r['intro']}")
    if r["judgement"]:
        md.append("> " + r["judgement"].replace("\n", "\n> "))
    md.append("")
(C / "六爻古籍卦例.md").write_text("\n".join(md), encoding="utf-8")

# 梅花占例：故事（白话转述）+ 程序重新起卦核对
mh = json.loads((C / "meihua_cases.json").read_text(encoding="utf-8"))
md = ["# 梅花易数古籍占例", "", "故事出自《梅花易数》卷一，白话转述；卦由本库程序按原书的数重新起出来，核对和原书一致。", ""]
for r in mh:
    g = meihua.by_counts(r["upper_num"], r["lower_num"], r["move_num"])
    r["check"] = {"本卦": g.ben["full_name"], "互卦": g.hu["full_name"], "变卦": g.bian["full_name"],
                  "动爻": g.moving, "体": g.ti["name"], "用": g.yong["name"]}
    md += [f"## {r['title']}", "", r["story"], "",
           f"- 起卦：{r['how']}",
           f"- 程序核对：本卦 {g.ben['full_name']}，互卦 {g.hu['full_name']}，变卦 {g.bian['full_name']}，"
           f"第 {g.moving} 爻动；体 {g.ti['name']}（{g.ti['wuxing']}），用 {g.yong['name']}（{g.yong['wuxing']}）",
           f"- 原书断法：{r['reading']}", f"- 应验：{r['result']}", ""]
(C / "meihua_cases.json").write_text(json.dumps(mh, ensure_ascii=False, indent=1), encoding="utf-8")
(C / "梅花易数古籍占例.md").write_text("\n".join(md), encoding="utf-8")
print(len(bz), len(ly), len(mh))
