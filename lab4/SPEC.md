# 需求：下单服务（唯一规格来源）

> 本文件是该实验**唯一的需求依据**：判断"这是缺陷还是需求"只看这里的 R1–R7，不看代码注释。

## 接口

```python
OrderService(inventory, notify).place_order(user_id, sku, qty, unit_price) -> dict
```

## 规则

| 编号 | 规则 |
|---|---|
| R1 | `qty <= 0` → 抛 `OrderError("qty must be positive")`，**不调用**库存与通知 |
| R2 | 库存预占失败（`inventory.reserve` 返回 False）→ 抛 `OrderError("out of stock")`，**不发通知** |
| R3 | 预占成功 → 计算 `total = qty * unit_price`，金额按两位小数展示（通知文案 `%.2f`） |
| R4 | 通知发送使用 `notify.send(user_id, text)`，**恰好调用 1 次**，文案含总额 |
| R5 | **通知失败不影响订单成立**：`notify.send` 抛 `ConnectionError` 时，订单仍然创建成功，`notified=False` |
| R6 | 成功返回 `{"status": "created", "notified": <bool>, "total": <float>}`，`status` 固定 `created` |
| R7 | 库存预占与通知是两个外部依赖，本服务**不负责重试**；重试属于上层策略，不在本节范围 |

## 外部依赖契约（用于设计 Stub）

```python
InventoryClient.reserve(sku, qty) -> bool      # 够就扣减并返回 True，不够返回 False，不抛异常
NotifyClient.send(user_id, text) -> bool       # 成功返回 True；网关超时抛 ConnectionError
```

## 明确不在本节范围（不要当缺陷报）

- 金额精度：`total` 用浮点乘法（`0.1 * 3` 之类的精度问题属实验 1/5 的范围，本节不判）；
- 并发与幂等：单线程同步实现；
- 真实库存/短信服务：本节全部用 Stub / Mock，**禁止连真实服务**。

## 三策略对比的事实基线（`app/integration_demo/`）

`integration_demo` 里含 **1 处缺陷**。三策略的"缺陷最早发现层级"必须来自你实跑：

- 自底向上：先测 C，再测 B、A —— 单独测 C 时它只打印 `0`，**不会报错**；
- 自顶向下：先测 A —— A 拿到 `0` 继续算，可能也不报错；
- 一次集成（大爆炸）：三条一起跑 —— 业务断言（B 层）才会暴露差异。

所以"缺陷最早暴露在 C 层"是不成立的；写对比表前先各跑一遍，**把层级和现象写实**，
不要照抄"自底向上最早发现"这类书上结论。
