import os
from reports import generate_dashboard_data

import sqlite3
import csv
import io
from functools import wraps
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, Response
from werkzeug.security import check_password_hash
from utils import validate_product_input, parse_products_csv

app = Flask(__name__)
app.secret_key = "greenleaf-secret-key-change-later"
DB_PATH = "greenleaf.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# --- Role Decorators ---
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Access denied: Admin privileges required.", "danger")
            return redirect(url_for("billing"))
        return f(*args, **kwargs)
    return decorated

# --- Authentication Routes ---
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["user_id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['username']}!", "success")
            return redirect(url_for("products" if user["role"] == "admin" else "billing"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("login"))

# --- Product Management (Admin Only) ---
@app.route("/products")
@login_required
@admin_required
def products():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    conn = get_db()

    query = """
        SELECT p.*, s.name AS supplier_name 
        FROM products p 
        LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id 
        WHERE 1=1
    """
    params = []
    if search:
        query += " AND p.name LIKE ?"
        params.append(f"%{search}%")
    if category:
        query += " AND p.category = ?"
        params.append(category)

    items = conn.execute(query + " ORDER BY p.product_id DESC", params).fetchall()
    categories = [r["category"] for r in conn.execute("SELECT DISTINCT category FROM products").fetchall()]
    suppliers = conn.execute("SELECT * FROM suppliers").fetchall()
    conn.close()
    return render_template("products.html", products=items, categories=categories, suppliers=suppliers)

@app.route("/products/add", methods=["POST"])
@login_required
@admin_required
def add_product():
    ok, res = validate_product_input(
        request.form.get("name"),
        request.form.get("category"),
        request.form.get("unit_price"),
        request.form.get("stock_qty"),
        request.form.get("reorder_level"),
        request.form.get("expiry_date")
    )
    if not ok:
        flash(res, "danger")
        return redirect(url_for("products"))

    name, category, price, stock, reorder, expiry = res
    currency = request.form.get("currency", "INR")
    new_distributor = request.form.get("new_distributor", "").strip()

    conn = get_db()

    # Safely add 'currency' column to existing database if missing
    try:
        conn.execute("ALTER TABLE products ADD COLUMN currency TEXT DEFAULT 'INR'")
    except sqlite3.OperationalError:
        pass

    # Save new distributor if typed, otherwise use selected dropdown ID
    if new_distributor:
        cur = conn.execute("INSERT INTO suppliers (name) VALUES (?)", (new_distributor,))
        supplier_id = cur.lastrowid
    else:
        supplier_id = request.form.get("supplier_id", 1)

    conn.execute(
        """INSERT INTO products (name, category, unit_price, stock_qty, reorder_level, expiry_date, supplier_id, currency)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (name, category, price, stock, reorder, str(expiry), supplier_id, currency)
    )
    conn.commit()
    conn.close()
    flash(f"Product '{name}' added.", "success")
    return redirect(url_for("products"))


@app.route("/products/edit/<int:product_id>", methods=["POST"])
@login_required
@admin_required
def edit_product(product_id):
    ok, res = validate_product_input(
        request.form.get("name"),
        request.form.get("category"),
        request.form.get("unit_price"),
        request.form.get("stock_qty"),
        request.form.get("reorder_level"),
        request.form.get("expiry_date")
    )
    if not ok:
        flash(res, "danger")
        return redirect(url_for("products"))

    name, category, price, stock, reorder, expiry = res
    supplier_id = request.form.get("supplier_id", 1)

    conn = get_db()
    conn.execute(
        """UPDATE products 
           SET name = ?, category = ?, unit_price = ?, stock_qty = ?, reorder_level = ?, expiry_date = ?, supplier_id = ?
           WHERE product_id = ?""",
        (name, category, price, stock, reorder, str(expiry), supplier_id, product_id)
    )
    conn.commit()
    conn.close()
    flash(f"Product '{name}' updated successfully.", "success")
    return redirect(url_for("products"))


@app.route("/products/delete/<int:product_id>", methods=["POST"])
@login_required
@admin_required
def delete_product(product_id):
    conn = get_db()
    conn.execute("DELETE FROM products WHERE product_id = ?", (product_id,))
    conn.commit()
    conn.close()
    flash("Product deleted.", "info")
    return redirect(url_for("products"))


@app.route("/products/import_csv", methods=["POST"])
@login_required
@admin_required
def import_csv():

    file = request.files.get("csv_file")
    if not file or not file.filename.endswith(".csv"):
        flash("Please upload a valid .csv file.", "danger")
        return redirect(url_for("products"))

    valid_rows, errors = parse_products_csv(file.stream)
    if valid_rows:
        conn = get_db()
        conn.executemany(
            """INSERT INTO products (name, category, unit_price, stock_qty, reorder_level, expiry_date, supplier_id)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            [(r[0], r[1], r[2], r[3], r[4], str(r[5]), r[6]) for r in valid_rows]
        )
        conn.commit()
        conn.close()
        flash(f"Imported {len(valid_rows)} products successfully.", "success")
    for err in errors[:3]:
        flash(err, "warning")
    return redirect(url_for("products"))

# --- Billing Page (Admin & Cashier) ---
@app.route("/billing", methods=["GET", "POST"])
@login_required
def billing():
    conn = get_db()
    if request.method == "POST":
        product_ids = request.form.getlist("product_id[]")
        quantities = request.form.getlist("quantity[]")
        discount_pct = float(request.form.get("discount", 0) or 0)

        if not product_ids:
            flash("Add at least one item to generate a bill.", "warning")
            return redirect(url_for("billing"))

        try:
            line_items = []
            subtotal = 0.0

            # 1. Validate all items & check available stock BEFORE committing
            for pid, qty_str in zip(product_ids, quantities):
                qty = int(qty_str)
                if qty <= 0:
                    raise ValueError("Quantity must be greater than zero.")
                prod = conn.execute("SELECT * FROM products WHERE product_id = ?", (pid,)).fetchone()
                if not prod:
                    raise ValueError("Selected product does not exist.")
                if qty > prod["stock_qty"]:
                    raise ValueError(f"Insufficient stock for '{prod['name']}' (Available: {prod['stock_qty']}).")

                line_total = round(prod["unit_price"] * qty, 2)
                subtotal += line_total
                line_items.append((prod["product_id"], qty, prod["unit_price"]))

            discount_amt = round(subtotal * (max(0, min(discount_pct, 100)) / 100.0), 2)
            total_amount = round(subtotal - discount_amt, 2)
            now = datetime.now()

            # 2. Insert Sale, SaleItems & Deduct Stock Atomically
            cur = conn.execute(
                "INSERT INTO sales (sale_date, sale_time, user_id, total_amount) VALUES (?, ?, ?, ?)",
                (now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S"), session["user_id"], total_amount)
            )
            sale_id = cur.lastrowid

            for pid, qty, price in line_items:
                conn.execute(
                    "INSERT INTO sale_items (sale_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                    (sale_id, pid, qty, price)
                )
                conn.execute(
                    "UPDATE products SET stock_qty = stock_qty - ? WHERE product_id = ?",
                    (qty, pid)
                )

            conn.commit()
            flash(f"Bill #{sale_id} completed! Total: ₹{total_amount:.2f}", "success")
            return redirect(url_for("receipt", sale_id=sale_id))


        except ValueError as e:
            conn.rollback()
            flash(str(e), "danger")

    available_products = conn.execute("SELECT * FROM products WHERE stock_qty > 0 ORDER BY name").fetchall()
    conn.close()
    return render_template("billing.html", products=available_products)

@app.route("/receipt/<int:sale_id>")
@login_required
def receipt(sale_id):
    conn = get_db()
    sale = conn.execute(
        "SELECT s.*, u.username FROM sales s JOIN users u ON s.user_id = u.user_id WHERE s.sale_id = ?",
        (sale_id,)
    ).fetchone()
    items = conn.execute(
        """SELECT si.*, p.name FROM sale_items si 
           JOIN products p ON si.product_id = p.product_id WHERE si.sale_id = ?""",
        (sale_id,)
    ).fetchall()
    conn.close()
    return render_template("receipt.html", sale=sale, items=items)
@app.route("/reports")
@login_required
@admin_required
def reports():
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    metric = request.args.get("metric", "revenue")
    data = generate_dashboard_data(start_date, end_date, metric)
    return render_template("reports.html", **data)

@app.route("/reports/export_csv")
@login_required
@admin_required
def export_sales_csv():
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    data = generate_dashboard_data(start_date, end_date)
    csv_data = data["filtered_sales"].to_csv(index=False)
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment;filename=sales_report_{data['start_date']}_to_{data['end_date']}.csv"}
    )
if not os.path.exists(DB_PATH):
    import seed_data


if __name__ == "__main__":
    app.run(debug=True)
