import os
import time
import base64
import io
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.core.config import settings
from app.models.entities import Product, AuditLog
from app.schemas.all import ShelfScanResponse, DetectionItem, SyncVisionResponse, PlanogramRow

_yolo_instance = None

# Non-retail background classes in COCO that should never be counted as shelf stock
EXCLUDED_NON_RETAIL_CLASSES = {
    "person", "chair", "couch", "potted plant", "bed", "dining table", "toilet",
    "tv", "laptop", "mouse", "remote", "keyboard", "cell phone", "microwave",
    "oven", "toaster", "sink", "refrigerator", "bench", "tie", "traffic light",
    "fire hydrant", "stop sign", "parking meter", "bird", "cat", "dog", "horse",
    "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "backpack", "umbrella",
    "handbag", "suitcase", "frisbee", "skis", "snowboard", "sports ball", "kite",
    "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket"
}

# Distinct colors for retail detection boxes
CLASS_COLORS = {
    "bottle": "#06b6d4",    # cyan
    "cup": "#3b82f6",       # blue
    "wine glass": "#8b5cf6",# purple
    "banana": "#eab308",    # yellow
    "orange": "#f97316",    # orange
    "apple": "#ef4444",     # red
    "sandwich": "#ec4899",  # pink
    "bowl": "#10b981",      # emerald
    "book": "#6366f1",      # indigo
    "donut": "#d946ef",     # fuchsia
    "cake": "#f43f5e",      # rose
    "pizza": "#fb923c",     # amber
    "hot dog": "#f59e0b",   # amber-yellow
    "scissors": "#14b8a6",  # teal
    "toothbrush": "#84cc16",# lime
}

def get_yolo_model():
    """Lazy-loads and caches the YOLOv8 model instance."""
    global _yolo_instance
    if _yolo_instance is None:
        try:
            from ultralytics import YOLO
            model_path = getattr(settings, "YOLO_MODEL_PATH", "yolov8n.pt")
            if not os.path.exists(model_path):
                candidates = [
                    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "yolov8n.pt"),
                    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "yolov8n.pt"),
                    os.path.abspath("yolov8n.pt"),
                    "yolov8n.pt"
                ]
                for cand in candidates:
                    if os.path.exists(cand):
                        model_path = cand
                        break
            _yolo_instance = YOLO(model_path)
        except Exception as e:
            raise RuntimeError(f"Failed to load YOLO model: {str(e)}")
    return _yolo_instance

def deduplicate_detections(
    raw_detections: List[Dict[str, Any]],
    iou_thresh: float = 0.40,
    inclusion_thresh: float = 0.65
) -> List[Dict[str, Any]]:
    """
    Applies geometry-based Non-Maximum Suppression and containment filtering
    across same-class duplicates and conflicting cross-class detections.
    Ensures each physical object instance is counted strictly once.
    """
    # Sort detections by confidence score descending
    sorted_dets = sorted(raw_detections, key=lambda d: d["conf"], reverse=True)
    kept: List[Dict[str, Any]] = []

    for cand in sorted_dets:
        cand_box = cand["bbox"]
        cand_w = max(0.0, cand_box[2] - cand_box[0])
        cand_h = max(0.0, cand_box[3] - cand_box[1])
        cand_area = cand_w * cand_h
        if cand_area <= 0:
            continue

        duplicate = False
        for k in kept:
            k_box = k["bbox"]
            k_w = max(0.0, k_box[2] - k_box[0])
            k_h = max(0.0, k_box[3] - k_box[1])
            k_area = k_w * k_h
            if k_area <= 0:
                continue

            # Compute spatial intersection
            x1 = max(cand_box[0], k_box[0])
            y1 = max(cand_box[1], k_box[1])
            x2 = min(cand_box[2], k_box[2])
            y2 = min(cand_box[3], k_box[3])
            inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)

            if inter > 0:
                union = cand_area + k_area - inter
                iou = inter / union if union > 0 else 0.0
                smaller_area = min(cand_area, k_area)
                inclusion = inter / smaller_area if smaller_area > 0 else 0.0

                if cand["cls"] == k["cls"]:
                    # Same class overlap: one box is duplicate or containment of another
                    if iou > iou_thresh or inclusion > inclusion_thresh:
                        duplicate = True
                        break
                else:
                    # Cross-class conflict on the exact same physical space
                    if iou > 0.35 or inclusion > 0.60:
                        duplicate = True
                        break

        if not duplicate:
            kept.append(cand)

    # Re-assign sequential IDs
    for idx, item in enumerate(kept):
        item["id"] = idx + 1

    return kept

def annotate_shelf_image(image: Image.Image, detections: List[Dict[str, Any]]) -> str:
    """
    Renders clean, non-duplicated bounding box annotations matching
    strictly the final verified detections list.
    No person boxes or suppressed duplicate boxes are drawn.
    """
    draw_img = image.copy()
    draw = ImageDraw.Draw(draw_img)
    try:
        font = ImageFont.load_default()
    except Exception:
        font = None

    for det in detections:
        cname = det["cls"]
        conf = det["conf"]
        box = det["bbox"]
        color = CLASS_COLORS.get(cname, "#06b6d4")

        # Bounding box
        draw.rectangle(box, outline=color, width=3)

        # Label tag
        label = f"#{det['id']} {cname} {conf:.0%}"
        try:
            text_bbox = draw.textbbox((box[0], box[1]), label, font=font)
            text_w = text_bbox[2] - text_bbox[0]
            text_h = text_bbox[3] - text_bbox[1]
        except Exception:
            text_w = len(label) * 6
            text_h = 10

        label_y0 = max(0, box[1] - text_h - 4)
        draw.rectangle([box[0], label_y0, box[0] + text_w + 6, label_y0 + text_h + 4], fill=color)
        draw.text((box[0] + 3, label_y0 + 2), label, fill="#000000", font=font)

    buffered = io.BytesIO()
    draw_img.save(buffered, format="JPEG", quality=85)
    return base64.b64encode(buffered.getvalue()).decode("utf-8")

def build_planogram_matrix(
    db: Optional[Session],
    counts_by_class: Dict[str, int],
    shelf_name: str
) -> List[PlanogramRow]:
    """
    Constructs an accurate, explainable planogram discrepancy matrix.
    Only compares products that actually belong to the audited shelf bay/category.
    Unassigned custom scans report detected categories honestly as UNVERIFIED rather than inventing fake GAPs.
    """
    matrix: List[PlanogramRow] = []

    # 1. Identify if this scan maps to a specific retail bay / category
    lower_name = shelf_name.lower()
    target_category = None
    if "beverage" in lower_name or "aisle 1" in lower_name:
        target_category = "Beverages"
    elif "produce" in lower_name or "aisle 2" in lower_name or "fruit" in lower_name:
        target_category = "Fresh Produce"
    elif "snack" in lower_name or "aisle 3" in lower_name:
        target_category = "Packaged Snacks"

    all_products = db.query(Product).all() if db is not None else []

    if target_category:
        # Get products planned for this bay (matching exact name or partial category keywords)
        def is_category_match(prod_cat: str, target_cat: str) -> bool:
            if not prod_cat or not target_cat:
                return False
            pc = prod_cat.strip().lower()
            tc = target_cat.strip().lower()
            if pc == tc:
                return True
            if "snack" in pc and "snack" in tc:
                return True
            if "produce" in pc and "produce" in tc:
                return True
            if "fruit" in pc and "produce" in tc:
                return True
            if "beverage" in pc and "beverage" in tc:
                return True
            return False

        bay_products = [
            p for p in all_products 
            if is_category_match(p.category, target_category) and p.yolo_mapping
        ]
        
        handled_classes = set()
        for p in bay_products:
            ymap = (p.yolo_mapping or "").strip().lower()
            handled_classes.add(ymap)
            det = counts_by_class.get(ymap, 0)
            exp = p.expected_shelf_count
            diff = det - exp

            if det == exp:
                status_str = "MATCH"
            elif det < exp:
                status_str = f"GAP (-{exp - det})"
            else:
                status_str = f"SURPLUS (+{det - exp})"

            matrix.append(PlanogramRow(
                product_name=p.name,
                yolo_class=ymap,
                detected_count=det,
                expected_count=exp,
                discrepancy=diff,
                status=status_str,
                sku=p.sku,
                category=p.category
            ))

        # Check for any unexpected / misplaced items detected in this bay
        for cname, count in counts_by_class.items():
            if cname not in handled_classes:
                matrix.append(PlanogramRow(
                    product_name=f"Misplaced / Unplanned Item ({cname.capitalize()})",
                    yolo_class=cname,
                    detected_count=count,
                    expected_count=0,
                    discrepancy=count,
                    status=f"UNVERIFIED (Misplaced / +{count})",
                    sku="UNVERIFIED",
                    category="Misplaced"
                ))
    else:
        # Custom upload or webcam capture where no target planogram bay was pre-assigned
        for cname, count in counts_by_class.items():
            matching_prods = [
                p for p in all_products 
                if (p.yolo_mapping or "").strip().lower() == cname.lower()
            ]
            if len(matching_prods) == 1:
                p = matching_prods[0]
                exp = p.expected_shelf_count
                diff = count - exp
                if count == exp:
                    s_str = "MATCH"
                elif count < exp:
                    s_str = f"GAP (-{exp - count})"
                else:
                    s_str = f"SURPLUS (+{count - exp})"

                matrix.append(PlanogramRow(
                    product_name=p.name,
                    yolo_class=cname,
                    detected_count=count,
                    expected_count=exp,
                    discrepancy=diff,
                    status=s_str,
                    sku=p.sku,
                    category=p.category
                ))
            else:
                matrix.append(PlanogramRow(
                    product_name=f"Detected Object ({cname.capitalize()})",
                    yolo_class=cname,
                    detected_count=count,
                    expected_count=0,
                    discrepancy=count,
                    status="UNVERIFIED (No Planogram Assigned)",
                    sku="N/A",
                    category="Custom Shelf"
                ))

        if not counts_by_class:
            matrix.append(PlanogramRow(
                product_name="No retail objects recognized in shelf image",
                yolo_class="none",
                detected_count=0,
                expected_count=0,
                discrepancy=0,
                status="UNVERIFIED (No Detections)",
                sku="N/A",
                category="General"
            ))

    return matrix

def run_shelf_inference(
    image: Image.Image,
    confidence_threshold: float = 0.25,
    shelf_name: str = "Uploaded Image",
    db: Optional[Session] = None
) -> ShelfScanResponse:
    """
    Executes actual YOLOv8 inference, filters out non-retail background objects,
    performs geometric deduplication, renders matching annotations, and constructs
    an explainable planogram discrepancy matrix.
    """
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
    raw_detections: List[Dict[str, Any]] = []

    for i, box in enumerate(boxes):
        cls_id = int(box.cls[0])
        class_name = model.names[cls_id]

        # Filter out people and non-retail items
        if class_name in EXCLUDED_NON_RETAIL_CLASSES:
            continue

        conf = float(box.conf[0])
        xyxy = [float(coord) for coord in box.xyxy[0]]

        raw_detections.append({
            "id": i + 1,
            "cls": class_name,
            "conf": conf,
            "bbox": [round(c, 1) for c in xyxy]
        })

    # Apply geometric Non-Maximum Suppression and containment deduplication
    deduplicated = deduplicate_detections(raw_detections, iou_thresh=0.40, inclusion_thresh=0.65)

    # Calculate actual unique detected quantities per class
    counts_by_class: Dict[str, int] = {}
    detections_list: List[DetectionItem] = []

    for item in deduplicated:
        cname = item["cls"]
        counts_by_class[cname] = counts_by_class.get(cname, 0) + 1
        detections_list.append(DetectionItem(
            id=item["id"],
            class_name=cname,
            confidence=round(item["conf"], 4),
            confidence_pct=f"{item['conf']:.1%}",
            bbox=item["bbox"]
        ))

    # Generate annotated image matching strictly the deduplicated detections
    try:
        img_b64 = annotate_shelf_image(image, deduplicated)
    except Exception:
        img_b64 = ""

    # Build validated planogram discrepancy matrix
    planogram_matrix = build_planogram_matrix(db, counts_by_class, shelf_name)

    scan_id = f"scan-{uuid.uuid4().hex[:10]}"

    return ShelfScanResponse(
        scan_id=scan_id,
        timestamp=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        inference_ms=round(t_infer, 1),
        total_items=len(detections_list),
        shelf_name=shelf_name,
        counts_by_class=counts_by_class,
        detections=detections_list,
        annotated_image_base64=img_b64,
        planogram_matrix=planogram_matrix
    )

def sync_shelf_audit(
    db: Session,
    counts_by_class: Dict[str, int],
    location: str = "Shelf Bay 1",
    username: str = "system"
) -> SyncVisionResponse:
    """Updates detected product shelf counts and writes an immutable audit record."""
    matrix = build_planogram_matrix(db, counts_by_class, location)

    total_detected = sum(counts_by_class.values())
    discrepancies = 0
    total_expected = 0

    for row in matrix:
        total_expected += row.expected_count
        if "GAP" in row.status or "SURPLUS" in row.status:
            discrepancies += 1
        if row.sku and row.sku not in ("UNVERIFIED", "N/A"):
            prod = db.query(Product).filter(Product.sku == row.sku).first()
            if prod:
                prod.detected_shelf_count = row.detected_count

    # Also directly sync any products mapped to detected classes
    for prod in db.query(Product).all():
        ymap = (prod.yolo_mapping or "").strip().lower()
        if ymap and ymap in counts_by_class:
            prod.detected_shelf_count = counts_by_class[ymap]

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
    samples_path = getattr(settings, "SAMPLES_DIR", "")
    if not samples_path or not os.path.exists(samples_path):
        candidate_paths = [
            os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "samples"),
            os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "samples"),
            os.path.abspath("samples"),
        ]
        for p in candidate_paths:
            if os.path.exists(p):
                samples_path = p
                break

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
        },
        "Mixed Convenience Shelf": {
            "key": "mixed",
            "section": "Aisle 4 - Mixed Categories",
            "file": os.path.join(samples_path, "shelf_mixed.jpg"),
            "description": "Multi-category shelf displaying bottles alongside fresh produce."
        },
        "Empty Fixture Rack": {
            "key": "unrecognized",
            "section": "Aisle 5 - Unrecognized / Empty Shelf",
            "file": os.path.join(samples_path, "shelf_unrecognized.jpg"),
            "description": "Bare shelf rails and structural dividers with no retail products."
        }
    }
