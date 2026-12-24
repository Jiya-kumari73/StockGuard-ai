import os
from typing import List, Union

class Settings:
    PROJECT_NAME: str = "StockGuard AI"
    VERSION: str = "2.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Secret Key for JWT & Signing
    SECRET_KEY: str = os.getenv("SECRET_KEY", "stockguard-super-secret-production-key-change-in-env-2026")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440")) # 24 hours
    
    # Resolve project root (Stock-Ai directory)
    _CORE_DIR = os.path.dirname(os.path.abspath(__file__))
    _APP_DIR = os.path.dirname(_CORE_DIR)
    _BACKEND_DIR = os.path.dirname(_APP_DIR)
    _PROJECT_ROOT = os.path.dirname(_BACKEND_DIR)

    # Database Configuration (Defaults to canonical SQLite stockguard.db if DATABASE_URL is not provided)
    # If DATABASE_URL starts with postgres://, SQLAlchemy requires postgresql://
    raw_db_url = os.getenv("DATABASE_URL", "").strip()
    if not raw_db_url:
        db_path = os.getenv("DATABASE_PATH", "").strip()
        if not db_path:
            # Check canonical project root first, then current directory
            canonical_db = os.path.join(_PROJECT_ROOT, "stockguard.db")
            if os.path.exists(canonical_db):
                db_path = canonical_db
            elif os.path.exists("stockguard.db"):
                db_path = os.path.abspath("stockguard.db")
            else:
                db_path = canonical_db

        # Ensure forward slashes for SQLite URLs on Windows and correct prefix
        if not os.path.isabs(db_path) and not db_path.startswith("sqlite:"):
            abs_db_path = os.path.abspath(db_path)
            parent_dir = os.path.dirname(abs_db_path)
            if parent_dir:
                try:
                    os.makedirs(parent_dir, exist_ok=True)
                except OSError:
                    pass
            DATABASE_URL: str = f"sqlite:///{abs_db_path.replace(os.sep, '/')}"
        elif db_path.startswith("sqlite:"):
            DATABASE_URL: str = db_path
        else:
            abs_db_path = os.path.abspath(db_path)
            parent_dir = os.path.dirname(abs_db_path)
            if parent_dir:
                try:
                    os.makedirs(parent_dir, exist_ok=True)
                except OSError:
                    pass
            DATABASE_URL: str = f"sqlite:///{abs_db_path.replace(os.sep, '/')}"
    else:
        if raw_db_url.startswith("postgres://"):
            raw_db_url = raw_db_url.replace("postgres://", "postgresql+psycopg://", 1)
        elif raw_db_url.startswith("postgresql://") and not raw_db_url.startswith("postgresql+"):
            raw_db_url = raw_db_url.replace("postgresql://", "postgresql+psycopg://", 1)
        DATABASE_URL: str = raw_db_url

    # CORS Configuration
    default_cors = (
        "http://localhost:5173,"
        "http://localhost:5174,"
        "http://localhost:4173,"
        "http://localhost:3000,"
        "http://127.0.0.1:5173,"
        "http://127.0.0.1:5174,"
        "http://127.0.0.1:4173,"
        "http://127.0.0.1:3000,"
        "http://localhost:8501,"
        "https://stockguard-frontend.onrender.com"
    )
    raw_cors = os.getenv("CORS_ALLOWED_ORIGINS") or os.getenv("CORS_ORIGINS") or default_cors
    parsed_origins = [origin.strip().rstrip("/") for origin in raw_cors.split(",") if origin.strip()]
    prod_frontend = "https://stockguard-frontend.onrender.com"
    if prod_frontend not in parsed_origins and "*" not in parsed_origins:
        parsed_origins.append(prod_frontend)
    frontend_url = os.getenv("FRONTEND_URL", "").strip().rstrip("/")
    if frontend_url and frontend_url not in parsed_origins and "*" not in parsed_origins:
        parsed_origins.append(frontend_url)
    CORS_ORIGINS: List[str] = parsed_origins

    # Admin Setup Security
    ADMIN_SETUP_TOKEN: str = os.getenv("ADMIN_SETUP_TOKEN", "").strip()
    PUBLIC_URL: str = os.getenv("PUBLIC_URL", "").strip()

    # SMTP Configuration for Outbound Emails & Password Resets
    SMTP_SERVER: str = os.getenv("SMTP_SERVER", "").strip()
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME: str = os.getenv("SMTP_USERNAME", "").strip()
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "").strip()
    FROM_EMAIL: str = os.getenv("FROM_EMAIL", "noreply@stockguard.local").strip()
    FROM_NAME: str = os.getenv("FROM_NAME", "StockGuard AI Security").strip()
    SMTP_USE_TLS: bool = os.getenv("SMTP_USE_TLS", "true").lower() in ("true", "1", "yes")

    # Shelf Vision Model
    _default_yolo = os.path.join(_PROJECT_ROOT, "yolov8n.pt") if os.path.exists(os.path.join(_PROJECT_ROOT, "yolov8n.pt")) else "yolov8n.pt"
    YOLO_MODEL_PATH: str = os.getenv("YOLO_MODEL_PATH", _default_yolo)
    
    _default_samples = os.path.join(_PROJECT_ROOT, "samples") if os.path.exists(os.path.join(_PROJECT_ROOT, "samples")) else "samples"
    SAMPLES_DIR: str = os.getenv("SAMPLES_DIR", _default_samples)

settings = Settings()
