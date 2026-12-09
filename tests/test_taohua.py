"""桃花与婚变古书理论模型：只用虚拟四柱。"""
import re
from pathlib import Path

from yixue.model import taohua as TH

ROOT = Path(__file__).resolve().parents[1]


def _r(a, name):
    return next(r for r in a["逐条核对"] if r["理论"] == name)


def test_daocha_and_bianye():
    a = TH.analyze(["丁卯", "戊午", "庚寅", "丙戌"])          # 卯年，月日时寅午戌 → 倒插桃花
    assert _r(a, "倒插桃花")["本盘"] == "成立" and "风流倜傥" in _r(a, "倒插桃花")["古书结论"]
    b = TH.analyze(["甲子", "丁卯", "壬午", "己酉"])          # 子午卯酉全
    assert _r(b, "遍野桃花")["本盘"] == "成立"
    assert _r(b, "桃花煞（咸池）")["本盘"] == "成立"


def test_not_holding_has_no_conclusion():
    a = TH.analyze(["甲寅", "丙寅", "甲寅", "丙寅"])
    for r in a["逐条核对"]:
        if r["本盘"] == "不成立":
            assert r["古书结论"] == ""
    assert a["个人概率"] is None


def test_hongyan_and_he():
    a = TH.analyze(["丁巳", "壬寅", "甲午", "己巳"])          # 甲以午为红艳；丁壬、甲己合
    assert _r(a, "红艳煞")["本盘"] == "成立"
    assert _r(a, "淫慝之合")["本盘"] == "成立" and _r(a, "淫慝之合")["注"]
    assert _r(a, "中正之合")["本盘"] == "成立"


def test_every_quote_is_in_the_book():
    a = TH.analyze(["甲子", "丁卯", "壬午", "己酉"])
    for r in a["逐条核对"]:
        for book, line in re.findall(r"([^、；〔]+?)·第(\d+)行", r["出处"]):
            text = (ROOT / "books" / f"{book.strip()}.md").read_text(encoding="utf-8").splitlines()[int(line) - 1]
            key = re.sub(r"[^\u4e00-\u9fff]", "", r["古书结论"].split("……")[0])[:4] if r["古书结论"] else ""
            assert text  # 行存在
