import os
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database.session import get_db
from app.core.config import settings

router = APIRouter()

@router.get("/health")
def health_check(response: Response, db: Session = Depends(get_db)):
    """Comprehensive readiness and liveness health probe."""
    db_status = "healthy"
    db_connected = False
    try:
        db.execute(text("SELECT 1"))
        db_connected = True
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    if not db_connected:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    yolo_file_present = os.path.exists(settings.YOLO_MODEL_PATH) or os.path.exists("yolov8n.pt")

    return {
        "status": "ok" if db_connected else "unhealthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "database": db_status,
        "database_connected": db_connected,
        "vision_model_present": yolo_file_present,
        "auth_ready": db_connected,
    }
