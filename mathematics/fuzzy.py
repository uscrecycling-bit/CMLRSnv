"""模糊逻辑（设计 §4.4）：把「身强 / 中和 / 身弱」这类有边界模糊的概念表示成隶属度，
不在 0.55 这样的硬门槛上一刀切。现有 bazi.strength 用硬门槛（0.55 / 0.40），这里提供可对照的软版本。"""


def trapezoid(x: float, a: float, b: float, c: float, d: float) -> float:
    """梯形隶属函数：a–b 上升，b–c 为 1，c–d 下降。"""
    if x <= a or x >= d:
        return 1.0 if (a == b and x == a) or (c == d and x == d) else 0.0
    if b <= x <= c:
        return 1.0
    return (x - a) / (b - a) if x < b else (d - x) / (d - c)


def strength_membership(ratio: float) -> dict:
    """帮扶占比 → {身弱, 中和, 身强} 隶属度。边界与 bazi.strength 的硬门槛对齐（0.40、0.55 处各占一半）。"""
    return {"身弱": trapezoid(ratio, -1, -1, 0.35, 0.45),
            "中和": trapezoid(ratio, 0.35, 0.45, 0.50, 0.60),
            "身强": trapezoid(ratio, 0.50, 0.60, 2, 2)}


def f_and(*xs):
    return min(xs)


def f_or(*xs):
    return max(xs)


def f_not(x):
    return 1 - x
