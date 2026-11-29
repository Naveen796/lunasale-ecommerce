"""Fill the database with sample products and an admin account.

Run once after schema.sql:   python seed.py
Admin login it creates:      admin@lunasale.com / admin123   (change it!)
"""
import pymysql
from werkzeug.security import generate_password_hash

from config import Config

PRODUCTS = [
    ("Wireless Earbuds Pro", "Bluetooth 5.3 earbuds with noise cancellation and 30-hour battery.", "Electronics", 2499, 40),
    ("Smart Watch Fit", "Heart-rate, SpO2, sleep tracking and 7-day battery. Water resistant.", "Electronics", 3299, 25),
    ("Power Bank 20000mAh", "Fast-charging power bank with USB-C PD 22.5W.", "Electronics", 1499, 60),
    ("Mechanical Keyboard", "RGB backlit keyboard with blue switches, 87 keys.", "Electronics", 2799, 18),
    ("Classic Cotton T-Shirt", "100% cotton, regular fit, breathable everyday tee.", "Fashion", 499, 120),
    ("Denim Jacket", "Light-wash denim jacket with button front.", "Fashion", 1899, 30),
    ("Running Shoes", "Lightweight cushioned running shoes for daily training.", "Fashion", 2299, 35),
    ("Leather Wallet", "Slim genuine-leather wallet with RFID protection.", "Fashion", 799, 50),
    ("Stainless Steel Bottle", "1 litre insulated bottle, keeps drinks cold for 24 hours.", "Home", 649, 80),
    ("Ceramic Coffee Mug Set", "Set of 4 matte-finish 350ml mugs.", "Home", 899, 40),
    ("LED Desk Lamp", "Dimmable desk lamp with 3 colour modes and USB charging port.", "Home", 1199, 28),
    ("Scented Candle Trio", "Lavender, vanilla and sandalwood soy candles.", "Home", 699, 45),
    ("Atomic Habits (Paperback)", "James Clear's guide to building good habits.", "Books", 399, 70),
    ("Python Crash Course", "Hands-on, project-based introduction to programming.", "Books", 899, 22),
    ("Yoga Mat 6mm", "Non-slip, eco-friendly TPE yoga mat with carry strap.", "Sports", 999, 33),
    ("Adjustable Dumbbells", "Pair of 5 kg adjustable dumbbells for home workouts.", "Sports", 1799, 15),
]


def main():
    conn = pymysql.connect(host=Config.MYSQL_HOST, port=Config.MYSQL_PORT, user=Config.MYSQL_USER,
                           password=Config.MYSQL_PASSWORD, database=Config.MYSQL_DB, charset="utf8mb4")
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM products")
        if cur.fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO products (name, description, category, price, stock) VALUES (%s,%s,%s,%s,%s)",
                PRODUCTS)
            print(f"Added {len(PRODUCTS)} products")
        else:
            print("Products already exist - skipped")

        cur.execute("SELECT id FROM users WHERE email='admin@lunasale.com'")
        if not cur.fetchone():
            cur.execute(
                "INSERT INTO users (name, email, password_hash, is_admin) VALUES (%s,%s,%s,1)",
                ("Store Admin", "admin@lunasale.com", generate_password_hash("admin123")))
            print("Created admin: admin@lunasale.com / admin123")
        else:
            print("Admin already exists - skipped")
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
