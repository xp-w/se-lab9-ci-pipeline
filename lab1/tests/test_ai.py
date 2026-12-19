"""AI 第一版经逐条审计后的采纳稿；原始草稿见 ai_artifacts/test_ai_raw.py。
审计：剔除 3 条规格外幻觉，修正 1 条浮点精确比较；其余按 SPEC 保留。
"""
import pytest

from app.price import apply_discount, calc_tax, final_price


def test_rate_boundary_zero_and_max():
    # SPEC §1：0 与 0.30 都是合法端点
    assert apply_discount(100, 0) == pytest.approx(100.0)
    assert apply_discount(100, 0.30) == pytest.approx(70.0)


def test_rate_over_thirty_percent():
    # SPEC §1：0.31 > 0.30，必须拒绝
    with pytest.raises(ValueError):
        apply_discount(100, 0.31)


def test_tax_categories():
    # SPEC §2：三档税率
    assert calc_tax(100, "general") == pytest.approx(13.0)
    assert calc_tax(100, "agri") == pytest.approx(9.0)
    assert calc_tax(100, "service") == pytest.approx(6.0)


def test_decimal_comparison_uses_approx():
    # 原 AI 断言 == 0.1 + 0.2 会因二进制浮点误红；改为 approx 比较规格金额 0.30
    assert apply_discount(0.3, 0) == pytest.approx(0.30)


def test_negative_amount_and_unknown_category_rejected():
    # SPEC §1/§2：非法输入要拒绝；未知品类大小写敏感见 §4
    with pytest.raises(ValueError):
        apply_discount(-0.01, 0.1)
    with pytest.raises(ValueError, match="unknown category"):
        calc_tax(10, "General")
    with pytest.raises(ValueError):
        calc_tax(-0.01, "general")


def test_member_floor_zero_and_tax_base():
    # SPEC §3：先折后税；会员减免后下界为 0
    assert final_price(100, 0.1, "general") == pytest.approx(101.70)
    assert final_price(1, 0.1, "general", is_member=True) == pytest.approx(0.0)
