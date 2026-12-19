"""Stub 版单测：自己写假实现，不依赖 unittest.mock，先把逻辑测对。"""
import pytest

from app.order.service import OrderError, OrderService


class StubInventory:
    """只要能被 service 调用即可，不关心内部实现"""

    def __init__(self, ok=True):
        self.ok = ok
        self.calls = []

    def reserve(self, sku, qty):
        self.calls.append((sku, qty))
        return self.ok


class StubNotify:
    def __init__(self, fail=False):
        self.fail = fail
        self.sent = []
        self.calls = []

    def send(self, user_id, text):
        self.calls.append((user_id, text))
        if self.fail:
            raise ConnectionError("boom")
        self.sent.append((user_id, text))
        return True


def test_place_order_success():
    svc = OrderService(StubInventory(True), StubNotify(False))
    r = svc.place_order("u1", "SKU-1", 2, 10.0)
    assert r == {"status": "created", "notified": True, "total": 20.0}


def test_out_of_stock():
    svc = OrderService(StubInventory(False), StubNotify(False))
    with pytest.raises(OrderError):
        svc.place_order("u1", "SKU-1", 1, 10.0)


def test_notify_failure_does_not_block_order():
    req = StubNotify(fail=True)
    svc = OrderService(StubInventory(True), req)
    r = svc.place_order("u1", "SKU-1", 1, 10.0)
    assert r["status"] == "created" and r["notified"] is False


def test_qty_must_be_positive():
    svc = OrderService(StubInventory(True), StubNotify(False))
    with pytest.raises(OrderError):
        svc.place_order("u1", "SKU-1", 0, 10.0)


def test_negative_qty_rejected_before_any_dependency():
    # R1：负数也 <=0，必须在库存/通知之前拒绝，两个替身一次都不能被调用
    inv = StubInventory(True)
    notify = StubNotify(False)
    svc = OrderService(inv, notify)
    with pytest.raises(OrderError, match="qty must be positive"):
        svc.place_order("u1", "SKU-1", -3, 10.0)
    assert inv.calls == []
    assert notify.calls == []


def test_out_of_stock_does_not_notify():
    # R2：预占失败要抛 out of stock，且完全不调用通知
    inv = StubInventory(False)
    notify = StubNotify(False)
    svc = OrderService(inv, notify)
    with pytest.raises(OrderError, match="out of stock"):
        svc.place_order("u2", "SKU-NONE", 1, 10.0)
    assert inv.calls == [("SKU-NONE", 1)]
    assert notify.calls == []


def test_decimal_amount_total_and_notify_text():
    # R3/R4/R6：total=3×5.5=16.5 是 float，通知文案按 %.2f 显示 16.50，恰好发一次
    inv = StubInventory(True)
    notify = StubNotify(False)
    svc = OrderService(inv, notify)
    r = svc.place_order("u3", "SKU-D", 3, 5.5)
    assert r["status"] == "created"
    assert r["notified"] is True
    assert r["total"] == pytest.approx(16.5)
    assert inv.calls == [("SKU-D", 3)]
    assert notify.calls == [("u3", "订单已创建，金额 16.50")]
