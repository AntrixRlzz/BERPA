"""
backend/routers/users.py – CRUD de usuarios (solo admin puede crear/editar/eliminar).
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, asc, desc
from auth import get_current_user, require_admin, hash_password
from database import get_db
from models import User
from schemas import UserCreate, UserUpdate, UserResponse

router = APIRouter()
SORTABLE = {"name", "username", "role", "created_at", "active"}


@router.get("/", response_model=list[UserResponse])
async def list_users(
    sort_by:    str = Query("name", description="Campo de ordenamiento"),
    sort_order: str = Query("asc",  description="asc | desc"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    col = getattr(User, sort_by if sort_by in SORTABLE else "name")
    q   = select(User).order_by(asc(col) if sort_order == "asc" else desc(col))
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: AsyncSession = Depends(get_db),
                   _: User = Depends(get_current_user)):
    u = await db.get(User, user_id)
    if not u:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return u


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(payload: UserCreate, db: AsyncSession = Depends(get_db),
                      _: User = Depends(require_admin)):
    dup = await db.execute(select(User).where(User.username == payload.username))
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Username '{payload.username}' ya existe")
    u = User(name=payload.name, username=payload.username,
              password=hash_password(payload.password), role=payload.role)
    db.add(u)
    await db.flush()
    await db.refresh(u)
    return u


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, payload: UserUpdate,
                      db: AsyncSession = Depends(get_db),
                      _: User = Depends(require_admin)):
    u = await db.get(User, user_id)
    if not u:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    dup = await db.execute(
        select(User).where(User.username == payload.username, User.id != user_id)
    )
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Username '{payload.username}' ya existe")
    u.name     = payload.name
    u.username = payload.username
    u.role     = payload.role
    u.active   = payload.active
    if payload.password:
        u.password = hash_password(payload.password)
    await db.flush()
    await db.refresh(u)
    return u


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: int, db: AsyncSession = Depends(get_db),
                      current_user: User = Depends(require_admin)):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="No puedes eliminarte a ti mismo")
    u = await db.get(User, user_id)
    if not u:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    await db.delete(u)
