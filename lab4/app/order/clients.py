"""外部依赖：库存与通知（实验 4 里这些都要被 Stub / Mock 掉）"""


class InventoryClient:
    def __init__(self, stock):
        self.stock = dict(stock)          # {sku: 可用数量}

    def reserve(self, sku, qty):
        """预占库存，成功返回 True，不足返回 False"""
        if self.stock.get(sku, 0) < qty:
            return False
        self.stock[sku] -= qty
        return True


class NotifyClient:
    def __init__(self, fail_times=0):
        self.fail_times = fail_times
        self.sent = []

    def send(self, user_id, text):
        """发送通知；fail_times>0 时前 N 次抛异常（模拟外部服务抖动）"""
        if self.fail_times > 0:
            self.fail_times -= 1
            raise ConnectionError("sms gateway timeout")
        self.sent.append((user_id, text))
        return True
