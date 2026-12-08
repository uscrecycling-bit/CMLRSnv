"""时间推演（设计 §4.3）：出生时刻不确定时，输出所有可能的候选盘，而不是硬选一个。

处理三件事：
1. 历史夏令时：用 IANA 时区库（Python zoneinfo）。例如中国 1986–1991 年夏季钟点比标准时快 1 小时，
   出生证上的钟点要先扣回标准时（北京时间）。1988 年起始日时区库为 4 月 17 日（与部分民间资料的 4 月 10 日不同，以时区库为准）。
   夏令时结束那一刻会有一个钟点出现两次（fold），两种都列出来。
2. 时辰交界：子时 23 点起、丑时 1 点起……若记录的时刻在交界前后 tolerance 分钟内，两个时辰都列出来。
3. 节气交界：月柱以节气为界，同理用 tolerance 检查前后是否换了月柱（以及立春换年柱、子初换日柱）。
排盘使用 yixue.bazi（八字统一按北京时间 = UTC+8 标准时；真太阳时修正仍由 bazi.paipan 的 lng 参数处理）。
"""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from yixue import bazi as B

BEIJING_STD = timezone(timedelta(hours=8))


def to_beijing_standard(local: datetime, tz: str = "Asia/Shanghai"):
    """把当地钟点（不带时区）换算成北京标准时。返回 [(北京标准时, 说明)]，夏令时结束时的重复钟点给两个。"""
    z = ZoneInfo(tz)
    outs = []
    for fold in (0, 1):
        aware = local.replace(tzinfo=z, fold=fold)
        std = aware.astimezone(BEIJING_STD).replace(tzinfo=None)
        dst = aware.dst() or timedelta(0)
        note = f"{tz} 当时偏移 {aware.utcoffset()}" + ("（夏令时，已扣除）" if dst else "")
        if all(std != o[0] for o in outs):
            outs.append((std, note))
    if len(outs) == 2:
        outs = [(t, n + "；该钟点在夏令时结束时出现两次") for t, n in outs]
    return outs


def candidates(year, month, day, hour, minute=0, gender="男", tz="Asia/Shanghai", tolerance_min=15, lng=None):
    """返回候选盘列表：[{"beijing_std": datetime, "pillars": [...], "why": [...]}]，按四柱去重。"""
    seen, out = {}, []
    for std, note in to_beijing_standard(datetime(year, month, day, hour, minute), tz):
        for delta in sorted({-tolerance_min, 0, tolerance_min}, key=abs):
            t = std + timedelta(minutes=delta)
            b = B.paipan(t.year, t.month, t.day, t.hour, t.minute, gender=gender, lng=lng)
            key = tuple(b.pillars)
            why = [note] + ([f"记录时刻 {'+' if delta > 0 else ''}{delta} 分钟仍可能（误差范围内）"] if delta else [])
            if key not in seen:
                seen[key] = {"beijing_std": t, "pillars": list(b.pillars), "why": why}
                out.append(seen[key])
    if len(out) > 1:
        changed = {i for c in out[1:] for i in range(4) if c["pillars"][i] != out[0]["pillars"][i]}
        names = "、".join(["年柱", "月柱", "日柱", "时柱"][i] for i in sorted(changed))
        for c in out:
            c["why"].append(f"误差 ±{tolerance_min} 分钟内 {names} 会变，共 {len(out)} 个候选盘")
    return out
