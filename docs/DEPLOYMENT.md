# StockGuard AI - Production Multi-Tier Deployment Guide

This guide details how to deploy the decoupled StockGuard AI system with a **FastAPI backend** and **React + Vite frontend** across various production hosting platforms (Render, Railway, Fly.io, Vercel, Netlify, AWS, or Docker).

---

## 1. Architecture Overview

```
                      +-----------------------------+
                      |       Client Browser        |
                      +--------------+--------------+
                                     |
               HTTPS (Static CDN / Vercel / Netlify / Nginx)
                                     v
                      +-----------------------------+
                      |  React + Vite Frontend SPA  |
                      |   (Runs on Port 5173 / 80)  |
                      +--------------+--------------+
                                     |
                         REST API (JSON over HTTPS)
                                     v
                      +-----------------------------+
                      |   FastAPI REST API Backend  |
                      |   (Runs on Port 8000 / Uvicorn)
                      +--------------+--------------+
                                     |
                    SQLAlchemy 2.0 + Alembic Migrations
                                     v
                      +-----------------------------+
                      |  PostgreSQL / SQLite DB     |
                      | (stockguard_db / stockguard)|
                      +-----------------------------+
```

---

## 2. Environment Variables

### Backend Configuration

| Variable | Required | Description | Example |
| :--- | :---: | :--- | :--- |
| `DATABASE_URL` | Yes | Database connection string | `postgresql://user:pass@host:5432/stockguard` or `sqlite:///./stockguard.db` |
| `SECRET_KEY` | Yes | Min 32-character secret for signing JWTs | `a8f3b20c4e1d9...` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | JWT expiration duration in minutes (Default: 1440) | `1440` (24 hours) |
| `CORS_ORIGINS` | Yes | Comma-separated list of permitted frontend origins | `https://your-frontend.vercel.app,http://localhost:5173` |
| `ADMIN_SETUP_TOKEN` | No | Secret token required during initial admin setup | `secret-admin-bootstrap-token` |
| `PORT` | No | Port for Uvicorn server (assigned by host) | `8000` |
| `SMTP_SERVER` | No | Outbound mail server for password resets | `smtp-relay.brevo.com` |
| `SMTP_PORT` | No | SMTP port (usually 587 or 465) | `587` |
| `SMTP_USERNAME` | No | SMTP login username | `apikey` |
| `SMTP_PASSWORD` | No | SMTP secret / app password | `your-smtp-key` |
| `FROM_EMAIL` | No | Sender address | `noreply@yourstore.com` |
| `FROM_NAME` | No | Sender display name | `StockGuard AI Security` |

### Frontend Configuration

| Variable | Required | Description | Example |
| :--- | :---: | :--- | :--- |
| `VITE_API_URL` | Yes | Full base URL of the deployed FastAPI backend | `https://api.yourstore.com/api/v1` or `/api/v1` |

---

## 3. Local Development Setup

### Backend Setup

```bash
# 1. Install dependencies
pip install -r backend/requirements.txt

# 2. Run database migrations
python -m alembic upgrade head

# 3. Start FastAPI dev server
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

Interactive OpenAPI Swagger docs will be available at: `http://localhost:8000/docs`.

### Frontend Setup

```bash
# 1. Move to frontend directory
cd frontend

# 2. Install dependencies
npm install

# 3. Start Vite development server
npm run dev
```

Frontend application will be live at: `http://localhost:5173`.
All `/api/*` calls are automatically proxied to `http://localhost:8000`.

---

## 4. Docker Deployment

### Using Docker Compose (Full Stack with PostgreSQL)

```bash
# Build and run backend, frontend, and PostgreSQL together
docker compose up -d --build

# View logs
docker compose logs -f

# Stop all containers
docker compose down
```

---

## 5. Cloud Platform Deployments

### Option A: Render.com (Decoupled Services)

1. **PostgreSQL Database:**
   - Create a new **PostgreSQL** instance on Render.
   - Note the Internal/External Database URL.

2. **FastAPI Web Service:**
   - Create a **Web Service** pointing to your repository.
   - Root Directory: Leave empty or `.`
   - Build Command: `pip install -r backend/requirements.txt && pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu`
   - Start Command: `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`
   - Set Environment Variables: `DATABASE_URL`, `SECRET_KEY`, `CORS_ORIGINS`.

3. **React Static Site:**
   - Create a **Static Site** on Render.
   - Root Directory: `frontend`
   - Build Command: `npm install && npm run build`
   - Publish Directory: `dist`
   - Set Environment Variable: `VITE_API_URL` = `https://<your-backend>.onrender.com/api/v1`

### Option B: Railway.app

1. Deploy PostgreSQL template on Railway.
2. Deploy backend service using `backend/Dockerfile` with `DATABASE_URL` linked to PostgreSQL.
3. Deploy frontend service using `frontend/Dockerfile` or static build, setting `VITE_API_URL` to the public Railway backend domain.

---

## 6. Database Migration & Backup Procedure

### Automated Backup Script

A database backup script is provided in `scripts/backup_db.py`. To take a snapshot:

```bash
python scripts/backup_db.py
```

### Running Migrations

To apply database revisions safely without data loss:

```bash
python -m alembic upgrade head
```
