"""V0.4 研究候选：通根证据与从弱门禁；不改变稳定模型或训练标签。
传统术数规则研究，不作实际人生决策依据。
"""
from . import bazi_model as M
from .. import bazi as B
from ..common import gan_wuxing, relation


def audit(text, dayun_text=""):
    """保留 V0.3 原始输出，独立给出通根候选及差异。"""
    b = B.from_pillars(text)
    base = M.predict(text, dayun_text, version="0.3")
    st = base.strength
    me = st["日主五行"]
    total = sum(b.wuxing_score.values())
    raw = sum(v for k, v in b.wuxing_score.items()
              if relation(me, k) in ("同", "生我")) / total
    roots = [{"柱": B.PILLARS[i], "地支": b.pillars[i][1], "藏干": h,
              "层级": j, "本气": j == 0}
             for i, c in enumerate(b.canggan) for j, (h, _) in enumerate(c)
             if gan_wuxing(h) == me]
    strong_root = any(r["本气"] for r in roots)
    cutoff = M.R["BZ-R10"]["params"]["threshold"]
    baseline_follow = "BZ-R10" in base.used
    # 本气通根仅作为从弱反证，不等于身强；合化破根尚未建模。
    blocked = raw <= cutoff and strong_root
    rounded_disagreement = (raw <= cutoff) != baseline_follow
    candidate = {"用神": base.yongshen, "喜忌": base.xiji, "大运": base.dayun}
    if blocked:
        # 使用现有扶抑权重与病药规则，不引入未经考试的新分值。
        table = M.R["BZ-R03"]["weights"]
        fav = {w: table.get(relation(me, w), 0.0) for w in "木火土金水"}
        mz = b.pillars[1][1]
        if mz in M.WINTER:
            fav["火"] += M.R["BZ-R04"]["weight"]
            ys = "火"
        elif mz in M.SUMMER:
            fav["水"] += M.R["BZ-R04"]["weight"]
            ys = "水"
        else:
            groups = {r: b.wuxing_score[M._by_rel(me, r)]
                      for r in ("我生", "我克", "克我")}
            sick = max(groups, key=groups.get)
            ys = M._by_rel(me, {"克我": "生我", "我克": "同", "我生": "生我"}[sick])
        yun = [(g, x, M.verdict(x)) for g in dayun_text.split()
               for x in [M.yun_score_v3(g, ys)]]
        candidate = {"用神": ys, "喜忌": fav, "大运": yun}
    return {"版本": "0.4-root-research", "状态": "研究候选",
            "帮扶原始比例": raw, "基线四舍五入比例": st["帮扶占比"],
            "通根": roots, "本气通根": strong_root,
            "基线从弱": baseline_follow, "候选阻止从弱": blocked,
            "舍入门槛差异": rounded_disagreement,
            "基线": {"用神": base.yongshen, "喜忌": base.xiji, "大运": base.dayun},
            "候选": candidate,
            "依据": "滴天髓·从象（沿用 BZ-R10）；本气通根门禁为 GPT 研究假设，待古籍逐条核对及独立考试",
            "限制": "未判断合化破根；不把GPT意见当事实标签；不自动晋升"}
