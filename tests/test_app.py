import os
import io
import sqlite3
import tempfile
import pytest
from werkzeug.security import generate_password_hash
import app as flask_app
import reports


@pytest.fixture
def client():
    # Create a separate temporary database so greenleaf.db is never touched
    db_fd, temp_db_path = tempfile.mkstemp(suffix=".db")
    flask_app.DB_PATH = temp_db_path
    reports.DB_PATH = temp_db_path
    flask_app.app.config["TESTING"] = True

    conn = sqlite3.connect(temp_db_path)
    conn.executescript("""
        CREATE TABLE users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL
        );
        CREATE TABLE suppliers (
            supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT
        );
        CREATE TABLE products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            unit_price REAL NOT NULL,
            stock_qty INTEGER NOT NULL,
            reorder_level INTEGER NOT NULL,
            expiry_date TEXT NOT NULL,
            supplier_id INTEGER
        );
        CREATE TABLE sales (
            sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_date TEXT NOT NULL,
            sale_time TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            total_amount REAL NOT NULL
        );
        CREATE TABLE sale_items (
            sale_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL
        );
    """)
    conn.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        ("admin", generate_password_hash("admin123"), "admin"),
    )
    conn.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        ("cashier1", generate_password_hash("cashier123"), "cashier"),
    )
    conn.execute(
        "INSERT INTO suppliers (name, phone, email) VALUES (?, ?, ?)",
        ("Fresh Farms", "1234567890", "farm@test.com"),
    )
    conn.execute(
        """INSERT INTO products (name, category, unit_price, stock_qty, reorder_level, expiry_date, supplier_id)
           VALUES ('Organic Milk', 'Dairy', 4.00, 20, 5, '2027-05-01', 1)"""
    )
    conn.execute(
        """INSERT INTO products (name, category, unit_price, stock_qty, reorder_level, expiry_date, supplier_id)
           VALUES ('Low Stock Tea', 'Beverages', 5.00, 3, 10, '2026-12-05', 1)"""
    )
    conn.commit()
    conn.close()

    with flask_app.app.test_client() as test_client:
        yield test_client
    os.close(db_fd)
    try:
        os.unlink(temp_db_path)
    except PermissionError:
        pass

 


def login(client, username, password):
    return client.post("/login", data={"username": username, "password": password}, follow_redirects=True)


# --- 10 Required Unit Tests ---

def test_01_valid_admin_login(client):
    res = login(client, "admin", "admin123")
    assert b"Welcome back, admin!" in res.data


def test_02_invalid_login_rejected(client):
    res = login(client, "admin", "wrongpassword")
    assert b"Invalid username or password." in res.data


def test_03_cashier_blocked_from_admin_products(client):
    login(client, "cashier1", "cashier123")
    res = client.get("/products", follow_redirects=True)
    assert b"Access denied: Admin privileges required." in res.data


def test_04_cashier_blocked_from_admin_reports(client):
    login(client, "cashier1", "cashier123")
    res = client.get("/reports", follow_redirects=True)
    assert b"Access denied: Admin privileges required." in res.data


def test_05_add_valid_product(client):
    login(client, "admin", "admin123")
    res = client.post("/products/add", data={
        "name": "Brown Bread",
        "category": "Bakery",
        "unit_price": "2.50",
        "stock_qty": "30",
        "reorder_level": "8",
        "expiry_date": "2027-01-15",
        "supplier_id": "1"
    }, follow_redirects=True)
    assert b"Brown Bread" in res.data


def test_06_reject_negative_product_price_or_stock(client):
    login(client, "admin", "admin123")
    res = client.post("/products/add", data={
        "name": "Bad Item",
        "category": "Dairy",
        "unit_price": "-5.00",
        "stock_qty": "-10",
        "reorder_level": "5",
        "expiry_date": "2027-01-15",
        "supplier_id": "1"
    }, follow_redirects=True)
    assert b"cannot be negative" in res.data


def test_07_billing_creates_sale_and_deducts_stock(client):
    login(client, "cashier1", "cashier123")
    res = client.post("/billing", data={
        "product_id[]": ["1"],
        "quantity[]": ["3"],
        "discount": "10"
    }, follow_redirects=True)
    assert b"Bill #1 completed!" in res.data

    conn = sqlite3.connect(flask_app.DB_PATH)
    new_stock = conn.execute("SELECT stock_qty FROM products WHERE product_id = 1").fetchone()[0]
    conn.close()
    assert new_stock == 17  # 20 - 3 = 17


def test_08_billing_rejects_overselling(client):
    login(client, "cashier1", "cashier123")
    res = client.post("/billing", data={
        "product_id[]": ["1"],
        "quantity[]": ["999"],
        "discount": "0"
    }, follow_redirects=True)
    assert b"Insufficient stock" in res.data


def test_09_billing_rejects_zero_or_negative_quantity(client):
    login(client, "cashier1", "cashier123")
    res = client.post("/billing", data={
        "product_id[]": ["1"],
        "quantity[]": ["0"],
        "discount": "0"
    }, follow_redirects=True)
    assert b"Quantity must be greater than zero." in res.data


def test_10_csv_product_import_and_low_stock_report(client):
    login(client, "admin", "admin123")
    csv_content = b"name,category,unit_price,stock_qty,reorder_level,expiry_date,supplier_id\nGala Apples,Produce,3.20,40,10,2027-02-10,1\n"
    res = client.post("/products/import_csv", data={
        "csv_file": (io.BytesIO(csv_content), "products.csv")
    }, content_type="multipart/form-data", follow_redirects=True)
    assert b"Imported 1 products successfully." in res.data

    dash = reports.generate_dashboard_data()
    assert dash["kpis"]["low_stock_count"] >= 1
