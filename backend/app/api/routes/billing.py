from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.schemas.all import CheckoutRequest, ReceiptResponse
from backend.app.services import billing_service
from backend.app.security.deps import get_current_user
from backend.app.models.entities import User

router = APIRouter()

@router.post("/checkout", response_model=ReceiptResponse)
def checkout(
    data: CheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Executes a multi-product POS sale atomically:
    - Validates stock availability
    - Deducts inventory
    - Records sale and itemized line receipts
    - Generates SALE stock movement entries
    """
    return billing_service.process_checkout(
        db,
        request=data,
        cashier_username=current_user.username
    )

@router.get("/receipt/{sale_id}", response_model=ReceiptResponse)
def get_sale_receipt(
    sale_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves an existing receipt with line items and totals."""
    return billing_service.get_receipt(db, sale_id=sale_id)
