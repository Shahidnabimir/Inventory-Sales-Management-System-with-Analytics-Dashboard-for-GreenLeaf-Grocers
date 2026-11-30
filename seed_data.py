#!/usr/bin/env python3
"""
seed_data.py - GreenLeaf Grocers Database Seeder
Fixes: suppliers table supplier_id column, cur.execute errors
"""

import sqlite3
import random
import os
from datetime import date, timedelta

# ── Configuration ─────────────────────────────────────────────
RANDOM_SEED = 42
random.seed(RANDOM_SEED)

PRODUCT_NAMES = {
    "Produce": ["Apple", "Banana", "Carrot", "Tomato", "Lemon", "Orange", "Potato", "Onion", "Cucumber", "Bell Pepper"],
    "Dairy": ["Milk", "Cheese", "Yogurt", "Butter", "Cream", "Ice Cream", "Kefir", "Sour Cream", "Buttermilk", "Whey"],
    "Bakery": ["Bread", "Baguette", "Croissant", "Muffin", "Cake", "Biscuit", "Roll", "Pita", "Scone", "Bagel"],
    "Canned Goods": ["Beans", "Corn", "Soup", "Tomatoes", "Peas", "Carrots", "Corned Beef", "Tuna", "Chili", "Stew"],
    "Pantry": ["Rice", "Pasta", "Oil", "Flour", "Sugar", "Salt", "Pepper", "Vinegar", "Honey", "Syrup"],
    "Frozen": ["Peas", "Corn", "Spinach", "Mix Veg", "French Fries", "Nuggets", "Ice Cream", "Waffles", "Pizza", "Pot Pie"],
    "Beverages": ["Water", "Soda", "Juice", "Tea", "Coffee", "Beer", "Wine", "Cider", "Lemonade", "Smoothie"],
    "Snacks": ["Chips", "Crackers", "Nuts", "Popcorn", "Pretzels", "Cookies", "Candy", "Granola Bar", "Trail Mix", "Jerky"]
}

CATEGORIES = list(PRODUCT_NAMES.keys())
SUPPLIER_NAMES = [
    "FreshCo Distributors", "DairyDelight Farms", "BakeArtisan Bakery",
    "PureRefreshments Inc.", "Coastal Seafood Supplies"
]

PRICE_RANGES = {
    "Produce": (0.99, 4.99),
    "Dairy": (2.49, 7.99),
    "Bakery": (3.50, 8.50),
    "Canned Goods": (1.29, 3.75),
    "Pantry": (4.99, 12.99),
    "Frozen": (2.99, 6.99),
    "Beverages": (1.99, 4.50),
    "Snacks": (2.49, 5.99)
}

# ── Database Setup ────────────────────────────────────────────
DB_PATH = "greenleaf.db"
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)  # Start fresh to avoid schema conflicts

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

try:
    # ── Create tables with explicit column names ────────────────
    cur.executescript("""
    PRAGMA foreign_keys=ON;

    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'cashier'
    );

    CREATE TABLE IF NOT EXISTS suppliers (
        supplier_id INTEGER PRIMARY KEY,       -- <-- THIS IS THE KEY COLUMN
        name TEXT NOT NULL,
        phone TEXT,
        email TEXT
    );

    CREATE TABLE IF NOT EXISTS products (
        product_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        unit_price REAL NOT NULL,
        stock_qty INTEGER NOT NULL DEFAULT 0,
        reorder_level INTEGER NOT NULL DEFAULT 5,
        expiry_date TEXT NOT NULL,
        supplier_id INTEGER,                   -- <-- FK to suppliers.supplier_id
        CONSTRAINT fk_products_supplier FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
    );

    CREATE TABLE IF NOT EXISTS sales (
        sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
        sale_date TEXT NOT NULL,
        sale_time TEXT NOT NULL,
        user_id INTEGER NOT NULL,
        total_amount REAL NOT NULL DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS sale_items (
        sale_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
        sale_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        price REAL NOT NULL
    );
    """)
    print("✅ All tables created successfully with supplier_id column")

    # ── Verify suppliers table structure ────────────────────────
    cur.execute("PRAGMA table_info(suppliers)")
    cols = [row[1] for row in cur.fetchall()]
    print(f"📋 suppliers table columns: {cols}")
    if "supplier_id" not in cols:
        print("❌ ERROR: suppliers table missing supplier_id column!")
        # Add the column if missing
        cur.execute("ALTER TABLE suppliers ADD COLUMN supplier_id INTEGER PRIMARY KEY")
        print("🔧 Fixed: added supplier_id column")
    else:
        print("✅ supplier_id column exists")

    # ── Insert users ────────────────────────────────────────────
    admin_hash = " \$2b\$12$NzAk.dO8.kCG51ySiJ9TxuOc.7.E.tRcZo92.uGZ7uF4s8/."  # placeholder
    users = []
    for role, name in [("admin", "greenleaf_admin"), ("cashier1", "cashier1"), ("cashier2", "cashier2")]:
        cur.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)", (name, admin_hash, role))
        users.append(cur.lastrowid)
    print(f"👥 Inserted {len(users)} users")

    # ── Insert suppliers ────────────────────────────────────────
    suppliers = []
    for i, sname in enumerate(SUPPLIER_NAMES, 1):
        phone = f"555-{random.randint(100,999)}-{random.randint(1000,9999)}"
        email = f"contact{i}@supplyco.com"
        cur.execute("INSERT INTO suppliers (supplier_id, name, phone, email) VALUES (?, ?, ?, ?)",
                    (i, sname, phone, email))  # Explicit supplier_id
        suppliers.append(i)
    print(f"🏪 Inserted {len(suppliers)} suppliers with explicit supplier_id")

    # ── Insert products (60 items) ──────────────────────────────
    product_count = 0
    for category, names in PRODUCT_NAMES.items():
        price_min, price_max = PRICE_RANGES[category]
        for pname in names:
            price = round(random.uniform(price_min, price_max), 2)
            stock = random.randint(10, 200)
            reorder = random.randint(5, 30)
            today = date.today()
            expiry = today + timedelta(days=random.randint(30, 365))
            expiry_str = expiry.isoformat()
            # Link to supplier (cycle through)
            sup_id = suppliers[product_count % len(suppliers)]
            
            cur.execute(
                "INSERT INTO products (name, category, unit_price, stock_qty, reorder_level, expiry_date, supplier_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (pname, category, price, stock, reorder, expiry_str, sup_id)
            )
            product_count += 1
    print(f"📦 Inserted {product_count} products (50+ required ✅)")

    # ── Insert sales (500 records) ──────────────────────────────
    start_date = date.today() - timedelta(days=180)
    end_date = date.today()
    sale_count = 0

    for _ in range(500):
        days_between = (end_date - start_date).days
        rand_days = random.randint(0, days_between)
        sale_date = start_date + timedelta(days=rand_days)
        sale_date_str = sale_date.isoformat()
        
        hour = random.randint(8, 20)
        minute = random.randint(0, 59)
        second = random.randint(0, 59)
        sale_time_str = f"{hour:02d}:{minute:02d}:{second:02d}"
        
        user_id = random.choice(users)
        
        # Insert sale first to get sale_id
        cur.execute(
            "INSERT INTO sales (sale_date, sale_time, user_id, total_amount) VALUES (?, ?, ?, ?)",
            (sale_date_str, sale_time_str, user_id, 0.0)
        )
        sale_id = cur.lastrowid

        # Select 3-8 products
        num_items = random.randint(3, 8)
        if num_items > product_count:
            num_items = product_count
        selected_ids = random.sample(range(1, product_count + 1), num_items)

        items_total = 0.0
        for pid in selected_ids:
            cur.execute("SELECT unit_price, stock_qty, name FROM products WHERE product_id=?",
                        (pid,))
            row = cur.fetchone()
            if not row: continue
            up, cs, pname = row
            max_qty = min(5, cs)
            if max_qty < 1: max_qty = 1
            qty = random.randint(1, max_qty)
            ip = round(up * qty, 2)
            items_total += ip

            cur.execute(
                "INSERT INTO sale_items (sale_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                (sale_id, pid, qty, ip)
            )
            # Update stock
            cur.execute("UPDATE products SET stock_qty = stock_qty - ? WHERE product_id=?",
                        (qty, pid))

        # Update sale total
        cur.execute("UPDATE sales SET total_amount = ? WHERE sale_id=?",
                    (round(items_total, 2), sale_id))
        sale_count += 1

    conn.commit()
    print(f"💰 Inserted {sale_count} sales records")

    # ── Verification ────────────────────────────────────────────
    cur.execute("SELECT COUNT(*) FROM users"); u = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM products"); p = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM sales"); s = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM sale_items"); si = cur.fetchone()[0]

    print("\n" + "="*60)
    print("🌱 GreenLeaf Grocers Seed Data Summary")
    print("="*60)
    print(f"👥 Users: {u} (1 admin + {u-1} cashiers)")
    print(f"🏪 Suppliers: {len(SUPPLIER_NAMES)}")
    print(f"📦 Products: {p} (target: 50+ {'✅' if p >= 50 else '❌'})")
    print(f"💰 Sales Records: {s} (target: 500+ {'✅' if s >= 500 else '❌'})")
    print(f"📋 Sale Items: {si}")
    print("="*60)

except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

finally:
    conn.close()
    print("\nDatabase: greenleaf.db ✅")
    print("Run: python app.py")
