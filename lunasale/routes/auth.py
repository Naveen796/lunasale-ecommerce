"""AUTH route group: sign up, log in, log out, who am I."""
import re

import pymysql
from flask import Blueprint, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from db import execute, query
from routes.utils import error, login_required

auth_bp = Blueprint("auth", __name__)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _public(user):
    return {"id": user["id"], "name": user["name"], "email": user["email"],
            "is_admin": bool(user["is_admin"])}


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name or not EMAIL_RE.match(email):
        return error("Enter your name and a valid email")
    if len(password) < 6:
        return error("Password must be at least 6 characters")

    try:
        user_id = execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            (name, email, generate_password_hash(password)),
        )
    except pymysql.err.IntegrityError:
        return error("That email is already registered", 409)

    user = query("SELECT * FROM users WHERE id=%s", (user_id,), one=True)
    session.clear()
    session.update(user_id=user["id"], is_admin=bool(user["is_admin"]))
    return {"user": _public(user)}, 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = query("SELECT * FROM users WHERE email=%s", (email,), one=True)
    if not user or not check_password_hash(user["password_hash"], password):
        return error("Wrong email or password", 401)

    session.clear()
    session.update(user_id=user["id"], is_admin=bool(user["is_admin"]))
    return {"user": _public(user)}


@auth_bp.post("/logout")
def logout():
    session.clear()
    return {"message": "Logged out"}


@auth_bp.get("/me")
def me():
    if "user_id" not in session:
        return {"user": None}
    user = query("SELECT * FROM users WHERE id=%s", (session["user_id"],), one=True)
    if not user:
        session.clear()
        return {"user": None}
    return {"user": _public(user)}


@auth_bp.put("/me")
@login_required
def update_me():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return error("Name cannot be empty")
    execute("UPDATE users SET name=%s WHERE id=%s", (name, session["user_id"]))
    return me()
