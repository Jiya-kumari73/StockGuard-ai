# 🛡️ StockGuard AI — Complete Shop Management & Shelf Vision Platform

StockGuard AI is an all-in-one retail shop management and shelf vision web application built with **Python**, **Streamlit**, **SQLite**, and **Ultralytics YOLOv8**.

It integrates a **frontend POS & dashboard**, **persistent SQLite database**, **secure Scrypt authentication system**, **multi-product sales transactions with atomic stock deduction**, **complete product cataloging & stock movement history**, and **pretrained computer vision shelf auditing**.

---

## 🌟 Core Features & Modules

### 1. 🔐 Login & Secure Authentication
- **First Administrator Setup Wizard**: On initial launch, the system automatically detects that no user exists and prompts you to register the primary administrator.
- **Secure Password Hashing**: Passwords are cryptographically hashed using **Werkzeug's Scrypt algorithm** with salt. Plain-text passwords are never stored in the database.
- **Access Control & Protected Routes**: All shop management, inventory, POS, and vision features are strictly protected behind authentication.
- **Public Registration Lockout**: Once the primary administrator is registered, public sign-ups are locked. Additional staff and cashier accounts can only be provisioned by authenticated administrators inside the app.
- **Session Management & Logout**: Secure session state handling with 1-click logout in the sidebar.

### 2. 📊 Store Operations Dashboard
- **Executive KPIs**: Monitored SKUs, Total Units on Hand, Inventory Valuation ($), Sales Revenue ($), Net Profit ($), and Low-Stock Alert Counter.
- **Visual Analytics**: Interactive Plotly bar chart for category stock volume and donut chart for revenue distribution by payment method (*Cash, Card, Digital/UPI, Store Credit*).
- **Recent Sales Stream**: Live log of recent customer transactions.

### 3. 📦 Product Management
- **Full Catalog Operations**: Add, Edit, Search, and Delete products with immediate database persistence.
- **Comprehensive Fields**: SKU Code (unique), Product Name, Category, Cost Price ($), Selling Price ($), Current On-Hand Stock, Minimum Safe Stock Threshold, Shelf Capacity, and YOLO Vision Class Mapping.
- **Data Integrity**: Validates unique SKU codes, prevents duplicate entries, and rejects negative prices or quantities.

### 4. 📋 Inventory & Stock Tracking
- **Automatic Stock Deduction**: Completing customer sales automatically deducts stock in real time within an atomic database transaction.
- **Low-Stock Alert Center**: Automatically identifies products at or below their safety thresholds (`quantity <= min_stock_level`) with 1-click **Quick Restock** (+25, +50, or custom shipment quantities).
- **Stock Movement History Ledger**: Complete audit trail recording every change (*INITIAL_STOCK, SALE, RESTOCK, STOCK_ADJUSTMENT*) with timestamps, previous stock, quantity change, new stock, reason, and username.

### 5. 🛒 Point of Sale (POS) — Multi-Product Shopping Cart
- **Multi-Item Cart System**: Cashiers can select products, view live remaining stock, and add multiple items to a customer's basket.
- **Live Financial Calculations**: Automatically calculates line totals, cart subtotal, custom discount ($), tax rate (%), and final grand total.
- **Atomic Checkout**: Validates stock availability, deducts inventory, records all line items in `sale_items`, logs stock movements, and records the sale in a single database transaction.
- **Printable & Downloadable Receipts**: Generates a formatted digital receipt with unique receipt ID (`RCP-...`), itemized breakdown, cashier name, customer info, and a 1-click text file download button.

### 6. 📸 Shelf Vision Scanner (YOLOv8 AI)
- **Multi-Source Vision**:
  - **🚀 Quick Demo Mode**: Test immediately with preloaded supermarket shelf scenes (*Beverage Compartments, Produce Displays, and Snack Shelves with Out-of-Stock Gaps*).
  - **📁 Upload Photo**: Upload any retail shelf photo (`.jpg`, `.png`, `.webp`).
  - **📷 Live Camera**: Snap live shelf photos directly using your laptop or webcam.
- **Pretrained Neural Network**: Runs Ultralytics YOLOv8 locally on CPU to recognize facing items (bottles, cups, bananas, apples, oranges, bowls, books, etc.) in ~100 ms.
- **1-Click Database Sync**: Sync detected facing items directly into the persistent SQLite database.

### 7. 📑 Filterable Reports & CSV Export
- Search and filter sales by date range (*Start Date to End Date*) and payment method.
- View total orders, revenue, net profit, and average order value.
- **One-Click CSV Exports**:
  - 📥 **Export Sales Report (CSV)**
  - 📥 **Export Products Catalog (CSV)**
  - 📥 **Export Stock Movement History (CSV)**

### 8. 👤 Account & Staff Administration
- Self-service password change for all users.
- Administrator interface to create new staff/cashier accounts with role assignment (`admin` or `staff`).
- Registered users overview.

---

## 🪟 Exact Instructions to Run on Windows

### Step 1: Open Terminal in Project Folder
Open **PowerShell** or **Command Prompt** in `c:\Stock-Ai`:
```powershell
cd c:\Stock-Ai
```

### Step 2: Install Required Packages
```powershell
pip install -r requirements.txt
```

### Step 3: Launch StockGuard AI (Listening on 0.0.0.0)
```powershell
python -m streamlit run app.py
```
*(Streamlit is pre-configured in `.streamlit/config.toml` to bind to `0.0.0.0` on port `8501`, allowing access from your laptop and any device on your Wi-Fi).*

Or run with explicit network arguments:
```powershell
python -m streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

### Step 4: Open on Your Laptop
Open your web browser (Chrome, Edge, Brave, or Firefox) and navigate to:

👉 **[http://localhost:8501](http://localhost:8501)**

---

## 📱 How to Access from Mobile Phones, Tablets & Other Laptops (Same Wi-Fi)

You can use your smartphone, tablet, or secondary laptop as a portable POS terminal or aisle inventory scanner!

### Step 1: Find Your Laptop's Local IP Address on Windows
There are two easy ways:

- **Method A (Easiest)**: Look at the top banner or left sidebar inside StockGuard AI. It automatically displays:
  `📱 WI-FI: http://<YOUR_IP>:8501` (e.g. `http://10.162.19.186:8501`).
- **Method B (Via Terminal)**:
  1. Open PowerShell or Command Prompt.
  2. Type:
     ```powershell
     ipconfig
     ```
  3. Look for **Wireless LAN adapter Wi-Fi** (or Ethernet if wired).
  4. Find the **`IPv4 Address`** line (for example: `10.162.19.186`).

### Step 2: Connect Your Other Devices to the Same Wi-Fi
Ensure your iPhone, Android phone, iPad, or other laptop is connected to the **same Wi-Fi network** as your host laptop.

### Step 3: Open the Web App on Your Phone or Tablet
Open Safari, Chrome, or any mobile browser on your device and type:
```text
http://<YOUR_LAPTOP_IP>:8501
```
*(Example: `http://10.162.19.186:8501`)*

### 💡 Windows Firewall Note
If other devices cannot connect, Windows Firewall may be blocking incoming connections to port 8501.
To allow it in PowerShell:
```powershell
New-NetFirewallRule -DisplayName "StockGuard AI Port 8501" -Direction Inbound -LocalPort 8501 -Protocol TCP -Action Allow
```
*(Or click "Allow access" if Windows Defender displays a pop-up alert).*

> [!NOTE]
> **Network Scope Notice:** This configuration makes the application accessible to devices connected to your **local Wi-Fi / LAN network**. It is **not** publicly hosted on the open internet (which would require a cloud server, custom domain, and public reverse proxy).

---

## 🛡️ First-Time Login Instructions

1. On your very first visit to `http://localhost:8501`, the system displays the **Initial System Setup** screen.
2. Fill in:
   - **Administrator Full Name** (e.g., `Store Manager`)
   - **Administrator Username** (e.g., `admin`)
   - **Password** (minimum 6 characters)
   - **Confirm Password**
3. Click **"🚀 Create Administrator & Initialize System"**.
4. The system securely hashes your password using **Scrypt** and saves it in `stockguard.db`.
5. You can now log into the portal. Public registration is automatically locked for safety.

---

## 📁 Project Structure

```text
Stock-Ai/
├── app.py                  # Main Streamlit frontend application & routing
├── database.py             # SQLite backend (Auth, Products CRUD, POS, Movements)
├── reset_password.py       # Local password reset utility script for Windows
├── stockguard.db           # Persistent SQLite database file
├── requirements.txt        # Pinned dependencies
├── README.md               # User guide & documentation
├── yolov8n.pt              # Pretrained YOLOv8 weights (cached locally)
└── samples/                # High-definition retail shelf scenarios for testing
    ├── shelf_beverages.jpg
    ├── shelf_produce.jpg
    └── shelf_snacks.jpg
```

---

## 🔑 Forgot Password / Recovery Instructions

If you forget your password, your database records (products, sales, inventory) are 100% safe. You can reset your password using either of two methods:

### Method A: Directly from the Web Interface
1. Go to **[http://localhost:8501](http://localhost:8501)**.
2. Click the **"🔑 Forgot Password? Reset Here"** expander below the login form.
3. Select your username (`admin`), enter a new password (min 6 characters), confirm it, and click **"Reset Password"**.
4. Log in immediately with your new password!

### Method B: From the Windows Terminal (CLI)
Open your terminal in `c:\Stock-Ai` and run:
```powershell
python reset_password.py
```
Or specify your new password directly:
```powershell
python reset_password.py --username admin --password YourNewPassword123!
```

---

## 🔒 Security & Data Integrity Details
- **Password Protection**: Passwords use Scrypt salting and hashing. Plaintext passwords are never stored.
- **SQL Injection Prevention**: All database queries use parameterized SQL bindings (`?`).
- **Transaction Safety**: Multi-item sales and stock movements execute inside atomic database transactions (`BEGIN TRANSACTION`), rolling back automatically if any error occurs.
- **Notice**: For production deployments exposed to public networks, run Streamlit behind an HTTPS reverse proxy (such as Nginx or Caddy) with TLS encryption.

---

## 💾 Database Location & Backup Procedure

The application's SQLite database is stored locally at:
```text
C:\Stock-Ai\stockguard.db
```

### Creating an Immediate Backup
Before performing system upgrades or major catalog imports, create a backup copy of your database:

**Using PowerShell:**
```powershell
Copy-Item "C:\Stock-Ai\stockguard.db" -Destination "C:\Stock-Ai\stockguard_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss').db"
```

**Using Windows File Explorer:**
1. Navigate to `C:\Stock-Ai`.
2. Right-click `stockguard.db`, choose **Copy**.
3. Press `Ctrl + V` in the same folder to create a copy named `stockguard - Copy.db`.

### Restoring from Backup
If you ever need to restore your shop database:
1. Stop the Streamlit application (`Ctrl + C` in the terminal).
2. Copy your backup file back to `stockguard.db`:
   ```powershell
   Copy-Item "C:\Stock-Ai\stockguard_backup.db" -Destination "C:\Stock-Ai\stockguard.db" -Force
   ```
3. Restart the application (`python -m streamlit run app.py`).

---

## 🔬 AI Shelf Scanner: Scope, Accuracy Limitations & Manual Audit Protocol

The computer vision engine is powered by **Ultralytics YOLOv8** running locally on CPU.

### Scope & Recognized Classes
- Pretrained on the standard **Microsoft COCO dataset** (80 object categories).
- Reliably detects common supermarket items: `bottle` (drinks, oils, condiments), `cup` (cans, takeout cups), `banana`, `apple`, `orange` (produce), `bowl` (cereal boxes, packaged snacks), `sandwich`, and `book`.

### Critical Accuracy Limitations
> [!WARNING]
> - **No 100% Accuracy Claim:** Detection confidence varies depending on ambient retail lighting, shelf shadows, physical occlusions, and camera resolution.
> - **Branded Packaging Limitation:** Pretrained COCO weights classify object shapes, but cannot read fine-print retail barcodes, expiration dates, or differentiate sub-brands (e.g., distinguishing barbecue chips from salted chips) without custom neural fine-tuning.
> - **Stack Depth Blind Spots:** A single 2D camera view only captures the frontmost facings on a shelf. Items stacked in columns behind the front row cannot be seen by the vision model.

### Recommended Store Verification Workflow
1. Use the **YOLO Shelf Scanner** for rapid initial scans to flag potential out-of-stock gaps or misplaced items.
2. When the system displays a ⚠️ **Facing Shortage** alert, dispatch store staff to physically inspect that specific shelf bay.
3. Confirm counts and perform manual adjustments in the **Products** or **Inventory** tabs before committing inventory write-offs or ordering from suppliers.

---

## 🧪 Automated Verification Test Suite

StockGuard AI includes an automated verification test suite in `test_suite.py` that thoroughly tests:
- Database schema initialization, migrations, and foreign key integrity.
- Scrypt password hashing, admin lockouts, staff provisioning, and password resets.
- Catalog CRUD operations, valuation calculations, and restock movement logs.
- Single and multi-product billing, discount and tax math, and stock deductions.
- Protection against duplicate line-item stock overselling and invalid quantities.
- Transaction rollback on simulated failures.
- Sales reporting, date filters, and payment breakdown reconciliation.
- YOLO shelf scan synchronization and discrepancy calculations.
- Database persistence across simulated application restarts.

**Crucial Safety Guarantee:**
All automated tests run against an **isolated temporary database** (`test_temp_stockguard.db`). Your production shop database (`stockguard.db`) is **never touched or modified** during testing.

### Run the Automated Tests:
```powershell
cd C:\Stock-Ai
python test_suite.py
```
*(All 7 test suites must exit with code 0).*

---

## 📦 Creating a Clean ZIP Archive for Distribution

To prepare a clean, redistributable ZIP file of the complete StockGuard AI application without bundling `.venv`, python cache files, or temporary testing databases:

### Using PowerShell (One-Click Command):
```powershell
cd C:\Stock-Ai
powershell -NoProfile -Command @"
`$exclude = @('*.pyc', '__pycache__', '.venv', 'venv', 'test_temp_*', '*.tmp')
`$files = Get-ChildItem -Path . -Recurse | Where-Object {
    `$item = `$_
    -not (`$exclude | Where-Object { `$item.FullName -like "*`$_*" })
}
Compress-Archive -Path `$files.FullName -DestinationPath 'StockGuard_AI_Clean.zip' -Force
"@
```

### Files Included in the Distribution ZIP:
- `app.py`: Complete Streamlit frontend application.
- `database.py`: Backend SQLite database access and business logic.
- `reset_password.py`: Standalone password recovery utility.
- `test_suite.py`: Automated verification test suite.
- `requirements.txt`: Pinned package dependencies.
- `README.md`: Complete Windows user manual and documentation.
- `yolov8n.pt`: Local pretrained YOLOv8 neural network weights.
- `samples/`: Shelf imagery for demo mode testing.
- `.streamlit/config.toml`: Network configuration for `0.0.0.0` listening.
- `stockguard.db`: Initialized production SQLite database.

