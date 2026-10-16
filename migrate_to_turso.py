"""
StockGuard AI - Safe, Non-Destructive Turso Cloud Database Migration Script
Reads from local 'stockguard.db' in STRICT READ-ONLY MODE.
Recreates schema on Turso Cloud and copies all users, products, sales, and audit records.
Verifies row counts before and after migration.
"""

import os
import sys
import sqlite3

def run_migration(turso_url: str, turso_token: str):
    print("=" * 70)
    print("STOCKGUARD AI: SAFE TURSO CLOUD MIGRATION")
    print("=" * 70)

    # 1. Verify local database exists
    local_db_path = "stockguard.db"
    if not os.path.exists(local_db_path):
        print(f"[ERROR] Local database '{local_db_path}' not found!")
        sys.exit(1)

    # 2. Connect to local database in STRICT READ-ONLY URI mode
    # Even if an accidental write was attempted, SQLite will raise an OperationalError.
    print(f"[*] Opening local database '{local_db_path}' in READ-ONLY mode...")
    local_conn = sqlite3.connect(f"file:{os.path.abspath(local_db_path)}?mode=ro", uri=True)
    local_conn.row_factory = sqlite3.Row
    local_cursor = local_conn.cursor()

    # 3. Connect to Turso Cloud Database via libsql-client
    try:
        import libsql_client
    except ImportError:
        print("[ERROR] 'libsql-client' is not installed. Run: pip install libsql-client")
        sys.exit(1)

    print(f"[*] Connecting to Turso Cloud at: {turso_url}")
    client = libsql_client.create_client_sync(url=turso_url, auth_token=turso_token)

    # 4. Create Tables on Turso Cloud
    tables_sql = [
        # Users Table
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'staff',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        # Products Table
        """
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            yolo_mapping TEXT,
            quantity INTEGER NOT NULL DEFAULT 0,
            expected_shelf_count INTEGER NOT NULL DEFAULT 0,
            detected_shelf_count INTEGER NOT NULL DEFAULT 0,
            min_stock_level INTEGER NOT NULL DEFAULT 5,
            max_capacity INTEGER NOT NULL DEFAULT 50,
            selling_price REAL NOT NULL DEFAULT 0.0,
            cost_price REAL NOT NULL DEFAULT 0.0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        # Sales Table
        """
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cashier_id INTEGER,
            customer_name TEXT,
            customer_phone TEXT,
            subtotal REAL NOT NULL,
            discount REAL NOT NULL DEFAULT 0.0,
            tax REAL NOT NULL DEFAULT 0.0,
            total_amount REAL NOT NULL,
            payment_method TEXT NOT NULL,
            payment_status TEXT NOT NULL DEFAULT 'completed',
            receipt_number TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        # Sale Items Table
        """
        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER,
            sku TEXT,
            product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            cost_price REAL NOT NULL,
            total_price REAL NOT NULL
        );
        """,
        # Legacy Sales Records Table
        """
        CREATE TABLE IF NOT EXISTS sales_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            total_amount REAL NOT NULL,
            total_items INTEGER NOT NULL,
            payment_method TEXT NOT NULL
        );
        """,
        # Stock Movements Table
        """
        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            change_type TEXT NOT NULL,
            quantity_change INTEGER NOT NULL,
            previous_quantity INTEGER NOT NULL,
            new_quantity INTEGER NOT NULL,
            reason TEXT,
            performed_by TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        # Audit Logs Table
        """
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            location TEXT NOT NULL,
            total_items_detected INTEGER NOT NULL,
            out_of_stock_count INTEGER NOT NULL,
            discrepancy_rate REAL NOT NULL,
            notes TEXT
        );
        """,
        # Password Resets Table
        """
        CREATE TABLE IF NOT EXISTS password_resets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token_hash TEXT NOT NULL,
            expires_at TIMESTAMP NOT NULL,
            used INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    ]

    print("[*] Creating table schemas on Turso Cloud...")
    for sql in tables_sql:
        client.execute(sql)
    print("    [OK] All 8 tables created on Turso Cloud.")

    # 5. List of tables to migrate in dependency order
    table_names = [
        "users",
        "products",
        "sales",
        "sale_items",
        "sales_records",
        "stock_movements",
        "audit_logs",
        "password_resets"
    ]

    print("\n[*] Migrating table data from local read-only database to Turso Cloud...")
    migration_summary = {}

    for table in table_names:
        # Fetch columns and data from local database
        cols = [col[1] for col in local_cursor.execute(f"PRAGMA table_info({table});").fetchall()]
        rows = local_cursor.execute(f"SELECT * FROM {table};").fetchall()
        
        placeholders = ", ".join(["?"] * len(cols))
        col_names = ", ".join([f'"{c}"' for c in cols])
        insert_sql = f'INSERT OR REPLACE INTO "{table}" ({col_names}) VALUES ({placeholders})'

        migrated_count = 0
        for r in rows:
            client.execute(insert_sql, list(r))
            migrated_count += 1

        migration_summary[table] = {
            "local_count": len(rows),
            "cloud_count": migrated_count
        }
        print(f"    -> Table '{table}': {migrated_count} of {len(rows)} rows copied.")

    # 6. Verification: Query Turso Cloud directly to verify row counts
    print("\n[*] Verifying data integrity on Turso Cloud...")
    all_matched = True
    for table in table_names:
        res = client.execute(f'SELECT COUNT(*) FROM "{table}";')
        cloud_actual = res.rows[0][0]
        local_actual = migration_summary[table]["local_count"]
        status = "MATCH" if cloud_actual == local_actual else "MISMATCH"
        if status != "MATCH":
            all_matched = False
        print(f"    [{status}] {table}: Local={local_actual}, Cloud={cloud_actual}")

    local_conn.close()
    client.close()

    print("=" * 70)
    if all_matched:
        print("[SUCCESS] ALL DATA MIGRATED AND VERIFIED 100% IN TURSO CLOUD!")
        print("Your live local database was never modified.")
    else:
        print("[WARNING] Verification detected mismatched counts. Check logs.")
    print("=" * 70)

if __name__ == "__main__":
    url = os.getenv("TURSO_DATABASE_URL")
    token = os.getenv("TURSO_AUTH_TOKEN")
    if not url or not token:
        print("Usage: Provide TURSO_DATABASE_URL and TURSO_AUTH_TOKEN as environment variables.")
        print("Example:")
        print("  $env:TURSO_DATABASE_URL = 'libsql://your-db.turso.io'")
        print("  $env:TURSO_AUTH_TOKEN = 'your_token'")
        print("  python migrate_to_turso.py")
        sys.exit(1)
    run_migration(url, token)
