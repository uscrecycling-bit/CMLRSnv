"""事件时间分析（设计 §4.4、§7）：处理「到观察结束还没发生」的删失记录。

例如「多少岁结婚」：资料里没写结婚的人不能当作「没结婚」（可能只是没记载或已过世），
要当删失处理，否则会把结婚年龄估得偏早。
"""


def kaplan_meier(times, events):
    """times：事件或删失发生的时间（如年龄）；events：1 = 事件发生，0 = 删失。
    返回 [(时间, 该时刻之后仍未发生的比例)]。"""
    data = sorted(zip(times, events))
    n_at_risk = len(data)
    s, out, i = 1.0, [], 0
    while i < len(data):
        t = data[i][0]
        d = c = 0
        while i < len(data) and data[i][0] == t:
            d += data[i][1]
            c += 1
            i += 1
        if d:
            s *= 1 - d / n_at_risk
            out.append((t, s))
        n_at_risk -= c
    return out


def in_window(event_time, start, end) -> bool:
    """事件是否落在预先固定的时间窗 [start, end] 内（窗口必须在看结果之前定好）。"""
    return event_time is not None and start <= event_time <= end
