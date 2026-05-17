"""
backend/schemas.py – Esquemas Pydantic para validación de datos.
"""
from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Optional


# ── Auth ──────────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    user_id:      int
    username:     str
    name:         str
    role:         str


# ── Usuarios ──────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    name:     str
    username: str
    password: str
    role:     str = "usuario"

class UserUpdate(BaseModel):
    name:     str
    username: str
    role:     str
    active:   int
    password: Optional[str] = None

class UserResponse(BaseModel):
    id:         int
    name:       str
    username:   str
    role:       str
    active:     int
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Productos ─────────────────────────────────────────────────────────────────

class ProductCreate(BaseModel):
    code:         str
    description:  str
    category:     str
    location:     str
    unit:         str = "piezas"
    stock:        int = 0
    min_stock:    int = 5
    image_path:   Optional[str] = None
    shelf_letter: Optional[str] = None
    shelf_number: Optional[str] = None

    @field_validator("code")
    @classmethod
    def code_upper(cls, v: str) -> str:
        return v.strip().upper()

class ProductUpdate(ProductCreate):
    pass

class ProductResponse(ProductCreate):
    id:         int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── Movimientos ───────────────────────────────────────────────────────────────

class MovementCreate(BaseModel):
    product_id: int
    type:       str   # "entrada" | "salida"
    quantity:   int
    notes:      str = ""

    @field_validator("type")
    @classmethod
    def valid_type(cls, v: str) -> str:
        if v not in ("entrada", "salida"):
            raise ValueError("type debe ser 'entrada' o 'salida'")
        return v

    @field_validator("quantity")
    @classmethod
    def positive_qty(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("quantity debe ser mayor que 0")
        return v

class MovementResponse(BaseModel):
    id:          int
    product_id:  int
    type:        str
    quantity:    int
    notes:       str
    user_id:     int
    created_at:  datetime
    # campos extras via join
    code:        str = ""
    description: str = ""
    user_name:   str = ""

    model_config = {"from_attributes": True}


# ── Dashboard ─────────────────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_products:  int
    total_entries:   int
    total_exits:     int
    low_stock:       int
    movements_today: int

class DailyMovement(BaseModel):
    day:     str
    entries: int
    exits:   int

class TopProduct(BaseModel):
    code:        str
    description: str
    total_moved: int

class StockByLocation(BaseModel):
    location:    str
    total_stock: int


# ── WebSocket eventos ─────────────────────────────────────────────────────────

class WSEvent(BaseModel):
    event: str
    data:  dict
