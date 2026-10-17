from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.schemas.all import RestockRequest, ProductResponse, StockMovementResponse
from backend.app.services import product_service, report_service
from backend.app.security.deps import get_current_user
from backend.app.models.entities import User

router = APIRouter()

@router.post("/restock", response_model=ProductResponse)
def restock_inventory(
    data: RestockRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Adds stock to a product and logs an auditable RESTOCK stock movement."""
    return product_service.restock_product(
        db,
        product_id=data.product_id,
        quantity_to_add=data.quantity_to_add,
        reason=data.reason,
        username=current_user.username
    )

@router.get("/movements", response_model=List[StockMovementResponse])
def get_stock_movements(
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves chronological stock movement history ledger."""
    return report_service.get_stock_movements(db, limit=limit)
