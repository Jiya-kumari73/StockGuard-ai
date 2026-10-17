import os
from datetime import datetime
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from backend.app.models.entities import Product, Sale, SaleItem, StockMovement
from backend.app.schemas.all import CheckoutRequest, ReceiptResponse, ReceiptItem

def process_checkout(
    db: Session,
    request: CheckoutRequest,
    cashier_username: str
) -> ReceiptResponse:
    """
    Executes a complete multi-product sale within a single atomic database transaction:
    - Validates cart is not empty
    - Validates stock availability across all line items
    - Deducts stock from products
    - Inserts sale record with generated receipt number
    - Inserts sale items
    - Logs SALE stock movement entries
    - Returns full receipt details
    """
    if not request.cart_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cart is empty. Please add products to complete checkout."
        )

    # Begin atomic transaction block
    try:
        validated_items = []
        subtotal = 0.0
        total_cost = 0.0
        product_cache = {}
        running_stock = {}

        # 1. Validation & Pre-fetch
        for item in request.cart_items:
            prod_id = item.product_id
            qty = item.quantity

            if qty <= 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid quantity ({qty}) requested."
                )

            if prod_id not in product_cache:
                # Select product for update if DB supports row locking or fetch cleanly
                prod = db.query(Product).filter(Product.id == prod_id).with_for_update().first() if not db.bind.dialect.name == "sqlite" else db.query(Product).filter(Product.id == prod_id).first()
                if not prod:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Product with ID {prod_id} not found."
                    )
                product_cache[prod_id] = prod
                running_stock[prod_id] = prod.quantity

            prod = product_cache[prod_id]

            if running_stock[prod_id] < qty:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient stock for '{prod.name}'! Available: {running_stock[prod_id]} units, Requested: {qty} units."
                )

            prev_stock = running_stock[prod_id]
            running_stock[prod_id] -= qty
            new_stock = running_stock[prod_id]

            line_total = round(qty * prod.selling_price, 2)
            line_cost = round(qty * prod.cost_price, 2)
            subtotal += line_total
            total_cost += line_cost

            validated_items.append({
                "product_id": prod.id,
                "sku": prod.sku,
                "name": prod.name,
                "quantity": qty,
                "unit_price": prod.selling_price,
                "unit_cost": prod.cost_price,
                "total_price": line_total,
                "previous_stock": prev_stock,
                "new_stock": new_stock,
            })

        # Calculate final financials
        subtotal = round(subtotal, 2)
        discount = min(subtotal, max(0.0, float(request.discount_amount)))
        taxable_amount = max(0.0, subtotal - discount)
        tax = round(taxable_amount * (max(0.0, float(request.tax_rate_pct)) / 100.0), 2)
        grand_total = round(taxable_amount + tax, 2)
        profit = round((subtotal - discount) - total_cost, 2)

        receipt_no = f"RCP-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{os.urandom(2).hex().upper()}"

        # 2. Insert Sale Header
        sale = Sale(
            receipt_no=receipt_no,
            subtotal=subtotal,
            discount=discount,
            tax=tax,
            total_amount=grand_total,
            profit=profit,
            payment_method=request.payment_method,
            customer_name=(request.customer_name or "").strip() or "Walk-in Customer",
            cashier_username=cashier_username,
            notes=request.notes or "",
            created_at=datetime.utcnow()
        )
        db.add(sale)
        db.flush()

        # 3. Update Product Stock Levels
        for prod_id, final_stock in running_stock.items():
            prod = product_cache[prod_id]
            prod.quantity = final_stock

        # 4. Insert Sale Items and Stock Movements
        receipt_items = []
        for item in validated_items:
            sale_item = SaleItem(
                sale_id=sale.id,
                product_id=item["product_id"],
                sku=item["sku"],
                product_name=item["name"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                unit_cost=item["unit_cost"],
                total_price=item["total_price"]
            )
            db.add(sale_item)

            movement = StockMovement(
                product_id=item["product_id"],
                sku=item["sku"],
                product_name=item["name"],
                change_type="SALE",
                quantity_change=-item["quantity"],
                previous_stock=item["previous_stock"],
                new_stock=item["new_stock"],
                reason=f"Sale {receipt_no}",
                user_username=cashier_username,
                created_at=datetime.utcnow()
            )
            db.add(movement)

            receipt_items.append(ReceiptItem(
                product_id=item["product_id"],
                sku=item["sku"],
                name=item["name"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                unit_cost=item["unit_cost"],
                total_price=item["total_price"],
                previous_stock=item["previous_stock"],
                new_stock=item["new_stock"]
            ))

        db.commit()

        return ReceiptResponse(
            sale_id=sale.id,
            receipt_no=receipt_no,
            date=sale.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            cashier=cashier_username,
            customer=sale.customer_name,
            payment_method=sale.payment_method,
            items=receipt_items,
            subtotal=subtotal,
            discount=discount,
            tax=tax,
            grand_total=grand_total,
            profit=profit,
            notes=sale.notes or ""
        )

    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Checkout transaction failed: {str(e)}"
        )

def get_receipt(db: Session, sale_id: int) -> ReceiptResponse:
    """Fetches details for an existing sale receipt."""
    sale = db.query(Sale).filter(Sale.id == sale_id).first()
    if not sale:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Receipt not found.")

    items = db.query(SaleItem).filter(SaleItem.sale_id == sale.id).all()
    receipt_items = [
        ReceiptItem(
            product_id=it.product_id,
            sku=it.sku,
            name=it.product_name,
            quantity=it.quantity,
            unit_price=it.unit_price,
            unit_cost=it.unit_cost,
            total_price=it.total_price,
            previous_stock=0,
            new_stock=0
        )
        for it in items
    ]

    return ReceiptResponse(
        sale_id=sale.id,
        receipt_no=sale.receipt_no,
        date=sale.created_at.strftime("%Y-%m-%d %H:%M:%S") if sale.created_at else "",
        cashier=sale.cashier_username,
        customer=sale.customer_name,
        payment_method=sale.payment_method,
        items=receipt_items,
        subtotal=sale.subtotal,
        discount=sale.discount,
        tax=sale.tax,
        grand_total=sale.total_amount,
        profit=sale.profit,
        notes=sale.notes or ""
    )
