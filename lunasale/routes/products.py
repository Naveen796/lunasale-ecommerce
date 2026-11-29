"""PRODUCTS route group: list/search (public) + create/update/delete (admin)."""
from flask import Blueprint, request

from db import execute, query
from routes.utils import admin_required, error

products_bp = Blueprint("products", __name__)

SORTS = {
    "newest": "created_at DESC",
    "price_asc": "price ASC",
    "price_desc": "price DESC",
    "name": "name ASC",
}


def _clean(data, partial=False):
    """Check product fields. Returns (fields_dict, error_message)."""
    fields = {}
    if "name" in data or not partial:
        name = (data.get("name") or "").strip()
        if not name:
            return None, "Product name is required"
        fields["name"] = name
    if "price" in data or not partial:
        try:
            price = round(float(data.get("price")), 2)
            if price < 0:
                raise ValueError
        except (TypeError, ValueError):
            return None, "Price must be a positive number"
        fields["price"] = price
    if "stock" in data or not partial:
        try:
            stock = int(data.get("stock", 0))
            if stock < 0:
                raise ValueError
        except (TypeError, ValueError):
            return None, "Stock must be 0 or more"
        fields["stock"] = stock
    for key in ("description", "category", "image_url"):
        if key in data:
            fields[key] = (data.get(key) or "").strip() or None
    if not partial and not fields.get("category"):
        fields["category"] = "General"
    return fields, None


@products_bp.get("")
def list_products():
    """GET /api/products?q=shoe&category=Fashion&sort=price_asc&page=1"""
    q = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip()
    sort = SORTS.get(request.args.get("sort"), SORTS["newest"])
    page = max(int(request.args.get("page", 1) or 1), 1)
    per_page = min(max(int(request.args.get("per_page", 12) or 12), 1), 50)

    where, params = [], []
    if q:
        where.append("(name LIKE %s OR description LIKE %s)")
        params += [f"%{q}%", f"%{q}%"]
    if category:
        where.append("category = %s")
        params.append(category)
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    total = query(f"SELECT COUNT(*) AS n FROM products {where_sql}", params, one=True)["n"]
    rows = query(
        f"SELECT * FROM products {where_sql} ORDER BY {sort} LIMIT %s OFFSET %s",
        params + [per_page, (page - 1) * per_page],
    )
    return {"products": rows, "total": total, "page": page,
            "pages": max((total + per_page - 1) // per_page, 1)}


@products_bp.get("/categories")
def categories():
    rows = query("SELECT DISTINCT category FROM products ORDER BY category")
    return {"categories": [r["category"] for r in rows]}


@products_bp.get("/<int:pid>")
def get_product(pid):
    product = query("SELECT * FROM products WHERE id=%s", (pid,), one=True)
    if not product:
        return error("Product not found", 404)
    return {"product": product}


@products_bp.post("")
@admin_required
def create_product():
    fields, msg = _clean(request.get_json(silent=True) or {})
    if msg:
        return error(msg)
    cols = ", ".join(fields)
    marks = ", ".join(["%s"] * len(fields))
    pid = execute(f"INSERT INTO products ({cols}) VALUES ({marks})", tuple(fields.values()))
    return get_product(pid), 201


@products_bp.put("/<int:pid>")
@admin_required
def update_product(pid):
    if not query("SELECT id FROM products WHERE id=%s", (pid,), one=True):
        return error("Product not found", 404)
    fields, msg = _clean(request.get_json(silent=True) or {}, partial=True)
    if msg:
        return error(msg)
    if not fields:
        return error("Nothing to update")
    sets = ", ".join(f"{k}=%s" for k in fields)
    execute(f"UPDATE products SET {sets} WHERE id=%s", (*fields.values(), pid))
    return get_product(pid)


@products_bp.delete("/<int:pid>")
@admin_required
def delete_product(pid):
    if not query("SELECT id FROM products WHERE id=%s", (pid,), one=True):
        return error("Product not found", 404)
    execute("DELETE FROM products WHERE id=%s", (pid,))
    return {"message": "Product deleted"}
