import io
import os
import sys
import pytest
from PIL import Image

# Ensure backend is at sys.path[0] and parent directory (which has legacy Streamlit app.py) is not before backend
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
parent_dir = os.path.dirname(backend_dir)
while parent_dir in sys.path:
    sys.path.remove(parent_dir)
if not sys.path or sys.path[0] != backend_dir:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from app.main import app
from app.security.tokens import create_access_token
from app.database.session import SessionLocal
from app.models.entities import User, Product

client = TestClient(app)

@pytest.fixture(scope="module")
def auth_headers():
    db = SessionLocal()
    user = db.query(User).filter(User.email == "admin@stockguard.local").first()
    if not user:
        user = db.query(User).first()
    db.close()
    
    assert user is not None, "A user must exist in the database for vision testing"
    token = create_access_token(data={"sub": user.username})
    return {"Authorization": f"Bearer {token}"}

def test_list_demo_samples(auth_headers):
    response = client.get("/api/v1/vision/samples", headers=auth_headers)
    assert response.status_code == 200
    samples = response.json()
    assert len(samples) >= 3
    for s in samples:
        assert s["available"] is True, f"Sample {s['name']} should be available"
        assert "image_url" in s
        assert s["key"] in ("beverages", "produce", "snacks", "mixed", "unrecognized")

def test_get_demo_sample_image():
    response = client.get("/api/v1/vision/samples/beverages/image")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert len(response.content) > 1000

def test_scan_demo_beverages(auth_headers):
    payload = {"demo_key": "beverages", "confidence": 0.25}
    response = client.post("/api/v1/vision/scan-demo", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "timestamp" in data
    assert "inference_ms" in data
    assert data["total_items"] > 0
    assert "bottle" in data["counts_by_class"]
    assert len(data["annotated_image_base64"]) > 1000
    assert len(data["detections"]) == data["total_items"]
    # Check detection structure
    first_det = data["detections"][0]
    assert "class_name" in first_det
    assert "confidence" in first_det
    assert "confidence_pct" in first_det
    assert len(first_det["bbox"]) == 4

def test_scan_demo_produce(auth_headers):
    payload = {"demo_key": "produce", "confidence": 0.25}
    response = client.post("/api/v1/vision/scan-demo", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_items"] > 0
    assert any(k in data["counts_by_class"] for k in ("banana", "orange", "apple"))

def test_scan_upload_valid_image(auth_headers):
    # Open real sample image to upload
    sample_file = r"c:\Stock-Ai\samples\shelf_produce.jpg"
    with open(sample_file, "rb") as f:
        file_bytes = f.read()

    files = {"file": ("uploaded_shelf.jpg", file_bytes, "image/jpeg")}
    data = {"confidence": "0.25"}
    response = client.post("/api/v1/vision/scan-upload", files=files, data=data, headers=auth_headers)
    assert response.status_code == 200
    res = response.json()
    assert res["total_items"] > 0
    assert len(res["annotated_image_base64"]) > 1000
    assert res["shelf_name"] == "uploaded_shelf.jpg"

def test_scan_upload_empty_file_rejected(auth_headers):
    files = {"file": ("empty.jpg", b"", "image/jpeg")}
    response = client.post("/api/v1/vision/scan-upload", files=files, data={"confidence": "0.25"}, headers=auth_headers)
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()

def test_scan_upload_invalid_type_rejected(auth_headers):
    files = {"file": ("document.pdf", b"%PDF-1.4 dummy", "application/pdf")}
    response = client.post("/api/v1/vision/scan-upload", files=files, data={"confidence": "0.25"}, headers=auth_headers)
    assert response.status_code == 400
    assert "invalid" in response.json()["detail"].lower()

def test_scan_upload_corrupted_image_rejected(auth_headers):
    files = {"file": ("corrupt.jpg", b"\xFF\xD8\xFF\xE0not-a-valid-jpeg-image", "image/jpeg")}
    response = client.post("/api/v1/vision/scan-upload", files=files, data={"confidence": "0.25"}, headers=auth_headers)
    assert response.status_code == 400
    assert "corrupted" in response.json()["detail"].lower() or "unreadable" in response.json()["detail"].lower()

def test_sync_vision_and_audits(auth_headers):
    sync_payload = {
        "counts_by_class": {"bottle": 45, "cup": 20},
        "location": "Aisle 1 - Test Bay"
    }
    sync_resp = client.post("/api/v1/vision/sync", json=sync_payload, headers=auth_headers)
    assert sync_resp.status_code == 200
    sync_data = sync_resp.json()
    assert sync_data["total_detected"] >= 45

    # Check audit history
    audit_resp = client.get("/api/v1/vision/audits", headers=auth_headers)
    assert audit_resp.status_code == 200
    audits = audit_resp.json()
    assert len(audits) > 0
    latest = audits[0]
    assert latest["shelf_location"] == "Aisle 1 - Test Bay"
