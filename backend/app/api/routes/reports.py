from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.schemas.all import SaleSummaryResponse
from backend.app.services import report_service
from backend.app.security.deps import get_current_user
from backend.app.models.entities import User

router = APIRouter()

@router.get("/sales", response_model=List[SaleSummaryResponse])
def get_sales_report(
    start_date: Optional[str] = Query(None, description="Start Date YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="End Date YYYY-MM-DD"),
    payment_method: Optional[str] = Query(None, description="Filter by payment method"),
    cashier: Optional[str] = Query(None, description="Filter by cashier username"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves filtered sales history."""
    # Staff users only see their own sales unless admin
    cashier_filter = cashier if current_user.role == "admin" else current_user.username
    return report_service.get_sales(
        db,
        start_date=start_date,
        end_date=end_date,
        payment_method=payment_method,
        cashier=cashier_filter
    )

@router.get("/summary", response_model=Dict[str, Any])
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Aggregates dashboard metrics and financial totals."""
    return report_service.get_dashboard_summary(
        db,
        current_user_role=current_user.role,
        current_username=current_user.username
    )

@router.get("/export/sales")
def export_sales(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Streams sales transactions as CSV."""
    csv_data = report_service.export_sales_csv(db)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=sales_export.csv"}
    )

@router.get("/export/products")
def export_products(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Streams products catalog as CSV."""
    csv_data = report_service.export_products_csv(db)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=products_export.csv"}
    )

@router.get("/export/movements")
def export_movements(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Streams stock movements ledger as CSV."""
    csv_data = report_service.export_movements_csv(db)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=stock_movements_export.csv"}
    )
