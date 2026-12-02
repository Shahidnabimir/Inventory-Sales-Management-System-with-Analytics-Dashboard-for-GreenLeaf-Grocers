## 🚀 Live Demo
* **Live Application:**  https://greenleaf-grocers-ims.onrender.com
* **Admin Login:** `admin` / `admin123`
* **Cashier Login:** `cashier1` / `cashier123`

## 🥬 GreenLeaf Grocers — Inventory & Sales Management System

A full-stack Python web application built with **Flask, SQLite, Pandas, and Plotly** to replace manual paper registers with centralized inventory tracking, role-based Point of Sale (POS) billing, and real-time business analytics.

---
## 📌 Business Problem & Solution
Small and mid-sized retail stores using paper logs face frequent stock-outs, undetected expiry losses, slow reporting, and billing errors. This system solves those operational bottlenecks:

| Business Challenge | Technical Solution Implemented |
| :--- | :--- |
| **Stock-outs of fast-moving goods** | Automatic real-time stock deduction after every sale + **Low-Stock Reorder Alerts**. |
| **Overstocking & expiry waste** | **15-Day Near-Expiry Tracker** and **30-Day Slow-Moving Inventory Report**. |
| **No visibility into daily/monthly sales** | Interactive **Pandas & Plotly Analytics Dashboard** with date filters and CSV exports. |
| **Billing math errors & lack of audit trail** | Validated multi-item POS calculator with automatic discounts and cashier `user_id` logging. |

---

## ✨ Key Features
* **Role-Based Access Control (RBAC):** Secure login using `werkzeug.security` password hashing (`admin` vs. `cashier` route protection).
* **Inventory Management (CRUD):** Add, search, filter by category, delete products, and bulk-import items via `.csv`.
* **Atomic POS Billing Engine:** Multi-item cart with live subtotal/discount calculation, strict validation (blocks negative numbers and overselling beyond available stock), and printable PDF/browser receipts.
* **Analytics Dashboard & KPIs:**
  * **6 Live KPIs:** Total Revenue, Total Bills, Average Bill Value, Stock Turnover Ratio, Low-Stock Count, and Top Category Share (%).
  * **Interactive Charts:** Daily Sales Trend, Top 10 Selling Products, and Category Sales Share with a **Revenue ($) vs. Units Sold (Qty)** toggle.
* **Automated Test Suite:** 10 `pytest` unit tests running against an isolated temporary SQLite database.

---

## 🗄️ Database Schema (Normalized SQLite)
The relational database (`greenleaf.db`) is seeded via `seed_data.py` with **55+ grocery products** and **550+ historical sales** across 90 days:
* **`users`**: `user_id` (PK), `username`, `password_hash`, `role`
* **`suppliers`**: `supplier_id` (PK), `name`, `phone`, `email`
* **`products`**: `product_id` (PK), `name`, `category`, `unit_price`, `stock_qty`, `reorder_level`, `expiry_date`, `supplier_id` (FK)
* **`sales`**: `sale_id` (PK), `sale_date`, `sale_time`, `user_id` (FK), `total_amount`
* **`sale_items`**: `sale_item_id` (PK), `sale_id` (FK), `product_id` (FK), `quantity`, `price`

---

## 🛠️ Local Setup & Installation

1. **Clone the repository:**
   ```bash
 [  git clone https://github.com](https://github.com/Shahidnabimir/greenleaf-grocers-ims.git)
   cd Inventory-Sales-Management-System-with-Analytics-Dashboard-for-GreenLeaf-Grocers
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # Windows:
   .\venv\Scripts\Activate.ps1
   # macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies & seed the database:**
   ```bash
   pip install -r requirements.txt
   python seed_data.py
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```
   Open `http://127.0.0.1:5000` in your browser.

---

## 🧪 Running Unit Tests
Run the automated `pytest` suite (tests authentication, role restrictions, input validation, atomic stock deduction, and CSV imports):
```bash
python -m pytest tests/test_app.py -v
```
*(Full test execution output is also saved in `pytest_report.txt`.)*

---


## 📸 Application Screenshots
* **Inventory & Stock Management:**
* <img width="952" height="532" alt="Screenshot 2026-12-02 120748" src="https://github.com/user-attachments/assets/6973d10f-edc1-485c-8642-d2db9c626cc4" />


* **POS Billing & Printable Receipt:**
<img width="950" height="532" alt="Screenshot 2026-12-02 120926" src="https://github.com/user-attachments/assets/d997e1f2-eb59-4034-94b8-abf7ea648324" />
<img width="314" height="318" alt="Screenshot 2026-12-02 121004" src="https://github.com/user-attachments/assets/bb58dc78-c762-430d-8ce7-df1c836062e6" />

* **Pandas & Plotly Analytics Dashboard:**
* <img width="643" height="532" alt="Screenshot 2026-12-02 121131" src="https://github.com/user-attachments/assets/7d3d3c82-3e00-45ea-b4db-f87450fe5bec" />


---

## 📝 Project Summary: Design, Challenges & Learnings
* **Architecture & Design:** Separated concerns into modular files (`app.py` for routing/auth, `reports.py` for Pandas/Plotly analytics, `utils.py` for validation/CSV parsing, and `seed_data.py` for synthetic data generation).
* **Key Challenges Solved:**
  * Ensuring transactional integrity during multi-item checkouts so stock levels never drop below zero if one item in a cart fails validation.
  * Isolating unit tests using temporary SQLite databases (`tempfile`) so test runs never mutate production data.
* **Key Learnings:** Combining relational database constraints with Pandas DataFrames bridges operational transaction processing (OLTP) and analytical reporting (OLAP) in a lightweight Python stack.
