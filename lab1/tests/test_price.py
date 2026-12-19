"""实验 1 终稿：严格依据 SPEC.md 填写 13 条可失败断言。"""
import pytest

from app.price import apply_discount, calc_tax, final_price


class TestApplyDiscount:
    def test_regular(self):
        # SPEC §1：100 × (1-0.10) = 90.00
        assert apply_discount(100, 0.10) == pytest.approx(90.00)

    def test_boundary_rate_zero(self):
        # SPEC §1：rate=0 是合法端点，原价不变
        assert apply_discount(100, 0) == pytest.approx(100.00)

    def test_boundary_rate_max(self):
        # SPEC §1：rate=0.30 是合法端点
        assert apply_discount(100, 0.30) == pytest.approx(70.00)

    def test_invalid_rate_over_max(self):
        # SPEC §1：rate>0.30 抛 ValueError
        with pytest.raises(ValueError):
            apply_discount(100, 0.31)

    def test_invalid_amount_negative(self):
        # SPEC §1：amount<0 抛 ValueError
        with pytest.raises(ValueError):
            apply_discount(-1, 0.1)

    def test_rounding_half_up(self):
        # SPEC §1：ROUND_HALF_UP；0.125 到分应进位成 0.13
        assert apply_discount(0.125, 0) == pytest.approx(0.13)


class TestCalcTax:
    def test_general(self):
        # SPEC §2：general 13%
        assert calc_tax(100, "general") == pytest.approx(13.00)

    def test_agri(self):
        # SPEC §2：agri 9%
        assert calc_tax(100, "agri") == pytest.approx(9.00)

    def test_service(self):
        # SPEC §2：service 6%
        assert calc_tax(100, "service") == pytest.approx(6.00)

    def test_unknown_category(self):
        # SPEC §2：未知品类抛 ValueError，消息含 unknown category
        with pytest.raises(ValueError, match="unknown category"):
            calc_tax(100, "luxury")


class TestFinalPrice:
    def test_member_minus_five(self):
        # SPEC §3：折后 90，税 11.70，合计 101.70，会员再减 5 = 96.70
        assert final_price(100, 0.10, "general", is_member=True) == pytest.approx(96.70)

    def test_member_not_below_zero(self):
        # SPEC §3：1 + 0.13 - 5 = -3.87，按下界 0 计
        assert final_price(1, 0, "general", is_member=True) == pytest.approx(0.00)

    def test_tax_is_on_discounted_price(self):
        # SPEC §3：折后价 90，按 90 计税 11.70，合计 101.70；不是 90+13
        assert final_price(100, 0.10, "general") == pytest.approx(101.70)
