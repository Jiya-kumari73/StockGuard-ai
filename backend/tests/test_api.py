import os
import sys

# Ensure backend is at sys.path[0] and parent directory (which has legacy app.py) is not before backend
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
parent_dir = os.path.dirname(backend_dir)
while parent_dir in sys.path:
    sys.path.remove(parent_dir)
if not sys.path or sys.path[0] != backend_dir:
    sys.path.insert(0, backend_dir)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Set test environment variables BEFORE importing app
os.environ["DATABASE_URL"] = "sqlite:///./test_temp_backend.db"
os.environ["SECRET_KEY"] = "test-secret-key-1234567890-stockguard-secure-key-32b"

from app.database.session import Base, get_db
from app.main import app
from app.models.entities import User, Product

TEST_DB_URL = "sqlite:///./test_temp_backend.db"
test_engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    # Remove stale test database
    for ext in ["", "-wal", "-shm"]:
        p = f"test_temp_backend.db{ext}"
        if os.path.exists(p):
            try:
                os.remove(p)
            except Exception:
                pass

    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    for ext in ["", "-wal", "-shm"]:
        p = f"test_temp_backend.db{ext}"
        if os.path.exists(p):
            try:
                os.remove(p)
            except Exception:
                pass

client = TestClient(app)

# Global test state
state = {}

def test_01_health_check():
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in ("ok", "degraded")
    assert data["service"] == "StockGuard AI"

def test_02_admin_bootstrap_and_lockout():
    origin_headers = {"Origin": "https://stockguard-frontend.onrender.com"}

    # 1. Initial status when no admin exists
    s_resp = client.get("/api/v1/auth/status", headers=origin_headers)
    assert s_resp.status_code == 200
    assert s_resp.headers.get("access-control-allow-origin") == "https://stockguard-frontend.onrender.com"
    assert s_resp.headers.get("access-control-allow-credentials") == "true"
    s_data = s_resp.json()
    assert s_data["admin_exists"] is False
    assert s_data["setup_required"] is True

    # 2. Simulate existing ordinary non-admin account (e.g. staff member)
    staff_pre_data = {
        "full_name": "Pre-existing Staff",
        "email": "preexisting_staff@store.local",
        "password": "StaffPassword123",
        "confirm_password": "StaffPassword123"
    }
    reg_resp = client.post("/api/v1/auth/register", json=staff_pre_data, headers=origin_headers)
    assert reg_resp.status_code == 200
    assert reg_resp.json()["role"] == "staff"
    assert reg_resp.headers.get("access-control-allow-origin") == "https://stockguard-frontend.onrender.com"

    # Status must still report admin_exists is False because existing user has role='staff'
    s_resp2 = client.get("/api/v1/auth/status", headers=origin_headers)
    assert s_resp2.status_code == 200
    assert s_resp2.json()["admin_exists"] is False
    assert s_resp2.json()["setup_required"] is True

    # 3. Attempt admin setup using the existing non-admin email
    # MUST return HTTP 409 Conflict, NOT HTTP 500, and MUST NOT silently promote
    conflict_data = {
        "full_name": "Attempted Admin Setup",
        "email": "preexisting_staff@store.local",
        "password": "NewAdminPassword123",
        "confirm_password": "NewAdminPassword123"
    }
    conflict_resp = client.post("/api/v1/auth/setup-admin", json=conflict_data, headers=origin_headers)
    assert conflict_resp.status_code == 409
    assert "already exists" in conflict_resp.json()["detail"].lower()
    assert conflict_resp.headers.get("access-control-allow-origin") == "https://stockguard-frontend.onrender.com"
    assert conflict_resp.headers.get("access-control-allow-credentials") == "true"

    # Verify the existing staff account was NOT promoted to admin or modified
    db = TestingSessionLocal()
    existing_user = db.query(User).filter(User.email == "preexisting_staff@store.local").first()
    assert existing_user is not None
    assert existing_user.role == "staff"
    assert existing_user.full_name == "Pre-existing Staff"
    db.close()

    # admin_exists must remain False
    s_resp3 = client.get("/api/v1/auth/status")
    assert s_resp3.json()["admin_exists"] is False

    # 4. Create legitimate first admin with a fresh email
    admin_data = {
        "full_name": "Primary Admin",
        "email": "admin@store.local",
        "password": "AdminPassword123",
        "confirm_password": "AdminPassword123"
    }
    resp = client.post("/api/v1/auth/setup-admin", json=admin_data, headers=origin_headers)
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "https://stockguard-frontend.onrender.com"
    assert resp.headers.get("access-control-allow-credentials") == "true"
    u = resp.json()
    assert u["role"] == "admin"
    assert u["email"] == "admin@store.local"

    # Verify admin_exists is now True
    s_resp4 = client.get("/api/v1/auth/status", headers=origin_headers)
    assert s_resp4.json()["admin_exists"] is True
    assert s_resp4.json()["setup_required"] is False

    # 5. Subsequent admin creation attempts must be permanently blocked (HTTP 400, not 500)
    resp_blocked = client.post("/api/v1/auth/setup-admin", json=admin_data, headers=origin_headers)
    assert resp_blocked.status_code == 400
    assert "already been completed" in resp_blocked.json()["detail"].lower()
    assert resp_blocked.headers.get("access-control-allow-origin") == "https://stockguard-frontend.onrender.com"
    assert resp_blocked.headers.get("access-control-allow-credentials") == "true"

    # Also blocked with a different email
    resp_blocked2 = client.post("/api/v1/auth/setup-admin", json={
        "full_name": "Second Admin",
        "email": "second_admin@store.local",
        "password": "AdminPassword123",
        "confirm_password": "AdminPassword123"
    }, headers=origin_headers)
    assert resp_blocked2.status_code == 400
    assert "already been completed" in resp_blocked2.json()["detail"].lower()
    assert resp_blocked2.headers.get("access-control-allow-origin") == "https://stockguard-frontend.onrender.com"

    # 6. Successful login with newly created admin credentials
    login_resp = client.post("/api/v1/auth/login", json={
        "username_or_email": "admin@store.local",
        "password": "AdminPassword123"
    }, headers=origin_headers)
    assert login_resp.status_code == 200
    assert login_resp.headers.get("access-control-allow-origin") == "https://stockguard-frontend.onrender.com"
    token_data = login_resp.json()
    assert "access_token" in token_data
    state["admin_token"] = token_data["access_token"]

    # 7. Failed login with wrong password returns 401 with CORS headers
    bad_login = client.post("/api/v1/auth/login", json={
        "username_or_email": "admin@store.local",
        "password": "WrongPassword!"
    }, headers=origin_headers)
    assert bad_login.status_code == 401
    assert bad_login.headers.get("access-control-allow-origin") == "https://stockguard-frontend.onrender.com"

def test_03_staff_registration():
    staff_data = {
        "full_name": "Cashier Alice",
        "email": "alice@store.local",
        "password": "CashierPassword123",
        "confirm_password": "CashierPassword123"
    }
    resp = client.post("/api/v1/auth/register", json=staff_data)
    assert resp.status_code == 200
    u = resp.json()
    assert u["role"] == "staff"
    assert u["email"] == "alice@store.local"

    # Duplicate registration must fail
    dup_resp = client.post("/api/v1/auth/register", json=staff_data)
    assert dup_resp.status_code == 409

    # Staff login
    login_resp = client.post("/api/v1/auth/login", json={
        "username_or_email": "alice@store.local",
        "password": "CashierPassword123"
    })
    assert login_resp.status_code == 200
    state["staff_token"] = login_resp.json()["access_token"]

def test_04_role_authorization_enforcement():
    # Staff cannot view user list (admin only)
    headers_staff = {"Authorization": f"Bearer {state['staff_token']}"}
    resp_staff = client.get("/api/v1/users/", headers=headers_staff)
    assert resp_staff.status_code == 403

    # Admin can view user list
    headers_admin = {"Authorization": f"Bearer {state['admin_token']}"}
    resp_admin = client.get("/api/v1/users/", headers=headers_admin)
    assert resp_admin.status_code == 200
    assert len(resp_admin.json()) >= 2

def test_05_password_reset_flow():
    # Request code
    req_resp = client.post("/api/v1/auth/forgot-password", json={
        "email_or_username": "alice@store.local"
    })
    assert req_resp.status_code == 200
    data = req_resp.json()
    code = data.get("code_preview")
    assert code is not None

    # Reset password
    reset_resp = client.post("/api/v1/auth/reset-password", json={
        "email_or_username": "alice@store.local",
        "reset_code": code,
        "new_password": "NewAlicePassword456",
        "confirm_password": "NewAlicePassword456"
    })
    assert reset_resp.status_code == 200

    # Old password no longer works
    old_login = client.post("/api/v1/auth/login", json={
        "username_or_email": "alice@store.local",
        "password": "CashierPassword123"
    })
    assert old_login.status_code == 401

    # New password works
    new_login = client.post("/api/v1/auth/login", json={
        "username_or_email": "alice@store.local",
        "password": "NewAlicePassword456"
    })
    assert new_login.status_code == 200
    state["staff_token"] = new_login.json()["access_token"]

def test_06_product_crud_and_valuations():
    headers = {"Authorization": f"Bearer {state['admin_token']}"}
    prod_data = {
        "sku": "TEST-CHIP-01",
        "name": "Organic Potato Chips",
        "category": "Snacks",
        "cost_price": 1.25,
        "selling_price": 2.99,
        "quantity": 50,
        "min_stock_level": 10,
        "max_capacity": 100,
        "yolo_mapping": "sandwich",
        "expected_shelf_count": 25
    }
    create_resp = client.post("/api/v1/products/", json=prod_data, headers=headers)
    assert create_resp.status_code == 200
    p = create_resp.json()
    assert p["sku"] == "TEST-CHIP-01"
    assert p["inventory_value"] == 149.5 # 50 * 2.99
    assert p["cost_value"] == 62.5 # 50 * 1.25
    assert not p["is_low_stock"]
    state["test_product_id"] = p["id"]

    # Duplicate SKU must fail
    dup_resp = client.post("/api/v1/products/", json=prod_data, headers=headers)
    assert dup_resp.status_code == 409

    # Update product
    update_resp = client.put(f"/api/v1/products/{state['test_product_id']}", json={
        "selling_price": 3.49
    }, headers=headers)
    assert update_resp.status_code == 200
    assert update_resp.json()["selling_price"] == 3.49

def test_07_restock_and_movements():
    headers = {"Authorization": f"Bearer {state['staff_token']}"}
    restock_resp = client.post("/api/v1/inventory/restock", json={
        "product_id": state["test_product_id"],
        "quantity_to_add": 20,
        "reason": "Supplier Delivery Shipment"
    }, headers=headers)
    assert restock_resp.status_code == 200
    assert restock_resp.json()["quantity"] == 70 # 50 + 20

    # Check movements ledger
    mv_resp = client.get("/api/v1/inventory/movements", headers=headers)
    assert mv_resp.status_code == 200
    movements = mv_resp.json()
    assert len(movements) >= 2 # INITIAL_STOCK and RESTOCK
    latest = movements[0]
    assert latest["change_type"] == "RESTOCK"
    assert latest["quantity_change"] == 20

def test_08_atomic_billing_and_stock_deduction():
    headers = {"Authorization": f"Bearer {state['staff_token']}"}

    # 1. Attempt checkout with excessive quantity (must fail)
    excessive_cart = {
        "cart_items": [{"product_id": state["test_product_id"], "quantity": 999}],
        "payment_method": "Cash",
        "customer_name": "Test Customer"
    }
    fail_resp = client.post("/api/v1/billing/checkout", json=excessive_cart, headers=headers)
    assert fail_resp.status_code == 400
    assert "Insufficient stock" in fail_resp.json()["detail"]

    # Verify stock remained untouched
    p_check = client.get(f"/api/v1/products/{state['test_product_id']}", headers=headers).json()
    assert p_check["quantity"] == 70

    # 2. Valid multi-item checkout
    valid_cart = {
        "cart_items": [{"product_id": state["test_product_id"], "quantity": 5}],
        "payment_method": "Card",
        "customer_name": "Alice Customer",
        "discount_amount": 1.0,
        "tax_rate_pct": 5.0,
        "notes": "Express checkout"
    }
    checkout_resp = client.post("/api/v1/billing/checkout", json=valid_cart, headers=headers)
    assert checkout_resp.status_code == 200
    receipt = checkout_resp.json()
    assert receipt["receipt_no"].startswith("RCP-")
    assert receipt["items"][0]["quantity"] == 5
    assert receipt["items"][0]["new_stock"] == 65 # 70 - 5
    state["sale_id"] = receipt["sale_id"]

    # Verify inventory was accurately deducted
    p_after = client.get(f"/api/v1/products/{state['test_product_id']}", headers=headers).json()
    assert p_after["quantity"] == 65

    # 3. Retrieve receipt by ID
    get_rcp = client.get(f"/api/v1/billing/receipt/{state['sale_id']}", headers=headers)
    assert get_rcp.status_code == 200
    assert get_rcp.json()["receipt_no"] == receipt["receipt_no"]

def test_09_sales_reporting_and_analytics():
    headers = {"Authorization": f"Bearer {state['admin_token']}"}
    sales_resp = client.get("/api/v1/reports/sales", headers=headers)
    assert sales_resp.status_code == 200
    sales = sales_resp.json()
    assert len(sales) >= 1
    assert sales[0]["id"] == state["sale_id"]

    # Dashboard summary
    summary_resp = client.get("/api/v1/reports/summary", headers=headers)
    assert summary_resp.status_code == 200
    s = summary_resp.json()
    assert s["total_sales_count"] >= 1
    assert s["total_revenue"] > 0
    assert "category_counts" in s

def test_10_vision_samples_and_sync():
    headers = {"Authorization": f"Bearer {state['staff_token']}"}
    samples_resp = client.get("/api/v1/vision/samples", headers=headers)
    assert samples_resp.status_code == 200
    samples = samples_resp.json()
    assert len(samples) >= 3

    # Sync detections into database
    sync_resp = client.post("/api/v1/vision/sync", json={
        "counts_by_class": {"sandwich": 18, "bottle": 12},
        "location": "Aisle 3 - Snacks Bay"
    }, headers=headers)
    assert sync_resp.status_code == 200
    res = sync_resp.json()
    assert "total_detected" in res
    assert "discrepancies" in res

    # Verify product updated detected_shelf_count
    p_check = client.get(f"/api/v1/products/{state['test_product_id']}", headers=headers).json()
    assert p_check["detected_shelf_count"] == 18 # sandwich mapping

    # Verify audit logs
    audits_resp = client.get("/api/v1/vision/audits", headers=headers)
    assert audits_resp.status_code == 200
    assert len(audits_resp.json()) >= 1

def test_11_cors_and_error_handling():
    prod_origin = "https://stockguard-frontend.onrender.com"

    # 1. OPTIONS preflight request
    preflight_resp = client.options("/api/v1/auth/setup-admin", headers={
        "Origin": prod_origin,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type"
    })
    assert preflight_resp.status_code == 200
    assert preflight_resp.headers.get("access-control-allow-origin") == prod_origin
    assert "POST" in preflight_resp.headers.get("access-control-allow-methods", "")

    # 2. 422 Validation Error response includes CORS headers
    val_resp = client.post("/api/v1/auth/login", json={}, headers={"Origin": prod_origin})
    assert val_resp.status_code == 422
    assert val_resp.headers.get("access-control-allow-origin") == prod_origin
    assert val_resp.headers.get("access-control-allow-credentials") == "true"

    # 3. 404 Not Found response includes CORS headers
    not_found_resp = client.get("/api/v1/nonexistent-endpoint", headers={"Origin": prod_origin})
    assert not_found_resp.status_code == 404
    assert not_found_resp.headers.get("access-control-allow-origin") == prod_origin
    assert not_found_resp.headers.get("access-control-allow-credentials") == "true"

    # 4. Disallowed origin does NOT receive CORS allow-origin header
    disallowed_resp = client.get("/api/v1/health", headers={"Origin": "https://unauthorized-domain.com"})
    assert disallowed_resp.headers.get("access-control-allow-origin") is None

    # 5. 500 Internal Server Error handler includes CORS headers
    # Temporarily attach a test crash endpoint
    @app.get("/api/v1/test-server-error-cors")
    def trigger_crash():
        raise RuntimeError("Test server exception")

    crash_client = TestClient(app, raise_server_exceptions=False)
    crash_resp = crash_client.get("/api/v1/test-server-error-cors", headers={"Origin": prod_origin})
    assert crash_resp.status_code == 500
    assert crash_resp.headers.get("access-control-allow-origin") == prod_origin
    assert crash_resp.headers.get("access-control-allow-credentials") == "true"
    assert "internal server error" in crash_resp.json()["detail"].lower()

def test_12_transactional_rollback_on_integrity_error(monkeypatch):
    from unittest.mock import MagicMock
    from sqlalchemy.exc import IntegrityError
    from app.services import auth_service
    from fastapi import HTTPException

    db = TestingSessionLocal()
    # Simulate DB commit raising an IntegrityError (e.g. UniqueViolation on constraint ix_users_email)
    mock_commit = MagicMock(side_effect=IntegrityError("statement", {}, Exception("ix_users_email duplicate key")))
    monkeypatch.setattr(db, "commit", mock_commit)
    monkeypatch.setattr(auth_service, "has_admin", lambda _db: False)

    with pytest.raises(HTTPException) as exc_info:
        auth_service.create_first_admin(
            db,
            full_name="Transaction Test",
            email="unique_new_email_test@store.local",
            password="Password123",
            confirm_password="Password123"
        )
    # Must raise HTTP 409 (or 400), NEVER an unhandled 500
    assert exc_info.value.status_code in (400, 409)
    db.close()
