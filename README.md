## 🚀 Live Demo
* **Live Application:** https://your-app-name.onrender.com
* **Admin Login:** `admin` / `admin123`
* **Cashier Login:** `cashier1` / `cashier123`

# Inventory-Sales-Management-System-with-Analytics-Dashboard-for-GreenLeaf-Grocers
# Background and Context:
Small and mid-sized retail stores often track stock and sales using paper registers or scattered spreadsheets. This causes the problems listed below. GreenLeaf Grocers wants a single application to manage products, stock, billing, and sales reports.
• Stock-outs of fast-moving products
• Overstocking and expiry losses on slow-moving products
• No quick view of daily sales or top-selling items
• Billing errors and no record of who sold what
# Problem Statement:
GreenLeaf Grocers currently lacks the following. As a result, restocking is late, losses go unnoticed, and the owner cannot see which products earn the most.
• A central database of products and stock levels
• Automatic stock updates after every sale
• Low-stock alerts for reordering
• Sales summaries by day, month, and category
# Project Objectives:
• Build a working web application for product, stock, and sales management
• Automate billing and stock deduction
• Generate sales and inventory reports
# Secondary Objectives:
• Reduce stock-outs and expiry waste
• Improve billing speed and accuracy
• Give the owner data to support purchasing decisions
# Dataset Description:
The student designs the SQLite database with at least these tables. A sample dataset of 50+ products and 500+ sales records spread over several months must be generated (using Python's random module or the faker library, e.g. a seed_data.py script) for testing.
Table	Key Columns
users	user_id, username, password_hash, role (admin/cashier)
products	product_id, name, category, unit_price, stock_qty, reorder_level, expiry_date
suppliers	supplier_id, name, phone, email
sales	sale_id, sale_date, sale_time, user_id, total_amount
sale_items	sale_item_id, sale_id, product_id, quantity, price
# Functional Requirements:
• Login with roles: the admin manages products and views reports; the cashier can only bill
• Add, edit, delete, and search products
• Create a bill with multiple items, calculate the total and discount, and reduce stock automatically
• Low-stock and near-expiry alerts
• Import products from CSV and export reports to CSV
# Analytical Methodology (Step-by-Step):
Database Design:
• Draw an ER diagram and normalize the tables
• Add primary keys, foreign keys, and constraints
Backend Development:
• Use Flask with SQLite (sqlite3 or SQLAlchemy)
• Organize the code into modules: models, routes, database, reports, utils
• Hash passwords (werkzeug.security or bcrypt)
Data Analysis:
Use pandas to compute:
• Daily and monthly revenue
• Top 10 selling products
• Category-wise sales share
• Slow-moving products (little or no sales in 30 days)
Validation and Error Handling:
• Reject negative quantities, invalid dates, and selling more than the available stock
• Show friendly error messages and never crash on bad input
Testing Strategy:
• At least 10 unit tests using pytest or unittest
• Test billing logic, stock deduction, validation, and login
• Use a separate test database
# Reports and Evaluation Metrics:
Report	Purpose
Daily Sales Report	Revenue and bills per day
Monthly Sales Report	Trend over time
Top Products	Best sellers
Low Stock Report	Items to reorder
Expiry Report	Items expiring within 15 days
# Key Performance Indicators (KPIs):
KPI Name	Description
Total Revenue	Sales in a selected period
Average Bill Value	Revenue / number of bills
Stock Turnover	How fast inventory sells
Low-Stock Items Count	Products below reorder level
Top Category Share (%)	Contribution of the best category
# Web Application Requirements:
Core Modules:
• Login and role-based dashboard
• Product management page
• Billing page
• Reports page with charts (matplotlib or plotly)
User Capabilities:
• Search and filter products
• Date range selector for reports
• Print or download the bill (PDF or CSV)
• Switch between revenue and quantity views on charts
Suggested Milestones:
 Week	Goal
1	Database design, login, product CRUD
2	Billing, stock updates, validation, CSV import/export
3	Reports, charts, alerts
4	Testing, documentation, demo
# Bonus Features (Optional):
• Sales forecasting for the next 7 days
• Barcode input
• Email alerts for low stock
• Docker deployment
# Deliverables and Submission:
• Source code (GitHub repository with meaningful commits)
• Working web application
• README.md with setup steps and screenshots
• Test files and a test report
• Short project report (design, challenges, learnings)
• Live demo
