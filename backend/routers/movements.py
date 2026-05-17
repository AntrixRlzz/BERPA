"""
backend/routers/movements.py – Registro de entradas/salidas con stock atómico.
POST /movements        → registra movimiento, actualiza stock, emite WS event
GET  /movements        → historial con ORDER BY y filtros
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, asc, desc, or_
from sqlalchemy.orm import joinedload

from database import get_db
from models import Movement, Product, User
from schemas import MovementCreate, MovementResponse
from auth import get_current_user
from ws_manager import manager

router = APIRouter()

SORTABLE = {
    "created_at", "type", "quantity",
}


def _build_response(m: Movement) -> dict:
    return {
        "id":          m.id,
        "product_id":  m.product_id,
        "type":        m.type,
        "quantity":    m.quantity,
        "notes":       m.notes or "",
        "user_id":     m.user_id,
        "created_at":  m.created_at,
        "code":        m.product.code        if m.product else "",
        "description": m.product.description if m.product else "",
        "user_name":   m.user.name           if m.user    else "",
    }


@router.get("/", response_model=list[MovementResponse])
async def list_movements(
    type:       str = Query("",            description="entrada | salida | vacío=todos"),
    search:     str = Query("",            description="Buscar en código o descripción"),
    sort_by:    str = Query("created_at",  description="Campo de ordenamiento"),
    sort_order: str = Query("desc",        description="asc | desc"),
    limit:      int = Query(100,           ge=1, le=1000),
    date_from:  str = Query("",            description="YYYY-MM-DD"),
    date_to:    str = Query("",            description="YYYY-MM-DD"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = (
        select(Movement)
        .options(joinedload(Movement.product), joinedload(Movement.user))
    )
    if type:
        q = q.where(Movement.type == type)
    if search:
        term = f"%{search}%"
        q = q.join(Product).where(or_(
            Product.code.ilike(term),
            Product.description.ilike(term),
        ))
    if date_from:
        q = q.where(Movement.created_at >= date_from)
    if date_to:
        q = q.where(Movement.created_at <= date_to + " 23:59:59")

    # ORDER BY: solo columnas de la propia tabla movements para seguridad
    col = getattr(Movement, sort_by if sort_by in SORTABLE else "created_at")
    q   = q.order_by(asc(col) if sort_order == "asc" else desc(col))
    q   = q.limit(limit)

    result = await db.execute(q)
    rows   = result.scalars().unique().all()
    return [_build_response(m) for m in rows]


@router.post("/", response_model=MovementResponse, status_code=status.HTTP_201_CREATED)
async def create_movement(
    payload: MovementCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Registra una entrada o salida.
    Usa SELECT … FOR UPDATE para bloqueo a nivel de fila y garantizar
    que no se sobrepasen los límites de stock en acceso concurrente.
    """
    # ── Bloqueo de fila + validación de stock ─────────────────────────────
    result = await db.execute(
        select(Product).where(Product.id == payload.product_id).with_for_update()
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    if payload.type == "salida":
        if product.stock < payload.quantity:
            raise HTTPException(
                status_code=422,
                detail=f"Stock insuficiente. Disponible: {product.stock} {product.unit}",
            )
        product.stock -= payload.quantity
    else:
        product.stock += payload.quantity

    # ── Crear movimiento ──────────────────────────────────────────────────
    movement = Movement(
        product_id=payload.product_id,
        type=payload.type,
        quantity=payload.quantity,
        notes=payload.notes,
        user_id=current_user.id,
    )
    db.add(movement)
    await db.flush()

    # Recargar con relaciones para la respuesta
    await db.refresh(movement, ["product", "user"])

    # ── Emitir evento WebSocket a TODOS los clientes ──────────────────────
    await manager.broadcast("movement_created", {
        "product_id":   product.id,
        "code":         product.code,
        "description":  product.description,
        "movement_type":payload.type,
        "quantity":     payload.quantity,
        "new_stock":    product.stock,
        "min_stock":    product.min_stock,
        "user":         current_user.username,
        "low_stock":    product.stock <= product.min_stock,
    })

    return _build_response(movement)
