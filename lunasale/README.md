# Luna Sale: E-Commerce Backend & Web App

**Python · Flask · MySQL · JavaScript**

A complete online shop. Customers can sign up, log in, search products, add items to a cart and place orders. Admins can add, edit and delete products and change order status.

---

## 1. What's inside

```
lunasale/
├── app.py                 ← starts the website, connects all route groups
├── config.py              ← reads settings from .env
├── db.py                  ← connects to MySQL
├── schema.sql             ← the 6 database tables
├── init_db.py             ← one-time setup: creates tables + sample data
├── seed.py                ← 16 sample products + admin account
├── routes/
│   ├── auth.py            ← sign up, log in, log out
│   ├── products.py        ← list, search, create, update, delete products
│   ├── cart.py            ← view cart, add, change quantity, remove
│   ├── orders.py          ← place order, my orders, cancel, admin status
│   └── utils.py           ← "must be logged in" / "must be admin" checks
├── templates/             ← HTML pages
├── static/css/style.css   ← responsive design
├── static/js/app.js       ← front-end logic (talks to the API with fetch)
├── requirements.txt
├── .env.example           ← copy to .env and add your password
└── pythonanywhere_wsgi.py ← used when putting the site online
```

### Database tables (how they connect)

```
users ──1:1── carts ──1:many── cart_items ──many:1── products
  │                                                     │
  └──1:many── orders ──1:many── order_items ──many:1────┘
```

- **users**: name, email, hashed password, admin flag
- **products**: name, description, category, price, stock, image URL
- **carts** / **cart_items**: each user has one cart holding products + quantities
- **orders** / **order_items**: a placed order. Each item's price is saved at purchase time, so later price changes don't affect old orders.

---

## 2. Run it on your laptop (Windows)

### Step 1: Install the tools (one time)
1. **Python 3.10+**: https://www.python.org/downloads/ → tick **"Add Python to PATH"** during install.
2. **MySQL Server 8**: https://dev.mysql.com/downloads/installer/ → choose "Server only" (or "Developer Default" to get MySQL Workbench too). **Remember the root password you set.**

### Step 2: Open a terminal in the project folder
Open the `lunasale` folder in File Explorer → click the address bar → type `cmd` → press Enter.

### Step 3: Create a virtual environment and install packages
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
You should now see `(venv)` at the start of the line.

### Step 4: Create the database
Open **MySQL Command Line Client** (or Workbench), log in with your root password, then type:
```sql
CREATE DATABASE lunasale;
```

### Step 5: Add your settings
Copy `.env.example` and rename the copy to `.env`. Open it in Notepad and fill in:
```
SECRET_KEY=any-long-random-text-like-k2j3h4k2j3h4kjh
MYSQL_PASSWORD=the-root-password-you-set
```

### Step 6: Create the tables and sample products
```
python init_db.py
```
You should see:
```
Tables ready in database 'lunasale'
Added 16 products
Created admin: admin@lunasale.com / admin123
```

### Step 7: Start the website
```
python app.py
```
Open **http://127.0.0.1:5000** in your browser. 🎉

**Admin login:** `admin@lunasale.com` / `admin123` → the **Admin** link appears in the top bar.
Change this password before going live. The easiest way is to sign up with your own email and run this in MySQL:
`UPDATE users SET is_admin=1 WHERE email='you@example.com';`

> Next time, you only need: open terminal → `venv\Scripts\activate` → `python app.py`

---

## 3. Put it online for free (PythonAnywhere)

Your site will be at `https://YOUR_USERNAME.pythonanywhere.com`.

1. **Sign up** at https://www.pythonanywhere.com (free "Beginner" account).
2. **Upload the code:** go to the **Files** tab → make a folder `lunasale` → upload all the files, keeping the same folders (`routes`, `templates`, `static/css`, `static/js`).
   *Easier:* put the project on GitHub, then in a **Bash console** run `git clone https://github.com/YOU/lunasale.git`
3. **Create the database:** **Databases** tab → set a MySQL password → under "Create a database" type `lunasale` → Create.
   It will be called **`YOUR_USERNAME$lunasale`**. Note the **host** shown (like `YOUR_USERNAME.mysql.pythonanywhere-services.com`).
4. **Install packages:** open a **Bash console** and run:
   ```
   cd lunasale
   pip3.10 install --user -r requirements.txt
   ```
5. **Create `.env`** on the server (Files tab → lunasale → new file `.env`):
   ```
   SECRET_KEY=a-different-long-random-string
   MYSQL_HOST=YOUR_USERNAME.mysql.pythonanywhere-services.com
   MYSQL_USER=YOUR_USERNAME
   MYSQL_PASSWORD=the-mysql-password-from-step-3
   MYSQL_DB=YOUR_USERNAME$lunasale
   ```
6. **Create the tables:** in the Bash console: `python3.10 init_db.py`
7. **Create the web app:** **Web** tab → *Add a new web app* → Next → **Manual configuration** → pick **Python 3.10** (the same version as `pip3.10` in step 4).
8. **Point it at your app:** on the Web tab, click the **WSGI configuration file** link, delete everything inside, and paste the contents of `pythonanywhere_wsgi.py` (replace `YOUR_USERNAME`). Save.
9. Click the big green **Reload** button. Open your site. ✅

If something breaks, the **Error log** link on the Web tab shows the exact error.

---

## 4. API reference (all JSON)

| Group | Method & URL | What it does | Login? |
|---|---|---|---|
| Auth | `POST /api/auth/register` | Sign up `{name, email, password}` | – |
| | `POST /api/auth/login` | Log in `{email, password}` | – |
| | `POST /api/auth/logout` | Log out | – |
| | `GET /api/auth/me` · `PUT /api/auth/me` | Current user / change name | ✓ for PUT |
| Products | `GET /api/products?q=&category=&sort=&page=` | List + search + filter + sort | – |
| | `GET /api/products/categories` | All categories | – |
| | `GET /api/products/<id>` | One product | – |
| | `POST /api/products` | Create | Admin |
| | `PUT /api/products/<id>` | Update | Admin |
| | `DELETE /api/products/<id>` | Delete | Admin |
| Cart | `GET /api/cart` | View cart + total | ✓ |
| | `POST /api/cart/items` | Add `{product_id, quantity}` | ✓ |
| | `PUT /api/cart/items/<id>` | Change quantity | ✓ |
| | `DELETE /api/cart/items/<id>` · `DELETE /api/cart` | Remove one / empty | ✓ |
| Orders | `POST /api/orders` | Place order from cart `{shipping_name, shipping_address, phone}` | ✓ |
| | `GET /api/orders` · `GET /api/orders/<id>` | My orders / one order | ✓ |
| | `POST /api/orders/<id>/cancel` | Cancel (if not shipped yet) | ✓ |
| | `GET /api/orders/all` · `PUT /api/orders/<id>/status` | All orders / set status | Admin |

### Things worth mentioning in an interview
- **Route groups (Flask Blueprints):** auth, products, cart and orders each live in their own file under `/api/...`, so each feature can be built and tested on its own.
- **Safe ordering:** placing an order runs as **one database transaction**. It locks the stock rows (`SELECT … FOR UPDATE`), checks stock, creates the order, copies items, reduces stock and empties the cart. If any step fails, nothing is saved.
- **Security:** passwords are hashed (Werkzeug), SQL uses parameters (no SQL injection), the front end escapes HTML (no XSS), login uses HTTP-only session cookies, and admin routes are protected on the server.
- **Stock rules:** you can't add more than what's in stock. Cancelling an order puts the stock back.
- **Price snapshot:** `order_items` stores the price at purchase time.

---

## 5. Common problems

| Error | Fix |
|---|---|
| `Access denied for user 'root'` | Wrong `MYSQL_PASSWORD` in `.env` |
| `Unknown database 'lunasale'` | Do Step 4 (`CREATE DATABASE lunasale;`) |
| `Can't connect to MySQL server` | MySQL isn't running. Open **Services** and start **MySQL80** |
| `ModuleNotFoundError: flask` | Activate the venv first: `venv\Scripts\activate` |
| Page shows "Can't reach the server" | `python app.py` isn't running |
