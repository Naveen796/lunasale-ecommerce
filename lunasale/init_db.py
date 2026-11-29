"""One-time setup: create all tables, then add sample products + an admin.

Usage:   python init_db.py
It uses the database settings in your .env file.
"""
import os

import pymysql

import seed
from config import Config

HERE = os.path.dirname(os.path.abspath(__file__))


def create_tables():
    with open(os.path.join(HERE, "schema.sql"), encoding="utf-8") as f:
        sql = "\n".join(line for line in f if not line.strip().startswith("--"))
    statements = [s.strip() for s in sql.split(";") if s.strip()]

    conn = pymysql.connect(host=Config.MYSQL_HOST, port=Config.MYSQL_PORT, user=Config.MYSQL_USER,
                           password=Config.MYSQL_PASSWORD, database=Config.MYSQL_DB, charset="utf8mb4")
    with conn.cursor() as cur:
        for stmt in statements:
            cur.execute(stmt)
    conn.commit()
    conn.close()
    print(f"Tables ready in database '{Config.MYSQL_DB}'")


if __name__ == "__main__":
    create_tables()
    seed.main()
    print("All done! Now run:  python app.py")
