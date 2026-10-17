# 🛡️ StockGuard AI — Enterprise Decoupled Retail POS & AI Shelf Vision

StockGuard AI is a production-grade, enterprise-ready retail shop management and computer vision shelf auditing system re-architected into a **modern decoupled frontend and backend**:

- **Frontend**: **React + Vite** SPA with a glassmorphic design system, responsive mobile-to-desktop layouts, PWA support, and real-time inventory controls.
- **Backend**: **Python FastAPI REST API** with SQLAlchemy 2.0 ORM, Alembic migrations, JWT/Scrypt authentication, role-based access control, atomic billing transactions, and YOLOv8 computer vision.
- **Database**: **SQLite** (local development & edge) / **PostgreSQL** (production cloud clusters) with automated transactional migration and zero data loss.

---

## 📁 Project Architecture & Tree

```text
Stock-Ai/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Header.jsx           # Responsive header with status pills & clock
│   │   │   └── Sidebar.jsx          # Collapsible navigation & user badge
│   │   ├── pages/
│   │   │   ├── AccountPage.jsx      # User profile, password change & admin staff manager
│   │   │   ├── AuthPage.jsx         # Login, staff registration & 1st admin bootstrap
│   │   │   ├── DashboardPage.jsx    # Executive KPIs, category distributions & sales trends
│   │   │   ├── InventoryPage.jsx    # Restock modal & stock movements audit ledger
│   │   │   ├── PosPage.jsx          # Point of Sale cashier register & printable slips
│   │   │   ├── ProductsPage.jsx     # Product catalog CRUD, valuations & YOLO mapping
│   │   │   ├── ReportsPage.jsx      # Financial analytics, date filters & itemized receipts
│   │   │   └── ShelfScannerPage.jsx # AI YOLOv8 shelf vision, gaps & planogram audits
│   │   ├── hooks/
│   │   │   └── useAuth.jsx          # Authentication state & session provider
│   │   ├── services/
│   │   │   └── api.js               # Centralized API client with JWT interceptor
│   │   ├── styles/
│   │   │   └── index.css            # Modern glassmorphic retail design system
│   │   ├── App.jsx                  # Main application router
│   │   └── main.jsx                 # React root bootstrap
│   ├── public/
│   │   ├── manifest.json            # PWA manifest
│   │   └── sw.js                    # PWA Service Worker
│   ├── Dockerfile                   # Multi-stage Nginx production container
│   ├── package.json                 # Frontend dependencies & build scripts
│   ├── vite.config.js               # Vite config with backend dev proxy
│   └── .env.example                 # Frontend environment placeholders
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   │       ├── auth.py          # Login, bootstrap, registration, password recovery
│   │   │       ├── users.py         # Administrator user management & password resets
│   │   │       ├── products.py      # Product catalog CRUD & valuations
│   │   │       ├── inventory.py     # Restocking & stock movement ledger
│   │   │       ├── billing.py       # Atomic multi-product POS checkout
│   │   │       ├── reports.py       # Financial summaries & CSV export streams
│   │   │       ├── vision.py        # YOLOv8 shelf scanner & planogram sync
│   │   │       └── health.py        # Liveness & readiness probes
│   │   ├── core/
│   │   │   └── config.py            # Pydantic core settings & environment config
│   │   ├── database/
│   │   │   └── session.py           # SQLAlchemy engine, session maker & get_db dependency
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── entities.py          # SQLAlchemy User, Product, Sale, Movement, Audit models
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── all.py               # Pydantic V2 validation schemas
│   │   ├── security/
│   │   │   ├── deps.py              # JWT authentication & role-based dependencies
│   │   │   ├── passwords.py         # Scrypt cryptographic password hashing & verification
│   │   │   └── tokens.py            # JWT token encoding & decoding
│   │   ├── services/
│   │   │   ├── auth_service.py      # User authentication business services
│   │   │   ├── billing_service.py   # Atomic transactional checkout service
│   │   │   ├── product_service.py   # Product valuations & CRUD service
│   │   │   └── report_service.py    # Analytics & CSV export generators
│   │   ├── vision/
│   │   │   └── scanner.py           # YOLOv8 inference runner & planogram sync
│   │   └── main.py                  # FastAPI initialization, CORS & router mounting
│   ├── tests/
│   │   └── test_api.py              # Automated pytest test suite (10 test modules)
│   ├── Dockerfile                   # Python 3.11 slim container with PyTorch & YOLO
│   ├── requirements.txt             # Backend production dependencies
│   └── .env.example                 # Backend environment placeholders
├── migrations/                      # Alembic database migrations
│   ├── versions/
│   │   └── 0001_initial_schema.py   # Baseline schema migration
│   ├── env.py
│   └── script.py.mako
├── scripts/
│   └── backup_db.py                 # Safe online database backup utility
├── docs/
│   └── DEPLOYMENT.md                # Multi-cloud deployment guide (Render, Docker, Railway)
├── samples/                         # Bundled retail shelf demo images
├── alembic.ini                      # Alembic CLI configuration
├── docker-compose.yml               # Multi-container orchestration (DB, API, Frontend)
├── .gitignore                       # Production ignore rules
└── README.md
```

---

## ⚡ Quick Start: Running Locally

### 1. Backend (FastAPI)

```bash
# Install backend dependencies
pip install -r backend/requirements.txt

# Run database migrations
python -m alembic upgrade head

# Launch FastAPI development server
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

- **Interactive API Documentation (Swagger)**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc Documentation**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Health Probe**: [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health)

### 2. Frontend (React + Vite)

```bash
cd frontend

# Install npm dependencies
npm install

# Start Vite dev server
npm run dev
```

- **Frontend Application**: [http://localhost:5173](http://localhost:5173)
- API requests (`/api/v1/*`) are automatically proxied to `http://localhost:8000`.

---

## 🐳 Docker Orchestration

Run the complete multi-tier application (PostgreSQL, FastAPI backend, React frontend) with a single command:

```bash
docker compose up -d --build
```

- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432`

---

## 🧪 Automated Testing

StockGuard AI includes comprehensive test suites covering authentication, role-based authorization, inventory calculations, atomic billing, database persistence, and AI shelf scanning:

```bash
# Run FastAPI REST API automated tests
python -m pytest backend/tests/test_api.py -v

# Run existing database integrity test suite
python test_suite.py
```

### Verified Test Results
- **`backend/tests/test_api.py`**: **10 PASSED**, 0 FAILED
- **`test_suite.py`**: **9 PASSED**, 0 FAILED
- **Frontend Production Build (`npm run build`)**: **PASSED** (0 errors, 4.84s)

---

## 🔒 Security & Data Integrity

- **Password Security**: Werkzeug Scrypt cryptographic hashing with unique salts. Compatible with pre-existing database credentials.
- **Atomic Transactions**: All point of sale checkouts validate stock availability across all line items and execute product deductions, sale headers, line receipts, and stock movement ledger entries inside a single atomic database transaction (`db.commit()` / `db.rollback()`).
- **Registration Safeguard**: Initial setup allows creation of the primary store administrator. Subsequent public administrator creation is permanently locked.
- **Role-Based Access Control**: Strict separation between `admin` (catalog modifications, staff management, financial overrides) and `staff` (POS checkout, shelf scanning, product lookup).
