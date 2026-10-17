from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_
from fastapi import HTTPException, status

from backend.app.models.entities import Product, StockMovement
from backend.app.schemas.all import ProductCreate, ProductUpdate, ProductResponse

def format_product_response(p: Product) -> ProductResponse:
    """Computes calculated fields for ProductResponse."""
    inv_val = round(p.quantity * p.selling_price, 2)
    cost_val = round(p.quantity * p.cost_price, 2)
    margin = (
        round(((p.selling_price - p.cost_price) / p.selling_price) * 100, 1)
        if p.selling_price > 0
        else 0.0
    )
    is_low = p.quantity <= p.min_stock_level

    return ProductResponse(
        id=p.id,
        sku=p.sku,
        name=p.name,
        category=p.category,
        cost_price=p.cost_price,
        selling_price=p.selling_price,
        quantity=p.quantity,
        min_stock_level=p.min_stock_level,
        max_capacity=p.max_capacity,
        yolo_mapping=p.yolo_mapping or "",
        expected_shelf_count=p.expected_shelf_count,
        detected_shelf_count=p.detected_shelf_count,
        created_at=p.created_at,
        updated_at=p.updated_at,
        inventory_value=inv_val,
        cost_value=cost_val,
        profit_margin_pct=margin,
        is_low_stock=is_low
    )

def get_products(
    db: Session,
    search: Optional[str] = None,
    category: Optional[str] = None,
    low_stock_only: bool = False
) -> List[ProductResponse]:
    """Retrieves products with optional search, category, and low stock filters."""
    query = db.query(Product)
    if category and category != "All":
        query = query.filter(Product.category == category)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(or_(Product.sku.ilike(term), Product.name.ilike(term)))

    products = query.order_by(Product.id.asc()).all()
    results = [format_product_response(p) for p in products]

    if low_stock_only:
        results = [r for r in results if r.is_low_stock]

    return results

def get_product(db: Session, product_id: int) -> Product:
    """Retrieves a product by primary key."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Product with ID {product_id} not found.")
    return product

def create_product(db: Session, data: ProductCreate, username: str = "admin") -> ProductResponse:
    """Creates a new product and logs an initial stock movement."""
    sku = data.sku.strip().upper()
    existing = db.query(Product).filter(Product.sku == sku).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A product with SKU '{sku}' already exists."
        )

    product = Product(
        sku=sku,
        name=data.name.strip(),
        category=data.category.strip(),
        cost_price=float(data.cost_price),
        selling_price=float(data.selling_price),
        quantity=int(data.quantity),
        min_stock_level=int(data.min_stock_level),
        max_capacity=int(data.max_capacity),
        yolo_mapping=(data.yolo_mapping or "").strip().lower(),
        expected_shelf_count=int(data.expected_shelf_count),
        detected_shelf_count=0
    )
    db.add(product)
    db.flush()

    if product.quantity > 0:
        movement = StockMovement(
            product_id=product.id,
            sku=product.sku,
            product_name=product.name,
            change_type="INITIAL_STOCK",
            quantity_change=product.quantity,
            previous_stock=0,
            new_stock=product.quantity,
            reason="Product Added to Catalog",
            user_username=username
        )
        db.add(movement)

    db.commit()
    db.refresh(product)
    return format_product_response(product)

def update_product(db: Session, product_id: int, data: ProductUpdate, username: str = "admin") -> ProductResponse:
    """Updates an existing product and logs stock adjustments if quantity was modified."""
    product = get_product(db, product_id)

    if data.sku is not None:
        new_sku = data.sku.strip().upper()
        if new_sku != product.sku:
            existing = db.query(Product).filter(Product.sku == new_sku).first()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"SKU '{new_sku}' already taken.")
            product.sku = new_sku

    if data.name is not None:
        product.name = data.name.strip()
    if data.category is not None:
        product.category = data.category.strip()
    if data.cost_price is not None:
        product.cost_price = float(data.cost_price)
    if data.selling_price is not None:
        product.selling_price = float(data.selling_price)
    if data.min_stock_level is not None:
        product.min_stock_level = int(data.min_stock_level)
    if data.max_capacity is not None:
        product.max_capacity = int(data.max_capacity)
    if data.yolo_mapping is not None:
        product.yolo_mapping = data.yolo_mapping.strip().lower()
    if data.expected_shelf_count is not None:
        product.expected_shelf_count = int(data.expected_shelf_count)

    # Check quantity adjustment
    if data.quantity is not None and data.quantity != product.quantity:
        old_qty = product.quantity
        diff = data.quantity - old_qty
        product.quantity = int(data.quantity)

        movement = StockMovement(
            product_id=product.id,
            sku=product.sku,
            product_name=product.name,
            change_type="STOCK_ADJUSTMENT",
            quantity_change=diff,
            previous_stock=old_qty,
            new_stock=product.quantity,
            reason="Manual Stock Adjustment",
            user_username=username
        )
        db.add(movement)

    db.commit()
    db.refresh(product)
    return format_product_response(product)

def delete_product(db: Session, product_id: int) -> dict:
    """Deletes a product."""
    product = get_product(db, product_id)
    name = product.name
    sku = product.sku
    db.delete(product)
    db.commit()
    return {"message": f"Product '{name}' (SKU: {sku}) was successfully deleted."}

def restock_product(db: Session, product_id: int, quantity_to_add: int, reason: str = "Restock Shipment", username: str = "admin") -> ProductResponse:
    """Restocks a product and records RESTOCK movement."""
    if quantity_to_add <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Restock quantity must be positive.")

    product = get_product(db, product_id)
    prev_qty = product.quantity
    new_qty = prev_qty + quantity_to_add
    product.quantity = new_qty

    movement = StockMovement(
        product_id=product.id,
        sku=product.sku,
        product_name=product.name,
        change_type="RESTOCK",
        quantity_change=quantity_to_add,
        previous_stock=prev_qty,
        new_stock=new_qty,
        reason=reason,
        user_username=username
    )
    db.add(movement)
    db.commit()
    db.refresh(product)
    return format_product_response(product)
