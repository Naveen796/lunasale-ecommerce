"""Luna Sale - E-commerce backend & web app (Flask + MySQL).

Run locally:  python app.py   ->  http://127.0.0.1:5000
"""
from datetime import datetime
from decimal import Decimal

from flask import Flask, jsonify, render_template, request
from flask.json.provider import DefaultJSONProvider

from config import Config
from db import close_db
from routes.auth import auth_bp
from routes.products import products_bp
from routes.cart import cart_bp
from routes.orders import orders_bp


class JSONProvider(DefaultJSONProvider):
    """Send DECIMAL prices as numbers and times as UTC ISO strings in JSON
    (the browser then shows them in the visitor's own time zone)."""

    @staticmethod
    def default(o):
        if isinstance(o, Decimal):
            return float(o)
        if isinstance(o, datetime):
            return o.isoformat() + "Z"
        return DefaultJSONProvider.default(o)


def create_app():
    app = Flask(__name__)
    app.json_provider_class = JSONProvider
    app.json = JSONProvider(app)
    app.config.from_object(Config)
    app.teardown_appcontext(close_db)

    # --- API route groups (each feature lives in its own file) ---
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(products_bp, url_prefix="/api/products")
    app.register_blueprint(cart_bp, url_prefix="/api/cart")
    app.register_blueprint(orders_bp, url_prefix="/api/orders")

    # --- Pages (HTML shells; JavaScript fills them from the API) ---
    pages = {
        "/": "index.html",
        "/product/<int:pid>": "product.html",
        "/cart": "cart.html",
        "/checkout": "checkout.html",
        "/orders": "orders.html",
        "/login": "login.html",
        "/register": "register.html",
        "/admin": "admin.html",
    }
    for i, (url, tpl) in enumerate(pages.items()):
        app.add_url_rule(url, f"page_{i}", lambda tpl=tpl, **_: render_template(tpl))

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.errorhandler(404)
    def not_found(_e):
        if request.path.startswith("/api/"):
            return jsonify(error="Not found"), 404
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def server_error(_e):
        return jsonify(error="Something went wrong on the server"), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
