"""演禽通纂：已核月星、时星顺数法；不猜测起年星。"""
STARS=tuple("角亢氐房心尾箕斗牛女虚危室壁奎娄胃昴毕觜参井鬼柳星张翼轸")
SOURCE="books/演禽通纂.md"
def advance(star, offset):
    if star not in STARS or type(offset) is not int:
        raise ValueError("需要二十八宿及整数偏移")
    return STARS[(STARS.index(star)+offset)%28]

def month_star(year_star, month, *, leap=False):
    if leap or type(month) is not int or not 1<=month<=12:
        raise ValueError("需明确非闰月农历月")
    return advance(year_star,month-1)

def hour_star(day_star, hour_branch):
    if hour_branch not in tuple("子丑寅卯辰巳午未申酉戌亥"):
        raise ValueError("需明确时支")
    return advance(day_star,"子丑寅卯辰巳午未申酉戌亥".index(hour_branch))

def partial_chart(year_star, month, day_star, hour_branch):
    return {"year_star":year_star,"month_star":month_star(year_star,month),
            "day_star":day_star,"hour_star":hour_star(day_star,hour_branch),
            "year_day_derivation":"待核，年日星由调用者提供",
            "past_life":None,"source":SOURCE}
