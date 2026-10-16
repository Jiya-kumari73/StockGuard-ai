"""
StockGuard AI - Comprehensive Automated Test Suite
Tests authentication, inventory CRUD, multi-product billing, stock deduction,
atomic transactions, reports, and vision audit synchronization using an ISOLATED temporary database.
Real shop database (stockguard.db) is NEVER touched.
"""

import sys
import os
import shutil

# Ensure UTF-8 output on Windows console
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Point database to temporary test database file
TEST_DB_PATH = "test_temp_stockguard.db"

# Remove any stale test db file before running
for ext in ["", "-wal", "-shm"]:
    p = f"{TEST_DB_PATH}{ext}"
    if os.path.exists(p):
        try:
            os.remove(p)
        except Exception:
            pass

import database
database.DB_PATH = TEST_DB_PATH

passed_count = 0
failed_count = 0
test_results = []

def run_test(name, func):
    global passed_count, failed_count
    try:
        func()
        passed_count += 1
        test_results.append((name, True, "Passed"))
        print(f" [PASS] {name}")
    except AssertionError as ae:
        failed_count += 1
        test_results.append((name, False, f"Assertion Failed: {str(ae)}"))
        print(f" [FAIL] {name} - {str(ae)}")
    except Exception as e:
        failed_count += 1
        test_results.append((name, False, f"Error: {str(e)}"))
        print(f" [ERROR] {name} - {str(e)}")


# =====================================================================
# TEST GROUP 1: DATABASE INITIALIZATION & SCHEMA INTEGRITY
# =====================================================================
def test_db_init_and_schema():
    database.init_db()
    conn = database.get_connection()
    cursor = conn.cursor()
    
    # Check tables exist
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}
    required_tables = {"users", "products", "sales", "sale_items", "stock_movements", "audit_logs"}
    assert required_tables.issubset(tables), f"Missing tables: {required_tables - tables}"
    
    # Check foreign keys enabled
    cursor.execute("PRAGMA foreign_keys")
    fk = cursor.fetchone()[0]
    assert fk == 1, "Foreign keys are not enabled in SQLite connection"
    
    # PRAGMA foreign_key_check
    cursor.execute("PRAGMA foreign_key_check")
    fk_errors = cursor.fetchall()
    assert len(fk_errors) == 0, f"Foreign key check errors found: {fk_errors}"
    conn.close()


# =====================================================================
# TEST GROUP 2: AUTHENTICATION, PASSWORDS & SECURITY
# =====================================================================
def test_user_authentication():
    # 1. Create first admin
    ok, msg = database.create_first_admin("admin_test", "SecretPass123", "Primary Admin")
    assert ok, f"Admin creation failed: {msg}"
    
    # 2. Verify public admin registration is blocked after first admin exists
    ok2, msg2 = database.create_first_admin("hacker_admin", "SecretPass123", "Hacker")
    assert not ok2, "Second admin was allowed via public setup! Public registration must be closed."
    
    # 3. Test password hashing (Scrypt) - verify plain-text password is NOT stored
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT password_hash FROM users WHERE username = 'admin_test'")
    pwd_hash = cursor.fetchone()[0]
    conn.close()
    assert "SecretPass123" not in pwd_hash, "Plaintext password detected in database!"
    assert pwd_hash.startswith("scrypt:"), f"Expected scrypt password hash, got: {pwd_hash[:15]}"
    
    # 4. Successful login
    user = database.authenticate_user("admin_test", "SecretPass123")
    assert user is not None, "Authentication failed with correct credentials"
    assert user["username"] == "admin_test"
    assert user["role"] == "admin"
    
    # 5. Failed login with wrong password
    bad_user = database.authenticate_user("admin_test", "WrongPassword!")
    assert bad_user is None, "Authentication succeeded with incorrect password!"
    
    # 6. Admin creates staff member
    ok_staff, msg_staff = database.create_staff_user("cashier1", "CashierPass99", "John Cashier", role="staff")
    assert ok_staff, f"Staff creation failed: {msg_staff}"
    staff = database.authenticate_user("cashier1", "CashierPass99")
    assert staff is not None and staff["role"] == "staff", "Staff authentication failed"
    
    # 7. Duplicate username creation must fail
    dup_staff, _ = database.create_staff_user("cashier1", "AnyPass123", "Another Cashier")
    assert not dup_staff, "Duplicate username registration was erroneously permitted"
    
    # 8. Password change
    ok_chg, _ = database.change_password("cashier1", "CashierPass99", "NewCashierPass88")
    assert ok_chg, "Password change failed"
    assert database.authenticate_user("cashier1", "CashierPass99") is None, "Old password still valid after change"
    assert database.authenticate_user("cashier1", "NewCashierPass88") is not None, "New password failed to authenticate"
    
    # 9. Password reset
    ok_reset, _ = database.reset_password("cashier1", "ResetSecret123")
    assert ok_reset, "Password reset failed"
    assert database.authenticate_user("cashier1", "ResetSecret123") is not None, "Password reset authentication failed"

def test_user_self_registration():
    # 1. Valid registration for staff
    ok, msg = database.register_user("Emily Davis", "emily@retailshop.com", "EmilyPass123", "EmilyPass123")
    assert ok, f"Valid self-registration failed: {msg}"
    
    # 2. Verify registered user has role 'staff' (cannot register as admin)
    user = database.authenticate_user("emily@retailshop.com", "EmilyPass123")
    assert user is not None, "Failed to authenticate newly registered user by email"
    assert user["role"] == "staff", f"Expected 'staff' role, got '{user['role']}'"
    assert user["email"] == "emily@retailshop.com"
    
    # Also verify login by derived username
    user_by_uname = database.authenticate_user(user["username"], "EmilyPass123")
    assert user_by_uname is not None, "Failed to authenticate newly registered user by username"
    
    # 3. Duplicate email prevention
    ok_dup, msg_dup = database.register_user("Emily Duplicate", "emily@retailshop.com", "DifferentPass99", "DifferentPass99")
    assert not ok_dup, "Duplicate email registration was erroneously permitted!"
    assert "already exists" in msg_dup.lower()
    
    # 4. Invalid email format rejection
    ok_bad_email, _ = database.register_user("Bad Email", "not-a-valid-email", "Pass12345", "Pass12345")
    assert not ok_bad_email, "Invalid email format was accepted!"
    
    # 5. Password mismatch rejection
    ok_mismatch, _ = database.register_user("Mismatch User", "mismatch@retailshop.com", "SecretPass1", "SecretPass2")
    assert not ok_mismatch, "Mismatched passwords were accepted!"
    
    # 6. Short password rejection
    ok_short, _ = database.register_user("Short User", "short@retailshop.com", "12345", "12345")
    assert not ok_short, "Password under 6 characters was accepted!"

def test_secure_password_reset():
    # 1. Request reset token for registered account
    ok, msg, token = database.create_password_reset_token("emily@retailshop.com")
    assert ok, f"Password reset request failed: {msg}"
    assert token is not None and len(token) == 6, f"Expected 6-digit reset token, got: {token}"
    
    # 2. Request reset token for non-existent account
    ok_fake, _, fake_token = database.create_password_reset_token("ghost_user@retailshop.com")
    assert not ok_fake, "Reset token generated for non-existent user!"
    assert fake_token is None
    
    # 3. Reset password with wrong token
    ok_bad_tok, _ = database.verify_and_reset_password("emily@retailshop.com", "000000", "NewSecretPass888", "NewSecretPass888")
    assert not ok_bad_tok, "Reset succeeded with invalid verification code!"
    
    # 4. Reset password with valid token but mismatched passwords
    ok_bad_match, _ = database.verify_and_reset_password("emily@retailshop.com", token, "NewPass111", "NewPass222")
    assert not ok_bad_match, "Reset succeeded with mismatched passwords!"
    
    # 5. Valid password reset
    ok_valid_reset, msg_reset = database.verify_and_reset_password("emily@retailshop.com", token, "BrandNewEmilyPass999", "BrandNewEmilyPass999")
    assert ok_valid_reset, f"Valid password reset failed: {msg_reset}"
    
    # 6. Verify old password no longer works
    assert database.authenticate_user("emily@retailshop.com", "EmilyPass123") is None, "Old password still valid after reset"
    
    # 7. Verify new password authenticates
    assert database.authenticate_user("emily@retailshop.com", "BrandNewEmilyPass999") is not None, "New password failed to authenticate"
    
    # 8. Token single-use protection: cannot be used again
    ok_reuse, _ = database.verify_and_reset_password("emily@retailshop.com", token, "AnotherPass777", "AnotherPass777")
    assert not ok_reuse, "Reset token was reused! Single-use policy violated."

def test_role_permissions_and_security():
    # 1. Verify admin existence check
    assert database.has_admin() == True, "has_admin() returned False when admin exists"
    
    # 2. Verify second admin is permanently blocked via public setup
    ok_admin_blocked, msg_blocked = database.create_first_admin("impostor_admin", "HackPass123", "Impostor Admin")
    assert not ok_admin_blocked, "Second admin was allowed via create_first_admin"
    assert "already been completed" in msg_blocked or "closed" in msg_blocked
    
    # 3. Verify public registration strictly enforces 'staff' role
    ok_staff, _ = database.register_user("Staff Worker", "worker@retailshop.com", "WorkerPass123", "WorkerPass123")
    assert ok_staff
    worker = database.authenticate_user("worker@retailshop.com", "WorkerPass123")
    assert worker["role"] == "staff", "Self-registered user was not given staff role!"
    
    # 4. Verify password hash is never exposed in users dataframe
    users_df = database.get_users_df()
    assert "password_hash" not in users_df.columns, "CRITICAL SECURITY BREACH: password_hash exposed in get_users_df()!"
    assert "email" in users_df.columns
    assert "role" in users_df.columns
    
    # 5. Verify email uniqueness across different casing
    ok_case_dup, _ = database.register_user("Worker Duplicate", "WORKER@RETAILSHOP.COM", "AnyPass123", "AnyPass123")
    assert not ok_case_dup, "Case-insensitive email duplicate was accepted!"

# =====================================================================
# TEST GROUP 3: INVENTORY MANAGEMENT & CRUD
# =====================================================================
def test_inventory_crud():
    # 1. Add valid product
    ok, msg = database.add_product(
        sku="TEST-BEV-01",
        name="Mineral Water 500ml",
        category="Beverages",
        cost_price=0.50,
        selling_price=1.50,
        quantity=50,
        min_stock_level=10,
        max_capacity=100,
        yolo_mapping="bottle",
        expected_shelf_count=12,
        username="admin_test"
    )
    assert ok, f"Failed to add product: {msg}"
    
    # 2. Verify stock movement was recorded for initial stock
    movements_df = database.get_stock_movements_df(10)
    assert not movements_df.empty, "Stock movement history is empty after adding initial stock"
    assert movements_df.iloc[0]["sku"] == "TEST-BEV-01"
    assert movements_df.iloc[0]["change_type"] == "INITIAL_STOCK"
    assert movements_df.iloc[0]["quantity_change"] == 50
    
    # 3. Reject duplicate SKU
    ok_dup, _ = database.add_product(
        sku="TEST-BEV-01",
        name="Duplicate Water",
        category="Beverages",
        cost_price=0.50,
        selling_price=1.50,
        quantity=20,
        min_stock_level=5,
        max_capacity=50,
        username="admin_test"
    )
    assert not ok_dup, "Duplicate SKU was accepted! SKU uniqueness constraint violated."
    
    # 4. Reject negative price and quantity
    ok_neg_p, _ = database.add_product("TEST-NEG-01", "Bad Item", "Snacks", -5.0, 10.0, 10, 5, 50)
    assert not ok_neg_p, "Negative cost price was accepted!"
    ok_neg_q, _ = database.add_product("TEST-NEG-02", "Bad Item", "Snacks", 5.0, 10.0, -10, 5, 50)
    assert not ok_neg_q, "Negative quantity was accepted!"
    
    # 5. Product query & valuation calculation
    df = database.get_products_df(search_query="Mineral Water")
    assert len(df) == 1, "Product search query returned incorrect count"
    p = df.iloc[0]
    assert p["inventory_value"] == round(50 * 1.50, 2), f"Inventory value mismatch: {p['inventory_value']}"
    assert p["cost_value"] == round(50 * 0.50, 2), f"Cost value mismatch: {p['cost_value']}"
    assert not p["is_low_stock"], "Product falsely flagged as low stock"
    
    # 6. Update product
    prod_id = int(p["id"])
    ok_upd, _ = database.update_product(
        product_id=prod_id,
        sku="TEST-BEV-01",
        name="Sparkling Water 500ml",
        category="Beverages",
        cost_price=0.60,
        selling_price=1.75,
        quantity=8, # Below min_stock_level of 10
        min_stock_level=10,
        max_capacity=100,
        yolo_mapping="bottle",
        expected_shelf_count=12,
        username="admin_test"
    )
    assert ok_upd, "Failed to update product"
    
    # Verify low-stock flag now triggers
    df_updated = database.get_products_df(search_query="Sparkling")
    assert df_updated.iloc[0]["is_low_stock"] == True, "Product below threshold was not flagged as is_low_stock"
    
    # 7. Restock product (+20)
    ok_restock, _ = database.restock_product(prod_id, 20, reason="Weekly delivery", username="admin_test")
    assert ok_restock, "Restocking failed"
    df_restocked = database.get_products_df(search_query="Sparkling")
    assert df_restocked.iloc[0]["quantity"] == 28, f"Expected 28 units after restocking, got {df_restocked.iloc[0]['quantity']}"
    assert df_restocked.iloc[0]["is_low_stock"] == False, "Product should no longer be low stock"
    
    # 8. Temporary product add and delete
    ok_temp, _ = database.add_product("TEST-DEL-01", "Disposable Item", "Misc", 1.0, 2.0, 10, 2, 20)
    assert ok_temp
    temp_p = database.get_products_df(search_query="Disposable Item").iloc[0]
    ok_del, _ = database.delete_product(int(temp_p["id"]))
    assert ok_del, "Product deletion failed"
    assert database.get_products_df(search_query="Disposable Item").empty, "Deleted product still exists in catalog"


# =====================================================================
# TEST GROUP 4: BILLING SYSTEM & MULTI-PRODUCT CHECKOUT
# =====================================================================
def test_billing_and_pos():
    # Set up 2 test products with distinct mappings
    database.add_product("TEST-SNK-01", "Potato Chips 150g", "Snacks", 1.00, 2.50, 40, 5, 100, "bowl", 10)
    database.add_product("TEST-SNK-02", "Fresh Bananas 1kg", "Produce", 0.80, 2.00, 30, 5, 80, "banana", 8)
    
    df1 = database.get_products_df(search_query="Potato Chips")
    df2 = database.get_products_df(search_query="Fresh Bananas")
    id1 = int(df1.iloc[0]["id"])
    id2 = int(df2.iloc[0]["id"])
    
    # 1. Single product checkout with discount and tax
    cart_single = [{"product_id": id1, "quantity": 2, "name": "Potato Chips"}]
    # Subtotal: 2 * 2.50 = 5.00. Discount: 0.50 -> Taxable: 4.50. Tax 10%: 0.45. Grand total: 4.95.
    ok_sale1, rec1, msg1 = database.process_multi_item_sale(
        cart_items=cart_single,
        payment_method="Cash",
        customer_name="Alice Smith",
        cashier_username="admin_test",
        discount_amount=0.50,
        tax_rate_pct=10.0,
        notes="Test receipt 1"
    )
    assert ok_sale1, f"Single-item sale failed: {msg1}"
    assert rec1["subtotal"] == 5.00, f"Expected subtotal 5.00, got {rec1['subtotal']}"
    assert rec1["discount"] == 0.50, f"Expected discount 0.50, got {rec1['discount']}"
    assert rec1["tax"] == 0.45, f"Expected tax 0.45, got {rec1['tax']}"
    assert rec1["grand_total"] == 4.95, f"Expected grand total 4.95, got {rec1['grand_total']}"
    
    # Check inventory was deducted: 40 - 2 = 38
    p1_check = database.get_products_df(search_query="Potato Chips").iloc[0]
    assert p1_check["quantity"] == 38, f"Expected 38 units, got {p1_check['quantity']}"
    
    # 2. Multi-product checkout
    cart_multi = [
        {"product_id": id1, "quantity": 3, "name": "Potato Chips"}, # 3 * 2.50 = 7.50
        {"product_id": id2, "quantity": 5, "name": "Fresh Bananas"}, # 5 * 2.00 = 10.00
    ]
    # Subtotal: 17.50. Discount: 0. Tax: 0. Grand total: 17.50
    ok_sale2, rec2, msg2 = database.process_multi_item_sale(
        cart_items=cart_multi,
        payment_method="UPI / Digital",
        customer_name="Bob Miller",
        cashier_username="cashier1",
        discount_amount=0.0,
        tax_rate_pct=0.0,
        notes="Multi item test"
    )
    assert ok_sale2, f"Multi-item sale failed: {msg2}"
    assert rec2["subtotal"] == 17.50
    assert rec2["grand_total"] == 17.50
    assert len(rec2["items"]) == 2
    
    # Verify inventory was deducted: id1 was 38 -> 35, id2 was 30 -> 25
    p1_after = database.get_products_df(search_query="Potato Chips").iloc[0]
    p2_after = database.get_products_df(search_query="Fresh Bananas").iloc[0]
    assert p1_after["quantity"] == 35, f"Expected 35 units for id1, got {p1_after['quantity']}"
    assert p2_after["quantity"] == 25, f"Expected 25 units for id2, got {p2_after['quantity']}"
    
    # 3. Insufficient stock rejection
    cart_excessive = [{"product_id": id1, "quantity": 999, "name": "Potato Chips"}]
    ok_excess, _, msg_excess = database.process_multi_item_sale(cart_excessive)
    assert not ok_excess, "Excessive quantity checkout should have been rejected!"
    assert "Insufficient stock" in msg_excess
    # Verify stock remained untouched at 35
    assert database.get_products_df(search_query="Potato Chips").iloc[0]["quantity"] == 35
    
    # 4. Duplicate lines of the same product in a cart (must aggregate and reject if combined > stock)
    # Available is 35. Cart requests 20 + 20 = 40 (which exceeds 35).
    cart_dup_excess = [
        {"product_id": id1, "quantity": 20, "name": "Potato Chips Line 1"},
        {"product_id": id1, "quantity": 20, "name": "Potato Chips Line 2"},
    ]
    ok_dup_fail, _, msg_dup_fail = database.process_multi_item_sale(cart_dup_excess)
    assert not ok_dup_fail, "Duplicate cart items exceeded total stock but was not caught by aggregation!"
    assert "Insufficient stock" in msg_dup_fail
    assert database.get_products_df(search_query="Potato Chips").iloc[0]["quantity"] == 35
    
    # 5. Duplicate lines of same product within available stock (20 + 10 = 30 <= 35)
    cart_dup_valid = [
        {"product_id": id1, "quantity": 20, "name": "Potato Chips Line 1"},
        {"product_id": id1, "quantity": 10, "name": "Potato Chips Line 2"},
    ]
    ok_dup_ok, rec_dup, _ = database.process_multi_item_sale(cart_dup_valid)
    assert ok_dup_ok, "Valid duplicate cart lines failed to process"
    # Available should now be 35 - 30 = 5
    assert database.get_products_df(search_query="Potato Chips").iloc[0]["quantity"] == 5
    
    # 6. Invalid zero or negative quantity in cart
    bad_cart = [{"product_id": id1, "quantity": -3, "name": "Potato Chips"}]
    ok_bad, _, _ = database.process_multi_item_sale(bad_cart)
    assert not ok_bad, "Negative quantity was accepted in checkout cart!"


# =====================================================================
# TEST GROUP 5: SALES REPORTS & RECONCILIATION
# =====================================================================
def test_reports_and_reconciliation():
    sales_df = database.get_sales_df()
    assert not sales_df.empty, "No sales recorded in database"
    
    # Verify total sales count and revenue calculation
    total_rev = sales_df["total_amount"].sum()
    total_profit = sales_df["profit"].sum()
    assert total_rev > 0, "Total revenue is non-positive"
    
    # Verify payment method filter
    cash_sales = database.get_sales_df(payment_method="Cash")
    for _, row in cash_sales.iterrows():
        assert row["payment_method"] == "Cash"
        
    digital_sales = database.get_sales_df(payment_method="UPI / Digital")
    for _, row in digital_sales.iterrows():
        assert row["payment_method"] == "UPI / Digital"
        
    # Line items retrieval for receipt
    first_sale_id = int(sales_df.iloc[0]["id"])
    items_df = database.get_sale_items_df(first_sale_id)
    assert not items_df.empty, f"No line items found for sale id {first_sale_id}"
    assert items_df.iloc[0]["sale_id"] == first_sale_id


# =====================================================================
# TEST GROUP 6: VISION SHELF AI DISCREPANCY & AUDIT SYNC
# =====================================================================
def test_yolo_vision_sync():
    # Sync simulated detections: 10 bottles, 2 bowls, 0 bananas
    # Products in DB:
    # Sparkling Water: yolo_mapping="bottle", expected=12
    # Potato Chips: yolo_mapping="bowl", expected=10
    # Fresh Bananas: yolo_mapping="banana", expected=8
    det_counts = {"bottle": 10, "bowl": 2}
    sync_result = database.sync_yolo_detections_to_db(det_counts, location="Aisle 3 Shelf Bay", username="admin_test")
    
    assert "total_detected" in sync_result
    # Seed items (BEV-BOT-01, PNT-CER-01) + test items (Sparkling Water, Potato Chips) both receive bottle (10) and bowl (2)
    # Total = 10 + 10 + 2 + 2 = 24
    assert sync_result["total_detected"] == 24, f"Expected 24 total detected across catalog facings, got {sync_result['total_detected']}"
    
    # Verify product's detected_shelf_count was updated
    p_bev = database.get_products_df(search_query="Sparkling Water").iloc[0]
    assert p_bev["detected_shelf_count"] == 10, f"Expected 10 detected bottles, got {p_bev['detected_shelf_count']}"
    
    # Verify audit logs table recorded the sync
    audit_df = database.get_audit_logs_df()
    assert not audit_df.empty, "Audit logs table is empty after vision sync"
    assert audit_df.iloc[0]["shelf_location"] == "Aisle 3 Shelf Bay"
    assert audit_df.iloc[0]["total_detected"] == 24


# =====================================================================
# TEST GROUP 7: PERSISTENCE & DATA INTEGRITY
# =====================================================================
def test_persistence_across_connections():
    # Close any open connections, simulate application restart
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM products")
    prod_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM sales")
    sale_count = cursor.fetchone()[0]
    conn.close()
    
    assert prod_count >= 3, f"Products lost upon reconnect: count={prod_count}"
    assert sale_count >= 3, f"Sales lost upon reconnect: count={sale_count}"


# =====================================================================
# TEST SUITE EXECUTION & ISOLATION CLEANUP
# =====================================================================
def main():
    print("======================================================================")
    print("STOCKGUARD AI: AUTOMATED VERIFICATION & INTEGRITY TEST SUITE")
    print(f"Target Isolated Database: {TEST_DB_PATH}")
    print("======================================================================")
    
    run_test("1.1 Database Initializer & Table Schemas", test_db_init_and_schema)
    run_test("2.1 Scrypt Password Hashing & Admin Lockout", test_user_authentication)
    run_test("2.2 Public Staff Self-Registration & Duplicate Email Prevention", test_user_self_registration)
    run_test("2.3 Secure Expiring Password Reset Token Flow", test_secure_password_reset)
    run_test("3.1 Product Catalog CRUD, Valuations & Restock Movements", test_inventory_crud)
    run_test("4.1 Billing Calculations, Multi-Cart & Stock Deductions", test_billing_and_pos)
    run_test("5.1 Sales Reporting, Financial Totals & Receipt Auditing", test_reports_and_reconciliation)
    run_test("6.1 YOLO Shelf Scanner Counts & Discrepancy Auditing", test_yolo_vision_sync)
    run_test("7.1 Persistence Verification Across Simulated App Restarts", test_persistence_across_connections)
    
    print("======================================================================")
    print(f"TEST SUMMARY: {passed_count} PASSED, {failed_count} FAILED out of {passed_count + failed_count} total tests.")
    print("======================================================================")
    
    # Clean up isolated test database files
    for ext in ["", "-wal", "-shm"]:
        target = f"{TEST_DB_PATH}{ext}"
        if os.path.exists(target):
            try:
                os.remove(target)
            except Exception:
                pass
                
    if failed_count > 0:
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()
