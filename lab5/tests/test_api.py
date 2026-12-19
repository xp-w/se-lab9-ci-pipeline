"""实验 5 终稿：事实表驱动的本地接口测试（只打 127.0.0.1:5050）。

注释中的 F-xx 指向 facts.md / openapi.json。保留原始 autouse 复位 fixture，防止模块级库存跨用例污染。
amount 期望严格按 openapi 的 ROUND_HALF_UP 用 Decimal 算，不用实现里的 round 倒推。
"""
from decimal import Decimal, ROUND_HALF_UP

import pytest
import requests

BASE = "http://127.0.0.1:5050"
PRODUCT_FIELDS = {"id", "name", "price", "stock", "status"}
ORDER_FIELDS = {"order_id", "product_id", "quantity", "amount", "state"}


@pytest.fixture(autouse=True)
def _reset_server_state():
    """每条用例前复位库存/订单；连不上是环境问题，应让用例失败得清楚。"""
    try:
        r = requests.post(BASE + "/api/_reset", timeout=5)
        assert r.status_code == 200 and r.json() == {"ok": True}
    except requests.RequestException as e:
        pytest.fail("被测服务未启动或 5050 不可达：%s" % e)


def _expected_amount(unit_price, qty):
    """F-19：单价×数量，Decimal 精确乘积，ROUND_HALF_UP 到两位，再转 number(float)。"""
    value = Decimal(str(unit_price)) * Decimal(qty)
    return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _assert_product_schema(p):
    # F-05~F-09：Product 五个必填字段的类型与状态枚举
    assert PRODUCT_FIELDS <= set(p)
    assert isinstance(p["id"], int) and not isinstance(p["id"], bool)
    assert isinstance(p["name"], str)
    assert isinstance(p["price"], (int, float)) and not isinstance(p["price"], bool)
    assert isinstance(p["stock"], int) and not isinstance(p["stock"], bool)
    assert p["status"] in ("on", "off")


def _assert_order_schema(o):
    # F-17~F-20：Order 五个必填字段的类型/枚举（amount 数值另行按 F-19 算）
    assert o.keys() == ORDER_FIELDS
    assert isinstance(o["order_id"], int) and not isinstance(o["order_id"], bool)
    assert isinstance(o["product_id"], int) and not isinstance(o["product_id"], bool)
    assert isinstance(o["quantity"], int) and not isinstance(o["quantity"], bool)
    assert isinstance(o["amount"], (int, float)) and not isinstance(o["amount"], bool)
    assert o["state"] == "created"


def test_list_products_ok():
    # F-02/F-03/F-05~F-09：无过滤列表 total==len(items)，逐项校验 Product
    r = requests.get(BASE + "/api/products", timeout=5)
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"total", "items"}
    assert isinstance(body["total"], int) and not isinstance(body["total"], bool)
    assert isinstance(body["items"], list)
    assert body["total"] == len(body["items"])
    for p in body["items"]:
        _assert_product_schema(p)


@pytest.mark.parametrize("want", ["on", "off"])
def test_list_products_filter_enum(want):
    # F-01：status 查询参数合法枚举；过滤结果应是全量里对应 status 的精确子集
    all_items = requests.get(BASE + "/api/products", timeout=5).json()["items"]
    r = requests.get(BASE + "/api/products", params={"status": want}, timeout=5)
    assert r.status_code == 200
    body = r.json()
    expected = [p for p in all_items if p["status"] == want]
    assert body["total"] == len(body["items"]) == len(expected)
    assert [p["id"] for p in body["items"]] == [p["id"] for p in expected]
    assert all(p["status"] == want for p in body["items"])


@pytest.mark.parametrize("bad_status", ["maybe", "ON", ""])
def test_list_products_invalid_status_is_400_e_param(bad_status):
    # F-01/F-04：非 on/off（含大小写不符/空）→400 + E_PARAM，不是空列表200
    r = requests.get(BASE + "/api/products", params={"status": bad_status}, timeout=5)
    assert r.status_code == 400
    body = r.json()
    assert body["code"] == "E_PARAM"
    assert isinstance(body["message"], str)


def test_product_detail_ok():
    # F-10/F-11/F-05~F-09：已存在 pid 的 200 返回 Product，路径标识与响应一致
    r = requests.get(BASE + "/api/products/1", timeout=5)
    assert r.status_code == 200
    p = r.json()
    _assert_product_schema(p)
    assert p["id"] == 1


def test_product_detail_404_error_shape():
    # F-10/F-12/F-13/F-27/F-28：不存在资源→404 + Error.code/message 都是 string
    r = requests.get(BASE + "/api/products/999", timeout=5)
    assert r.status_code == 404
    body = r.json()
    assert body["code"] == "E_NOT_FOUND"
    assert isinstance(body["code"], str) and isinstance(body["message"], str)
    assert body["message"]


def test_create_order_happy_path():
    # F-14/F-15/F-16(quantity=1下界)/F-17~F-20：正常下单，五字段+金额+state，并回查订单
    p = requests.get(BASE + "/api/products/1", timeout=5).json()
    r = requests.post(BASE + "/api/orders", json={"product_id": 1, "quantity": 1}, timeout=5)
    assert r.status_code == 200
    o = r.json()
    _assert_order_schema(o)
    assert o["product_id"] == 1 and o["quantity"] == 1
    assert o["amount"] == pytest.approx(_expected_amount(p["price"], 1))
    # F-24/F-25：按返回的 order_id 回查，五字段值一致
    g = requests.get(BASE + "/api/orders/%d" % o["order_id"], timeout=5)
    assert g.status_code == 200
    assert g.json() == o


def test_create_order_quantity_upper_bound_99():
    # F-16 上界99合法（包含）且 F-19：0.125×99=12.375→HALF_UP 12.38
    p = requests.get(BASE + "/api/products/4", timeout=5).json()
    r = requests.post(BASE + "/api/orders", json={"product_id": 4, "quantity": 99}, timeout=5)
    assert r.status_code == 200
    o = r.json()
    _assert_order_schema(o)
    assert o["product_id"] == 4 and o["quantity"] == 99
    assert o["amount"] == pytest.approx(_expected_amount(p["price"], 99))


@pytest.mark.parametrize("bad_qty", [0, 100, -1, "1", 1.5])
def test_create_order_invalid_quantity_is_400_e_param(bad_qty):
    # F-16/F-21：integer 且 1..99；越界0/100、负数、字符串、小数都拒绝为400 E_PARAM
    r = requests.post(BASE + "/api/orders", json={"product_id": 1, "quantity": bad_qty}, timeout=5)
    assert r.status_code == 400
    assert r.json()["code"] == "E_PARAM"


def test_create_order_missing_product_id_is_400_e_param():
    # F-14/F-15/F-21：requestBody required 的 product_id 缺失，不得创建订单
    r = requests.post(BASE + "/api/orders", json={"quantity": 1}, timeout=5)
    assert r.status_code == 400
    assert r.json()["code"] == "E_PARAM"


def test_create_order_nonexistent_product_is_404():
    # F-15/F-22：product_id 类型合法但不存在→404 E_NOT_FOUND
    r = requests.post(BASE + "/api/orders", json={"product_id": 999, "quantity": 1}, timeout=5)
    assert r.status_code == 404
    assert r.json()["code"] == "E_NOT_FOUND"


def test_create_order_off_shelf_product_is_409():
    # F-23：商品3存在但 status=off，下单→409 E_OFF_SHELF
    r = requests.post(BASE + "/api/orders", json={"product_id": 3, "quantity": 1}, timeout=5)
    assert r.status_code == 409
    assert r.json()["code"] == "E_OFF_SHELF"


def test_create_order_insufficient_stock_is_409():
    # F-23：商品2 on 但库存0，qty1 超出库存→409 E_NO_STOCK（不是参数错误E_PARAM）
    r = requests.post(BASE + "/api/orders", json={"product_id": 2, "quantity": 1}, timeout=5)
    assert r.status_code == 409
    assert r.json()["code"] == "E_NO_STOCK"


def test_get_missing_order_is_404_error_shape():
    # F-24/F-26/F-13：不存在的订单→404 + E_NOT_FOUND，Error code/message 为字符串
    r = requests.get(BASE + "/api/orders/999999", timeout=5)
    assert r.status_code == 404
    body = r.json()
    assert body["code"] == "E_NOT_FOUND"
    assert isinstance(body["message"], str) and body["message"]


def test_create_order_amount_round_half_up():
    # F-19（核心缺陷断言）：商品4单价0.125，qty=1，规格 0.125→0.13；实际 round 得0.12
    p = requests.get(BASE + "/api/products/4", timeout=5).json()
    assert p["price"] == pytest.approx(0.125)       # 先确认输入的单价事实
    r = requests.post(BASE + "/api/orders", json={"product_id": 4, "quantity": 1}, timeout=5)
    assert r.status_code == 200
    o = r.json()
    _assert_order_schema(o)
    expected = _expected_amount(p["price"], 1)
    assert expected == pytest.approx(0.13)          # 规格按 HALF_UP 应得0.13
    assert o["amount"] == pytest.approx(expected)   # 实际返回0.12 → 本条应红，是系统缺陷证据
