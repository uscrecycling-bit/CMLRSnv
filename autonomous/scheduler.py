"""CMLRS V2.0 自主运行编排器（设计 §8、§9、§10；P0-C）。

由 GitHub Actions 每 2 小时触发一次（UTC cron），在程序里换算美东本地时间（自动处理夏令时）：
- 当天到点、还没跑过的阶段按顺序补跑（漏跑、延迟都会补上）；
- 隔天补跑（2026-12-10）：GitHub 定时器常常一天只触发一两次，下午的候选 / 门槛 / 日报会跑不到。
  每次 --due 先看前 catchup_days 天（默认 1）：那天有运行记录、但还有阶段没走完，就按那一天的日期把剩下的全部补完，
  再跑今天到点的；补跑时阶段产物仍记在那一天（环境变量 CMLRS_DAY）；当天已失败、重试用完的不再自动重跑，第二天重来；
- 同一天同一阶段只跑一次（run_id = 美东日期:阶段名，幂等）；
- 依赖失败 → 本阶段记「blocked」不跑；依赖「跳过」视同成功；
- 阶段可声明输入；输入哈希与上次成功时相同 → 记「skipped」（无新数据不跑昂贵训练）；
- 每阶段有超时、重试上限（config）；收费阶段在预算为 0 时一律拒绝（熔断）；
- 状态写 autonomous/state/<日期>.json（Actions 用缓存保存，不往 main 写流水账）。

退出码：0 = 全部成功或跳过；2 = 有阶段失败 / 被阻断；3 = 配置或熔断拒绝。
用法：
  python -m autonomous.scheduler --dry-run            # 只打印现在该跑什么
  python -m autonomous.scheduler --due                # 跑到点的阶段（Actions 用）
  python -m autonomous.scheduler --stage train        # 手动跑一个阶段（仍检查依赖与预算）
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "autonomous.json"
STATE_DIR = ROOT / "autonomous" / "state"


def load_config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def now_local(cfg, now_utc=None):
    now_utc = now_utc or dt.datetime.now(dt.timezone.utc)
    return now_utc.astimezone(ZoneInfo(cfg["timezone"]))


def state_path(day: str) -> Path:
    return STATE_DIR / f"{day}.json"


def load_state(day: str) -> dict:
    p = state_path(day)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"date": day, "stages": {}}


def save_state(st: dict):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    state_path(st["date"]).write_text(json.dumps(st, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def last_success_hash(stage: str, before_day: str):
    """往回找最近一次该阶段成功时的输入哈希（跨天比较「有没有新数据」）。"""
    if not STATE_DIR.exists():
        return None
    for p in sorted(STATE_DIR.glob("*.json"), reverse=True):
        if p.stem > before_day:
            continue
        s = json.loads(p.read_text(encoding="utf-8"))["stages"].get(stage, {})
        if s.get("status") == "ok" and s.get("input_hash"):
            return s["input_hash"]
    return None


def input_hash(globs) -> str:
    h = hashlib.sha256()
    for pat in globs:
        for f in sorted(ROOT.glob(pat)):
            if f.is_file():
                h.update(str(f.relative_to(ROOT)).encode())
                h.update(f.read_bytes())
    return h.hexdigest()


def due_stages(cfg, local_now):
    return [s for s in cfg["stages"] if s["hour"] <= local_now.hour]


def plan(cfg, st, local_now, only=None):
    """返回 [(阶段, 决定, 理由)]，决定 ∈ run / done / blocked / wait。"""
    out, status = [], {k: v.get("status") for k, v in st["stages"].items()}
    stages = [s for s in cfg["stages"] if s["name"] == only] if only else due_stages(cfg, local_now)
    for s in stages:
        if status.get(s["name"]) in ("ok", "skipped"):
            out.append((s, "done", "今天已完成"))
            continue
        if status.get(s["name"]) in ("failed", "timeout", "refused") and not only:
            out.append((s, "done", "今天已失败且重试用完，明天再跑（可手动 --stage 重跑）"))
            continue
        bad = [d for d in s["deps"] if status.get(d) in ("failed", "blocked", "timeout")]
        pending = [d for d in s["deps"] if status.get(d) not in ("ok", "skipped", "failed", "blocked", "timeout")]
        if bad:
            out.append((s, "blocked", f"依赖失败：{'、'.join(bad)}"))
            status[s["name"]] = "blocked"
        elif pending and not only:
            # 依赖还没跑：若依赖也在本轮计划中、排在前面，会先跑；这里按顺序处理即可
            out.append((s, "run", f"依赖 {'、'.join(pending)} 本轮先跑"))
            status[s["name"]] = "planned"
        elif pending and only:
            out.append((s, "wait", f"依赖未完成：{'、'.join(pending)}"))
        else:
            out.append((s, "run", "到点"))
            status[s["name"]] = "planned"
    return out


def run_stage(cfg, st, s):
    from . import stages as STG
    name = s["name"]
    if name in cfg.get("paid_stages", []) and cfg.get("api_budget_usd", 0) <= 0:
        st["stages"][name] = {"status": "refused", "reason": "预算为 0，收费阶段熔断",
                              "run_id": f"{st['date']}:{name}"}
        save_state(st)
        return "refused"
    fn, inputs = STG.REGISTRY[name]
    rec = {"run_id": f"{st['date']}:{name}", "started": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    if inputs:
        rec["input_hash"] = input_hash(inputs)
        if s.get("expensive") and rec["input_hash"] == last_success_hash(name, st["date"]):
            rec.update(status="skipped", reason="输入没变（无新数据），跳过")
            st["stages"][name] = rec
            save_state(st)
            return "skipped"
    deadline = time.time() + 60 * s["timeout_min"]
    status, detail = "failed", ""
    for attempt in range(1, cfg["max_retries"] + 2):
        try:
            detail = fn(deadline=deadline) or ""
            status = "ok"
            break
        except STG.Skip as e:
            status, detail = "skipped", str(e)
            break
        except STG.StageTimeout as e:
            status, detail = "timeout", str(e)
            break                                   # 超时不重试，避免拖垮整轮
        except Exception as e:                      # noqa: BLE001  记录后重试
            status, detail = "failed", f"{type(e).__name__}: {e}"[:500]
        rec["attempts"] = attempt
    rec.update(status=status, detail=detail, finished=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    st["stages"][name] = rec
    save_state(st)
    return status


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true")
    g.add_argument("--due", action="store_true")
    g.add_argument("--stage")
    ap.add_argument("--now", help="测试用：UTC 时间，ISO 格式")
    a = ap.parse_args(argv)
    cfg = load_config()
    if cfg.get("auto_release") and not cfg.get("rollback"):
        print("配置错误：auto_release 开启时必须配置 rollback（自动上线必须能自动回滚）")
        return 3
    now = dt.datetime.fromisoformat(a.now).replace(tzinfo=dt.timezone.utc) if a.now else None
    local = now_local(cfg, now)
    st = load_state(local.date().isoformat())
    p = plan(cfg, st, local, only=a.stage)
    print(f"美东 {local:%Y-%m-%d %H:%M}（{local.tzname()}）")
    for s, d, why in p:
        print(f"  {s['hour']:02d}点 {s['name']:<11} {d:<8} {why}")
    if a.dry_run:
        return 0
    worst = 0
    if a.due:
        for back in range(int(cfg.get("catchup_days", 1)), 0, -1):
            day = (local.date() - dt.timedelta(days=back)).isoformat()
            if not state_path(day).exists():
                continue                          # 那天系统没运行过（或状态丢失）：不凭空补一整天
            old = load_state(day)
            end = local.replace(hour=23, minute=59) - dt.timedelta(days=back)
            todo = [x for x in plan(cfg, old, end) if x[1] in ("run", "blocked")]
            if todo:
                print(f"补跑 {day}：")
                for s, d, why in todo:
                    print(f"  {s['hour']:02d}点 {s['name']:<11} {d:<8} {why}")
                worst = max(worst, execute(cfg, old, todo))
    print(f"今天 {st['date']}：")
    return max(worst, execute(cfg, st, p))


def execute(cfg, st, p):
    """按计划跑某一天的阶段；阶段产物记在 st['date'] 那一天。"""
    prev = os.environ.get("CMLRS_DAY")
    os.environ["CMLRS_DAY"] = st["date"]
    try:
        return _execute(cfg, st, p)
    finally:
        if prev is None:
            os.environ.pop("CMLRS_DAY", None)
        else:
            os.environ["CMLRS_DAY"] = prev


def _execute(cfg, st, p):
    worst = 0
    for s, d, _ in p:
        if d == "blocked":
            st["stages"][s["name"]] = {"status": "blocked", "run_id": f"{st['date']}:{s['name']}"}
            save_state(st)
            worst = max(worst, 2)
        elif d == "run":
            deps_bad = [x for x in s["deps"] if st["stages"].get(x, {}).get("status") in ("failed", "blocked", "timeout", "refused")]
            if deps_bad:
                st["stages"][s["name"]] = {"status": "blocked", "reason": f"依赖失败：{'、'.join(deps_bad)}"}
                save_state(st)
                worst = max(worst, 2)
                continue
            r = run_stage(cfg, st, s)
            print(f"  → {s['name']}: {r}")
            if r in ("failed", "timeout"):
                worst = max(worst, 2)
            if r == "refused":
                worst = max(worst, 3)
    if st["stages"].get("report", {}).get("status") == "ok":
        from . import report as RP
        RP.write(st["date"])              # 日报阶段跑完后再刷新一次，把它自己的状态也写进去
    return worst


if __name__ == "__main__":
    sys.exit(main())
