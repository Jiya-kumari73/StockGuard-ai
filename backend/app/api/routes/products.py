from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.schemas.all import ProductCreate, ProductUpdate, ProductResponse
from backend.app.services import product_service
from backend.app.security.deps import get_current_user, get_current_admin
from backend.app.models.entities import User

router = APIRouter()

@router.get("/", response_model=List[ProductResponse])
def get_products(
    search: Optional[str] = Query(None, description="Search by SKU or Product Name"),
    category: Optional[str] = Query(None, description="Filter by Category"),
    low_stock_only: bool = Query(False, description="Filter items below or equal to min stock"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves list of products with valuation calculations and health metrics."""
    return product_service.get_products(db, search=search, category=category, low_stock_only=low_stock_only)

@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Fetches details for a single product."""
    p = product_service.get_product(db, product_id)
    return product_service.format_product_response(p)

@router.post("/", response_model=ProductResponse)
def create_product(
    data: ProductCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Creates a new product in the catalog."""
    return product_service.create_product(db, data, username=current_user.username)

@router.put("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    data: ProductUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Updates an existing product."""
    return product_service.update_product(db, product_id, data, username=current_user.username)

@router.delete("/{product_id}")
def delete_product(
    product_id: int,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """Deletes a product (Admin only)."""
    return product_service.delete_product(db, product_id)
