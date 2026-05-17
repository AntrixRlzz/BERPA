"""
backend/routers/products.py – CRUD de productos con ORDER BY dinámico.
GET    /products          → lista con búsqueda, filtro y ORDER BY
POST   /products          → crear
PUT    /products/{id}     → editar
DELETE /products/{id}     → eliminar
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, asc, desc, func
from typing import Optional

from database import get_db
from models import Product, User
from schemas import ProductCreate, ProductUpdate, ProductResponse
from auth import get_current_user, require_admin

router = APIRouter()

# Columnas permitidas para ORDER BY (seguridad contra SQL injection)
SORTABLE = {
    "code", "description", "category", "location",
    "unit", "stock", "min_stock", "created_at", "updated_at",
}


def _order(sort_by: str, sort_order: str):
    col = getattr(Product, sort_by if sort_by in SORTABLE else "description")
    return asc(col) if sort_order.lower() == "asc" else desc(col)


@router.get("/", response_model=list[ProductResponse])
async def list_products(
    search:     str = Query("", description="Buscar en código, descripción o categoría"),
    category:   str = Query("", description="Filtrar por categoría exacta"),
    sort_by:    str = Query("description", description="Campo de ordenamiento"),
    sort_order: str = Query("asc",         description="asc | desc"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = select(Product)
    if search:
        term = f"%{search}%"
        q = q.where(or_(
            Product.code.ilike(term),
            Product.description.ilike(term),
            Product.category.ilike(term),
        ))
    if category:
        q = q.where(Product.category == category)
    q = q.order_by(_order(sort_by, sort_order))
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/low-stock", response_model=list[ProductResponse])
async def low_stock(db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)):
    q = select(Product).where(Product.stock <= Product.min_stock).order_by(asc(Product.stock))
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    p = await db.get(Product, product_id)
    if not p:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return p


@router.post("/", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    payload: ProductCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    # Verificar código único
    existing = await db.execute(select(Product).where(Product.code == payload.code))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Código '{payload.code}' ya existe")
    p = Product(**payload.model_dump())
    db.add(p)
    await db.flush()
    await db.refresh(p)
    return p


@router.put("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    p = await db.get(Product, product_id)
    if not p:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    # Verificar código único (excepto el propio)
    dup = await db.execute(
        select(Product).where(Product.code == payload.code, Product.id != product_id)
    )
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Código '{payload.code}' ya existe")

    for field, value in payload.model_dump().items():
        setattr(p, field, value)
    await db.flush()
    await db.refresh(p)
    return p


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    p = await db.get(Product, product_id)
    if not p:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    await db.delete(p)
