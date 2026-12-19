"""实验 5 被测接口（本地运行，只监听 127.0.0.1:5050）

启动：python app/api.py
接口行为以 openapi.json 为唯一规格；本文件按规格实现。
需要靠你写的断言发现（不告诉你是哪个）。
"""
from decimal import Decimal, ROUND_HALF_UP

from flask import Flask, jsonify, request

app = Flask(__name__)

PRODUCTS = {
    1: {"id": 1, "name": "机械键盘", "price": 399.0, "stock": 12, "status": "on"},
    2: {"id": 2, "name": "人体工学椅", "price": 1299.0, "stock": 0, "status": "on"},
    3: {"id": 3, "name": "显示器支架", "price": 159.0, "stock": 5, "status": "off"},
    4: {"id": 4, "name": "贴纸", "price": 0.125, "stock": 100, "status": "on"},
}

ORDERS = {}
NEXT_ID = [1000]
_INIT_STOCK = {pid: p["stock"] for pid, p in PRODUCTS.items()}


@app.get("/api/products")
def list_products():
    status = request.args.get("status")
    if status is not None and status not in ("on", "off"):
        return jsonify({"code": "E_PARAM", "message": "status must be on|off"}), 400
    items = [p for p in PRODUCTS.values() if status is None or p["status"] == status]
    return jsonify({"total": len(items), "items": items}), 200


@app.get("/api/products/<int:pid>")
def get_product(pid):
    p = PRODUCTS.get(pid)
    if p is None:
        return jsonify({"code": "E_NOT_FOUND", "message": "product not found"}), 404
    return jsonify(p), 200


@app.post("/api/orders")
def create_order():
    body = request.get_json(silent=True) or {}
    pid = body.get("product_id")
    qty = body.get("quantity")
    if not isinstance(pid, int) or isinstance(pid, bool) or not isinstance(qty, int) or isinstance(qty, bool):
        return jsonify({"code": "E_PARAM", "message": "product_id/quantity must be int"}), 400
    if qty < 1 or qty > 99:
        return jsonify({"code": "E_PARAM", "message": "quantity must be 1..99"}), 400
    p = PRODUCTS.get(pid)
    if p is None:
        return jsonify({"code": "E_NOT_FOUND", "message": "product not found"}), 404
    if p["status"] != "on":
        return jsonify({"code": "E_OFF_SHELF", "message": "product off shelf"}), 409
    if p["stock"] < qty:
        return jsonify({"code": "E_NO_STOCK", "message": "insufficient stock"}), 409
    p["stock"] -= qty
    NEXT_ID[0] += 1
    # BUG-01 (lab9 CI copy): the contract requires decimal ROUND_HALF_UP to cents.
    # Python's binary round() is half-even, so 0.125 became 0.12 instead of 0.13.
    amount = (Decimal(str(p["price"])) * qty).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    order = {"order_id": NEXT_ID[0], "product_id": pid, "quantity": qty,
             "amount": float(amount), "state": "created"}
    ORDERS[order["order_id"]] = order
    return jsonify(order), 200


@app.post("/api/_reset")
def reset_state():
    """仅测试用：把库存/订单/自增 id 复位到初始值。

    每轮 pytest 之前调一次，避免上一轮下单把库存扣光后出现大量伪 409。
    生产环境不会有这个接口，不要把它当业务接口断言。
    """
    for pid, init in _INIT_STOCK.items():
        PRODUCTS[pid]["stock"] = init
    ORDERS.clear()
    NEXT_ID[0] = 1000
    return jsonify({"ok": True}), 200


@app.get("/api/orders/<int:oid>")
def get_order(oid):
    o = ORDERS.get(oid)
    if o is None:
        return jsonify({"code": "E_NOT_FOUND", "message": "order not found"}), 404
    return jsonify(o), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False, threaded=True)
