
"""Tiny database helper around PyMySQL.

One connection per request, stored on Flask's g, closed automatically.
"""
import pymysql
from flask import current_app, g


def get_db():
    if "db" not in g:
        cfg = current_app.config

        g.db = pymysql.connect(
            host=cfg["MYSQL_HOST"],
            port=cfg["MYSQL_PORT"],
            user=cfg["MYSQL_USER"],
            password=cfg["MYSQL_PASSWORD"],
            database=cfg["MYSQL_DB"],

            # Secure TLS connection for TiDB Cloud
            ssl_ca="/etc/ssl/certs/ca-certificates.crt",
            ssl_verify_cert=True,
            ssl_verify_identity=True,

            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False,
            charset="utf8mb4",
            init_command="SET time_zone = '+00:00'",
        )

    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql, params=(), one=False):
    """Run a SELECT and return rows (or a single row)."""
    with get_db().cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone() if one else cur.fetchall()


def execute(sql, params=()):
    """Run INSERT/UPDATE/DELETE, commit, and return the new row id."""
    db = get_db()
    with db.cursor() as cur:
        cur.execute(sql, params)
        new_id = cur.lastrowid
    db.commit()
    return new_id
