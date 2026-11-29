"""CART route group: view cart, add item, change quantity, remove item, empty cart."""
from flask import Blueprint, request, session

from db import execute, query
from routes.utils import error, login_required

cart_bp = Blueprint("cart", __name__)


def get_cart_id(user_id):
    """Every user has exactly one cart; create it the first time."""
    row = query("SELECT id FROM carts WHERE user_id=%s", (user_id,), one=True)
    if row:
        return row["id"]
    return execute("INSERT INTO carts (user_id) VALUES (%s)", (user_id,))


def cart_summary(user_id):
    cart_id = get_cart_id(user_id)
    items = query(
        """SELECT ci.id, ci.product_id, ci.quantity,
                  p.name, p.price, p.image_url, p.stock,
                  (p.price * ci.quantity) AS line_total
           FROM cart_items ci JOIN products p ON p.id = ci.product_id
           WHERE ci.cart_id=%s ORDER BY ci.id""",
        (cart_id,),
    )
    total = round(sum(float(i["line_total"]) for i in items), 2)
    count = sum(i["quantity"] for i in items)
    return {"items": items, "total": total, "count": count}


def _quantity(value):
    try:
        qty = int(value)
    except (TypeError, ValueError):
        return None
    return qty if qty >= 1 else None


@cart_bp.get("")
@login_required
def view_cart():
    return cart_summary(session["user_id"])


@cart_bp.post("/items")
@login_required
def add_item():
    data = request.get_json(silent=True) or {}
    qty = _quantity(data.get("quantity", 1))
    if not qty:
        return error("Quantity must be 1 or more")
    product = query("SELECT id, stock FROM products WHERE id=%s",
                    (data.get("product_id"),), one=True)
    if not product:
        return error("Product not found", 404)

    cart_id = get_cart_id(session["user_id"])
    existing = query("SELECT quantity FROM cart_items WHERE cart_id=%s AND product_id=%s",
                     (cart_id, product["id"]), one=True)
    new_qty = qty + (existing["quantity"] if existing else 0)
    if new_qty > product["stock"]:
        return error(f"Only {product['stock']} left in stock")

    execute(
        """INSERT INTO cart_items (cart_id, product_id, quantity) VALUES (%s, %s, %s)
           ON DUPLICATE KEY UPDATE quantity=%s""",
        (cart_id, product["id"], new_qty, new_qty),
    )
    return cart_summary(session["user_id"]), 201


@cart_bp.put("/items/<int:item_id>")
@login_required
def update_item(item_id):
    qty = _quantity((request.get_json(silent=True) or {}).get("quantity"))
    if not qty:
        return error("Quantity must be 1 or more")
    cart_id = get_cart_id(session["user_id"])
    item = query(
        """SELECT ci.id, p.stock FROM cart_items ci JOIN products p ON p.id=ci.product_id
           WHERE ci.id=%s AND ci.cart_id=%s""", (item_id, cart_id), one=True)
    if not item:
        return error("Item not in your cart", 404)
    if qty > item["stock"]:
        return error(f"Only {item['stock']} left in stock")
    execute("UPDATE cart_items SET quantity=%s WHERE id=%s", (qty, item_id))
    return cart_summary(session["user_id"])


@cart_bp.delete("/items/<int:item_id>")
@login_required
def remove_item(item_id):
    cart_id = get_cart_id(session["user_id"])
    execute("DELETE FROM cart_items WHERE id=%s AND cart_id=%s", (item_id, cart_id))
    return cart_summary(session["user_id"])


@cart_bp.delete("")
@login_required
def clear_cart():
    execute("DELETE FROM cart_items WHERE cart_id=%s", (get_cart_id(session["user_id"]),))
    return cart_summary(session["user_id"])
