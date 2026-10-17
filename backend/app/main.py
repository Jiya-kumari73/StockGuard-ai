import os
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.core.config import settings
from backend.app.database.session import engine, Base, SessionLocal
from sqlalchemy import text
from backend.app.models.entities import Product, StockMovement
from backend.app.api.routes import auth, users, products, inventory, billing, reports, vision, health

# Ensure tables exist
Base.metadata.create_all(bind=engine)

def check_and_migrate_schema():
    """Performs non-destructive schema checks and applies backwards-compatible column additions."""
    with engine.connect() as conn:
        try:
            if engine.dialect.name == "sqlite":
                res = conn.execute(text("PRAGMA table_info(products)")).fetchall()
                cols = {r[1] for r in res}
                if "created_at" not in cols and "id" in cols:
                    conn.execute(text("ALTER TABLE products ADD COLUMN created_at TIMESTAMP"))
                    conn.execute(text("UPDATE products SET created_at = datetime('now') WHERE created_at IS NULL"))
                    conn.commit()
        except Exception as e:
            print(f"[MIGRATION NOTE] {str(e)}")

check_and_migrate_schema()

def seed_catalog_if_empty():
    """Seeds default products into catalog if products table is empty."""
    db = SessionLocal()
    try:
        count = db.query(Product).count()
        if count == 0:
            seed_data = [
                ("BEV-BOT-01", "Beverage Bottle (Soda / Water)", "Beverages", 0.85, 1.99, 85, 20, 75, "bottle", 50),
                ("BEV-CAN-02", "Soda / Energy Can", "Beverages", 0.65, 1.49, 60, 15, 50, "cup", 30),
                ("PRD-BAN-01", "Organic Banana Cluster", "Fresh Produce", 0.70, 1.59, 35, 6, 25, "banana", 15),
                ("PRD-ORG-02", "Sun-Ripened Navel Orange", "Fresh Produce", 0.50, 1.19, 28, 5, 20, "orange", 12),
                ("PRD-APP-03", "Fresh Gala Apple", "Fresh Produce", 0.40, 0.99, 40, 6, 24, "apple", 16),
                ("SNK-BAG-01", "Artisan Snack Bag", "Packaged Snacks", 1.20, 2.79, 45, 8, 30, "sandwich", 20),
                ("PNT-CER-01", "Pantry Bowl / Cereal Box", "Pantry", 1.80, 3.49, 25, 4, 20, "bowl", 10),
                ("GEN-BOK-01", "Retail Catalog & Guide", "Media", 4.50, 9.99, 15, 3, 15, "book", 8),
            ]
            for sku, name, cat, cost, sell, qty, min_st, max_cap, yolo_map, exp_sh in seed_data:
                prod = Product(
                    sku=sku, name=name, category=cat, cost_price=cost, selling_price=sell,
                    quantity=qty, min_stock_level=min_st, max_capacity=max_cap,
                    yolo_mapping=yolo_map, expected_shelf_count=exp_sh, detected_shelf_count=0
                )
                db.add(prod)
                db.flush()
                mv = StockMovement(
                    product_id=prod.id, sku=sku, product_name=name,
                    change_type="INITIAL_STOCK", quantity_change=qty,
                    previous_stock=0, new_stock=qty, reason="System Initial Inventory Setup",
                    user_username="system"
                )
                db.add(mv)
            db.commit()
    except Exception as e:
        db.rollback()
        print(f"[SEED ERROR] {str(e)}")
    finally:
        db.close()

seed_catalog_if_empty()

app = FastAPI(
    title="StockGuard AI REST API",
    description="Production-Ready Full-Stack Retail Shop Management, AI Shelf Vision, and Inventory Control API.",
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS
origins = settings.CORS_ORIGINS
# If wildcards or dev environments, handle safely
if "*" in origins:
    allow_origins = ["*"]
    allow_credentials = False
else:
    allow_origins = origins
    allow_credentials = True

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Centralized Error Handlers
@app.exception_handler(StarletteHTTPException)
async def custom_http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "status_code": exc.status_code}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for err in exc.errors():
        loc = " -> ".join([str(x) for x in err.get("loc", [])])
        msg = err.get("msg", "Validation error")
        errors.append(f"{loc}: {msg}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "; ".join(errors), "errors": exc.errors()}
    )

# Include API Routers under /api/v1
app.include_router(health.router, prefix=settings.API_V1_STR, tags=["Health"])
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["Authentication"])
app.include_router(users.router, prefix=f"{settings.API_V1_STR}/users", tags=["Users"])
app.include_router(products.router, prefix=f"{settings.API_V1_STR}/products", tags=["Products"])
app.include_router(inventory.router, prefix=f"{settings.API_V1_STR}/inventory", tags=["Inventory"])
app.include_router(billing.router, prefix=f"{settings.API_V1_STR}/billing", tags=["Billing & POS"])
app.include_router(reports.router, prefix=f"{settings.API_V1_STR}/reports", tags=["Reports & Analytics"])
app.include_router(vision.router, prefix=f"{settings.API_V1_STR}/vision", tags=["Shelf Vision AI"])

@app.get("/")
def root():
    return {
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "docs": "/docs",
        "api": f"{settings.API_V1_STR}/health"
    }
