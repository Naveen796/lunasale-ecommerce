"""ORDERS route group: place order from cart, list my orders, view one,
cancel, and (admin) list all orders / change status."""
from flask import Blueprint, request, session

from db import get_db, query
from routes.cart import get_cart_id
from routes.utils import admin_required, error, login_required

orders_bp = Blueprint("orders", __name__)
STATUSES = ("placed", "shipped", "delivered", "cancelled")


def _with_items(order):
    order["items"] = query(
        "SELECT product_id, product_name, unit_price, quantity FROM order_items WHERE order_id=%s",
        (order["id"],),
    )
    return order


@orders_bp.post("")
@login_required
def place_order():
    """Turn the cart into an order. Runs as ONE transaction:
    lock stock -> create order -> copy items -> reduce stock -> empty cart."""
    data = request.get_json(silent=True) or {}
    name = (data.get("shipping_name") or "").strip()
    address = (data.get("shipping_address") or "").strip()
    phone = (data.get("phone") or "").strip()
    if not (name and address and phone):
        return error("Name, address and phone are required")

    user_id = session["user_id"]
    cart_id = get_cart_id(user_id)
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(
                """SELECT ci.product_id, ci.quantity, p.name, p.price, p.stock
                   FROM cart_items ci JOIN products p ON p.id = ci.product_id
                   WHERE ci.cart_id=%s FOR UPDATE""",
                (cart_id,),
            )
            items = cur.fetchall()
            if not items:
                db.rollback()
                return error("Your cart is empty")
            for it in items:
                if it["quantity"] > it["stock"]:
                    db.rollback()
                    return error(f"Not enough stock for {it['name']} (only {it['stock']} left)")

            total = round(sum(float(i["price"]) * i["quantity"] for i in items), 2)
            cur.execute(
                """INSERT INTO orders (user_id, total, shipping_name, shipping_address, phone)
                   VALUES (%s, %s, %s, %s, %s)""",
                (user_id, total, name, address, phone),
            )
            order_id = cur.lastrowid
            for it in items:
                cur.execute(
                    """INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (order_id, it["product_id"], it["name"], it["price"], it["quantity"]),
                )
                cur.execute("UPDATE products SET stock = stock - %s WHERE id=%s",
                            (it["quantity"], it["product_id"]))
            cur.execute("DELETE FROM cart_items WHERE cart_id=%s", (cart_id,))
        db.commit()
    except Exception:
        db.rollback()
        raise

    order = query("SELECT * FROM orders WHERE id=%s", (order_id,), one=True)
    return {"order": _with_items(order)}, 201


@orders_bp.get("")
@login_required
def my_orders():
    rows = query("SELECT * FROM orders WHERE user_id=%s ORDER BY created_at DESC, id DESC",
                 (session["user_id"],))
    return {"orders": [_with_items(o) for o in rows]}


@orders_bp.get("/<int:oid>")
@login_required
def get_order(oid):
    order = query("SELECT * FROM orders WHERE id=%s", (oid,), one=True)
    if not order or (order["user_id"] != session["user_id"] and not session.get("is_admin")):
        return error("Order not found", 404)
    return {"order": _with_items(order)}


@orders_bp.post("/<int:oid>/cancel")
@login_required
def cancel_order(oid):
    """Customers can cancel while the order is still 'placed'. Stock goes back."""
    order = query("SELECT * FROM orders WHERE id=%s AND user_id=%s",
                  (oid, session["user_id"]), one=True)
    if not order:
        return error("Order not found", 404)
    if order["status"] != "placed":
        return error("Only orders that have not shipped can be cancelled")
    db = get_db()
    with db.cursor() as cur:
        cur.execute("UPDATE orders SET status='cancelled' WHERE id=%s", (oid,))
        cur.execute(
            """UPDATE products p JOIN order_items oi ON oi.product_id = p.id
               SET p.stock = p.stock + oi.quantity WHERE oi.order_id=%s""", (oid,))
    db.commit()
    return get_order(oid)


# ---------- admin ----------
@orders_bp.get("/all")
@admin_required
def all_orders():
    rows = query(
        """SELECT o.*, u.email FROM orders o JOIN users u ON u.id=o.user_id
           ORDER BY o.created_at DESC, o.id DESC LIMIT 200""")
    return {"orders": [_with_items(o) for o in rows]}


@orders_bp.put("/<int:oid>/status")
@admin_required
def set_status(oid):
    status = (request.get_json(silent=True) or {}).get("status")
    if status not in STATUSES:
        return error(f"Status must be one of: {', '.join(STATUSES)}")
    order = query("SELECT id, status FROM orders WHERE id=%s", (oid,), one=True)
    if not order:
        return error("Order not found", 404)
    if order["status"] == "cancelled" and status != "cancelled":
        return error("A cancelled order cannot be re-opened")
    db = get_db()
    with db.cursor() as cur:
        cur.execute("UPDATE orders SET status=%s WHERE id=%s", (status, oid))
        if status == "cancelled" and order["status"] != "cancelled":
            cur.execute(
                """UPDATE products p JOIN order_items oi ON oi.product_id = p.id
                   SET p.stock = p.stock + oi.quantity WHERE oi.order_id=%s""", (oid,))
    db.commit()
    return get_order(oid)
