import sqlite3
from datetime import datetime, timedelta
import pandas as pd
import plotly.express as px

DB_PATH = "greenleaf.db"

def generate_dashboard_data(start_date=None, end_date=None, metric="revenue"):
    conn = sqlite3.connect(DB_PATH)

    # Load database tables into Pandas DataFrames
    products_df = pd.read_sql_query("SELECT * FROM products", conn)
    sales_df = pd.read_sql_query("SELECT * FROM sales", conn)
    items_df = pd.read_sql_query("SELECT * FROM sale_items", conn)
    conn.close()

    today = datetime.now().date()

    # Default date range: last 90 days
    if not start_date:
        start_date = (today - timedelta(days=90)).strftime("%Y-%m-%d")
    if not end_date:
        end_date = today.strftime("%Y-%m-%d")

    # Filter sales by date range
    filtered_sales = sales_df[
        (sales_df["sale_date"] >= start_date) & (sales_df["sale_date"] <= end_date)
    ].copy()

    # Merge sale_items with filtered_sales and products
    merged = items_df.merge(filtered_sales[["sale_id", "sale_date"]], on="sale_id", how="inner")
    merged = merged.merge(products_df[["product_id", "name", "category"]], on="product_id", how="left")
    merged["line_revenue"] = merged["quantity"] * merged["price"]

    # --- 1. Key Performance Indicators (KPIs) ---
    total_revenue = round(float(filtered_sales["total_amount"].sum()), 2) if not filtered_sales.empty else 0.0
    total_bills = len(filtered_sales)
    avg_bill_value = round(total_revenue / total_bills, 2) if total_bills > 0 else 0.0

    total_units_sold = int(merged["quantity"].sum()) if not merged.empty else 0
    current_stock_total = int(products_df["stock_qty"].sum()) if not products_df.empty else 1
    stock_turnover = round(total_units_sold / max(current_stock_total, 1), 2)

    low_stock_df = products_df[products_df["stock_qty"] <= products_df["reorder_level"]]
    low_stock_count = len(low_stock_df)

    if not merged.empty:
        cat_rev = merged.groupby("category")["line_revenue"].sum()
        top_cat_name = cat_rev.idxmax()
        top_cat_share = round((cat_rev.max() / cat_rev.sum()) * 100, 1)
    else:
        top_cat_name, top_cat_share = "N/A", 0.0

    kpis = {
        "total_revenue": total_revenue,
        "total_bills": total_bills,
        "avg_bill_value": avg_bill_value,
        "stock_turnover": stock_turnover,
        "low_stock_count": low_stock_count,
        "top_category": f"{top_cat_name} ({top_cat_share}%)"
    }

    # --- 2. Alerts & Slow-Moving Products ---
    products_df["expiry_dt"] = pd.to_datetime(products_df["expiry_date"]).dt.date
    near_expiry_df = products_df[
        products_df["expiry_dt"] <= (today + timedelta(days=15))
    ].sort_values("expiry_dt")

    thirty_days_ago = (today - timedelta(days=30)).strftime("%Y-%m-%d")
    recent_sales = sales_df[sales_df["sale_date"] >= thirty_days_ago]
    recent_items = items_df.merge(recent_sales[["sale_id"]], on="sale_id", how="inner")
    recent_qty = recent_items.groupby("product_id")["quantity"].sum().reset_index()
    slow_df = products_df.merge(recent_qty, on="product_id", how="left").fillna({"quantity": 0})
    slow_moving_df = slow_df[slow_df["quantity"] <= 2][
        ["product_id", "name", "category", "stock_qty", "quantity"]
    ]

       # --- 3. Interactive Plotly Charts ---
    value_col = "line_revenue" if metric == "revenue" else "quantity"
    label_text = "Revenue (₹)" if metric == "revenue" else "Units Sold"
    axis_labels = {
        "line_revenue": "Revenue (₹)",
        "quantity": "Units Sold",
        "sale_date": "Date",
        "sale_month": "Month",
        "name": "Product",
        "category": "Category"
    }

    if not merged.empty:
        # Daily Sales Trend
        daily = merged.groupby("sale_date")[value_col].sum().reset_index()
        fig_daily = px.line(daily, x="sale_date", y=value_col, labels=axis_labels, title=f"Daily Sales Trend ({label_text})", markers=True)
        fig_daily.update_layout(height=320, margin=dict(l=20, r=20, t=40, b=20))
        if metric == "revenue":
            fig_daily.update_yaxes(tickprefix="₹")
        chart_daily = fig_daily.to_html(full_html=False)

        # Monthly Sales Trend
        merged["sale_month"] = pd.to_datetime(merged["sale_date"]).dt.to_period("M").astype(str)
        monthly = merged.groupby("sale_month")[value_col].sum().reset_index()
        fig_monthly = px.bar(monthly, x="sale_month", y=value_col, labels=axis_labels, title=f"Monthly Sales Trend ({label_text})", text_auto=True)
        fig_monthly.update_layout(height=320, margin=dict(l=20, r=20, t=40, b=20))
        if metric == "revenue":
            fig_monthly.update_yaxes(tickprefix="₹")
        chart_monthly = fig_monthly.to_html(full_html=False)

        # Top 10 Products
        top10 = merged.groupby("name")[value_col].sum().nlargest(10).reset_index()
        fig_top = px.bar(top10, x=value_col, y="name", orientation="h", labels=axis_labels, title=f"Top 10 Products ({label_text})", color=value_col)
        fig_top.update_layout(yaxis={"categoryorder": "total ascending"}, height=350, margin=dict(l=20, r=20, t=40, b=20))
        if metric == "revenue":
            fig_top.update_xaxes(tickprefix="₹")
        chart_top = fig_top.to_html(full_html=False)

        # Category Share
        cat_share = merged.groupby("category")[value_col].sum().reset_index()
        fig_cat = px.pie(cat_share, names="category", values=value_col, labels=axis_labels, title=f"Category Share ({label_text})", hole=0.4)
        fig_cat.update_layout(height=350, margin=dict(l=20, r=20, t=40, b=20))
        chart_cat = fig_cat.to_html(full_html=False)
    else:
        chart_daily = chart_monthly = chart_top = chart_cat = "<p class='text-muted p-4'>No sales data in selected date range.</p>"

    return {
        "kpis": kpis,
        "start_date": start_date,
        "end_date": end_date,
        "metric": metric,
        "chart_daily": chart_daily,
        "chart_monthly": chart_monthly,
        "chart_top": chart_top,
        "chart_cat": chart_cat,
        "low_stock": low_stock_df.to_dict(orient="records"),
        "near_expiry": near_expiry_df.to_dict(orient="records"),
        "slow_moving": slow_moving_df.to_dict(orient="records"),
        "filtered_sales": filtered_sales
    }
