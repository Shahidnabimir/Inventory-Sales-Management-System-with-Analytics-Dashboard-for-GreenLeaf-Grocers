import csv
import io
from datetime import datetime

def validate_product_input(name, category, unit_price, stock_qty, reorder_level, expiry_date_str):
    if not name or not category:
        return False, "Product name and category are required."
    try:
        price = float(unit_price)
        stock = int(stock_qty)
        reorder = int(reorder_level)
        if price <= 0 or stock < 0 or reorder < 0:
            return False, "Price must be positive, and stock/reorder levels cannot be negative."
        expiry = datetime.strptime(expiry_date_str, "%Y-%m-%d").date()
        return True, (name.strip(), category.strip(), price, stock, reorder, expiry)
    except ValueError:
        return False, "Invalid number or date format (expected YYYY-MM-DD)."

def parse_products_csv(file_stream):
    stream = io.StringIO(file_stream.read().decode("UTF8"), newline=None)
    reader = csv.DictReader(stream)
    valid_rows = []
    errors = []
    for idx, row in enumerate(reader, start=2):
        ok, result = validate_product_input(
            row.get("name"),
            row.get("category"),
            row.get("unit_price"),
            row.get("stock_qty"),
            row.get("reorder_level", 10),
            row.get("expiry_date")
        )
        if ok:
            valid_rows.append((*result, int(row.get("supplier_id", 1))))
        else:
            errors.append(f"Row {idx}: {result}")
    return valid_rows, errors
