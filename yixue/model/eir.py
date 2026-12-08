"""CMLRS-EIR: traditional symbolic features, not intimate trait prediction."""
GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
CYCLE = {GAN[i % 10] + ZHI[i % 12] for i in range(60)}
PEACH = {z: p for group, p in [("寅午戌","卯"),("巳酉丑","午"),("申子辰","酉"),("亥卯未","子")] for z in group}
SOURCE = "三命通会-四库本·论咸池，3973–3978行；简化支法，未采用纳音附注"
NOTICE = "传统术数，仅供学习研究，不作人生、医疗、投资决策依据。"

def symbols(pillars, annual=None):
    """Accept four precomputed pillars; annual is optional sexagenary pillar."""
    if isinstance(pillars, str):
        pillars = pillars.split()
    if len(pillars) != 4 or any(p not in CYCLE for p in pillars):
        raise ValueError("需要四个有效干支")
    if annual is not None and annual not in CYCLE:
        raise ValueError("无效流年干支")
    branches = [p[1] for p in pillars]
    targets = {"年支": PEACH[branches[0]], "日支": PEACH[branches[2]]}
    hits = [{"位置": loc, "桃花支": z, "原局位置": [i for i, x in enumerate(branches) if x == z],
             "流年命中": None if annual is None else annual[1] == z}
            for loc, z in targets.items()]
    return {"module": "CMLRS-EIR", "status": "research_only", "source": SOURCE,
            "桃花取象": hits, "性欲": None, "夫妻生活质量": None,
            "实际吸引力": None, "notice": NOTICE}
