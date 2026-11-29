"""Shared helpers: login checks and simple error replies."""
from functools import wraps

from flask import jsonify, session


def error(message, code=400):
    return jsonify(error=message), code


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return error("Please log in first", 401)
        return view(*args, **kwargs)
    return wrapper


def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return error("Please log in first", 401)
        if not session.get("is_admin"):
            return error("Admins only", 403)
        return view(*args, **kwargs)
    return wrapper
