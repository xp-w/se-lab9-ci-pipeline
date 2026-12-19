"""实验 1 被测代码：价格计算（请勿修改被测代码，测试发现的问题应写进报告）"""
from decimal import Decimal, ROUND_HALF_UP

MAX_DISCOUNT = Decimal("0.30")   # 折扣上限 30%
TAX_RATES = {"general": Decimal("0.13"), "agri": Decimal("0.09"), "service": Decimal("0.06")}


def _d(x):
    if isinstance(x, float):
        return Decimal(str(x))
    return Decimal(x)


def _q(x):
    return float(x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def apply_discount(amount, rate):
    """满减后打折。amount: 原价（元，>=0）；rate: 折扣力度（0~0.30，超过上限抛 ValueError）"""
    a, r = _d(amount), _d(rate)
    if a < 0:
        raise ValueError("amount must be >= 0")
    if r < 0 or r > MAX_DISCOUNT:
        raise ValueError("rate must be within 0..0.30")
    return _q(a * (Decimal(1) - r))


def calc_tax(amount, category):
    """按品类计税，category 取 general/agri/service，其他取值抛 ValueError"""
    a = _d(amount)
    if a < 0:
        raise ValueError("amount must be >= 0")
    if category not in TAX_RATES:
        raise ValueError("unknown category: %s" % category)
    return _q(a * TAX_RATES[category])


def final_price(amount, rate, category, is_member=False):
    """应付金额 = 折后价 + 税；会员在此基础上再减 5 元（不足 5 元按 0 计）"""
    net = apply_discount(amount, rate)
    tax = calc_tax(net, category)
    total = _d(net) + _d(tax)
    if is_member:
        total = total - Decimal("5")
        if total < 0:
            total = Decimal("0")
    return _q(total)
