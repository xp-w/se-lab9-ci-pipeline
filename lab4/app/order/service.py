"""实验 4 被测业务：下单服务

关注两件事：
1) 单测必须用 Stub 隔离 InventoryClient / NotifyClient（不连真实外部服务）
2) 用 Mock 断言"通知确实发出去了"，但不要把 OrderService 自身 mock 掉
"""
from .clients import InventoryClient, NotifyClient


class OrderError(Exception):
    pass


class OrderService:
    def __init__(self, inventory: InventoryClient, notify: NotifyClient):
        self.inventory = inventory
        self.notify = notify

    def place_order(self, user_id, sku, qty, unit_price):
        if qty <= 0:
            raise OrderError("qty must be positive")
        if not self.inventory.reserve(sku, qty):
            raise OrderError("out of stock")
        total = qty * unit_price
        try:
            self.notify.send(user_id, "订单已创建，金额 %.2f" % total)
        except ConnectionError:
            # 通知失败不影响下单（这是需求，不是缺陷）
            return {"status": "created", "notified": False, "total": total}
        return {"status": "created", "notified": True, "total": total}
