"""Mock 版：验证交互（调用次数与参数），并给出你识别出的"过度 Mock"。"""
import pytest
from unittest.mock import Mock

from app.order.service import OrderError, OrderService


def test_notify_called_once_with_amount():
    inv = Mock()
    inv.reserve.return_value = True
    notify = Mock()
    svc = OrderService(inv, notify)

    svc.place_order("u9", "SKU-2", 3, 5.5)

    inv.reserve.assert_called_once_with("SKU-2", 3)
    notify.send.assert_called_once()
    args, kwargs = notify.send.call_args
    assert args[0] == "u9"
    assert "16.50" in args[1]


def test_overmocked_example_documented():
    """这条不是有效测试，是反面例子：把被测对象自己 mock 掉，等于什么都没测。
    请在你的 overmock.md 里解释它错在哪，并写一条正确版本。
    """
    svc = Mock()
    svc.place_order.return_value = {"status": "created"}
    assert svc.place_order("u1", "S", 1, 1.0)["status"] == "created"


def test_notify_failure_still_attempted_once_with_formatted_amount():
    """R4/R5/R6：通知恰好尝试1次、参数精确到两位小数；抛 ConnectionError 后订单仍成功。"""
    inv = Mock()
    inv.reserve.return_value = True
    notify = Mock()
    notify.send.side_effect = ConnectionError("sms gateway timeout")
    svc = OrderService(inv, notify)          # 被测对象是真的 OrderService

    r = svc.place_order("u8", "SKU-3", 3, 5.5)

    assert r == {"status": "created", "notified": False, "total": 16.5}
    inv.reserve.assert_called_once_with("SKU-3", 3)
    notify.send.assert_called_once_with("u8", "订单已创建，金额 16.50")


def test_invalid_qty_has_no_dependency_interactions():
    """R1：qty=-2 时库存和通知的交互次数都必须是0。"""
    inv = Mock()
    notify = Mock()
    svc = OrderService(inv, notify)
    with pytest.raises(OrderError, match="qty must be positive"):
        svc.place_order("u1", "SKU-X", -2, 9.9)
    inv.reserve.assert_not_called()
    notify.send.assert_not_called()


def test_out_of_stock_does_not_send_notification():
    """R2：reserve(u, qty) 调用一次并返回 False 后，notify.send 的调用次数必须为0。"""
    inv = Mock()
    inv.reserve.return_value = False
    notify = Mock()
    svc = OrderService(inv, notify)
    with pytest.raises(OrderError, match="out of stock"):
        svc.place_order("u7", "SKU-EMPTY", 4, 2.5)
    inv.reserve.assert_called_once_with("SKU-EMPTY", 4)
    notify.send.assert_not_called()
