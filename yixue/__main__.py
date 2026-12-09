"""命令行：
  python -m yixue bazi 1990-05-15 10:30 男
  python -m yixue ziwei 1990-05-15 10:30 女
  python -m yixue meihua now            # 按当前时间起卦
  python -m yixue meihua 2026-12-07 11:30
  python -m yixue meihua 3 8            # 数字起卦
  python -m yixue all 1990-05-15 10:30 男   # 八字 + 紫微 一起出报告
  python -m yixue search 七杀 [书名]       # 古籍原文检索
  python -m yixue kb 调候 辛 子            # 知识库：调候 / 日时 / 格局 / 紫微 / 相法
  python -m yixue liuyao 明夷之小过 申 丙子 占出门   # 六爻排盘 + 模型预测（卦、月建、日辰、所问）
  python -m yixue multi 1990-05-15 10:30 男 [经度]    # 多方法分析：扶抑、调候、格局、神煞、各法看大运（不投票）
  python -m yixue multi 丁卯 己酉 甲子 庚午           # 直接给四柱（不排大运）
"""
import sys
from datetime import datetime

from . import bazi, meihua, search, ziwei


def _dt(d, t):
    return datetime.strptime(f"{d} {t}", "%Y-%m-%d %H:%M")


def main(argv=None):
    a = argv if argv is not None else sys.argv[1:]
    if not a:
        print(__doc__)
        return
    cmd = a[0]
    if cmd == "multi":
        from .model import multi as MU
        if len(a) >= 4 and "-" in a[1]:
            d = _dt(a[1], a[2])
            lng = float(a[4]) if len(a) > 4 else None
            b = bazi.paipan(d.year, d.month, d.day, d.hour, d.minute, gender=a[3], **({"lng": lng} if lng else {}))
            print(MU.report(b.text.split(), [y for _, _, y in b.dayun]))
        else:
            print(MU.report(a[1:5]))
        return
    if cmd in ("eir", "eir-dual"):
        import json
        from .model import eir as EIR
        args = [x for x in a[1:] if x not in ("男", "女")]
        sexes = [x for x in a[1:] if x in ("男", "女")]
        if cmd == "eir":
            if len(args) not in (4, 5):
                raise SystemExit("用法: python -m yixue eir 年柱 月柱 日柱 时柱 [流年] [男|女]")
            out = {"单盘": EIR.single(args[:4], sexes[0] if sexes else None)}
            if len(args) == 5:
                out["流年"] = EIR.annual(args[:4], args[4], sexes[0] if sexes else None)
        else:
            if len(args) not in (8, 9):
                raise SystemExit("用法: python -m yixue eir-dual A四柱 B四柱 [流年] [A性别 B性别]")
            ga, gb = (sexes + [None, None])[:2]
            out = {"双盘": EIR.compare(args[:4], args[4:8], ga, gb)}
            if len(args) == 9:
                out["同年引动"] = EIR.dual_annual(args[:4], args[4:8], args[8], ga, gb)
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    if cmd == "liuyao":
        from . import liuyao
        from .model import liuyao_model
        print(liuyao.chart_text(liuyao.paipan(a[1], a[2], a[3])))
        print()
        print(liuyao_model.predict(a[1], a[2], a[3], a[4] if len(a) > 4 else "").explain())
        print("\n> 传统术数，仅供学习，不作人生、医疗、投资决策依据。")
        return
    if cmd == "kb":
        from . import kb
        f = {"调候": kb.tiaohou, "日时": kb.rishi, "格局": kb.geju, "紫微": kb.ziwei, "相法": kb.xiang}[a[1]]
        for r in f(*a[2:]):
            print(f"【{r['book']}·{r['chapter']}】\n{r['text'][:600]}\n")
        return
    if cmd == "search":
        for book, head, line in search.search(a[1], a[2] if len(a) > 2 else ""):
            print(f"【{book}·{head}】{line[:200]}")
        return
    if cmd == "meihua":
        if len(a) == 1 or a[1] == "now":
            n = datetime.now()
            g = meihua.by_time(n.year, n.month, n.day, n.hour, n.minute)
        elif "-" in a[1]:
            t = _dt(a[1], a[2] if len(a) > 2 else "12:00")
            g = meihua.by_time(t.year, t.month, t.day, t.hour, t.minute)
        else:
            g = meihua.by_numbers(int(a[1]), int(a[2]))
        print(meihua.report(g))
        return
    t = _dt(a[1], a[2])
    sex = a[3] if len(a) > 3 else "男"
    if cmd in ("bazi", "all"):
        from .model import bazi_model
        print(bazi.report(bazi.paipan(t.year, t.month, t.day, t.hour, t.minute, sex)))
        print("\n## 八字模型预测（V0.2，成绩见 docs/模型成绩单-八字.md）")
        pred = bazi_model.predict_birth(t.year, t.month, t.day, t.hour, t.minute, sex)
        print(pred.explain())
        from . import liunian, shensha
        bb = bazi.paipan(t.year, t.month, t.day, t.hour, t.minute, sex)
        pil = [g + z for g, z in bb.pillars]
        print()
        print(shensha.report(pil))
        this = datetime.now().year
        print()
        print(liunian.report(liunian.analyze(pil, pred.yongshen, bb.dayun, range(this - 1, this + 6), sex)))
        from .model import eir as EIR
        e = EIR.single(pil, sex)
        print("\n## 情感与夫妻关系·传统符号（CMLRS-EIR，研究用；不推断真实性欲、吸引力或关系质量）")
        sp = e["配偶星"]
        print(f"配偶星：{sp['五行'] + '（透干 ' + str(sp['透干数']) + '，本气 ' + str(sp['本气数']) + '）' if sp else '性别不详'}；"
              f"夫妻宫 {e['夫妻宫']['日支']}：{'、'.join(r['关系'] + r['符号'] for r in e['夫妻宫']['本盘关系']) or '本盘无刑冲合害'}")
        print(f"咸池：{'；'.join(x['起'] + '见于' + x['见于'] for x in e['咸池']) or '无'}；"
              f"红艳：{'各派一致' if e['红艳']['流派一致'] else '各派不一'} {e['红艳']['各派']}；日坐沐浴：{e['沐浴']['裸形']}")
        print("（神煞类仅参考：滴天髓·女命章「咸池驿马半推详」。出处见 knowledge/eir_rules.json）")
        from . import hunyin, cite
        print()
        print(hunyin.report(hunyin.analyze(pil, bb.dayun, t.year, sex), pillars=pil))
        print()
        print(cite.report(cite.for_bazi(pil, pred.geju, [h["name"] for h in shensha.find(pil)], sex)))
    if cmd in ("ziwei", "all"):
        print()
        print(ziwei.report(ziwei.paipan(t.year, t.month, t.day, t.hour, t.minute, sex)))
    print("\n> 传统术数，仅供学习，不作人生、医疗、投资决策依据。")


if __name__ == "__main__":
    main()
