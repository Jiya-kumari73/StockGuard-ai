import os
import time
import base64
import io
from datetime import datetime
from typing import Dict, Any, List, Optional
from PIL import Image
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from backend.app.core.config import settings
from backend.app.models.entities import Product, AuditLog
from backend.app.schemas.all import ShelfScanResponse, DetectionItem, SyncVisionResponse

_yolo_instance = None

def get_yolo_model():
    """Lazy-loads and caches the YOLOv8 model instance."""
    global _yolo_instance
    if _yolo_instance is None:
        try:
            from ultralytics import YOLO
            model_path = settings.YOLO_MODEL_PATH
            if not os.path.exists(model_path):
                # Search project root or relative path
                possible_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "yolov8n.pt")
                if os.path.exists(possible_path):
                    model_path = possible_path
                else:
                    model_path = "yolov8n.pt"
            _yolo_instance = YOLO(model_path)
        except Exception as e:
            raise RuntimeError(f"Failed to load YOLO model: {str(e)}")
    return _yolo_instance

def run_shelf_inference(
    image: Image.Image,
    confidence_threshold: float = 0.25,
    shelf_name: str = "Uploaded Image"
) -> ShelfScanResponse:
    """Runs YOLOv8 inference on a PIL Image and returns structured detection metrics and annotated base64 image."""
    try:
        model = get_yolo_model()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI Vision Engine is unavailable: {str(e)}"
        )

    t_start = time.time()
    try:
        results = model.predict(source=image, conf=confidence_threshold, iou=0.45, verbose=False)
    except Exception as infer_err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Inference execution failed: {str(infer_err)}"
        )
    t_infer = (time.time() - t_start) * 1000

    res = results[0]
    boxes = res.boxes
    detections_list: List[DetectionItem] = []
    counts_by_class: Dict[str, int] = {}

    for i, box in enumerate(boxes):
        cls_id = int(box.cls[0])
        class_name = model.names[cls_id]
        if class_name == "person":
            continue

        conf = float(box.conf[0])
        xyxy = [float(coord) for coord in box.xyxy[0]]

        counts_by_class[class_name] = counts_by_class.get(class_name, 0) + 1
        detections_list.append(DetectionItem(
            id=i + 1,
            class_name=class_name,
            confidence=round(conf, 4),
            confidence_pct=f"{conf:.1%}",
            bbox=[round(c, 1) for c in xyxy]
        ))

    # Generate annotated image
    try:
        annotated_np = res.plot()
        annotated_img = Image.fromarray(annotated_np[..., ::-1])
        buffered = io.BytesIO()
        annotated_img.save(buffered, format="JPEG", quality=85)
        img_b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
    except Exception:
        img_b64 = ""

    return ShelfScanResponse(
        timestamp=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        inference_ms=round(t_infer, 1),
        total_items=len(detections_list),
        shelf_name=shelf_name,
        counts_by_class=counts_by_class,
        detections=detections_list,
        annotated_image_base64=img_b64
    )

def sync_shelf_audit(
    db: Session,
    counts_by_class: Dict[str, int],
    location: str = "Shelf Bay 1",
    username: str = "system"
) -> SyncVisionResponse:
    """Updates detected product shelf counts and writes an immutable audit record."""
    products = db.query(Product).all()

    total_detected = 0
    total_expected = 0
    discrepancies = 0

    for p in products:
        mapping = (p.yolo_mapping or "").strip().lower()
        det_count = int(counts_by_class.get(mapping, 0)) if mapping else 0
        total_detected += det_count
        exp_count = p.expected_shelf_count
        total_expected += exp_count

        if det_count < p.min_stock_level or (det_count == 0 and exp_count > 0):
            discrepancies += 1

        p.detected_shelf_count = det_count

    fulfillment = min(100.0, (total_detected / total_expected) * 100) if total_expected > 0 else 100.0

    audit = AuditLog(
        shelf_location=location,
        total_detected=total_detected,
        discrepancy_count=discrepancies,
        fulfillment_score=round(fulfillment, 1),
        notes=f"AI scan verified and synced by {username}"
    )
    db.add(audit)
    db.commit()

    return SyncVisionResponse(
        total_detected=total_detected,
        discrepancies=discrepancies,
        fulfillment_score=round(fulfillment, 1)
    )

def get_demo_samples() -> Dict[str, Dict[str, str]]:
    """Returns metadata about bundled demo retail shelf images."""
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    samples_path = os.path.join(base_dir, "samples")
    
    return {
        "Beverage Refrigerator": {
            "key": "beverages",
            "section": "Aisle 1 - Beverages",
            "file": os.path.join(samples_path, "shelf_beverages.jpg"),
            "description": "Stocked soda bottles, energy drinks, and flavored water cans."
        },
        "Produce Display Island": {
            "key": "produce",
            "section": "Aisle 2 - Fresh Produce",
            "file": os.path.join(samples_path, "shelf_produce.jpg"),
            "description": "Apples, bananas, and oranges on display racks."
        },
        "Snack Gondola Bay": {
            "key": "snacks",
            "section": "Aisle 3 - Packaged Snacks",
            "file": os.path.join(samples_path, "shelf_snacks.jpg"),
            "description": "Packaged chips, popcorn, and confectionery bags."
        }
    }
