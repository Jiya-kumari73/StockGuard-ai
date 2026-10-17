import csv
import io
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_

from backend.app.models.entities import Sale, SaleItem, Product, StockMovement
from backend.app.schemas.all import SaleSummaryResponse, StockMovementResponse

def get_sales(
    db: Session,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    payment_method: Optional[str] = None,
    cashier: Optional[str] = None
) -> List[SaleSummaryResponse]:
    """Retrieves list of sales with optional filters."""
    query = db.query(Sale)

    if start_date:
        try:
            s_dt = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(Sale.created_at >= s_dt)
        except ValueError:
            pass

    if end_date:
        try:
            e_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(Sale.created_at < e_dt)
        except ValueError:
            pass

    if payment_method and payment_method != "All":
        query = query.filter(Sale.payment_method == payment_method)

    if cashier:
        query = query.filter(Sale.cashier_username == cashier)

    sales = query.order_by(Sale.created_at.desc(), Sale.id.desc()).all()

    # Pre-fetch item counts
    sale_ids = [s.id for s in sales]
    item_counts = {}
    if sale_ids:
        counts = (
            db.query(SaleItem.sale_id, func.sum(SaleItem.quantity))
            .filter(SaleItem.sale_id.in_(sale_ids))
            .group_by(SaleItem.sale_id)
            .all()
        )
        item_counts = {cid: total for cid, total in counts}

    return [
        SaleSummaryResponse(
            id=s.id,
            receipt_no=s.receipt_no,
            subtotal=s.subtotal,
            discount=s.discount,
            tax=s.tax,
            total_amount=s.total_amount,
            profit=s.profit,
            payment_method=s.payment_method,
            customer_name=s.customer_name,
            cashier_username=s.cashier_username,
            notes=s.notes,
            created_at=s.created_at,
            items_count=item_counts.get(s.id, 0)
        )
        for s in sales
    ]

def get_dashboard_summary(db: Session, current_user_role: str = "admin", current_username: str = "admin") -> Dict[str, Any]:
    """Aggregates executive KPIs and dashboard metrics."""
    # Product totals
    products = db.query(Product).all()
    total_products = len(products)
    total_units = sum(p.quantity for p in products)
    total_inv_value = round(sum(p.quantity * p.selling_price for p in products), 2)
    total_cost_value = round(sum(p.quantity * p.cost_price for p in products), 2)
    estimated_profit = round(total_inv_value - total_cost_value, 2)
    low_stock_count = sum(1 for p in products if p.quantity <= p.min_stock_level)

    # Category breakdown
    category_counts = {}
    for p in products:
        category_counts[p.category] = category_counts.get(p.category, 0) + p.quantity

    # Sales totals
    sales_query = db.query(Sale)
    if current_user_role != "admin":
        sales_query = sales_query.filter(Sale.cashier_username == current_username)

    sales = sales_query.all()
    total_sales_count = len(sales)
    total_revenue = round(sum(s.total_amount for s in sales), 2)
    total_profit = round(sum(s.profit for s in sales), 2)

    # Today's sales
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_sales = [s for s in sales if s.created_at and s.created_at >= today_start]
    today_revenue = round(sum(s.total_amount for s in today_sales), 2)
    today_count = len(today_sales)

    # Payment method breakdown
    pay_methods = {}
    for s in sales:
        pay_methods[s.payment_method] = pay_methods.get(s.payment_method, 0) + s.total_amount

    # Recent sales
    recent_sales = [
        {
            "id": s.id,
            "receipt_no": s.receipt_no,
            "total_amount": s.total_amount,
            "payment_method": s.payment_method,
            "customer_name": s.customer_name,
            "cashier_username": s.cashier_username,
            "created_at": s.created_at.strftime("%Y-%m-%d %H:%M") if s.created_at else ""
        }
        for s in sorted(sales, key=lambda x: x.created_at or datetime.min, reverse=True)[:5]
    ]

    return {
        "total_products": total_products,
        "total_units": total_units,
        "total_inv_value": total_inv_value,
        "total_cost_value": total_cost_value,
        "estimated_profit": estimated_profit,
        "low_stock_count": low_stock_count,
        "total_sales_count": total_sales_count,
        "total_revenue": total_revenue,
        "total_profit": total_profit,
        "today_revenue": today_revenue,
        "today_count": today_count,
        "category_counts": category_counts,
        "payment_method_totals": {k: round(v, 2) for k, v in pay_methods.items()},
        "recent_sales": recent_sales
    }

def get_stock_movements(db: Session, limit: int = 100) -> List[StockMovementResponse]:
    """Retrieves audit trail of stock movements."""
    movements = db.query(StockMovement).order_by(StockMovement.id.desc()).limit(limit).all()
    return [StockMovementResponse.model_validate(m) for m in movements]

def export_sales_csv(db: Session) -> str:
    """Exports all sales as CSV string."""
    sales = db.query(Sale).order_by(Sale.created_at.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Receipt No", "Date", "Customer", "Cashier", "Payment Method", "Subtotal", "Discount", "Tax", "Total Amount", "Profit", "Notes"])
    for s in sales:
        writer.writerow([
            s.id, s.receipt_no, s.created_at.strftime("%Y-%m-%d %H:%M:%S") if s.created_at else "",
            s.customer_name, s.cashier_username, s.payment_method,
            s.subtotal, s.discount, s.tax, s.total_amount, s.profit, s.notes
        ])
    return output.getvalue()

def export_products_csv(db: Session) -> str:
    """Exports all products as CSV string."""
    products = db.query(Product).order_by(Product.id.asc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "SKU", "Name", "Category", "Cost Price", "Selling Price", "Quantity", "Min Stock Level", "Max Capacity", "YOLO Mapping", "Expected Shelf Count", "Detected Shelf Count"])
    for p in products:
        writer.writerow([
            p.id, p.sku, p.name, p.category, p.cost_price, p.selling_price,
            p.quantity, p.min_stock_level, p.max_capacity, p.yolo_mapping,
            p.expected_shelf_count, p.detected_shelf_count
        ])
    return output.getvalue()

def export_movements_csv(db: Session) -> str:
    """Exports stock movements as CSV string."""
    movements = db.query(StockMovement).order_by(StockMovement.id.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Date", "SKU", "Product Name", "Change Type", "Quantity Change", "Previous Stock", "New Stock", "Reason", "User"])
    for m in movements:
        writer.writerow([
            m.id, m.created_at.strftime("%Y-%m-%d %H:%M:%S") if m.created_at else "",
            m.sku, m.product_name, m.change_type, m.quantity_change,
            m.previous_stock, m.new_stock, m.reason, m.user_username
        ])
    return output.getvalue()
