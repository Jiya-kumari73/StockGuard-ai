# 🌐 StockGuard AI — 24/7 Cloud Deployment Guide (No GitHub, No Render)

This guide provides concrete, tested pathways to deploy **StockGuard AI** to an independent cloud server so it runs **24/7, 365 days a year**, completely independent of your laptop. Even when your laptop is turned off, unplugged, or disconnected from the internet, your staff and cashiers can access the application via a secure, public HTTPS URL from any mobile phone (Android/iOS) or computer worldwide.

---

## 📋 Pre-Deployment Verification Summary

- **Existing Data Preserved:** All user accounts (`admin` Jiya kumari, staff accounts `jyoti34`, `rahul_sharma`), 7 catalog products, stock levels, and sales history in `stockguard.db` are preserved.
- **Safety Backup Created:** A timestamped backup (`stockguard_backup_1792150012.db`) is stored safely on your machine.
- **Automated Tests:** 9 of 9 tests pass cleanly (`python test_suite.py`).
- **PWA Ready:** Static web manifest (`/static/manifest.json`) and service worker (`/static/sw.js`) are installed, making the app installable as a native-like PWA on Android and iOS.
- **Deployable ZIP Package:** `StockGuard_AI_Deploy_247.zip` (8.85 MB) is ready in `c:\Stock-Ai\`.

---

## 🏆 Top 3 Cloud Platforms (No GitHub, No Render)

| Platform | Deployment Method | Persistent Database | 24/7 Independent | Cost / Plan | Best For |
|---|---|---|---|---|---|
| **1. Railway.app** *(Recommended)* | **Direct CLI Upload** (`railway up`) | ✅ **Persistent Volume** (`/data`) | ✅ 100% Cloud (Laptop off) | $5 credit trial / $5/mo Hobby | Fastest, easiest setup, Docker-native |
| **2. Hugging Face Spaces** | **Browser Drag-and-Drop** (Web UI) | ✅ Cloud DB / Attached Storage | ✅ 100% Cloud (Laptop off) | **Free** (Sleeps if inactive 48h unless upgraded) | 100% browser-based upload without CLI |
| **3. Cloud VPS** *(DigitalOcean / Lightsail)* | **Direct SFTP / ZIP Upload** (FileZilla) | ✅ **100% Native SSD** | ✅ 100% Dedicated Server | $3.50 – $5 / month | Full ownership, permanent SQLite |

---

## 🚀 Option 1: Railway.app (Recommended — Direct Local Upload)

Railway is the simplest and most robust platform for Dockerized Python/Streamlit applications. It allows you to upload and deploy directly from your local terminal with **zero GitHub integration** and attach a persistent SSD volume with one click.

### Why Railway Fits All Your Requirements:
1. **No GitHub Needed:** Uses Railway CLI `railway up` to upload code directly.
2. **No Render Needed:** 100% independent cloud container.
3. **24/7 Uptime:** Runs continuously on cloud hardware even if your laptop is completely powered off.
4. **Persistent Storage:** Railway Volumes mount at `/data`. On first start, `database.py` automatically copies your existing `stockguard.db` into `/data/stockguard.db`. Your users, inventory, and sales will never be wiped on restarts.
5. **Public HTTPS:** Gives you a permanent SSL address: `https://<your-app>.up.railway.app`.

### Step-by-Step Deployment:

#### Step 1: Create an Account
1. Visit **[railway.app](https://railway.app/)** in your browser.
2. Sign up with your email address. (Railway provides a free trial credit; continuing requires the $5/month Hobby plan).

#### Step 2: Install Railway CLI on Your Laptop
Open PowerShell as Administrator and run:
```powershell
winget install Railway.railway
```
*(Or run `npm i -g @railway/cli` if Node.js is installed).*

#### Step 3: Log In to Railway from Terminal
In PowerShell:
```powershell
cd c:\Stock-Ai
railway login
```
A browser window will open asking you to click **"Verify"** to authenticate your terminal.

#### Step 4: Initialize the Project & Attach Persistent Volume
```powershell
# 1. Initialize empty cloud project (choose 'Empty Project')
railway init

# 2. Add persistent disk volume mounted at /data
railway volume add --mount-path /data

# 3. Deploy project directly from local directory
railway up
```

#### Step 5: Generate Public HTTPS Domain
1. In your browser, open the Railway project dashboard (`railway open`).
2. Click on your service tile -> Go to **Settings** tab.
3. Under **Networking**, click **"Generate Domain"**.
4. You will receive a live URL: `https://stockguard-ai-production-xxxx.up.railway.app`.
5. Open this link on your phone, tablet, and laptop. All devices now share the exact same persistent database!

---

## 🌐 Option 2: Hugging Face Spaces (Direct Web Browser Drag-and-Drop)

If you prefer uploading through your web browser without running any command-line tools:

### Step 1: Create a Free Hugging Face Account
1. Go to **[huggingface.co](https://huggingface.co/)** and create a free account.

### Step 2: Create a New Space
1. Click your profile avatar (top right) -> **"New Space"**.
2. **Space Name:** `stockguard-ai`
3. **License:** Open source (e.g. `apache-2.0` or `mit`).
4. **Select Space SDK:** Choose **Docker** (Blank).
5. **Space Hardware:** Free (CPU basic, 2 vCPU, 16 GB RAM).
6. Click **"Create Space"**.

### Step 3: Upload Project Files Directly
1. In your new Space, click the **"Files and versions"** tab.
2. Click **"Add file"** -> **"Upload files"**.
3. Unzip `StockGuard_AI_Deploy_247.zip` into a folder on your laptop, or drag-and-drop the files (`app.py`, `database.py`, `Dockerfile`, `requirements.txt`, `stockguard.db`, `yolov8n.pt`, etc.) directly into the browser upload box.
4. Click **"Commit changes to main"**.

### Step 4: Access Your Live Application
- Hugging Face automatically detects `Dockerfile`, installs dependencies, and launches Streamlit.
- Within 2-3 minutes, your public HTTPS URL will be active at:
  `https://huggingface.co/spaces/<your-username>/stockguard-ai`
- *Note on Free Tier:* Hugging Face Spaces free tier pauses if untouched for 48 hours. When someone opens the URL, it automatically wakes up in ~30 seconds. To run 24/7 without sleeping or to attach persistent storage, HF charges ~$5/month under Space Settings.

---

## 🖥️ Option 3: Linux Cloud VPS (DigitalOcean Droplet / AWS Lightsail / Hetzner)

A Virtual Private Server is a dedicated cloud machine in a data center. It is 100% yours, runs 24/7/365, and has true native SSD disk storage where `stockguard.db` lives directly on the filesystem.

### Pricing:
- **DigitalOcean Droplet:** $4 to $6/month (often includes $200 free credit for new users).
- **Hetzner Cloud:** ~€4/month (~$4.30).
- **AWS Lightsail:** $3.50/month (first 3 months free).

### Step-by-Step Deployment:
1. **Create the VPS:** Select **Ubuntu 24.04 LTS** with 1 GB or 2 GB RAM.
2. **Upload `StockGuard_AI_Deploy_247.zip`:**
   Use a free SFTP tool like **FileZilla** or **WinSCP**:
   - Host: `<Your-Server-Public-IP>`
   - Username: `root`
   - Password / SSH Key: Set during VPS creation.
   - Drag and drop `StockGuard_AI_Deploy_247.zip` into `/root/`.
3. **SSH into the Server & Run:**
   ```bash
   ssh root@<Your-Server-Public-IP>
   
   # Unzip project
   apt update && apt install -y unzip docker.io
   unzip StockGuard_AI_Deploy_247.zip -d stockguard
   cd stockguard
   
   # Build and launch Docker container in background (24/7)
   docker build -t stockguard-ai .
   docker run -d --name stockguard -p 8501:8501 -v /root/stockguard_data:/data --restart always stockguard-ai
   ```
4. **Automatic SSL / HTTPS Domain:**
   Install Caddy in 30 seconds for free, automatic SSL:
   ```bash
   apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
   curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
   curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | tee /etc/apt/sources.list.d/caddy-stable.list
   apt update && apt install -y caddy
   ```
   Add reverse proxy to `/etc/caddy/Caddyfile`:
   ```caddyfile
   yourdomain.com {
       reverse_proxy localhost:8501
   }
   ```
   Run `systemctl restart caddy`. You now have an enterprise-grade 24/7 setup!

---

## 📱 How to Install StockGuard AI as a PWA on Android & iOS

Once deployed to your public HTTPS URL:

### On Android (Google Chrome):
1. Open the public HTTPS URL in **Chrome**.
2. Tap the **three dots (⋮)** in the top right corner.
3. Tap **"Install App"** (or **"Add to Home screen"**).
4. Tap **Install**. StockGuard AI will appear on your app drawer and home screen with its custom shield icon and runs in full-screen standalone mode.

### On iPhone / iPad (Safari):
1. Open the public HTTPS URL in **Safari**.
2. Tap the **Share button** (square with an arrow pointing up).
3. Scroll down and tap **"Add to Home Screen"**.
4. Tap **Add**.

---

## 🔒 Security & Data Protection Checklist

1. **Passwords:** Werkzeug Scrypt cryptographic hashing is active. No plaintext passwords exist.
2. **Initial Admin Setup:** Admin `Jiya kumari` is configured. Public registration of Admin accounts is permanently locked.
3. **Staff Roles:** Public self-registration assigns the `staff` role with POS cashier, restocking, and scanning privileges, but blocks product deletion and catalog edits.
4. **Cross-Origin Security:** XSRF protection is strictly enforced in `.streamlit/config.toml`.
5. **Shared Database:** Every phone, tablet, and laptop connecting to the public HTTPS URL queries the exact same database. When a cashier sells an item on their mobile phone, stock is deducted in real-time on all other connected devices.
