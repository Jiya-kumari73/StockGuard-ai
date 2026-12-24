from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, EmailStr, field_validator, model_validator, ConfigDict

# =========================================================
# Authentication & User Schemas
# =========================================================
class UserResponse(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    full_name: str
    role: str
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    role: Optional[str] = None
    exp: Optional[int] = None

class LoginRequest(BaseModel):
    username_or_email: Optional[str] = None
    username: Optional[str] = None
    email: Optional[str] = None
    password: str

    @model_validator(mode="before")
    @classmethod
    def resolve_identifier(cls, data: Any) -> Any:
        if isinstance(data, dict):
            ident = data.get("username_or_email") or data.get("username") or data.get("email")
            if ident:
                data["username_or_email"] = str(ident).strip()
        return data

    @field_validator("username_or_email")
    @classmethod
    def validate_identifier(cls, v: Optional[str]) -> str:
        if not v or not v.strip():
            raise ValueError("Username or email is required.")
        return v.strip()

class AdminSetupRequest(BaseModel):
    full_name: str
    email: str
    password: str
    confirm_password: str
    setup_token: Optional[str] = None

class StaffRegisterRequest(BaseModel):
    full_name: str
    email: str
    password: str
    confirm_password: str

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str
    confirm_password: str

class ForgotPasswordRequest(BaseModel):
    email_or_username: str

class ResetPasswordRequest(BaseModel):
    email_or_username: str
    reset_code: str
    new_password: str
    confirm_password: str

class AdminResetPasswordRequest(BaseModel):
    username: str
    new_password: str

class UserCreateRequest(BaseModel):
    username: str
    email: Optional[str] = None
    full_name: str
    password: str
    role: str = "staff"

# =========================================================
# Product Schemas
# =========================================================
class ProductBase(BaseModel):
    sku: str
    name: str
    category: str
    cost_price: float = Field(default=0.0, ge=0.0)
    selling_price: float = Field(default=0.0, ge=0.0)
    quantity: int = Field(default=0, ge=0)
    min_stock_level: int = Field(default=5, ge=0)
    max_capacity: int = Field(default=50, ge=1)
    yolo_mapping: Optional[str] = ""
    expected_shelf_count: int = Field(default=0, ge=0)

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    sku: Optional[str] = None
    name: Optional[str] = None
    category: Optional[str] = None
    cost_price: Optional[float] = Field(default=None, ge=0.0)
    selling_price: Optional[float] = Field(default=None, ge=0.0)
    quantity: Optional[int] = Field(default=None, ge=0)
    min_stock_level: Optional[int] = Field(default=None, ge=0)
    max_capacity: Optional[int] = Field(default=None, ge=1)
    yolo_mapping: Optional[str] = None
    expected_shelf_count: Optional[int] = Field(default=None, ge=0)

class ProductResponse(ProductBase):
    id: int
    detected_shelf_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    inventory_value: float = 0.0
    cost_value: float = 0.0
    profit_margin_pct: float = 0.0
    is_low_stock: bool = False

    model_config = ConfigDict(from_attributes=True)

# =========================================================
# Inventory & Stock Movement Schemas
# =========================================================
class RestockRequest(BaseModel):
    product_id: int
    quantity_to_add: int = Field(..., gt=0)
    reason: str = "Restock Shipment"

class StockMovementResponse(BaseModel):
    id: int
    product_id: Optional[int] = None
    sku: str
    product_name: str
    change_type: str
    quantity_change: int
    previous_stock: int
    new_stock: int
    reason: Optional[str] = ""
    user_username: Optional[str] = "system"
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

# =========================================================
# Billing & Sales Schemas
# =========================================================
class CartItemInput(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0)

class CheckoutRequest(BaseModel):
    cart_items: List[CartItemInput]
    payment_method: str = "Cash"
    customer_name: Optional[str] = "Walk-in Customer"
    discount_amount: float = Field(default=0.0, ge=0.0)
    tax_rate_pct: float = Field(default=0.0, ge=0.0)
    notes: Optional[str] = ""

class ReceiptItem(BaseModel):
    product_id: Optional[int] = None
    sku: str
    name: str
    quantity: int
    unit_price: float
    unit_cost: float
    total_price: float
    previous_stock: int
    new_stock: int

class ReceiptResponse(BaseModel):
    sale_id: int
    receipt_no: str
    date: str
    cashier: str
    customer: str
    payment_method: str
    items: List[ReceiptItem]
    subtotal: float
    discount: float
    tax: float
    grand_total: float
    profit: float
    notes: Optional[str] = ""

class SaleSummaryResponse(BaseModel):
    id: int
    receipt_no: str
    subtotal: float
    discount: float
    tax: float
    total_amount: float
    profit: float
    payment_method: str
    customer_name: Optional[str] = None
    cashier_username: str
    notes: Optional[str] = None
    created_at: Optional[datetime] = None
    items_count: Optional[int] = 0

    model_config = ConfigDict(from_attributes=True)

# =========================================================
# Vision & Shelf Scanner Schemas
# =========================================================
class DetectionItem(BaseModel):
    id: int
    class_name: str
    confidence: float
    confidence_pct: str
    bbox: List[float]

class PlanogramRow(BaseModel):
    product_name: str
    yolo_class: str
    detected_count: int
    expected_count: int
    discrepancy: int
    status: str
    sku: Optional[str] = None
    category: Optional[str] = None

class ShelfScanResponse(BaseModel):
    scan_id: Optional[str] = ""
    timestamp: str
    inference_ms: float
    total_items: int
    shelf_name: str
    counts_by_class: Dict[str, int]
    detections: List[DetectionItem]
    annotated_image_base64: str
    planogram_matrix: Optional[List[PlanogramRow]] = []

class SyncVisionRequest(BaseModel):
    counts_by_class: Dict[str, int]
    location: str = "Shelf Bay 1"

class SyncVisionResponse(BaseModel):
    total_detected: int
    discrepancies: int
    fulfillment_score: float

class AuditLogResponse(BaseModel):
    id: int
    shelf_location: str
    total_detected: int
    discrepancy_count: int
    fulfillment_score: float
    notes: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
Token.model_rebuild()

