"""
StockGuard AI - Complete Shop Management Database & Authentication Layer
Supports SQLite, Parameterized Secure Queries, Werkzeug Scrypt Password Hashing,
Multi-Product Sales Transactions, Stock Movement History, and Product Cataloging.
"""

import os
import sqlite3
import re
import secrets
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = os.getenv("DATABASE_PATH", "stockguard.db")

def seed_persistent_volume_if_needed():
    """
    If DATABASE_PATH points to a persistent volume (e.g., /data/stockguard.db)
    and the file does not exist yet, copy the pre-existing stockguard.db so existing users,
    products, and sales history are immediately available in the cloud and survive restarts.
    """
    target = DB_PATH
    if target != "stockguard.db" and not target.endswith("test_temp_stockguard.db"):
        if not os.path.exists(target):
            parent_dir = os.path.dirname(target)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
            local_seed = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stockguard.db")
            if os.path.exists(local_seed) and os.path.abspath(local_seed) != os.path.abspath(target):
                import shutil
                shutil.copyfile(local_seed, target)

def get_connection():
    """Returns a SQLite connection with row factory and foreign keys enabled."""
    seed_persistent_volume_if_needed()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn

def is_valid_email(email: str) -> bool:
    """Validates email format using standard RFC-compliant regex."""
    if not email or not isinstance(email, str):
        return False
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    return bool(re.match(pattern, email.strip()))

def init_db():
    """Initializes tables, migrates legacy schemas if present, and seeds catalog if empty."""
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Users Table (No hardcoded passwords!)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'staff',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Check for legacy schema migration in users table
    cursor.execute("PRAGMA table_info(users)")
    existing_user_cols = {row["name"] for row in cursor.fetchall()}
    if "email" not in existing_user_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN email TEXT")
        cursor.execute("UPDATE users SET email = username || '@stockguard.local' WHERE email IS NULL OR email = ''")
        conn.commit()

    cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users(email)")

    # Password Resets Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS password_resets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            email TEXT NOT NULL,
            reset_token TEXT NOT NULL,
            expires_at TIMESTAMP NOT NULL,
            used INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_password_resets_token ON password_resets(reset_token)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_password_resets_email ON password_resets(email)")

    # 2. Products Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            cost_price REAL NOT NULL DEFAULT 0.0,
            selling_price REAL NOT NULL DEFAULT 0.0,
            quantity INTEGER NOT NULL DEFAULT 0,
            min_stock_level INTEGER NOT NULL DEFAULT 5,
            max_capacity INTEGER NOT NULL DEFAULT 50,
            yolo_mapping TEXT DEFAULT '',
            expected_shelf_count INTEGER NOT NULL DEFAULT 0,
            detected_shelf_count INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Check for legacy schema migration in products table
    cursor.execute("PRAGMA table_info(products)")
    existing_cols = {row["name"] for row in cursor.fetchall()}
    
    # If legacy column names exist, migrate them cleanly
    if "stock_quantity" in existing_cols and "quantity" not in existing_cols:
        cursor.execute("ALTER TABLE products RENAME COLUMN stock_quantity TO quantity")
    if "unit_price" in existing_cols and "selling_price" not in existing_cols:
        cursor.execute("ALTER TABLE products RENAME COLUMN unit_price TO selling_price")
    if "unit_cost" in existing_cols and "cost_price" not in existing_cols:
        cursor.execute("ALTER TABLE products RENAME COLUMN unit_cost TO cost_price")
    if "min_threshold" in existing_cols and "min_stock_level" not in existing_cols:
        cursor.execute("ALTER TABLE products RENAME COLUMN min_threshold TO min_stock_level")

    # 3. Sales Table (Multi-Item Header)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            receipt_no TEXT UNIQUE NOT NULL,
            subtotal REAL NOT NULL DEFAULT 0.0,
            discount REAL NOT NULL DEFAULT 0.0,
            tax REAL NOT NULL DEFAULT 0.0,
            total_amount REAL NOT NULL DEFAULT 0.0,
            profit REAL NOT NULL DEFAULT 0.0,
            payment_method TEXT NOT NULL DEFAULT 'Cash',
            customer_name TEXT DEFAULT 'Walk-in Customer',
            cashier_username TEXT NOT NULL,
            notes TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 4. Sale Items Table (Multi-Product Line Items)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER,
            sku TEXT NOT NULL,
            product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            unit_cost REAL NOT NULL,
            total_price REAL NOT NULL,
            FOREIGN KEY (sale_id) REFERENCES sales(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
        )
    """)

    # 5. Stock Movements History Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            sku TEXT NOT NULL,
            product_name TEXT NOT NULL,
            change_type TEXT NOT NULL,
            quantity_change INTEGER NOT NULL,
            previous_stock INTEGER NOT NULL,
            new_stock INTEGER NOT NULL,
            reason TEXT DEFAULT '',
            user_username TEXT DEFAULT 'system',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
        )
    """)

    # 6. Vision Shelf Audits Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            shelf_location TEXT NOT NULL,
            total_detected INTEGER NOT NULL,
            discrepancy_count INTEGER NOT NULL,
            fulfillment_score REAL NOT NULL,
            notes TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()

    # Seed products catalog if empty
    cursor.execute("SELECT COUNT(*) FROM products")
    if cursor.fetchone()[0] == 0:
        seed_products = [
            ("BEV-BOT-01", "Beverage Bottle (Soda / Water)", "Beverages", 0.85, 1.99, 85, 20, 75, "bottle", 50, 0),
            ("BEV-CAN-02", "Soda / Energy Can", "Beverages", 0.65, 1.49, 60, 15, 50, "cup", 30, 0),
            ("PRD-BAN-01", "Organic Banana Cluster", "Fresh Produce", 0.70, 1.59, 35, 6, 25, "banana", 15, 0),
            ("PRD-ORG-02", "Sun-Ripened Navel Orange", "Fresh Produce", 0.50, 1.19, 28, 5, 20, "orange", 12, 0),
            ("PRD-APP-03", "Fresh Gala Apple", "Fresh Produce", 0.40, 0.99, 40, 6, 24, "apple", 16, 0),
            ("SNK-BAG-01", "Artisan Snack Bag", "Packaged Snacks", 1.20, 2.79, 45, 8, 30, "sandwich", 20, 0),
            ("PNT-CER-01", "Pantry Bowl / Cereal Box", "Pantry", 1.80, 3.49, 25, 4, 20, "bowl", 10, 0),
            ("GEN-BOK-01", "Retail Catalog & Guide", "Media", 4.50, 9.99, 15, 3, 15, "book", 8, 0),
        ]
        cursor.executemany("""
            INSERT INTO products 
            (sku, name, category, cost_price, selling_price, quantity, min_stock_level, max_capacity, yolo_mapping, expected_shelf_count, detected_shelf_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, seed_products)

        # Log initial stock movements for seed items
        cursor.execute("SELECT id, sku, name, quantity FROM products")
        for p in cursor.fetchall():
            cursor.execute("""
                INSERT INTO stock_movements 
                (product_id, sku, product_name, change_type, quantity_change, previous_stock, new_stock, reason, user_username)
                VALUES (?, ?, ?, 'INITIAL_STOCK', ?, 0, ?, 'System Initial Inventory Setup', 'system')
            """, (p["id"], p["sku"], p["name"], p["quantity"], p["quantity"]))

        conn.commit()

    conn.close()

# =========================================================
# Authentication & User Management Functions
# =========================================================
def has_users() -> bool:
    """Returns True if at least one user exists in the database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0

def has_admin() -> bool:
    """Returns True if at least one administrator exists in the database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0

def create_first_admin(username_or_email: str, password: str, full_name: str, email: str = None) -> tuple[bool, str]:
    """
    Registers the very first administrator during initial bootstrap setup.
    If an admin already exists, setup is permanently locked.
    Never stores plain-text passwords.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
    if cursor.fetchone()[0] > 0:
        conn.close()
        return False, "Initial administrator setup has already been completed. Public setup is closed."

    full_name = (full_name or "").strip()
    password = (password or "").strip()
    ident = (username_or_email or "").strip().lower()

    if not full_name or not ident or not password:
        conn.close()
        return False, "All fields are required."

    if len(password) < 6:
        conn.close()
        return False, "Password must be at least 6 characters long."

    if "@" in ident and not email:
        email_val = ident
        username_val = ident.split("@")[0]
    else:
        username_val = ident
        email_val = (email or f"{ident}@stockguard.local").strip().lower()

    password_hash = generate_password_hash(password, method="scrypt")
    try:
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, full_name, role)
            VALUES (?, ?, ?, ?, 'admin')
        """, (username_val, email_val, password_hash, full_name))
        conn.commit()
        return True, "Administrator account created successfully! You can now log in."
    except Exception as e:
        return False, f"Failed to create admin user: {str(e)}"
    finally:
        conn.close()

def register_user(full_name: str, email: str, password: str, confirm_password: str) -> tuple[bool, str]:
    """
    Public self-registration for store staff.
    - Validates full name, email format, password matching and length.
    - Strictly prevents duplicate email registration.
    - Assigns role = 'staff' (users can NEVER register as admin themselves).
    """
    full_name = (full_name or "").strip()
    email = (email or "").strip().lower()
    password = (password or "").strip()
    confirm_password = (confirm_password or "").strip()

    if not full_name:
        return False, "Full name is required."
    if len(full_name) < 2:
        return False, "Full name must be at least 2 characters long."
    if not is_valid_email(email):
        return False, "Please provide a valid email address (e.g. yourname@domain.com)."
    if not password:
        return False, "Password is required."
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."
    if password != confirm_password:
        return False, "Passwords do not match. Please verify your password."

    conn = get_connection()
    cursor = conn.cursor()

    # Check for duplicate email or username
    cursor.execute("SELECT id FROM users WHERE LOWER(email) = ? OR LOWER(username) = ?", (email, email))
    if cursor.fetchone():
        conn.close()
        return False, f"An account with email '{email}' already exists. Please log in or use password reset."

    # Derive unique username from email
    base_user = email.split("@")[0]
    clean_base = re.sub(r"[^a-zA-Z0-9_]", "_", base_user)
    cursor.execute("SELECT id FROM users WHERE LOWER(username) = ?", (clean_base,))
    if cursor.fetchone():
        unique_username = f"{clean_base}_{secrets.token_hex(2)}"
    else:
        unique_username = clean_base

    password_hash = generate_password_hash(password, method="scrypt")
    try:
        # Strictly assign role = 'staff' - never trust client input
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, full_name, role)
            VALUES (?, ?, ?, ?, 'staff')
        """, (unique_username, email, password_hash, full_name))
        conn.commit()
        return True, "Account created successfully! You can now log in with your email and password."
    except sqlite3.IntegrityError:
        return False, "An account with this email address already exists."
    except Exception as e:
        return False, f"Registration failed: {str(e)}"
    finally:
        conn.close()

def authenticate_user(email_or_username: str, password: str) -> dict | None:
    """Verifies email or username and password hash. Returns user dict on success, None on failure."""
    identifier = (email_or_username or "").strip().lower()
    if not identifier or not password:
        return None

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, username, email, password_hash, full_name, role 
        FROM users 
        WHERE LOWER(username) = ? OR LOWER(email) = ?
    """, (identifier, identifier))
    user = cursor.fetchone()
    conn.close()

    if user and check_password_hash(user["password_hash"], password):
        return {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"] or f"{user['username']}@stockguard.local",
            "full_name": user["full_name"],
            "role": user["role"],
        }
    return None

def send_password_reset_email(to_email: str, recipient_name: str, reset_code: str) -> tuple[bool, str]:
    """
    Sends a password reset verification code via SMTP.
    Configured via environment variables:
      SMTP_SERVER, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, FROM_EMAIL, FROM_NAME, SMTP_USE_TLS
    Returns (success: bool, status_message: str).
    """
    smtp_server = os.getenv("SMTP_SERVER", "").strip()
    if not smtp_server:
        return False, "SMTP server is not configured in environment variables."

    try:
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError:
        smtp_port = 587

    smtp_user = os.getenv("SMTP_USERNAME", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "").strip()
    from_email = os.getenv("FROM_EMAIL", smtp_user or "noreply@stockguard.local").strip()
    from_name = os.getenv("FROM_NAME", "StockGuard AI Security").strip()
    use_tls = os.getenv("SMTP_USE_TLS", "true").lower() in ("true", "1", "yes")

    subject = "Your StockGuard AI Password Reset Verification Code"
    body_text = f"""Hello {recipient_name},

A password reset request was received for your StockGuard AI account.

Your 6-digit security verification code is: {reset_code}

This code is valid for 15 minutes. If you did not request a password reset, please ignore this email or contact your store administrator.

Best regards,
{from_name}
"""

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{from_name} <{from_email}>"
    msg["To"] = to_email
    msg.attach(MIMEText(body_text, "plain", "utf-8"))

    try:
        if smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=10)
        else:
            server = smtplib.SMTP(smtp_server, smtp_port, timeout=10)
            if use_tls:
                server.starttls()

        if smtp_user and smtp_password:
            server.login(smtp_user, smtp_password)

        server.sendmail(from_email, [to_email], msg.as_string())
        server.quit()
        return True, "Verification email sent successfully."
    except Exception as e:
        return False, f"Failed to send email via SMTP: {str(e)}"

def create_password_reset_token(email_or_username: str) -> tuple[bool, str, str | None]:
    """
    Generates a secure, expiring 6-digit password reset verification code (valid for 15 minutes).
    If SMTP is configured, dispatches the code to the user's email.
    Invalidates any previous unused codes for this account.
    """
    identifier = (email_or_username or "").strip().lower()
    if not identifier:
        return False, "Please enter your registered email address.", None

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, email, full_name FROM users 
        WHERE LOWER(email) = ? OR LOWER(username) = ?
    """, (identifier, identifier))
    user = cursor.fetchone()

    if not user:
        conn.close()
        return False, f"No registered account found matching '{identifier}'.", None

    user_id = user["id"]
    email = user["email"] or identifier
    full_name = user["full_name"] or "User"

    # Invalidate old unused tokens for this user
    cursor.execute("UPDATE password_resets SET used = 1 WHERE user_id = ? AND used = 0", (user_id,))

    # Generate a cryptographically secure 6-digit verification code
    reset_code = f"{secrets.randbelow(900000) + 100000}"
    expires_at = datetime.now() + timedelta(minutes=15)

    cursor.execute("""
        INSERT INTO password_resets (user_id, email, reset_token, expires_at, used)
        VALUES (?, ?, ?, ?, 0)
    """, (user_id, email, reset_code, expires_at.isoformat()))
    conn.commit()
    conn.close()

    # Dispatch email if SMTP is configured
    smtp_server = os.getenv("SMTP_SERVER", "").strip()
    if smtp_server:
        try:
            ok_send, mail_msg = send_password_reset_email(email, full_name, reset_code)
            if not ok_send:
                print(f"[SECURITY/SMTP WARNING] {mail_msg}")
        except Exception as smtp_err:
            print(f"[SECURITY/SMTP ERROR] {str(smtp_err)}")

    return True, f"Reset verification code generated for {email}. It will expire in 15 minutes.", reset_code

def verify_and_reset_password(email_or_username: str, reset_token: str, new_password: str, confirm_password: str) -> tuple[bool, str]:
    """
    Verifies reset token validity, expiration, and updates password hash securely.
    """
    identifier = (email_or_username or "").strip().lower()
    reset_token = (reset_token or "").strip()
    new_password = (new_password or "").strip()
    confirm_password = (confirm_password or "").strip()

    if not identifier:
        return False, "Email address is required."
    if not reset_token:
        return False, "Verification code is required."
    if len(new_password) < 6:
        return False, "New password must be at least 6 characters long."
    if new_password != confirm_password:
        return False, "Passwords do not match."

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT pr.id, pr.user_id, pr.expires_at, pr.used, u.email, u.full_name
        FROM password_resets pr
        JOIN users u ON pr.user_id = u.id
        WHERE (LOWER(u.email) = ? OR LOWER(u.username) = ?)
          AND pr.reset_token = ?
          AND pr.used = 0
        ORDER BY pr.id DESC LIMIT 1
    """, (identifier, identifier, reset_token))
    record = cursor.fetchone()

    if not record:
        conn.close()
        return False, "Invalid verification code or code already used. Please request a new code."

    try:
        exp_time = datetime.fromisoformat(record["expires_at"])
    except Exception:
        exp_time = datetime.now() - timedelta(seconds=1)

    if datetime.now() > exp_time:
        cursor.execute("UPDATE password_resets SET used = 1 WHERE id = ?", (record["id"],))
        conn.commit()
        conn.close()
        return False, "Verification code has expired (15-minute window). Please request a fresh code."

    # Update password hash
    new_hash = generate_password_hash(new_password, method="scrypt")
    cursor.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, record["user_id"]))
    cursor.execute("UPDATE password_resets SET used = 1 WHERE id = ?", (record["id"],))
    conn.commit()
    conn.close()

    return True, f"Password for {record['full_name']} updated successfully! You can now log in."

def create_staff_user(username: str, password: str, full_name: str, role: str = "staff", creator_username: str = "admin", email: str = None) -> tuple[bool, str]:
    """Admin function to create a new staff or cashier account."""
    username = username.strip().lower()
    full_name = full_name.strip()
    email = (email or f"{username}@stockguard.local").strip().lower()
    if not username or not password or not full_name:
        return False, "All fields are required."
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."
    if role not in ("admin", "staff"):
        role = "staff"

    conn = get_connection()
    cursor = conn.cursor()
    try:
        password_hash = generate_password_hash(password, method="scrypt")
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, full_name, role)
            VALUES (?, ?, ?, ?, ?)
        """, (username, email, password_hash, full_name, role))
        conn.commit()
        return True, f"User '{username}' ({role}) created successfully."
    except sqlite3.IntegrityError:
        return False, f"Username '{username}' or email '{email}' is already taken."
    except Exception as e:
        return False, f"Error: {str(e)}"
    finally:
        conn.close()

def get_users_df() -> pd.DataFrame:
    """Returns users list without password hashes for administrative overview."""
    conn = get_connection()
    df = pd.read_sql_query("SELECT id, username, email, full_name, role, created_at FROM users ORDER BY id ASC", conn)
    conn.close()
    return df

def change_password(username: str, old_password: str, new_password: str) -> tuple[bool, str]:
    """Allows authenticated user to change their password."""
    if len(new_password) < 6:
        return False, "New password must be at least 6 characters long."
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, password_hash FROM users WHERE username = ? OR email = ?", (username.strip().lower(), username.strip().lower()))
    user = cursor.fetchone()

    if not user or not check_password_hash(user["password_hash"], old_password):
        conn.close()
        return False, "Current password verification failed."

    new_hash = generate_password_hash(new_password, method="scrypt")
    cursor.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user["id"]))
    conn.commit()
    conn.close()
    return True, "Password updated successfully."

def reset_password(username: str, new_password: str) -> tuple[bool, str]:
    """Resets the password for a user without requiring previous password (for administrative recovery)."""
    username = username.strip().lower()
    if len(new_password) < 6:
        return False, "New password must be at least 6 characters long."

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, full_name FROM users WHERE username = ? OR email = ?", (username, username))
    user = cursor.fetchone()

    if not user:
        conn.close()
        return False, f"User '{username}' was not found in the database."

    new_hash = generate_password_hash(new_password, method="scrypt")
    cursor.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user["id"]))
    conn.commit()
    conn.close()
    return True, f"Password for '{user['username']}' ({user['full_name']}) has been successfully reset! You can now log in."

def get_all_usernames() -> list[str]:
    """Returns a list of all registered usernames in the database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT username FROM users ORDER BY id ASC")
    users = [row[0] for row in cursor.fetchall()]
    conn.close()
    return users

# =========================================================
# Product & Inventory Management Functions
# =========================================================
def get_products_df(search_query: str = "", category: str = "All") -> pd.DataFrame:
    """Retrieves products catalog with calculated inventory valuations and stock health."""
    conn = get_connection()
    query = "SELECT * FROM products WHERE 1=1"
    params = []

    if category != "All" and category:
        query += " AND category = ?"
        params.append(category)

    if search_query:
        query += " AND (sku LIKE ? OR name LIKE ?)"
        term = f"%{search_query.strip()}%"
        params.extend([term, term])

    query += " ORDER BY id ASC"
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()

    if not df.empty:
        df["inventory_value"] = (df["quantity"] * df["selling_price"]).round(2)
        df["cost_value"] = (df["quantity"] * df["cost_price"]).round(2)
        df["profit_margin_pct"] = np.where(
            df["selling_price"] > 0,
            (((df["selling_price"] - df["cost_price"]) / df["selling_price"]) * 100).round(1),
            0.0
        )
        df["is_low_stock"] = df["quantity"] <= df["min_stock_level"]
    return df

def add_product(sku: str, name: str, category: str, cost_price: float, selling_price: float,
                quantity: int, min_stock_level: int, max_capacity: int,
                yolo_mapping: str = "", expected_shelf_count: int = 0,
                username: str = "admin") -> tuple[bool, str]:
    """Adds a new product and logs initial stock movement."""
    sku = sku.strip().upper()
    name = name.strip()
    category = category.strip()
    yolo_mapping = (yolo_mapping or "").strip().lower()

    if not sku or not name:
        return False, "SKU and Product Name are required."
    if cost_price < 0 or selling_price < 0:
        return False, "Prices cannot be negative."
    if quantity < 0 or min_stock_level < 0:
        return False, "Quantities cannot be negative."

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO products 
            (sku, name, category, cost_price, selling_price, quantity, min_stock_level, max_capacity, yolo_mapping, expected_shelf_count, detected_shelf_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
        """, (sku, name, category, float(cost_price), float(selling_price), int(quantity), int(min_stock_level), int(max_capacity), yolo_mapping, int(expected_shelf_count)))
        
        prod_id = cursor.lastrowid

        # Log stock movement
        if quantity > 0:
            cursor.execute("""
                INSERT INTO stock_movements 
                (product_id, sku, product_name, change_type, quantity_change, previous_stock, new_stock, reason, user_username)
                VALUES (?, ?, ?, 'INITIAL_STOCK', ?, 0, ?, 'Product Added to Catalog', ?)
            """, (prod_id, sku, name, quantity, quantity, username))

        conn.commit()
        return True, f"Product '{name}' (SKU: {sku}) added successfully."
    except sqlite3.IntegrityError:
        return False, f"A product with SKU '{sku}' already exists. SKUs must be unique."
    except Exception as e:
        return False, f"Database error: {str(e)}"
    finally:
        conn.close()

def update_product(product_id: int, sku: str, name: str, category: str, cost_price: float, selling_price: float,
                   quantity: int, min_stock_level: int, max_capacity: int,
                   yolo_mapping: str = "", expected_shelf_count: int = 0,
                   username: str = "admin") -> tuple[bool, str]:
    """Updates an existing product and logs stock adjustments if quantity changed."""
    sku = sku.strip().upper()
    name = name.strip()
    category = category.strip()
    yolo_mapping = (yolo_mapping or "").strip().lower()

    if cost_price < 0 or selling_price < 0 or quantity < 0:
        return False, "Prices and quantities cannot be negative."

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT quantity, name, sku FROM products WHERE id = ?", (product_id,))
        old_prod = cursor.fetchone()
        if not old_prod:
            return False, "Product not found."

        old_qty = old_prod["quantity"]
        qty_diff = quantity - old_qty

        cursor.execute("""
            UPDATE products SET
                sku = ?, name = ?, category = ?,
                cost_price = ?, selling_price = ?,
                quantity = ?, min_stock_level = ?, max_capacity = ?,
                yolo_mapping = ?, expected_shelf_count = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (sku, name, category, float(cost_price), float(selling_price), int(quantity),
              int(min_stock_level), int(max_capacity), yolo_mapping, int(expected_shelf_count), int(product_id)))

        # Log movement if quantity was adjusted manually
        if qty_diff != 0:
            cursor.execute("""
                INSERT INTO stock_movements 
                (product_id, sku, product_name, change_type, quantity_change, previous_stock, new_stock, reason, user_username)
                VALUES (?, ?, ?, 'STOCK_ADJUSTMENT', ?, ?, ?, 'Manual Stock Adjustment', ?)
            """, (product_id, sku, name, qty_diff, old_qty, quantity, username))

        conn.commit()
        return True, f"Product '{name}' updated successfully."
    except sqlite3.IntegrityError:
        return False, f"SKU '{sku}' is already used by another product."
    except Exception as e:
        return False, f"Update failed: {str(e)}"
    finally:
        conn.close()

def delete_product(product_id: int, username: str = "admin") -> tuple[bool, str]:
    """Deletes a product by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT sku, name, quantity FROM products WHERE id = ?", (product_id,))
        prod = cursor.fetchone()
        if not prod:
            return False, "Product not found."

        cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()
        return True, f"Product '{prod['name']}' (SKU: {prod['sku']}) deleted."
    except Exception as e:
        return False, f"Deletion failed: {str(e)}"
    finally:
        conn.close()

def restock_product(product_id: int, quantity_to_add: int, reason: str = "Restock Shipment", username: str = "admin") -> tuple[bool, str]:
    """Increments product stock and records a RESTOCK stock movement."""
    if quantity_to_add <= 0:
        return False, "Restock quantity must be positive."

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, sku, name, quantity FROM products WHERE id = ?", (product_id,))
        prod = cursor.fetchone()
        if not prod:
            return False, "Product not found."

        prev_qty = prod["quantity"]
        new_qty = prev_qty + quantity_to_add

        cursor.execute("""
            UPDATE products 
            SET quantity = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (new_qty, product_id))

        cursor.execute("""
            INSERT INTO stock_movements 
            (product_id, sku, product_name, change_type, quantity_change, previous_stock, new_stock, reason, user_username)
            VALUES (?, ?, ?, 'RESTOCK', ?, ?, ?, ?, ?)
        """, (product_id, prod["sku"], prod["name"], quantity_to_add, prev_qty, new_qty, reason, username))

        conn.commit()
        return True, f"Restocked +{quantity_to_add} units for '{prod['name']}'. New stock: {new_qty}."
    except Exception as e:
        conn.rollback()
        return False, f"Restock error: {str(e)}"
    finally:
        conn.close()

# =========================================================
# Multi-Product Sales & POS Transactions
# =========================================================
def process_multi_item_sale(cart_items: list[dict], payment_method: str = "Cash",
                            customer_name: str = "Walk-in Customer", cashier_username: str = "admin",
                            discount_amount: float = 0.0, tax_rate_pct: float = 0.0,
                            notes: str = "") -> tuple[bool, dict | None, str]:
    """
    Executes a complete multi-product sale within a single atomic database transaction:
    - Validates stock availability for every item
    - Deducts stock from products
    - Inserts sale record into `sales`
    - Inserts each item into `sale_items`
    - Records `SALE` stock movement in `stock_movements`
    """
    if not cart_items:
        return False, None, "Cart is empty. Please add products to complete sale."

    conn = get_connection()
    cursor = conn.cursor()

    try:
        # 1. Validate Stock for all items first
        validated_items = []
        subtotal = 0.0
        total_cost = 0.0

        # Track product data and running available stock to correctly handle multiple rows of same product
        product_cache = {}
        running_stock = {}

        # Validate basic inputs and pre-fetch products
        for item in cart_items:
            prod_id = item["product_id"]
            qty_requested = int(item["quantity"])

            if qty_requested <= 0:
                conn.close()
                return False, None, f"Invalid quantity ({qty_requested}) for {item.get('name', 'item')}."

            if prod_id not in product_cache:
                cursor.execute("SELECT id, sku, name, quantity, cost_price, selling_price FROM products WHERE id = ?", (prod_id,))
                prod = cursor.fetchone()
                if not prod:
                    conn.close()
                    return False, None, f"Product ID {prod_id} not found in database."
                product_cache[prod_id] = prod
                running_stock[prod_id] = prod["quantity"]

            prod = product_cache[prod_id]

            if running_stock[prod_id] < qty_requested:
                conn.close()
                return False, None, (
                    f"Insufficient stock for '{prod['name']}'! "
                    f"Available: {running_stock[prod_id]} units, Requested: {qty_requested} units."
                )

            # Deduct from running stock for this transaction pass
            prev_item_stock = running_stock[prod_id]
            running_stock[prod_id] -= qty_requested
            new_item_stock = running_stock[prod_id]

            line_total = round(qty_requested * prod["selling_price"], 2)
            line_cost = round(qty_requested * prod["cost_price"], 2)
            subtotal += line_total
            total_cost += line_cost

            validated_items.append({
                "product_id": prod["id"],
                "sku": prod["sku"],
                "name": prod["name"],
                "quantity": qty_requested,
                "unit_price": prod["selling_price"],
                "unit_cost": prod["cost_price"],
                "total_price": line_total,
                "previous_stock": prev_item_stock,
                "new_stock": new_item_stock,
            })

        # Calculate final financials
        subtotal = round(subtotal, 2)
        discount = min(subtotal, max(0.0, float(discount_amount)))
        taxable_amount = max(0.0, subtotal - discount)
        tax = round(taxable_amount * (max(0.0, float(tax_rate_pct)) / 100.0), 2)
        grand_total = round(taxable_amount + tax, 2)
        profit = round((subtotal - discount) - total_cost, 2)

        receipt_no = f"RCP-{datetime.now().strftime('%Y%m%d%H%M%S')}-{os.urandom(2).hex().upper()}"

        # 2. Insert into Sales Table
        cursor.execute("""
            INSERT INTO sales 
            (receipt_no, subtotal, discount, tax, total_amount, profit, payment_method, customer_name, cashier_username, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (receipt_no, subtotal, discount, tax, grand_total, profit, payment_method, customer_name.strip() or "Walk-in Customer", cashier_username, notes))
        sale_id = cursor.lastrowid

        # 3. Update products with final remaining stock
        for prod_id, final_stock in running_stock.items():
            cursor.execute("""
                UPDATE products 
                SET quantity = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (final_stock, prod_id))

        # 4. Insert each line item and stock movement
        for item in validated_items:
            # Insert line item
            cursor.execute("""
                INSERT INTO sale_items 
                (sale_id, product_id, sku, product_name, quantity, unit_price, unit_cost, total_price)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (sale_id, item["product_id"], item["sku"], item["name"], item["quantity"], item["unit_price"], item["unit_cost"], item["total_price"]))

            # Log stock movement
            cursor.execute("""
                INSERT INTO stock_movements 
                (product_id, sku, product_name, change_type, quantity_change, previous_stock, new_stock, reason, user_username)
                VALUES (?, ?, ?, 'SALE', ?, ?, ?, ?, ?)
            """, (item["product_id"], item["sku"], item["name"], -item["quantity"], item["previous_stock"], item["new_stock"], f"Sale {receipt_no}", cashier_username))

        conn.commit()

        receipt_data = {
            "sale_id": sale_id,
            "receipt_no": receipt_no,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "cashier": cashier_username,
            "customer": customer_name or "Walk-in Customer",
            "payment_method": payment_method,
            "items": validated_items,
            "subtotal": subtotal,
            "discount": discount,
            "tax": tax,
            "grand_total": grand_total,
            "profit": profit,
            "notes": notes,
        }

        return True, receipt_data, f"Sale completed successfully! Receipt #{receipt_no}"

    except Exception as e:
        conn.rollback()
        return False, None, f"Transaction failed and was rolled back: {str(e)}"
    finally:
        conn.close()

def get_sales_df(start_date=None, end_date=None, payment_method: str = "All", cashier_username: str = None) -> pd.DataFrame:
    """Retrieves sales transactions with optional date range, payment method, and cashier username filters."""
    conn = get_connection()
    query = "SELECT * FROM sales WHERE 1=1"
    params = []

    if start_date:
        query += " AND date(created_at) >= date(?)"
        params.append(str(start_date))
    if end_date:
        query += " AND date(created_at) <= date(?)"
        params.append(str(end_date))
    if payment_method != "All" and payment_method:
        query += " AND payment_method = ?"
        params.append(payment_method)
    if cashier_username:
        query += " AND cashier_username = ?"
        params.append(cashier_username)

    query += " ORDER BY created_at DESC, id DESC"
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

def get_sale_items_df(sale_id: int) -> pd.DataFrame:
    """Retrieves itemized line items for a given sale receipt."""
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM sale_items WHERE sale_id = ? ORDER BY id ASC", conn, params=(sale_id,))
    conn.close()
    return df

def get_stock_movements_df(limit: int = 200) -> pd.DataFrame:
    """Retrieves historical stock movements ledger."""
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT id, created_at, sku, product_name, change_type, quantity_change, previous_stock, new_stock, reason, user_username FROM stock_movements ORDER BY id DESC LIMIT ?",
        conn,
        params=(limit,)
    )
    conn.close()
    return df

# =========================================================
# Vision Shelf AI Auditing Integration
# =========================================================
def sync_yolo_detections_to_db(counts_by_class: dict, location: str = "Shelf Bay 1", username: str = "system") -> dict:
    """Syncs YOLO detected object counts into products' detected_shelf_count and logs audit."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id, sku, name, yolo_mapping, expected_shelf_count, min_stock_level FROM products")
    products = cursor.fetchall()

    total_detected = 0
    total_expected = 0
    discrepancies = 0

    for p in products:
        mapping = (p["yolo_mapping"] or "").strip().lower()
        det_count = int(counts_by_class.get(mapping, 0)) if mapping else 0
        total_detected += det_count
        exp_count = p["expected_shelf_count"]
        total_expected += exp_count

        if det_count < p["min_stock_level"] or (det_count == 0 and exp_count > 0):
            discrepancies += 1

        cursor.execute("""
            UPDATE products 
            SET detected_shelf_count = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (det_count, p["id"]))

    fulfillment = min(100.0, (total_detected / total_expected) * 100) if total_expected > 0 else 100.0

    cursor.execute("""
        INSERT INTO audit_logs (shelf_location, total_detected, discrepancy_count, fulfillment_score, notes)
        VALUES (?, ?, ?, ?, ?)
    """, (location, total_detected, discrepancies, round(fulfillment, 1), f"AI scan synced by {username}"))

    conn.commit()
    conn.close()

    return {
        "total_detected": total_detected,
        "discrepancies": discrepancies,
        "fulfillment_score": round(fulfillment, 1),
    }

def get_audit_logs_df() -> pd.DataFrame:
    """Retrieves vision audit log entries."""
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM audit_logs ORDER BY created_at DESC", conn)
    conn.close()
    return df
