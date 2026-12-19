# 接口事实表（lab5，唯一来源 `openapi.json` v1.0.0）

> 只记录 `openapi.json` 明示的字段/约束；`/api/_reset` 是测试专用复位口，不属于业务断言。来源列是 `openapi.json` 的完整 JSON 路径（分号分隔多处证据），可在原文件逐条核对。`F-xx` 编号供用例映射引用。

| 编号 | 接口 | 字段 | 类型 | 必填 | 枚举/范围/规则 | 来源 |
|---|---|---|---|---|---|---|
| F-01 | GET /api/products | status（查询参数） | string | 否 | 枚举 `on` / `off`；其他值应 400，不是空列表 | paths./api/products.get.parameters[0].schema.enum；paths./api/products.get.description |
| F-02 | GET /api/products | 200 total | integer | 是* | 返回的条目总数 | paths./api/products.get.responses.200.content.application/json.schema.properties.total |
| F-03 | GET /api/products | 200 items | array\<Product\> | 是* | 每个元素按 Product：id/name/price/stock/status | paths./api/products.get.responses.200.content.application/json.schema.properties.items.items.$ref=#/components/schemas/Product |
| F-04 | GET /api/products | 400 code | string | 说明规定 | 固定 `E_PARAM`（status 非 on/off） | paths./api/products.get.responses.400.description |
| F-05 | Product（列表项/详情） | id | integer | 是 | 商品标识 | components.schemas.Product.required；components.schemas.Product.properties.id.type |
| F-06 | Product | name | string | 是 | 商品名 | components.schemas.Product.required；components.schemas.Product.properties.name.type |
| F-07 | Product | price | number | 是 | 单价（元） | components.schemas.Product.required；components.schemas.Product.properties.price.type |
| F-08 | Product | stock | integer | 是 | 库存数量 | components.schemas.Product.required；components.schemas.Product.properties.stock.type |
| F-09 | Product | status | string | 是 | 枚举 `on` / `off` | components.schemas.Product.required；components.schemas.Product.properties.status.enum |
| F-10 | GET /api/products/{pid} | pid（路径参数） | integer | 是 | 商品标识 | paths./api/products/{pid}.get.parameters[0].schema.type；required=true |
| F-11 | GET /api/products/{pid} | 200 响应 | Product | 是 | 含 F-05~F-09 五字段 | paths./api/products/{pid}.get.responses.200.content.application/json.schema.$ref=#/components/schemas/Product |
| F-12 | GET /api/products/{pid} | 404 code | string | 是（Error） | 固定 `E_NOT_FOUND` | paths./api/products/{pid}.get.responses.404.description；content.application/json.schema.$ref=#/components/schemas/Error |
| F-13 | Error（404 响应体） | code、message | string、string | 两者都是 | Error.required 包含 code/message，均为 string | components.schemas.Error.required；components.schemas.Error.properties.code.type；components.schemas.Error.properties.message.type |
| F-14 | POST /api/orders | 请求体 | JSON object | 是 | Content-Type application/json；必须含 product_id、quantity | paths./api/orders.post.requestBody.required；requestBody.content.application/json.schema.required |
| F-15 | POST /api/orders | product_id | integer | 是 | 存在商品 id；不存在 404 E_NOT_FOUND | paths./api/orders.post.requestBody.content.application/json.schema.properties.product_id.type；paths./api/orders.post.responses.404.description |
| F-16 | POST /api/orders | quantity | integer | 是 | 最小值 1、最大值 99（两端包含 integer） | paths./api/orders.post.requestBody.content.application/json.schema.properties.quantity.type/minimum/maximum；schema.required |
| F-17 | POST /api/orders | 200 order_id | integer | 是 | 订单标识 | paths./api/orders.post.responses.200.content.application/json.schema.required；…properties.order_id.type |
| F-18 | POST /api/orders | 200 product_id、quantity | integer、integer | 是 | 回显已创建订单的商品和数量 | paths./api/orders.post.responses.200.content.application/json.schema.properties.product_id/quantity.type（同Order schema） |
| F-19 | POST /api/orders | 200 amount | number | 是 | `单价 × 数量`，四舍五入保留2位，**ROUND_HALF_UP** | paths./api/orders.post.responses.200.description；components.schemas.Order.properties.amount.description |
| F-20 | POST /api/orders | 200 state | string | 是 | 枚举固定 `created` | paths./api/orders.post.responses.200.content.application/json.schema.properties.state.enum |
| F-21 | POST /api/orders | 400 code | string | 说明规定 | 参数非法 `E_PARAM`（如 quantity 越界/类型非 integer） | paths./api/orders.post.responses.400.description |
| F-22 | POST /api/orders | 404 code | string | 说明规定 | 商品不存在 `E_NOT_FOUND` | paths./api/orders.post.responses.404.description |
| F-23 | POST /api/orders | 409 code | string | 说明规定 | 下架 `E_OFF_SHELF` 或库存不足 `E_NO_STOCK` | paths./api/orders.post.responses.409.description |
| F-24 | GET /api/orders/{oid} | oid（路径参数） | integer | 是 | 订单标识 | paths./api/orders/{oid}.get.parameters[0].schema.type；required=true |
| F-25 | GET /api/orders/{oid} | 200 响应 | Order | 是 | order_id/product_id/quantity/amount/state 五字段，规则同 F-17~F-20 | paths./api/orders/{oid}.get.responses.200.content.application/json.schema.$ref=#/components/schemas/Order |
| F-26 | GET /api/orders/{oid} | 404 code | string | 是（Error） | 不存在订单 `E_NOT_FOUND` | paths./api/orders/{oid}.get.responses.404.description；content.application/json.schema.$ref=#/components/schemas/Error |
| F-27 | 所有引用 Error 的响应 | code | string | 是 | 错误标识字符串（如 E_NOT_FOUND） | components.schemas.Error.required；components.schemas.Error.properties.code.type |
| F-28 | 所有引用 Error 的响应 | message | string | 是 | 可读错误消息 | components.schemas.Error.required；components.schemas.Error.properties.message.type |

\* F-02/F-03：GET 列表的200 schema 未单列 `required` 数组，但列出的固定响应结构就是 total+items；测试按实际协议结构断言两者同时存在且一致。

**最不确定的一行**：F-19 `amount`。OpenAPI 的 `amount` schema只有 `type:number`，舍入规则藏在 **200响应的 description** 与 `Order.properties.amount.description`，不是 validation 关键字，很容易漏读；我先以为 `round()`（银行家/二进制）即可，后来按描述“ROUND_HALF_UP”用 Decimal 复算 product_id=4 的 `0.125×1=0.125→0.13`，实测返回0.12，确认这是唯一的系统不符。由 F-19 反查才把断言写成规格期望而不是按返回值倒推。
