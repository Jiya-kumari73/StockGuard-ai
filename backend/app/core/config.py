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
    
    # Database Configuration (Defaults to local SQLite stockguard.db if DATABASE_URL is not provided)
    # If DATABASE_URL starts with postgres://, SQLAlchemy requires postgresql://
    raw_db_url = os.getenv("DATABASE_URL", "")
    if not raw_db_url:
        db_path = os.getenv("DATABASE_PATH", "stockguard.db")
        # Ensure relative path works nicely with SQLite
        if not os.path.isabs(db_path) and not db_path.startswith("sqlite:"):
            # Make sure it points correctly relative to root or current working dir
            DATABASE_URL: str = f"sqlite:///{os.path.abspath(db_path)}"
        elif db_path.startswith("sqlite:"):
            DATABASE_URL: str = db_path
        else:
            DATABASE_URL: str = f"sqlite:///{db_path}"
    else:
        if raw_db_url.startswith("postgres://"):
            raw_db_url = raw_db_url.replace("postgres://", "postgresql+psycopg://", 1)
        elif raw_db_url.startswith("postgresql://") and not raw_db_url.startswith("postgresql+"):
            raw_db_url = raw_db_url.replace("postgresql://", "postgresql+psycopg://", 1)
        DATABASE_URL: str = raw_db_url

    # CORS Configuration
    raw_cors = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000,http://localhost:8501")
    CORS_ORIGINS: List[str] = [origin.strip() for origin in raw_cors.split(",") if origin.strip()]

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
    YOLO_MODEL_PATH: str = os.getenv("YOLO_MODEL_PATH", "yolov8n.pt")
    SAMPLES_DIR: str = os.getenv("SAMPLES_DIR", "samples")

settings = Settings()
