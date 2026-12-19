# 价格计算规格（唯一事实来源）

> 本文件是实验 1 的唯一规格。测试断言必须以本文件为依据；AI 编造出本文件没有的行为，属幻觉。

## 1. apply_discount(amount, rate)

| 项 | 规则 |
|---|---|
| amount | 原价，单位元，**>= 0**；负数 → `ValueError` |
| rate | 折扣力度，取值 **0 ~ 0.30**（含端点）；小于 0 或大于 0.30 → `ValueError` |
| 返回 | `amount * (1 - rate)`，**四舍五入保留 2 位小数**（ROUND_HALF_UP） |
| 边界示例 | 0 元 → 0.0；rate=0.30 合法；rate=0.31 抛错 |

## 2. calc_tax(amount, category)

| category | 税率 |
|---|---|
| general | 0.13 |
| agri | 0.09 |
| service | 0.06 |

- amount < 0 → `ValueError`
- category 不在上表 → `ValueError`（错误信息含 "unknown category"）
- 返回：`amount * 税率`，保留 2 位小数

## 3. final_price(amount, rate, category, is_member=False)

- 先 `apply_discount`，再对**折后价**计税，两者相加
- `is_member=True` 时总额再减 5 元；**减到负数时按 0 计**
- 返回保留 2 位小数

## 4. 规格未定义、因此不得断言的行为

- 不做库存判断
- 不做优惠券叠加
- 不校验 category 大小写（`"General"` 属于未知品类，抛错）
- 不保留超过 2 位小数
