"""蒙特卡洛（设计 §4.4）：估计「随机猜」的成绩分布，作为考试的随机基准。必须给 seed。"""
import random


def random_guess_accuracy(n_options_per_q, n_sims: int = 10000, seed: int = 0):
    """每题选项数不同时，随机作答的正确率分布。返回 (均值, 2.5% 分位, 97.5% 分位)。"""
    rng = random.Random(seed)
    accs = []
    for _ in range(n_sims):
        accs.append(sum(rng.randrange(k) == 0 for k in n_options_per_q) / len(n_options_per_q))
    accs.sort()
    return sum(accs) / n_sims, accs[int(0.025 * n_sims)], accs[int(0.975 * n_sims)]
