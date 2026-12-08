"""宿曜经三九法：传统符号计算，不推断真实前世或关系结局。"""
STARS = tuple("角亢氐房心尾箕斗女虚危室壁奎娄胃昴毕觜参井鬼柳星张翼轸")
FULL_MOON = tuple("翼角氐心箕女室娄昴觜鬼星")
REL = tuple("命荣衰安危成坏友亲业荣衰安危成坏友亲胎荣衰安危成坏友亲")
SOURCE = "books/宿曜经-术数部分.md"
NOTICE = "传统术数，仅供学习研究，不作人生、医疗、投资决策依据。"

def natal_star(month, day, *, leap=False):
    """原书卷上月望宿逆顺数；输入已确定的农历月日，闰月未定义。"""
    if type(month) is not int or type(day) is not int or not 1 <= month <= 12 or not 1 <= day <= 30:
        raise ValueError("需要农历月1–12、日1–30")
    if leap:
        raise ValueError("原典闰月规则待核")
    return STARS[(STARS.index(FULL_MOON[month-1]) + day - 15) % 27]

def relation(a, b):
    """原书三九秘宿品：从自己的命宿顺数对方命宿，保留方向。"""
    if a not in STARS or b not in STARS:
        raise ValueError("需要二十七宿之一（不含牛宿）")
    offset = (STARS.index(b)-STARS.index(a)) % 27
    return {"from": a, "to": b, "offset": offset, "group": offset//9+1,
            "relation": REL[offset]+"宿"}

def compare(a,b):
    return {"a_to_b": relation(a,b), "b_to_a": relation(b,a),
            "source": SOURCE, "past_life": None, "relationship_prediction": None,
            "notice": NOTICE}

def natal_map(month,day,*,leap=False):
    a=natal_star(month,day,leap=leap)
    return {"natal":a,"relations":[relation(a,STARS[(STARS.index(a)+i)%27]) for i in range(27)],
            "source":SOURCE,"notice":NOTICE}
