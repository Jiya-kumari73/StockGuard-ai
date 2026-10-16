# 🚀 StockGuard AI — Production Deployment & Public HTTPS Guide

This guide provides step-by-step instructions to deploy your **StockGuard AI Shop Management & Shelf Vision Platform** to a **public, secure HTTPS URL**. Once deployed, the application is accessible from any internet connection worldwide across **Android phones, iPhones, iPads, tablets, laptops, and desktop browsers** without requiring local network or Wi-Fi pairing.

---

## 🌟 Architecture & Security Summary

| Feature | Production Implementation |
|---|---|
| **Public Accessibility** | Global HTTPS URL (managed SSL/TLS certificate) |
| **Cross-Device Support** | Mobile, tablet, and desktop responsive UI with viewport scaling |
| **Authentication** | Two-panel interface: Left = Create Account (Staff), Right = Login |
| **Password Security** | Werkzeug Scrypt cryptographic salt & hash (no plaintext storage) |
| **Password Recovery** | 15-minute expiring single-use verification code + CLI utility |
| **Role Authorization** | Strict server-side enforcement: Admin (master catalog, staff accounts, deletion) vs Staff (POS cashier, restocking, scanning) |
| **Database Durability** | Persistent SQLite WAL storage (`DATABASE_PATH`) with cloud disk mount support |
| **Machine Learning** | Pretrained YOLOv8 computer vision running on CPU without GPU dependencies |

---

## 📱 Why Localhost & LAN IPs Don't Work for Public Internet

- `localhost` or `127.0.0.1` refers **only** to the device running the program.
- Local network IPs (such as `192.168.1.X` or `10.0.0.X`) are private internal addresses that cannot be routed over the public internet or accessed when a phone is on cellular data (4G/5G) or outside your home/store Wi-Fi.
- Deploying to a managed cloud host provisions a **publicly routed DNS hostname** with **automatic HTTPS encryption (TLS 1.3)**, ensuring fast, secure access from any carrier and network.

---

## 🚀 Option 1: Streamlit Community Cloud (Recommended — Free & Instant)

Streamlit Community Cloud is the fastest way to get a permanent public HTTPS URL with zero infrastructure management.

### Step 1: Initialize Git and Push to GitHub
1. Open PowerShell or Terminal inside your project directory:
   ```powershell
   cd c:\Stock-Ai
   git init
   git add .
   git commit -m "feat: Production-ready StockGuard AI with dual-panel auth and persistent DB"
   ```
2. Create a new repository on [GitHub](https://github.com/new) (e.g. `stockguard-ai`).
3. Link and push your code:
   ```powershell
   git remote add origin https://github.com/YOUR_GITHUB_USERNAME/stockguard-ai.git
   git branch -M main
   git push -u origin main
   ```

### Step 2: Deploy on Streamlit Community Cloud
1. Visit [share.streamlit.io](https://share.streamlit.io/) and log in with your GitHub account.
2. Click **"New app"**.
3. Select your repository: `YOUR_GITHUB_USERNAME/stockguard-ai`.
4. Set **Branch**: `main`.
5. Set **Main file path**: `app.py`.
6. Click **"Advanced settings"** (optional):
   - Python version: `3.11`
   - Secrets: (Leave blank or add custom environment variables if needed).
7. Click **"Deploy!"**.

### Step 3: Access Your Public Application
- Within 2-3 minutes, your app will be live at:
  **`https://<your-custom-subdomain>.streamlit.app`**
- Test this URL on your iPhone, Android phone, tablet, and PC.

---

## 🛡️ Option 2: Render.com (Production with Persistent Disk)

Render provides persistent SSD disk storage so that your SQLite database (`stockguard.db`), product catalog, and sales history remain 100% durable across container restarts and redeployments.

### Step 1: Sign up and Link GitHub
1. Create a free account at [render.com](https://render.com/).
2. Connect your GitHub account.

### Step 2: Create a Web Service via Blueprint or Manual Setup
#### Using the included `render.yaml` Blueprint:
1. In Render Dashboard, click **"Blueprints"** -> **"New Blueprint Instance"**.
2. Select your repository.
3. Render automatically detects `render.yaml`, configures the persistent disk (`/var/data`), sets `DATABASE_PATH=/var/data/stockguard.db`, and provisions the service.

#### Or Manual Setup:
1. Click **"New +"** -> **"Web Service"**.
2. Select your repository.
3. Configure the service settings:
   - **Environment**: `Python`
   - **Build Command**:
     ```bash
     pip install --upgrade pip && pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu && pip install -r requirements.txt
     ```
   - **Start Command**:
     ```bash
     streamlit run app.py --server.port=$PORT --server.address=0.0.0.0 --server.headless=true --server.enableCORS=false --server.enableXsrfProtection=true
     ```
4. Click **"Advanced"** -> **"Add Disk"**:
   - **Name**: `stockguard-data`
   - **Mount Path**: `/var/data`
   - **Size**: `1 GB` (or more as needed)
5. Add Environment Variables:
   - `PYTHON_VERSION` = `3.11.9`
   - `DATABASE_PATH` = `/var/data/stockguard.db`
   - `ADMIN_SETUP_TOKEN` = *(optional secret token to protect initial admin setup)*
6. Click **"Create Web Service"**.

### Step 3: Obtain Public HTTPS URL
- Render assigns a public URL: `https://stockguard-ai.onrender.com`.
- Traffic is automatically served over SSL/TLS HTTPS.

---

## 🐳 Option 3: Docker VPS Deployment (Railway / Fly.io / AWS / DigitalOcean)

The project includes an optimized `Dockerfile` with system libraries for OpenCV and PyTorch CPU.

### Build and Test Locally:
```bash
docker build -t stockguard-ai:latest .
docker run -p 8501:8501 -v stockguard_vol:/data stockguard-ai:latest
```

### Deploy to Railway:
1. Log in to [railway.app](https://railway.app/).
2. Click **"New Project"** -> **"Deploy from GitHub repo"**.
3. Add a **Persistent Volume** mounted to `/data`.
4. Set environment variable `DATABASE_PATH=/data/stockguard.db`.
5. Railway provides a public HTTPS domain: `https://<app>.up.railway.app`.

### Deploy to Fly.io:
```bash
fly launch
fly volumes create stockguard_data --size 1
fly deploy
```

---

## 👥 User Roles & Administrative Workflow

### Role Privileges Matrix

| Capability / Action | Admin Role | Staff Role |
|---|:---:|:---:|
| Executive KPI Dashboard | ✅ Full Access | ✅ Full Access |
| View Catalog & Product Search | ✅ Full Access | ✅ Full Access |
| Add New Products to Catalog | ✅ Permitted | ❌ Blocked (Server-side enforced) |
| Edit Product SKU, Cost & Pricing | ✅ Permitted | ❌ Blocked (Server-side enforced) |
| Permanently Delete Products | ✅ Permitted | ❌ Blocked (Server-side enforced) |
| Physical Stock Restocking | ✅ Permitted | ✅ Permitted (Warehouse/Shelf restock) |
| Cashier Point-of-Sale Checkout | ✅ Permitted | ✅ Permitted (Receipt generation) |
| YOLOv8 AI Shelf Scanner | ✅ Permitted | ✅ Permitted (Discrepancy audits) |
| Sales Reports & CSV Download | ✅ Permitted | ✅ Permitted |
| Create New Staff Accounts | ✅ Permitted | ❌ Blocked (Server-side enforced) |
| Grant Administrator Privileges | ✅ Permitted | ❌ Blocked (Server-side enforced) |
| View System Users Ledger | ✅ Permitted | ❌ Blocked (Server-side enforced) |
| Change Own Password | ✅ Permitted | ✅ Permitted |

### Registration & Login Behavior
1. **Public Self-Registration:**
   - Any team member visits the public HTTPS URL.
   - Under the left **"Create Account"** panel, they provide their Full Name, Work Email, and Password.
   - The system validates email uniqueness and assigns the account role **`staff`**.
   - Users **cannot** register as Admin themselves.
2. **Initial Administrator Setup:**
   - If the database contains no administrator, the system presents the Initial Administrator Setup Wizard.
   - If `ADMIN_SETUP_TOKEN` is configured in the environment, the administrator must provide this token.
   - Once the first administrator is created, the public setup wizard locks permanently.
3. **Password Recovery:**
   - Click **"Forgot Password?"** on the login panel.
   - **Step 1: Request Code:** Enter registered email or username. The application verifies account existence internally and dispatches a single-use, 6-digit verification code directly to the user's email inbox via SMTP.
   - **Anti-Enumeration Protection:** The code is **never** shown on the public screen. The public interface displays a neutral confirmation message to prevent account harvesting by unauthorized visitors.
   - **Step 2: Enter Code & New Password:** The user copies the 6-digit code received in their email and enters their new password. The code expires in 15 minutes and can only be used once.
   - **Administrative Fallback:** Store administrators can always reset user passwords via server console using: `python reset_password.py`.

---

## ✉️ Secure Email-Based Password Reset (SMTP Configuration)

To enable automated outbound delivery of password reset verification codes, configure the following environment variables in your `.env` file or cloud host secrets panel:

| Variable | Description | Example / Default |
|---|---|---|
| `SMTP_SERVER` | Hostname of your outbound SMTP relay | `smtp-relay.brevo.com` or `smtp.gmail.com` |
| `SMTP_PORT` | Port number (587 for TLS, 465 for SSL) | `587` |
| `SMTP_USERNAME` | SMTP account login / API key ID | `7d8f9a0...` or `admin@yourstore.com` |
| `SMTP_PASSWORD` | SMTP password or generated API token | `xsmtpib-...` or Google App Password |
| `FROM_EMAIL` | Sender email address appearing in inbox | `security@yourstore.com` |
| `FROM_NAME` | Sender display name | `StockGuard AI Security` |
| `SMTP_USE_TLS` | Upgrade plain connection to TLS (`true`/`false`) | `true` |

> [!NOTE]
> **Zero Plaintext Secrets:** Never commit `.env` or real SMTP credentials to GitHub. Always use `.env.example` as a template and enter real keys in your host provider's **Environment Secrets** dashboard.

### Recommended Free / Low-Cost SMTP Providers:

#### 1. Brevo (Formerly Sendinblue) — Recommended (300 free emails/day)
1. Sign up at [brevo.com](https://www.brevo.com/).
2. Navigate to **Transactional** -> **Settings** -> **Configuration**.
3. Copy SMTP Server (`smtp-relay.brevo.com`), Port (`587`), and generate an SMTP Key.
4. Set `FROM_EMAIL` to your verified sender address.

#### 2. Resend or SendGrid
1. Create an API key with Mail Send permissions.
2. For Resend: SMTP server is `smtp.resend.com`, port `465` (SSL) or `587` (TLS), user is `resend`, password is your API key.
3. For SendGrid: SMTP server is `smtp.sendgrid.net`, port `587`, user is `apikey`, password is your API key.

#### 3. Google Workspace / Gmail (Development / Small Store)
1. In your Google Account, enable **2-Step Verification**.
2. Visit **Security** -> **App Passwords**.
3. Generate a 16-character App Password for "Mail".
4. Set `SMTP_SERVER=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_USERNAME=your_gmail@gmail.com`, `SMTP_PASSWORD=your_16_char_app_password`, `SMTP_USE_TLS=true`.

---

## 🔒 Streamlit Security & XSRF Protection

### Understanding XSRF (Cross-Site Request Forgery) Protection
Cross-Site Request Forgery (XSRF) is an attack where an untrusted site causes a user's browser to execute unauthorized actions on a web application where they are currently authenticated.

In `.streamlit/config.toml`, XSRF protection is strictly enabled:
```toml
[server]
enableXsrfProtection = true
```

### Why a "Missing XSRF cookie" Warning May Occur:
1. **Server Hot-Reload vs. Restart:** When Streamlit is running and server-level flags (such as `enableXsrfProtection` or `port`) are added to `.streamlit/config.toml`, Streamlit's file-watcher reloads application code but does **not** reinitialize the underlying Tornado server security tokens.
2. **Stale Browser Session:** A browser tab that was opened *before* XSRF protection was enabled sends WebSocket frames without the cryptographic `_xsrf` cookie.

### How to Safely Resolve the Warning:
1. **Never disable `enableXsrfProtection`**: Disabling this leaves your publicly exposed web application vulnerable to forged cross-origin state manipulations.
2. **Restart the Streamlit Server Cleanly**:
   - Stop the running process in PowerShell / Terminal: `Ctrl + C`.
   - Start the server again:
     ```powershell
     python -m streamlit run app.py
     ```
3. **Hard Refresh Open Browsers**:
   - In your browser (Chrome, Edge, Safari, Firefox), press **`Ctrl + F5`** (or `Cmd + Shift + R` on macOS).
   - This clears stale session cookies and re-establishes the fresh `_xsrf` token cookie handshake.

---

## ✅ Production Verification Checklist

Before publishing, verify the following:
- [x] All 9 automated test cases pass (`python test_suite.py`).
- [x] Existing database data (`stockguard.db`) has been verified and preserved.
- [x] Plaintext passwords are never stored (Scrypt hashing verified).
- [x] Cross-site request forgery protection is enabled in `.streamlit/config.toml`.
- [x] Responsive layout verified across desktop (side-by-side) and mobile (stacked cards).
- [x] Server-side authorization blocks non-administrators from deleting products or creating users.
- [x] Zero hardcoded secrets in codebase (`.env.example` provided).
