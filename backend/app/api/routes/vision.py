import os
import io
from typing import List, Dict, Any
from PIL import Image
from fastapi import APIRouter, Depends, UploadFile, File, Form, Query, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.all import ShelfScanResponse, SyncVisionRequest, SyncVisionResponse, AuditLogResponse
from app.vision import scanner
from app.security.deps import get_current_user
from app.models.entities import User, AuditLog

router = APIRouter()

class DemoScanRequest(BaseModel):
    demo_key: str
    confidence: float = 0.25

@router.get("/samples")
def list_demo_samples(current_user: User = Depends(get_current_user)):
    """Returns metadata for preloaded retail demo scenes."""
    samples = scanner.get_demo_samples()
    # Return serializable info
    return [
        {
            "name": name,
            "key": meta["key"],
            "section": meta["section"],
            "description": meta["description"],
            "available": os.path.exists(meta["file"]),
            "image_url": f"/api/v1/vision/samples/{meta['key']}/image"
        }
        for name, meta in samples.items()
    ]

@router.post("/scan-demo", response_model=ShelfScanResponse)
def scan_demo_scene(
    data: DemoScanRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Executes YOLOv8 shelf detection on a preloaded retail sample image."""
    samples = scanner.get_demo_samples()
    target_sample = None
    target_name = data.demo_key

    for name, meta in samples.items():
        if meta["key"] == data.demo_key or name.lower() == data.demo_key.lower():
            target_sample = meta
            target_name = name
            break

    if not target_sample or not os.path.exists(target_sample["file"]):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Demo scene '{data.demo_key}' not found."
        )

    try:
        img = Image.open(target_sample["file"]).convert("RGB")
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to open image: {str(e)}")

    return scanner.run_shelf_inference(
        img,
        confidence_threshold=data.confidence,
        shelf_name=f"Demo: {target_name}",
        db=db
    )

@router.get("/samples/{demo_key}/image")
def get_demo_sample_image(
    demo_key: str,
):
    """Returns raw sample image file for preview in frontend."""
    from fastapi.responses import FileResponse
    samples = scanner.get_demo_samples()
    for name, meta in samples.items():
        if meta["key"] == demo_key or name.lower() == demo_key.lower():
            if os.path.exists(meta["file"]):
                return FileResponse(meta["file"], media_type="image/jpeg")
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Sample '{demo_key}' not found.")

@router.post("/scan-upload", response_model=ShelfScanResponse)
async def scan_uploaded_image(
    file: UploadFile = File(...),
    confidence: float = Form(0.25),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Validates and analyzes an uploaded shelf image with YOLOv8."""
    # 1. Validate MIME type and file extension
    allowed_content_types = {
        "image/jpeg", "image/png", "image/webp", "image/jpg",
        "image/pjpeg", "image/x-png", "application/octet-stream"
    }
    filename = file.filename or "uploaded_shelf.jpg"
    ext = os.path.splitext(filename)[1].lower()
    allowed_exts = {".jpg", ".jpeg", ".png", ".webp"}

    if file.content_type not in allowed_content_types and ext not in allowed_exts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image format. Allowed formats: JPG, JPEG, PNG, WEBP."
        )

    # 2. Read bytes and validate file size (non-empty and < 15MB)
    contents = await file.read()
    if not contents or len(contents) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty. Please select or capture a valid shelf image."
        )

    if len(contents) > 15 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image size exceeds 15MB limit. Please upload a compressed image."
        )

    # 3. Open PIL image safely and verify integrity
    try:
        raw_io = io.BytesIO(contents)
        verify_img = Image.open(raw_io)
        verify_img.verify()
        # Re-open for conversion and inference
        img = Image.open(io.BytesIO(contents)).convert("RGB")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Corrupted or unreadable image file. Please provide a valid shelf photo."
        )

    return scanner.run_shelf_inference(
        img,
        confidence_threshold=confidence,
        shelf_name=filename,
        db=db
    )

@router.post("/sync", response_model=SyncVisionResponse)
def sync_detections(
    data: SyncVisionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Transactionally syncs verified object counts into the product catalog
    and records an immutable audit log entry.
    """
    return scanner.sync_shelf_audit(
        db,
        counts_by_class=data.counts_by_class,
        location=data.location,
        username=current_user.username
    )

@router.get("/audits", response_model=List[AuditLogResponse])
def get_audit_logs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves list of previous AI vision shelf audits."""
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(50).all()
    return logs
