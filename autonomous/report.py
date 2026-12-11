"""日报（设计 §8、§13）：运行状态、新资料、数据质量、实验、基准、失败原因、预算、候选、下一步。无进展如实写。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICON = {"ok": "✅", "skipped": "⏭️", "failed": "❌", "timeout": "⏱️", "blocked": "⛔", "refused": "🚫"}


def _j(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def write(day: str) -> Path:
    cfg = _j(ROOT / "config/autonomous.json")
    st = _j(ROOT / "autonomous/state" / f"{day}.json") or {"stages": {}}
    runs = ROOT / "reports/runs" / day
    L = [f"# CMLRS 日报 {day}（美东）", ""]
    L += ["## 运行状态", "", "| 时 | 阶段 | 状态 | 说明 |", "|---|---|---|---|"]
    for s in cfg["stages"]:
        r = st["stages"].get(s["name"], {})
        status = r.get("status", "未运行")
        L.append(f"| {s['hour']:02d} | {s['desc']} | {ICON.get(status, '·')} {status} | "
                 f"{str(r.get('detail') or r.get('reason') or '')[:120].replace(chr(10), ' ').replace('|', '/')} |")
    fails = [k for k, v in st["stages"].items() if v.get("status") in ("failed", "timeout", "blocked", "refused")]
    L += ["", f"失败 / 阻断：{'、'.join(fails) if fails else '无'}"]

    dev = _j(runs / "dev_exam.json")
    if dev:
        L += ["", "## 开发集成绩（对冻结基线）", "", "| 任务 | 题数 | 现在 | 冻结 | 变化 |", "|---|---|---|---|---|"]
        for t, c in dev.items():
            fmt = lambda x: "—" if x is None else f"{x:.0%}"
            L.append(f"| {t} | {c['n']}" + (f"（冻结 {c['n_frozen']}）" if c.get("题目变动") else "") +
                     f" | {fmt(c['dev_now'])} | {fmt(c['dev_frozen'])} | "
                     + ("题目变动，不比较" if c.get("题目变动") else
                        ('—' if c['变化'] is None else f"{c['变化']:+.0%}")) + " |")
    gate = _j(runs / "gate.json")
    L += ["", "## 候选与门禁", ""]
    L += [f"- {v['experiment_id']}：dev 提升 {v['dev_gain']:+.1%}，符号检验 p={v['sign_test_p']:.3f}，"
          f"n={v['dev_n']} → **{v['决定']}**" for v in (gate or [])] or ["- 今天没有候选实验"]
    up = _j(runs / "upgrade.json")
    if up:
        L += [""] + [f"- 升级申请 {u['experiment_id']}：{ {'auto': '已自动上线', 'rollback': '已自动回滚'}.get(u.get('mode'), '已自动开 PR，待人工批准' if u.get('open_pr') else '未上线') }（{u['why']}）"
                     for u in up]
    meth = _j(runs / "methods.json")
    if meth:
        L += ["", "## 方法考试与规则证据（明细见 docs/规则证据.md）", ""]
        L += [f"- {t}：train {v['train']} 题学、dev {v['dev']} 题验（坏结局 {v.get('dev坏结局', '?')} 题），dev AUC {v['dev_AUC']}（0.5 = 随机；坏结局少于 10 题时不可信）" for t, v in meth.items()]
    rules = _j(runs / "rules.json")
    if rules:
        L += ["", "## 规则研究", "", f"- 随机 {rules['charts']} 盘。",
              f"- 疑似按安星法排不出来：{'、'.join(rules.get('疑似排不出来', [])) or '无'}",
              f"- 因缺星只能答「不知道」（补星后再看）：{'、'.join(rules.get('缺星待补', [])) or '无'}"]
    L += ["", "## 预算", "", f"- API 预算 {cfg['api_budget_usd']} 美元；收费阶段（{'、'.join(cfg['paid_stages'])}）未运行。",
          f"- 自动发布：{'开（考过封存自动上线，开发集变差自动回滚）' if cfg['auto_release'] else '关（候选需封存考试与人工批准）'}。",
          "", "## 下一步", ""]
    L += ["- 修复失败阶段：" + "、".join(fails)] if fails else ["- 无失败。"]
    if gate and any(v["决定"].startswith("待") for v in gate):
        L.append("- 有达标候选：已进入封存考试流程（结果见上方升级记录）。")
    out = ROOT / "reports/daily" / f"{day}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return out
