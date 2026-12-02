# 📄 Project Report: GreenLeaf Grocers — Inventory & Sales Management System

**Live Demo:** https://greenleaf-grocers-ims.onrender.com 
**Tech Stack:** Python, Flask, SQLite, Pandas, Plotly, Pytest, Gunicorn, Render  

---

## 1. Executive Summary
**GreenLeaf Grocers** previously tracked inventory and daily sales using paper registers and disconnected spreadsheets, resulting in frequent stock-outs of popular items, unnoticed expiration waste on slow-moving goods, slow manual reporting, and billing errors without cashier accountability.

This project delivers a centralized, full-stack web application that combines transactional Point of Sale (POS) operations with real-time inventory control and interactive business intelligence.

---

## 2. System Architecture & Modular Design
The application follows a clean separation of concerns across modular Python files and Jinja2 HTML templates:

* **`database.py` & `seed_data.py` (Data Layer):** Defines the normalized SQLite schema (`greenleaf.db`) and generates a synthetic dataset of **55+ grocery products**, **8 suppliers**, and **550+ historical sales** across 90 days using `faker` and `random`.
* **`app.py` (Controller & Security Layer):** Handles session-based authentication (`werkzeug.security` password hashing), role-based route guards (`@admin_required`), product CRUD routes, CSV bulk imports, and atomic POS billing transactions.
* **`utils.py` (Validation & Parsing Layer):** Enforces strict input validation (rejecting negative prices/quantities, invalid dates, and overselling) and parses uploaded `.csv` inventory files.
* **`reports.py` (Analytics Layer):** Uses **Pandas** to aggregate SQLite tables into business KPIs and **Plotly** to render interactive charts.
* **`templates/` (Presentation Layer):** Responsive Bootstrap 5 user interfaces (`login.html`, `products.html`, `billing.html`, `receipt.html`, `reports.html`).
* **`tests/test_app.py` (Quality Assurance Layer):** Automated `pytest` suite of 10 unit tests running against isolated temporary databases.

---

## 3. Database Design & Entity-Relationship (ER) Diagram
The database is normalized to Third Normal Form (3NF) with primary keys, foreign keys, and `NOT NULL` constraints to prevent data anomalies.

```text
+------------------+       +--------------------+       +------------------+

|    suppliers     |       |      products      |       |    sale_items    |
+------------------+       +--------------------+       +------------------+

| PK supplier_id   |1     *| PK product_id      |1     *| PK sale_item_id  |
|    name          |-------|    name            |-------| FK sale_id       |
|    phone         |       |    category        |       | FK product_id    |
|    email         |       |    unit_price      |       |    quantity      |
+------------------+       |    stock_qty       |       |    price         |

                           |    reorder_level   |       +------------------+
                           |    expiry_date     |                | *
                           | FK supplier_id     |                |
                           +--------------------+                | 1
                                                        +------------------+
+------------------+                                    |      sales       |

|      users       |                                    +------------------+
+------------------+                                    | PK sale_id       |

| PK user_id       |1                                  *|    sale_date     |
|    username      |------------------------------------|    sale_time     |
|    password_hash |                                    | FK user_id       |
|    role          |                                    |    total_amount  |
+------------------+                                    +------------------+
```

---

## 4. Analytical Methodology & KPIs
Using **Pandas**, transactional records are joined and analyzed dynamically across user-selected date ranges:

* **Total Revenue & Average Bill Value:** Computed from filtered `sales` records (`SUM(total_amount)` and `Total Revenue / Total Bills`).
* **Stock Turnover Ratio:** Measures inventory velocity (`Total Units Sold / Current Total Stock`).
* **Top 10 Products & Category Share (%):** Grouped by product and category with a live toggle between **Revenue (₹)** and **Units Sold (Qty)**.
* **Actionable Inventory Alerts:**
  * **Low-Stock Report:** Flags items where `stock_qty <= reorder_level`.
  * **15-Day Expiry Report:** Flags perishable items expiring within 15 days.
  * **30-Day Slow-Moving Report:** Identifies products with ≤ 2 units sold over the last 30 days to prevent overstocking.

---

## 5. Testing Strategy & Quality Assurance
An automated test suite (`tests/test_app.py`) validates core workflows using `pytest` and isolated `tempfile` SQLite databases:
1. Valid admin authentication and invalid password rejection.
2. Role-based access control blocking `cashier` users from `/products` and `/reports`.
3. Product creation and rejection of negative stock/price values.
4. Atomic multi-item billing, discount calculation, and exact stock deduction.
5. Prevention of overselling (`requested_qty > stock_qty`) and zero/negative cart quantities.
6. Bulk CSV product import and low-stock alert computation.

All **10 unit tests pass** cleanly (documented in `pytest_report.txt`).

---

## 6. Key Challenges & Solutions

| Challenge | Root Cause | Solution Implemented |
| :--- | :--- | :--- |
| **Partial stock deduction on failed bills** | Multi-item carts could fail mid-loop if the second item exceeded available stock. | Implemented a two-phase validation check in `/billing` that verifies stock for **all** cart items before executing any `INSERT` or `UPDATE` statements. |
| **Test database pollution & Windows file locks** | Running tests directly on `greenleaf.db` altered live data, and Windows locked temp `.db` files during teardown. | Configured `pytest` fixtures with `tempfile.mkstemp()` and graceful `PermissionError` cleanup so tests remain 100% isolated. |
| **Ephemeral filesystem on cloud hosting** | Free cloud instances reset local SQLite files upon spin-down. | Added an auto-seed startup check (`seed_data.py`) and build command on Render so the live demo always initializes with populated data and valid hashed credentials. |

---

## 7. Key Learnings & Future Enhancements
* **Key Learnings:** Gained practical experience bridging relational OLTP database design with Pandas OLAP analytics, enforcing server-side validation, writing isolated unit tests, and deploying WSGI Python apps (`gunicorn`) to the cloud.
* **Future Enhancements:**
  * 7-day demand forecasting using moving averages or linear regression.
  * USB barcode scanner integration on the POS billing screen.
  * Automated SMTP email alerts when critical items fall below reorder thresholds.
